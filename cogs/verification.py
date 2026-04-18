import discord
from discord.ext import commands
from datetime import datetime, timezone
import asyncio
import config

# Diccionario: user_id → tarea de kick pendiente
pending_kicks: dict[int, asyncio.Task] = {}

EMOJI_VERIFICAR = "✅"


async def verificar_miembro(member: discord.Member, guild: discord.Guild, bot):
    rol_verificado = guild.get_role(config.ROL_VERIFICADO_ID)
    rol_sv         = guild.get_role(config.ROL_SIN_VERIFICAR_ID)

    try:
        if rol_verificado:
            await member.add_roles(rol_verificado, reason="Verificación completada")
        if rol_sv and rol_sv in member.roles:
            await member.remove_roles(rol_sv, reason="Verificación completada")
    except discord.Forbidden:
        return

    # Cancelar kick pendiente
    task = pending_kicks.pop(member.id, None)
    if task and not task.done():
        task.cancel()

    # Log
    canal_log = bot.get_channel(config.CANAL_LOGS_ID)
    if canal_log:
        log_embed = discord.Embed(
            title="✅ Miembro verificado",
            color=config.COLOR_VERIFICADO,
            timestamp=datetime.now(timezone.utc)
        )
        log_embed.add_field(name="Usuario", value=f"{member.mention} (`{member.id}`)", inline=True)
        log_embed.set_thumbnail(url=member.display_avatar.url)
        await canal_log.send(embed=log_embed)


async def kick_task(member: discord.Member, guild: discord.Guild, bot):
    await asyncio.sleep(config.TIEMPO_KICK_MINUTOS * 60)

    rol_verificado = guild.get_role(config.ROL_VERIFICADO_ID)
    if rol_verificado and rol_verificado in member.roles:
        return

    try:
        await member.kick(reason=f"No verificado en {config.TIEMPO_KICK_MINUTOS} minutos")
    except discord.Forbidden:
        return

    pending_kicks.pop(member.id, None)

    canal_log = bot.get_channel(config.CANAL_LOGS_ID)
    if canal_log:
        log_embed = discord.Embed(
            title="👢 Kick por no verificarse",
            description=f"**{member}** (`{member.id}`) fue expulsado por no verificarse.",
            color=config.COLOR_ERROR,
            timestamp=datetime.now(timezone.utc)
        )
        log_embed.set_thumbnail(url=member.display_avatar.url)
        await canal_log.send(embed=log_embed)


class Verification(commands.Cog):
    def __init__(self, bot):
        self.bot              = bot
        self.bienvenida_msg_id: int | None = None  # ID del mensaje de verificación

    @commands.Cog.listener()
    async def on_member_join(self, member: discord.Member):
        if member.guild.id != config.GUILD_ID:
            return
        task = self.bot.loop.create_task(
            kick_task(member, member.guild, self.bot)
        )
        pending_kicks[member.id] = task

    @commands.Cog.listener()
    async def on_member_remove(self, member: discord.Member):
        task = pending_kicks.pop(member.id, None)
        if task and not task.done():
            task.cancel()

    # ── Verificación por reacción ✅ ───────────────────────────
    @commands.Cog.listener()
    async def on_raw_reaction_add(self, payload: discord.RawReactionActionEvent):
        if payload.user_id == self.bot.user.id:
            return
        if str(payload.emoji) != EMOJI_VERIFICAR:
            return
        if self.bienvenida_msg_id and payload.message_id != self.bienvenida_msg_id:
            return

        guild = self.bot.get_guild(payload.guild_id)
        if not guild:
            return

        member = guild.get_member(payload.user_id)
        if not member:
            return

        rol_verificado = guild.get_role(config.ROL_VERIFICADO_ID)
        if rol_verificado and rol_verificado in member.roles:
            return

        await verificar_miembro(member, guild, self.bot)

    # ── /setup_bienvenida — embed de verificación con reacción ✅
    @discord.app_commands.default_permissions(administrator=True)
    @discord.app_commands.command(name="setup_bienvenida", description="Publica el embed de verificación con reacción ✅")
    @discord.app_commands.checks.has_permissions(administrator=True)
    async def setup_bienvenida(self, interaction: discord.Interaction):
        embed = discord.Embed(
            title=f"👋 ¡Bienvenido/a a {config.NOMBRE_SERVIDOR}!",
            description=(
                f"Este es el servidor oficial de **{config.NOMBRE_YOUTUBER}** y **{config.NOMBRE_YOUTUBER_2}** 🎥\n\n"
                "Aquí recibirás avisos de nuevos videos, podrás hablar con otros fans "
                "y participar en eventos exclusivos.\n\n"
                f"🔗 {config.YOUTUBE_URL}\n"
                f"🔗 {config.YOUTUBE_URL_2}"
            ),
            color=config.COLOR_BIENVENIDA
        )
        embed.add_field(
            name="📋 ¿Cómo empezar?",
            value=(
                f"**1.** Lee las normas en <#{config.CANAL_NORMAS_ID}>\n"
                f"**2.** Reacciona con {EMOJI_VERIFICAR} en este mensaje para verificarte\n"
                "**3.** ¡Disfruta del servidor!"
            ),
            inline=False
        )
        embed.set_thumbnail(url="https://cdn.discordapp.com/emojis/1031040967396036719.gif")
        embed.set_image(url="https://i.pinimg.com/originals/95/7b/cc/957bccfabd8a2c4092f7033a0e4ffe39.gif")
        embed.set_footer(text=f"{config.NOMBRE_SERVIDOR} • Reacciona con ✅ para acceder")

        msg = await interaction.channel.send(embed=embed)
        await msg.add_reaction(EMOJI_VERIFICAR)
        self.bienvenida_msg_id = msg.id

        await interaction.response.send_message("✅ Panel de verificación publicado.", ephemeral=True)

    # ── /setup_normas — solo las reglas, sin verificación ─────
    @discord.app_commands.default_permissions(administrator=True)
    @discord.app_commands.command(name="setup_normas", description="Publica las reglas del servidor")
    @discord.app_commands.checks.has_permissions(administrator=True)
    async def setup_normas(self, interaction: discord.Interaction):
        embed = discord.Embed(
            title=f"📜 Normas de {config.NOMBRE_SERVIDOR}",
            description="Para mantener una comunidad sana, todos deben seguir estas reglas:",
            color=config.COLOR_NORMAS
        )
        normas = [
            ("1️⃣ Sin spam ni autopromociones", "No envíes mensajes no deseados ni te autopromociones (invitaciones al servidor, anuncios, etc.) sin el permiso de un miembro del equipo. Esto incluye enviar mensajes directos a los demás miembros."),
            ("2️⃣ Respeto", "Trata a todos con respeto. No se tolerará absolutamente ningún acoso, persecución, sexismo, racismo o discurso de odio."),
            ("3️⃣ Sin contenido NSFW", "No permitimos contenido obsceno o con restricción de edad. Esto incluye texto, imágenes o enlaces que presenten desnudez, sexo, violencia extrema u otro contenido gráficamente perturbador."),
            ("4️⃣ Reporta infracciones", "Si ves algo que va en contra de las reglas o que te parece peligroso, avísale al equipo de moderación. ¡Queremos que este servidor sea un espacio agradable!"),
            ("5️⃣ Usa los canales correctamente", "Usa cada canal para su propósito. NSFW está prohibido."),
            ("6️⃣ Staff tiene la última palabra", "Las decisiones del equipo de moderación son finales."),
            ("7️⃣ Sin suplantación", "No te hagas pasar por otras personas ni por el staff."),
            ("8️⃣ Privacidad", "Respetar la privacidad de todos los miembros es obligatorio."),
            ("9️⃣ ToS de Discord", "Debes cumplir los términos de servicio de Discord en todo momento."),
        ]
        for titulo, desc in normas:
            embed.add_field(name=titulo, value=desc, inline=False)
        embed.set_thumbnail(url="https://cdn.discordapp.com/attachments/1493103886284881951/1493126602329161799/317100-rememberemoji.png?ex=69ddd602&is=69dc8482&hm=c2a43bc43570d8902b6235f4dc0e55904e52a3094008c279bda60cc1eedac286&")
        embed.set_image(url="https://media.tenor.com/9640938056201017792/ghast-baby-ghast.gif")
        embed.set_footer(text=f"{config.NOMBRE_SERVIDOR} • El incumplimiento conlleva sanciones")

        await interaction.channel.send(embed=embed)
        await interaction.response.send_message("✅ Normas publicadas.", ephemeral=True)

    # ── Verificar manualmente ──────────────────────────────────
    @discord.app_commands.default_permissions(administrator=True)
    @discord.app_commands.command(name="verificar", description="Verifica manualmente a un miembro")
    @discord.app_commands.checks.has_permissions(manage_roles=True)
    async def verificar_manual(self, interaction: discord.Interaction, miembro: discord.Member):
        await verificar_miembro(miembro, interaction.guild, self.bot)
        await interaction.response.send_message(
            f"✅ {miembro.mention} verificado manualmente.", ephemeral=True
        )

    # ── Ver pendientes ─────────────────────────────────────────
    @discord.app_commands.default_permissions(administrator=True)
    @discord.app_commands.command(name="pendientes", description="Lista de miembros sin verificar")
    @discord.app_commands.checks.has_permissions(manage_roles=True)
    async def listar_pendientes(self, interaction: discord.Interaction):
        rol_sv = interaction.guild.get_role(config.ROL_SIN_VERIFICAR_ID)
        if not rol_sv:
            await interaction.response.send_message("Rol no encontrado.", ephemeral=True)
            return

        miembros = rol_sv.members
        if not miembros:
            await interaction.response.send_message("✅ No hay miembros pendientes.", ephemeral=True)
            return

        lista = "\n".join(f"• {m.mention} — unido {discord.utils.format_dt(m.joined_at, 'R')}" for m in miembros[:20])
        embed = discord.Embed(
            title=f"⏳ Pendientes de verificación ({len(miembros)})",
            description=lista,
            color=config.COLOR_LOG
        )
        await interaction.response.send_message(embed=embed, ephemeral=True)


async def setup(bot):
    await bot.add_cog(Verification(bot))
