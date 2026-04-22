import discord
from discord.ext import commands, tasks
import asyncio
import os
import itertools
from dotenv import load_dotenv
import config

load_dotenv()

intents = discord.Intents.default()
intents.members = True
intents.message_content = True
intents.guilds = True

bot = commands.Bot(command_prefix="!", intents=intents)

COGS = ["cogs.welcome", "cogs.verification", "cogs.logs", "cogs.antiraid", "cogs.youtube", "cogs.tickets", "cogs.comandos", "cogs.propuestas", "cogs.chatbot"]

ACTIVIDADES = itertools.cycle([
    (discord.ActivityType.watching,   "Viendo a osheito_o 🎥"),
    (discord.ActivityType.watching,   "Viendo a marushansito 🎮"),
    (discord.ActivityType.playing,    "Jugando Minecraft ⛏️"),
    (discord.ActivityType.listening,  "Escuchando a la comunidad 🎧"),
    (discord.ActivityType.watching,   "Viendo el calabozo 🏰"),
    (discord.ActivityType.playing,    "Jugando con los tickets 🎫"),
    (discord.ActivityType.watching,   "Viendo quién se verifica ✅"),
])

@bot.event
async def on_ready():
    for cog in COGS:
        try:
            await bot.load_extension(cog)
            print(f"[OK] Cog cargado: {cog}")
        except Exception as e:
            print(f"[ERROR] No se pudo cargar {cog}: {e}")

    guild = discord.Object(id=config.GUILD_ID)

    # Copiar comandos al servidor y borrar los globales
    bot.tree.copy_global_to(guild=guild)
    bot.tree.clear_commands(guild=None)   # vacía el árbol global
    await bot.tree.sync(guild=None)       # elimina comandos globales de Discord
    await bot.tree.sync(guild=guild)      # registra solo en el servidor
    rotar_actividad.start()
    print(f"\n✅ Bot listo como {bot.user} (ID: {bot.user.id})")
    print(f"   Servidores: {len(bot.guilds)}")

@tasks.loop(minutes=30)
async def rotar_actividad():
    tipo, nombre = next(ACTIVIDADES)
    if tipo == discord.ActivityType.playing:
        activity = discord.Game(name=nombre)
    elif tipo == discord.ActivityType.listening:
        activity = discord.Activity(type=discord.ActivityType.listening, name=nombre)
    elif tipo == discord.ActivityType.watching:
        activity = discord.Activity(type=discord.ActivityType.watching, name=nombre)
    else:
        activity = discord.Activity(type=tipo, name=nombre)
    await bot.change_presence(activity=activity)

@rotar_actividad.before_loop
async def before_rotar():
    await bot.wait_until_ready()

bot.run(os.getenv("DISCORD_TOKEN"))
