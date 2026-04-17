import discord
from discord.ext import commands
from datetime import datetime, timezone
from PIL import Image, ImageDraw, ImageFont
import aiohttp
import io
import config

BG_BIENVENIDA = "https://cdn.discordapp.com/attachments/1070115904362381314/1493133406152822916/5ae6a8833d_minecrafts-hidden-valley.webp?ex=69dddc59&is=69dc8ad9&hm=2b180b39b0f9638c9ee8be11458c05e081c0c9800aa0a62691d2b84930da1b00&"
BG_DESPEDIDA  = "https://assets.badlion.net/blog/minecraft-backgrounds/campfire-mountain.webp"

# Fuentes de Windows (bold y regular)
try:
    FONT_BIG   = ImageFont.truetype("C:/Windows/Fonts/arialbd.ttf", 44)
    FONT_SMALL = ImageFont.truetype("C:/Windows/Fonts/arial.ttf",   26)
except Exception:
    FONT_BIG   = ImageFont.load_default()
    FONT_SMALL = ImageFont.load_default()


async def generar_imagen(member: discord.Member, bg_url: str, titulo: str, color_titulo: tuple) -> io.BytesIO:
    avatar_url = str(member.display_avatar.with_size(256).with_format("png"))

    async with aiohttp.ClientSession() as session:
        async with session.get(bg_url) as r:
            bg_bytes = await r.read()
        async with session.get(avatar_url) as r:
            av_bytes = await r.read()

    W, H = 600, 220
    bg = Image.open(io.BytesIO(bg_bytes)).convert("RGBA").resize((W, H))

    overlay = Image.new("RGBA", (W, H), (0, 0, 0, 110))
    bg = Image.alpha_composite(bg, overlay)
    draw = ImageDraw.Draw(bg)

    # ── Avatar circular ───────────────────────────────────────
    AV = 110
    av_img = Image.open(io.BytesIO(av_bytes)).convert("RGBA").resize((AV, AV))
    mask = Image.new("L", (AV, AV), 0)
    ImageDraw.Draw(mask).ellipse((0, 0, AV, AV), fill=255)
    av_img.putalpha(mask)

    BORDE = AV + 10
    circle_bg = Image.new("RGBA", (BORDE, BORDE), (0, 0, 0, 0))
    ImageDraw.Draw(circle_bg).ellipse((0, 0, BORDE, BORDE), fill=color_titulo)

    av_x = (W - AV) // 2
    av_y = 20
    bg.paste(circle_bg, (av_x - 5, av_y - 5), circle_bg)
    bg.paste(av_img,    (av_x, av_y),          av_img)

    # ── Textos ────────────────────────────────────────────────
    WHITE = (255, 255, 255, 255)
    BLACK = (0, 0, 0, 200)
    cx = W // 2
    ty = av_y + AV + 14

    draw.text((cx + 2, ty + 2), titulo,              font=FONT_BIG,   fill=BLACK,        anchor="mt")
    draw.text((cx,     ty),     titulo,              font=FONT_BIG,   fill=color_titulo, anchor="mt")

    ny = ty + 50
    draw.text((cx + 1, ny + 1), member.display_name, font=FONT_SMALL, fill=BLACK,        anchor="mt")
    draw.text((cx,     ny),     member.display_name, font=FONT_SMALL, fill=WHITE,        anchor="mt")

    out = io.BytesIO()
    bg.convert("RGB").save(out, "PNG")
    out.seek(0)
    return out


class Welcome(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @commands.Cog.listener()
    async def on_member_join(self, member: discord.Member):
        if member.guild.id != config.GUILD_ID:
            return

        guild = member.guild

        # 1. Rol sin verificar
        rol_sv = guild.get_role(config.ROL_SIN_VERIFICAR_ID)
        if rol_sv:
            try:
                await member.add_roles(rol_sv, reason="Nuevo miembro — pendiente de verificación")
            except discord.Forbidden:
                pass

        # 2. Imagen de bienvenida generada
        canal = self.bot.get_channel(config.CANAL_BIENVENIDA_ID)
        if canal:
            try:
                img = await generar_imagen(
                    member,
                    bg_url=BG_BIENVENIDA,
                    titulo="BIENVENID@",
                    color_titulo=(0, 210, 150, 255)   # teal
                )
                await canal.send(
                    content=f"¡Bienvenido/a {member.mention} a **{config.NOMBRE_SERVIDOR}**! 🎉",
                    file=discord.File(img, filename="bienvenida.png")
                )
            except Exception as e:
                print(f"[Welcome] Error generando imagen: {e}")
                await canal.send(f"¡Bienvenido/a {member.mention} a **{config.NOMBRE_SERVIDOR}**! 🎉")

        # 3. DM de bienvenida
        try:
            dm_texto = config.DM_BIENVENIDA.format(
                nombre=member.display_name,
                servidor=guild.name,
                youtuber=config.NOMBRE_YOUTUBER,
                youtuber2=config.NOMBRE_YOUTUBER_2,
                yt_url=config.YOUTUBE_URL
            )
            embed_dm = discord.Embed(description=dm_texto, color=config.COLOR_BIENVENIDA)
            embed_dm.set_thumbnail(url=guild.icon.url if guild.icon else None)
            await member.send(embed=embed_dm)
        except discord.Forbidden:
            pass

    @commands.Cog.listener()
    async def on_member_remove(self, member: discord.Member):
        if member.guild.id != config.GUILD_ID:
            return
        canal = self.bot.get_channel(config.CANAL_DESPEDIDA_ID)
        if canal:
            try:
                img = await generar_imagen(
                    member,
                    bg_url=BG_DESPEDIDA,
                    titulo="HASTA LUEGO",
                    color_titulo=(220, 100, 80, 255)   # naranja/rojo
                )
                await canal.send(
                    content=f"**{member.display_name}** ha abandonado **{config.NOMBRE_SERVIDOR}**. 👋",
                    file=discord.File(img, filename="despedida.png")
                )
            except Exception as e:
                print(f"[Despedida] Error generando imagen: {e}")
                await canal.send(f"**{member.display_name}** ha abandonado el servidor. 👋")

    def _fmt_antiguedad(self, dias: int) -> str:
        if dias < 1:
            return "Hoy"
        elif dias < 30:
            return f"{dias} días"
        elif dias < 365:
            return f"{dias // 30} meses"
        else:
            años = dias // 365
            return f"{años} año{'s' if años > 1 else ''}"

    def _check_hito(self, count: int) -> str | None:
        hitos = {
            100:   "🎊 ¡Somos 100 miembros!",
            500:   "🔥 ¡500 miembros!",
            1000:  "🚀 ¡1,000 miembros!",
            5000:  "🌟 ¡5,000 miembros!",
            10000: "🏆 ¡10,000 miembros!",
        }
        return hitos.get(count)


async def setup(bot):
    await bot.add_cog(Welcome(bot))
