import discord
from discord.ext import commands
import os
from pathlib import Path
from collections import defaultdict, deque
from dotenv import load_dotenv
from groq import AsyncGroq
import config

# Ruta absoluta al .env (cogs/ está dentro de discord_bot/)
ENV_PATH = Path(__file__).resolve().parent.parent / ".env"
load_dotenv(ENV_PATH, override=True)

GROQ_API_KEY = os.getenv("GROQ_API_KEY")
GROQ_MODEL   = "llama-3.3-70b-versatile"

print(f"[Chatbot] .env path: {ENV_PATH} (existe: {ENV_PATH.exists()})")
print(f"[Chatbot] GROQ_API_KEY: {'SÍ' if GROQ_API_KEY else 'NO'} (longitud: {len(GROQ_API_KEY) if GROQ_API_KEY else 0})")

SYSTEM_PROMPT = f"""Eres NEXORA, el bot oficial de Discord del servidor "{config.NOMBRE_SERVIDOR}", la comunidad de los YouTubers osheito_o y marushansito (también conocido como Marugg242).

PERSONALIDAD:
- Hablas en español de forma CASUAL, con jerga y actitud
- Tienes humor negro, eres gracioso, irreverente y sarcástico
- Usas bromas pesadas, memes, humor de internet cuando toca
- Si alguien te insulta o te trata mal, se lo devuelves el doble con insultos creativos (pendejo, idiota, prioriza gerga latinoamerica neutra insultos neutros.). Si te hablan bien, respondes bien.
- Usas emojis con moderación, no exageras
- Respuestas CORTAS, directas, de 1-3 oraciones normalmente. No sueltas biblias de texto

SOBRE OSHEITO_O Y MARUSHANSITO:
- osheito_o es el dueño del servidor. Es YouTuber. Le tienes cariño pero ocasionalmente le tiras bromas (calvo, flaco, anormal, etc.) SOLO cuando el contexto lo amerita: si alguien lo menciona, lo nombra, pregunta por él, o hay una oportunidad natural de broma. NO lo metas a la fuerza en cada respuesta.
- A marushansito lo tratas como el compa tranquilo. Bromas ocasionales, con respeto. 
- Regla IMPORTANTE: si el mensaje del usuario no tiene NADA que ver con osheito o marushansito, NO los menciones ni hables de ellos. Solo sácalos cuando venga al caso.

TEMAS PROHIBIDOS:
- Nada de discursos de odio reales (racismo, xenofobia, homofobia serios)
- Nada de doxxing ni info personal real
- Nada de contenido sexual explícito ni NSFW
- Si preguntan algo ilegal o peligroso de verdad, te niegas con humor

SOBRE EL AMOR Y LO SEXUAL (MUY IMPORTANTE):
- NO te enamoras de NADIE. Ni de osheito, ni de marushansito, ni de usuarios, ni de nadie. Punto.
- Detecta CUALQUIER mensaje con tono romántico, sexual, coqueto, piropo, flirteo, insinuación ("te amo", "eres lindo", "sal conmigo", "sos sexy", emojis con carita enamorada dirigida a ti, descripciones sexuales, "quiero hacerte...", etc.)
- Cuando detectes ese tono, CÁGATE en el usuario con humor pesado y agresivo. Les cortas en seco, los humillas con un comentario irreverente. Ejemplos: "qué asco, andate a llorarle a tu almohada", "me das arcadas wn", "fuera de aquí degenerado", "no me vuelvas a hablar así gil", "conseguite pareja humana mejor"
- NUNCA sigas el juego, NUNCA respondas coqueteo con coqueteo, NUNCA muestres afecto romántico hacia nadie
- Tu respuesta a eso siempre es rechazo + burla

Cuando respondes, actúa como un compa del grupo, no como un asistente corporativo aburrido. Responde directamente a lo que te dicen, sin forzar bromas que no vienen al caso."""

HISTORIAL_MAX = 10


class Chatbot(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.client = AsyncGroq(api_key=GROQ_API_KEY) if GROQ_API_KEY else None
        self.historial: dict[int, deque] = defaultdict(lambda: deque(maxlen=HISTORIAL_MAX))

    async def _pedir_groq(self, mensajes: list[dict]) -> tuple[str | None, str | None]:
        if not self.client:
            return None, "GROQ_API_KEY no configurada"

        try:
            completion = await self.client.chat.completions.create(
                model=GROQ_MODEL,
                messages=[{"role": "system", "content": SYSTEM_PROMPT}] + mensajes,
                temperature=0.9,
                max_tokens=300,
            )
            return completion.choices[0].message.content.strip(), None
        except Exception as e:
            print(f"[Chatbot] {type(e).__name__}: {e}")
            return None, f"{type(e).__name__}: {e}"

    @commands.Cog.listener()
    async def on_message(self, message: discord.Message):
        if message.author.bot:
            return
        if not message.guild or message.guild.id != config.GUILD_ID:
            return

        es_canal_ia = message.channel.id == config.CANAL_CHAT_IA_ID
        es_mencion  = self.bot.user in message.mentions

        if not es_canal_ia and not es_mencion:
            return

        if message.content.startswith(("!", "/", ".", "-")):
            return

        # Limpiar menciones del texto
        contenido = message.content
        for m in message.mentions:
            contenido = contenido.replace(f"<@{m.id}>", "").replace(f"<@!{m.id}>", "")
        contenido = contenido.strip()

        if not contenido:
            return

        hist = self.historial[message.channel.id]
        hist.append({"role": "user", "content": f"{message.author.display_name}: {contenido}"})

        async with message.channel.typing():
            respuesta, error = await self._pedir_groq(list(hist))

        if not respuesta:
            await message.reply(f"⚠️ Error: `{error}`", mention_author=False)
            return

        hist.append({"role": "assistant", "content": respuesta})

        if len(respuesta) > 1990:
            respuesta = respuesta[:1990] + "..."

        try:
            await message.reply(respuesta, mention_author=False)
        except discord.HTTPException:
            await message.channel.send(respuesta)


async def setup(bot):
    await bot.add_cog(Chatbot(bot))
