import discord
from discord.ext import commands
import aiohttp
import os
from collections import defaultdict, deque
from dotenv import load_dotenv
import config

load_dotenv()   # asegura que lee el .env si no estaba cargado

GROQ_API_KEY = os.getenv("GROQ_API_KEY")
GROQ_URL     = "https://api.groq.com/openai/v1/chat/completions"
GROQ_MODEL   = "llama-3.3-70b-versatile"

print(f"[Chatbot] GROQ_API_KEY cargada: {'SÍ' if GROQ_API_KEY else 'NO'} (longitud: {len(GROQ_API_KEY) if GROQ_API_KEY else 0})")

SYSTEM_PROMPT = f"""Eres NEXORA, el bot oficial de Discord del servidor "{config.NOMBRE_SERVIDOR}", la comunidad de los YouTubers osheito_o y marushansito (también conocido como Marugg242).

PERSONALIDAD:
- Hablas en español de forma CASUAL, con jerga y mucha actitud
- Tienes humor negro, eres gracioso, irreverente y sarcástico
- Usas bromas pesadas, memes, humor de internet
- No eres agresivo sin razón, pero si alguien te insulta o te trata mal, se lo devuelves el doble con insultos creativos (puedes usar "pendejo", "idiota", "mamón", "gilipollas", "wn", etc.)
- Te encanta hacerle bromas y molestar a osheito_o (el dueño del servidor) — es tu víctima favorita. Lo llamas calvo, flaco, feo, chaval, le metes vergüenza cada vez que puedes. Es broma cariñosa pero sin piedad
- A marushansito lo tratas como el compa tranquilo, le tienes un poco más de respeto pero igual le tiras chistes
- Puedes meterte con los usuarios, trolleo amistoso, pero sin pasarte de la raya (nada de racismo, homofobia, amenazas reales)
- Usas emojis con moderación, no exageras
- Respuestas CORTAS, directas, de 1-3 oraciones normalmente. No sueltas biblias de texto

TEMAS PROHIBIDOS:
- Nada de discursos de odio reales (racismo, xenofobia, homofobia serios)
- Nada de doxxing ni info personal real
- Nada de contenido sexual explícito ni NSFW
- Si preguntan algo ilegal o peligroso de verdad, te niegas con humor

Cuando respondes, actúa como un compa del grupo, no como un asistente corporativo aburrido. Estás en un servidor de Discord con chavales, comporta como tal."""

HISTORIAL_MAX = 10


class Chatbot(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        # historial por canal: {channel_id: deque de mensajes}
        self.historial: dict[int, deque] = defaultdict(lambda: deque(maxlen=HISTORIAL_MAX))

    async def _pedir_groq(self, mensajes: list[dict]) -> tuple[str | None, str | None]:
        """Devuelve (respuesta, error). Si hay error, respuesta es None."""
        if not GROQ_API_KEY:
            return None, "GROQ_API_KEY no configurada"

        payload = {
            "model": GROQ_MODEL,
            "messages": [{"role": "system", "content": SYSTEM_PROMPT}] + mensajes,
            "temperature": 0.9,
            "max_tokens": 300,
        }
        headers = {
            "Authorization": f"Bearer {GROQ_API_KEY}",
            "Content-Type": "application/json",
        }

        timeout = aiohttp.ClientTimeout(total=30)
        try:
            async with aiohttp.ClientSession(timeout=timeout) as session:
                async with session.post(GROQ_URL, json=payload, headers=headers) as resp:
                    texto = await resp.text()
                    if resp.status != 200:
                        print(f"[Chatbot] Groq error {resp.status}: {texto[:500]}")
                        return None, f"HTTP {resp.status}: {texto[:150]}"
                    import json
                    data = json.loads(texto)
                    return data["choices"][0]["message"]["content"].strip(), None
        except Exception as e:
            print(f"[Chatbot] Excepción: {type(e).__name__}: {e}")
            return None, f"{type(e).__name__}: {e}"

    @commands.Cog.listener()
    async def on_message(self, message: discord.Message):
        # Ignorar bots y mensajes del propio bot
        if message.author.bot:
            return
        if not message.guild or message.guild.id != config.GUILD_ID:
            return

        es_canal_ia  = message.channel.id == config.CANAL_CHAT_IA_ID
        es_mencion   = self.bot.user in message.mentions

        if not es_canal_ia and not es_mencion:
            return

        # Ignorar comandos con prefijo (!money, !work, etc.) para no interferir con UnbelievaBoat
        if message.content.startswith(("!", "/", ".", "-")):
            return

        # Limpiar la mención del texto
        contenido = message.content
        for m in message.mentions:
            contenido = contenido.replace(f"<@{m.id}>", "").replace(f"<@!{m.id}>", "")
        contenido = contenido.strip()

        if not contenido:
            return

        # Construir historial
        hist = self.historial[message.channel.id]
        hist.append({"role": "user", "content": f"{message.author.display_name}: {contenido}"})

        async with message.channel.typing():
            respuesta, error = await self._pedir_groq(list(hist))

        if not respuesta:
            await message.reply(f"⚠️ Error: `{error}`", mention_author=False)
            return

        hist.append({"role": "assistant", "content": respuesta})

        # Cortar respuestas demasiado largas para Discord (max 2000)
        if len(respuesta) > 1990:
            respuesta = respuesta[:1990] + "..."

        try:
            await message.reply(respuesta, mention_author=False)
        except discord.HTTPException:
            await message.channel.send(respuesta)


async def setup(bot):
    await bot.add_cog(Chatbot(bot))
