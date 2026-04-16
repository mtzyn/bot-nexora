import discord
from discord.ext import commands
from datetime import datetime, timezone
import config

class Logs(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    async def _log(self, embed: discord.Embed):
        canal = self.bot.get_channel(config.CANAL_LOGS_ID)
        if canal:
            try:
                await canal.send(embed=embed)
            except discord.Forbidden:
                pass

    @commands.Cog.listener()
    async def on_member_join(self, member: discord.Member):
        if member.guild.id != config.GUILD_ID:
            return
        ahora     = datetime.now(timezone.utc)
        dias      = (ahora - member.created_at).days
        embed = discord.Embed(
            title="📥 Nuevo miembro",
            color=0x57F287,
            timestamp=ahora
        )
        embed.set_thumbnail(url=member.display_avatar.url)
        embed.add_field(name="Usuario", value=f"{member.mention}\n`{member.id}`", inline=True)
        embed.add_field(name="Cuenta creada", value=f"{dias} días", inline=True)
        embed.add_field(name="Miembro #", value=f"{member.guild.member_count:,}", inline=True)
        await self._log(embed)

    @commands.Cog.listener()
    async def on_member_remove(self, member: discord.Member):
        if member.guild.id != config.GUILD_ID:
            return
        roles_txt = ", ".join(r.mention for r in member.roles[1:]) or "Ninguno"
        tiempo_en_server = ""
        if member.joined_at:
            delta = datetime.now(timezone.utc) - member.joined_at
            tiempo_en_server = f"{delta.days}d {delta.seconds // 3600}h"

        embed = discord.Embed(
            title="📤 Miembro salió",
            color=0xED4245,
            timestamp=datetime.now(timezone.utc)
        )
        embed.set_thumbnail(url=member.display_avatar.url)
        embed.add_field(name="Usuario", value=f"**{member}**\n`{member.id}`", inline=True)
        embed.add_field(name="Tiempo en server", value=tiempo_en_server or "Desconocido", inline=True)
        embed.add_field(name="Roles tenía", value=roles_txt[:1000], inline=False)
        await self._log(embed)

    @commands.Cog.listener()
    async def on_member_ban(self, guild: discord.Guild, user: discord.User):
        if guild.id != config.GUILD_ID:
            return
        embed = discord.Embed(
            title="🔨 Usuario baneado",
            description=f"**{user}** (`{user.id}`) fue baneado.",
            color=0xED4245,
            timestamp=datetime.now(timezone.utc)
        )
        embed.set_thumbnail(url=user.display_avatar.url)
        await self._log(embed)

    @commands.Cog.listener()
    async def on_member_unban(self, guild: discord.Guild, user: discord.User):
        if guild.id != config.GUILD_ID:
            return
        embed = discord.Embed(
            title="🔓 Usuario desbaneado",
            description=f"**{user}** (`{user.id}`) fue desbaneado.",
            color=0x57F287,
            timestamp=datetime.now(timezone.utc)
        )
        await self._log(embed)

    @commands.Cog.listener()
    async def on_member_update(self, before: discord.Member, after: discord.Member):
        if before.guild.id != config.GUILD_ID:
            return
        # Log de cambios de rol
        roles_antes  = set(before.roles)
        roles_despues = set(after.roles)
        añadidos    = roles_despues - roles_antes
        removidos   = roles_antes - roles_despues

        if not añadidos and not removidos:
            return

        embed = discord.Embed(
            title="🎭 Cambio de roles",
            color=config.COLOR_LOG,
            timestamp=datetime.now(timezone.utc)
        )
        embed.set_thumbnail(url=after.display_avatar.url)
        embed.add_field(name="Usuario", value=f"{after.mention} (`{after.id}`)", inline=False)
        if añadidos:
            embed.add_field(name="Roles añadidos", value=" ".join(r.mention for r in añadidos), inline=True)
        if removidos:
            embed.add_field(name="Roles removidos", value=" ".join(r.mention for r in removidos), inline=True)
        await self._log(embed)


async def setup(bot):
    await bot.add_cog(Logs(bot))
