import discord
from discord.ext import commands
import asyncio
import os
from dotenv import load_dotenv
import config

load_dotenv()

intents = discord.Intents.default()
intents.members = True
intents.message_content = True
intents.guilds = True

bot = commands.Bot(command_prefix="!", intents=intents)

COGS = ["cogs.welcome", "cogs.verification", "cogs.logs", "cogs.antiraid", "cogs.youtube", "cogs.tickets"]

@bot.event
async def on_ready():
    for cog in COGS:
        try:
            await bot.load_extension(cog)
            print(f"[OK] Cog cargado: {cog}")
        except Exception as e:
            print(f"[ERROR] No se pudo cargar {cog}: {e}")

    guild = discord.Object(id=config.GUILD_ID)
    bot.tree.copy_global_to(guild=guild)
    await bot.tree.sync(guild=guild)
    await bot.change_presence(
        activity=discord.Activity(
            type=discord.ActivityType.watching,
            name="la comunidad de YouTube"
        )
    )
    print(f"\n✅ Bot listo como {bot.user} (ID: {bot.user.id})")
    print(f"   Servidores: {len(bot.guilds)}")

bot.run(os.getenv("DISCORD_TOKEN"))
