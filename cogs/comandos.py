import discord
from discord.ext import commands
import config

GIF_COMANDOS = "https://cdn.discordapp.com/attachments/936096509815062548/1495130171504726238/gifs-for-you-v0-24udiikpheu71.gif?ex=69e51ffb&is=69e3ce7b&hm=5b6d890d9f1d762846958d9c327e6b74ca999fd7445befc71295bb69c2163220&"

class Comandos(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @discord.app_commands.default_permissions(administrator=True)
    @discord.app_commands.command(name="setup_comandos", description="Publica el embed de comandos de UnbelievaBoat")
    @discord.app_commands.checks.has_permissions(administrator=True)
    async def setup_comandos(self, interaction: discord.Interaction):

        embed = discord.Embed(
            title="📋 Comandos disponibles",
            description=f"Todos los comandos usan el prefijo **`!`**\nÚsalos en los canales correspondientes de **{config.NOMBRE_SERVIDOR}**.",
            color=config.COLOR_LOG
        )

        embed.add_field(
            name="💰 Economía",
            value=(
                "`!money` — Ver tu balance\n"
                "`!dep [cantidad]` — Depositar al banco\n"
                "`!with [cantidad]` — Retirar del banco\n"
                "`!give @usuario [cant]` — Dar dinero a alguien\n"
                "`!lb` — Ranking de dinero del servidor\n"
                "`!daily` — Recompensa diaria\n"
                "`!work` — Trabajar para ganar dinero\n"
                "`!beg` — Mendigar dinero\n"
                "`!crime` — Cometer un crimen (riesgo)\n"
                "`!rob @usuario` — Robar a alguien"
            ),
            inline=False
        )

        embed.add_field(
            name="🎰 Juegos",
            value=(
                "`!slots [apuesta]` — Tragamonedas\n"
                "`!cf [apuesta] [heads/tails]` — Cara o cruz\n"
                "`!bj [apuesta]` — Blackjack\n"
                "`!roulette [apuesta] [opción]` — Ruleta\n"
                "`!dice [apuesta]` — Dados"
            ),
            inline=False
        )

        embed.add_field(
            name="🛒 Tienda e inventario",
            value=(
                "`!shop` — Ver la tienda del servidor\n"
                "`!inv` — Ver tu inventario\n"
                "`!buy [item]` — Comprar un item\n"
                "`!use [item]` — Usar un item"
            ),
            inline=False
        )

        embed.add_field(
            name="🐾 Animales & Diversión",
            value=(
                "`!cat` — Foto aleatoria de gato\n"
                "`!dog` — Foto aleatoria de perro\n"
                "`!fox` — Foto aleatoria de zorro\n"
                "`!bird` — Foto aleatoria de pájaro\n"
                "`!8ball [pregunta]` — La bola mágica\n"
                "`!meme` — Meme aleatorio\n"
                "`!joke` — Chiste aleatorio"
            ),
            inline=False
        )

        embed.add_field(
            name="ℹ️ Info",
            value=(
                "`!userinfo [@usuario]` — Info de un usuario\n"
                "`!serverinfo` — Info del servidor\n"
                "`!avatar [@usuario]` — Ver avatar de alguien"
            ),
            inline=False
        )

        embed.set_image(url=GIF_COMANDOS)
        embed.set_footer(text=f"{config.NOMBRE_SERVIDOR} • UnbelievaBoat")

        await interaction.channel.send(embed=embed)
        await interaction.response.send_message("✅ Embed de comandos publicado.", ephemeral=True)


async def setup(bot):
    await bot.add_cog(Comandos(bot))
