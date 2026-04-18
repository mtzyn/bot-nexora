import discord
from discord.ext import commands
from datetime import datetime, timezone, timedelta
from collections import deque
import asyncio
import config

class AntiRaid(commands.Cog):
    def __init__(self, bot):
        self.bot         = bot
        self.join_times  = deque()     # timestamps de joins recientes
        self.lockdown    = False       # estado de lockdown
        self._lock       = asyncio.Lock()

    @commands.Cog.listener()
    async def on_member_join(self, member: discord.Member):
        if member.guild.id != config.GUILD_ID:
            return

        ahora = datetime.now(timezone.utc)

        # ── 1. Verificar edad mínima de la cuenta ─────────────
        dias_cuenta = (ahora - member.created_at).days
        if dias_cuenta < config.MIN_EDAD_CUENTA_DIAS:
            await self._kick_cuenta_nueva(member, dias_cuenta)
            return

        # ── 2. Detector de raid (demasiados joins por minuto) ──
        async with self._lock:
            self.join_times.append(ahora)
            # Limpiar joins de hace más de 1 minuto
            while self.join_times and (ahora - self.join_times[0]).seconds > 60:
                self.join_times.popleft()

            if len(self.join_times) >= config.MAX_JOINS_POR_MINUTO:
                if not self.lockdown:
                    await self._activar_lockdown(member.guild)

    async def _kick_cuenta_nueva(self, member: discord.Member, dias: int):
        try:
            embed = discord.Embed(
                title="⚠️ Cuenta demasiado nueva",
                description=(
                    f"Tu cuenta fue creada hace solo **{dias} día(s)**.\n"
                    f"Por seguridad, necesitas una cuenta de al menos "
                    f"**{config.MIN_EDAD_CUENTA_DIAS} días** para unirte.\n\n"
                    "Vuelve cuando tu cuenta sea más antigua."
                ),
                color=config.COLOR_ERROR
            )
            await member.send(embed=embed)
        except discord.Forbidden:
            pass

        try:
            await member.kick(reason=f"Cuenta demasiado nueva ({dias} días)")
        except discord.Forbidden:
            pass

        # Log
        canal_log = self.bot.get_channel(config.CANAL_LOGS_ID)
        if canal_log:
            embed_log = discord.Embed(
                title="🚫 Kick — cuenta nueva",
                description=f"**{member}** (`{member.id}`) | Cuenta de {dias} día(s)",
                color=config.COLOR_ERROR,
                timestamp=datetime.now(timezone.utc)
            )
            embed_log.set_thumbnail(url=member.display_avatar.url)
            await canal_log.send(embed=embed_log)

    async def _activar_lockdown(self, guild: discord.Guild):
        self.lockdown = True
        canal_log     = self.bot.get_channel(config.CANAL_LOGS_ID)

        # Notificar al staff
        rol_staff = guild.get_role(config.ROL_STAFF_ID)
        mención   = rol_staff.mention if rol_staff else "@here"

        if canal_log:
            embed = discord.Embed(
                title="🚨 ALERTA DE RAID DETECTADA",
                description=(
                    f"{mención} — Se detectaron **{config.MAX_JOINS_POR_MINUTO}+ entradas en 1 minuto**.\n\n"
                    "**Acciones automáticas:**\n"
                    "• Modo lento activado en todos los canales\n"
                    "• Se notifica al staff\n\n"
                    "Usa `/desactivar_lockdown` cuando sea seguro."
                ),
                color=config.COLOR_ERROR,
                timestamp=datetime.now(timezone.utc)
            )
            await canal_log.send(embed=embed)

        # Activar slowmode en canales públicos (10 segundos)
        canal_normas = guild.get_channel(config.CANAL_NORMAS_ID)
        if canal_normas:
            try:
                await canal_normas.edit(slowmode_delay=10)
            except discord.Forbidden:
                pass

    # ── Comando: desactivar lockdown ───────────────────────────
    @discord.app_commands.default_permissions(administrator=True)
    @discord.app_commands.command(name="desactivar_lockdown", description="Desactiva el modo anti-raid")
    @discord.app_commands.checks.has_permissions(administrator=True)
    async def desactivar_lockdown(self, interaction: discord.Interaction):
        self.lockdown = False
        self.join_times.clear()

        canal_normas = interaction.guild.get_channel(config.CANAL_NORMAS_ID)
        if canal_normas:
            try:
                await canal_normas.edit(slowmode_delay=0)
            except discord.Forbidden:
                pass

        await interaction.response.send_message(
            "✅ Modo lockdown desactivado. El servidor vuelve a la normalidad.", ephemeral=True
        )

    @discord.app_commands.default_permissions(administrator=True)
    @discord.app_commands.command(name="estado_raid", description="Estado del sistema anti-raid")
    @discord.app_commands.checks.has_permissions(manage_guild=True)
    async def estado_raid(self, interaction: discord.Interaction):
        ahora     = datetime.now(timezone.utc)
        recientes = sum(1 for t in self.join_times if (ahora - t).seconds <= 60)
        embed = discord.Embed(title="🛡️ Estado Anti-Raid", color=config.COLOR_LOG)
        embed.add_field(name="Lockdown activo", value="🔴 Sí" if self.lockdown else "🟢 No", inline=True)
        embed.add_field(name="Joins últimos 60s", value=str(recientes), inline=True)
        embed.add_field(name="Límite configurado", value=str(config.MAX_JOINS_POR_MINUTO), inline=True)
        embed.add_field(name="Edad mínima cuenta", value=f"{config.MIN_EDAD_CUENTA_DIAS} días", inline=True)
        await interaction.response.send_message(embed=embed, ephemeral=True)


async def setup(bot):
    await bot.add_cog(AntiRaid(bot))
