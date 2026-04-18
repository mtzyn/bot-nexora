import discord
from discord.ext import commands, tasks
from datetime import datetime, timezone
import aiohttp
import config

class YouTube(commands.Cog):
    def __init__(self, bot):
        self.bot            = bot
        self.ultimo_video   = None   # ID del último video anunciado
        self.check_videos.start()

    def cog_unload(self):
        self.check_videos.cancel()

    # ──────────────────────────────────────────────────────────
    # Loop: revisa nuevos videos cada 15 minutos
    # ──────────────────────────────────────────────────────────
    @tasks.loop(minutes=15)
    async def check_videos(self):
        if not config.YOUTUBE_API_KEY:
            return  # API key no configurada, omitir

        url = (
            f"https://www.googleapis.com/youtube/v3/search"
            f"?key={config.YOUTUBE_API_KEY}"
            f"&channelId={config.YOUTUBE_CHANNEL_ID}"
            f"&part=snippet,id&order=date&maxResults=1&type=video"
        )

        try:
            async with aiohttp.ClientSession() as session:
                async with session.get(url) as resp:
                    if resp.status != 200:
                        return
                    data = await resp.json()

            items = data.get("items", [])
            if not items:
                return

            video    = items[0]
            video_id = video["id"].get("videoId")

            if not video_id or video_id == self.ultimo_video:
                return  # Ya anunciado

            self.ultimo_video = video_id
            snippet    = video["snippet"]
            titulo     = snippet["title"]
            miniatura  = snippet["thumbnails"]["high"]["url"]
            publicado  = snippet["publishedAt"]
            descripcion = snippet.get("description", "")[:200]
            video_url  = f"https://www.youtube.com/watch?v={video_id}"

            await self._anunciar_video(titulo, descripcion, miniatura, video_url, publicado)

        except Exception as e:
            print(f"[YouTube] Error: {e}")

    @check_videos.before_loop
    async def before_check(self):
        await self.bot.wait_until_ready()

    # ──────────────────────────────────────────────────────────
    # Publicar anuncio de nuevo video
    # ──────────────────────────────────────────────────────────
    async def _anunciar_video(self, titulo, descripcion, miniatura, url, publicado):
        canal = self.bot.get_channel(config.CANAL_YOUTUBE_ID)
        if not canal:
            return

        embed = discord.Embed(
            title=f"🎥 ¡Nuevo video de {config.NOMBRE_YOUTUBER}!",
            description=f"**{titulo}**\n\n{descripcion}...\n\n[▶️ Ver ahora]({url})",
            color=0xFF0000,  # Rojo YouTube
            url=url,
            timestamp=datetime.now(timezone.utc)
        )
        embed.set_image(url=miniatura)
        embed.set_footer(text=f"Publicado • {config.YOUTUBE_URL}")

        # Mención a suscriptores (si tienen rol)
        rol_sub = canal.guild.get_role(config.ROL_SUSCRIPTOR_ID)
        mención = rol_sub.mention if rol_sub else "@here"

        await canal.send(content=f"{mención} ¡Nuevo video!", embed=embed)

    # ──────────────────────────────────────────────────────────
    # Comando: anunciar video manualmente
    # ──────────────────────────────────────────────────────────
    @discord.app_commands.default_permissions(administrator=True)
    @discord.app_commands.command(name="anunciar_video", description="Anuncia un video de YouTube manualmente")
    @discord.app_commands.checks.has_permissions(administrator=True)
    async def anunciar_video_manual(
        self,
        interaction: discord.Interaction,
        url_video: str,
        titulo: str,
        descripcion: str = ""
    ):
        video_id = url_video.split("v=")[-1].split("&")[0] if "v=" in url_video else url_video.split("/")[-1]
        miniatura = f"https://img.youtube.com/vi/{video_id}/maxresdefault.jpg"
        self.ultimo_video = video_id

        await self._anunciar_video(titulo, descripcion, miniatura, url_video, "")
        await interaction.response.send_message("✅ Video anunciado.", ephemeral=True)

    # ──────────────────────────────────────────────────────────
    # Comando: dar rol de suscriptor manualmente
    # ──────────────────────────────────────────────────────────
    @discord.app_commands.default_permissions(administrator=True)
    @discord.app_commands.command(name="dar_rol_suscriptor", description="Asigna el rol de suscriptor a un miembro")
    @discord.app_commands.checks.has_permissions(manage_roles=True)
    async def dar_rol_suscriptor(self, interaction: discord.Interaction, miembro: discord.Member):
        rol = interaction.guild.get_role(config.ROL_SUSCRIPTOR_ID)
        if not rol:
            await interaction.response.send_message("Rol de suscriptor no encontrado.", ephemeral=True)
            return
        await miembro.add_roles(rol)
        await interaction.response.send_message(
            f"✅ {miembro.mention} ahora tiene el rol de suscriptor.", ephemeral=True
        )

    # ──────────────────────────────────────────────────────────
    # Comando: embed de info del canal de YouTube
    # ──────────────────────────────────────────────────────────
    @discord.app_commands.default_permissions(administrator=True)
    @discord.app_commands.command(name="youtube_info", description="Muestra información del canal de YouTube")
    async def youtube_info(self, interaction: discord.Interaction):
        embed = discord.Embed(
            title=f"📺 Canal de {config.NOMBRE_YOUTUBER}",
            description=(
                f"¡Suscríbete para apoyar al creador y no perderte ningún video!\n\n"
                f"🔗 {config.YOUTUBE_URL}\n\n"
                f"🔔 Activa las notificaciones para enterarte primero"
            ),
            color=0xFF0000
        )
        embed.add_field(
            name="¿Tienes rol de suscriptor?",
            value=f"Habla con el staff para que te asignen el rol {interaction.guild.get_role(config.ROL_SUSCRIPTOR_ID).mention if interaction.guild.get_role(config.ROL_SUSCRIPTOR_ID) else '@suscriptor'}",
            inline=False
        )
        await interaction.response.send_message(embed=embed)


async def setup(bot):
    await bot.add_cog(YouTube(bot))
