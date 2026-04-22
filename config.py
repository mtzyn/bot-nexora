# ============================================================
#  config.py — Cambia TODOS estos valores con los tuyos
# ============================================================

# ── IDs del servidor ────────────────────────────────────────
GUILD_ID = 1493034966160900227

# ── IDs de canales ──────────────────────────────────────────
CANAL_BIENVENIDA_ID   = 1493111316682903594   # #bienvenida
CANAL_DESPEDIDA_ID    = 1493409771578069072   # #despedidas
CANAL_NORMAS_ID       = 1493111441908170812   # #normas
CANAL_VERIFICACION_ID = 1493035237599477760   # #verificacion (privado)
CANAL_LOGS_ID         = 1493103886284881951   # #staff-logs
CANAL_MIEMBROS_ID     = 1493111786264858714   # Canal contador "👥 Miembros: X"
CANAL_YOUTUBE_ID      = 1493112000866291732   # #anuncios-youtube
CANAL_TICKETS_ID      = 1493125610296442970   # Canal donde va el panel de tickets
CANAL_CHAT_IA_ID      = 1496354046313762969   # Canal donde NEXORA responde a todo sin mención
CATEGORIA_TICKETS_ID  = 1493035146859905185   # Categoría donde se crean los tickets

# ── IDs de roles ─────────────────────────────────────────────
ROL_SIN_VERIFICAR_ID  = 1493035283724238888   # Nuevo miembro sin verificar
ROL_VERIFICADO_ID     = 1493106824264683672   # Miembro verificado
ROL_SUSCRIPTOR_ID     = 1493112175018115293   # Suscriptor de YouTube
ROL_STAFF_ID          = 1493112319167959090   # Staff / mods

# ── Configuración de verificación ───────────────────────────
TIEMPO_KICK_MINUTOS   = 10      # Minutos para verificar antes de kick
MIN_EDAD_CUENTA_DIAS  = 3       # Edad mínima de cuenta en días (anti-raid)
MAX_JOINS_POR_MINUTO  = 5       # Límite de entradas antes de anti-raid

# ── Tu canal de YouTube ──────────────────────────────────────
YOUTUBE_CHANNEL_ID    = "UCdInOpYSwyMLGKzYhYPWvqw"
YOUTUBE_API_KEY       = "AIzaSyCp79L7N2uQSnpXoStbDVD9XeeCQ-Nq1dg"

# ── Colores de embeds (hex) ──────────────────────────────────
COLOR_BIENVENIDA  = 0x7F77DD   # Morado
COLOR_NORMAS      = 0xF0997B   # Coral
COLOR_VERIFICADO  = 0x1D9E75   # Verde
COLOR_ERROR       = 0xE24B4A   # Rojo
COLOR_LOG         = 0x378ADD   # Azul

# ── Textos personalizables ──────────────────────────────────
NOMBRE_SERVIDOR   = "El calabozo"
NOMBRE_YOUTUBER   = "osheito_o"
YOUTUBE_URL       = "https://www.youtube.com/@osheitoo"
YOUTUBE_URL_2     = "https://www.youtube.com/@Marugg242"
NOMBRE_YOUTUBER_2 = "marushansito"

# ── Mensaje de bienvenida (DM) ───────────────────────────────
DM_BIENVENIDA = """👋 **¡Hola, {nombre}!**

¡Bienvenido/a a **{servidor}**! 🎉

Somos la comunidad oficial de **{youtuber}** y **{youtuber2}** en Discord.

📋 **Para acceder al servidor:**
> Lee las normas y verifícate en el canal de verificación

🔗 {yt_url}
🔗 {yt_url2}

¡Nos alegra tenerte aquí! Si tienes dudas, habla con el staff."""

# ── Preguntas del captcha ─────────────────────────────────────
# El bot elige una al azar. El usuario debe responder correctamente.
PREGUNTAS_CAPTCHA = [
    {"pregunta": "¿Cuánto es 2 + 2?", "respuesta": "4"},
    {"pregunta": "¿De qué color es el cielo? (en español)", "respuesta": "azul"},
    {"pregunta": f"¿Cómo se llama el dueño de este servidor?", "respuesta": NOMBRE_YOUTUBER.lower()},
    {"pregunta": "Escribe 'acepto' para confirmar tu verificación", "respuesta": "acepto"},
]
