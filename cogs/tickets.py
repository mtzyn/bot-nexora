import discord
from discord.ext import commands
from datetime import datetime, timezone
import config

# ──────────────────────────────────────────────────────────────
# Tipos de ticket disponibles
# ──────────────────────────────────────────────────────────────
TIPOS_TICKET = {
    "alianzas":       {"emoji": "🤝", "label": "Alianzas",                   "desc": "Propuestas de colaboración o alianzas con el servidor"},
    "osheito":        {"emoji": "🎥", "label": "Soporte — osheito_o",         "desc": "Dudas o consultas relacionadas con el canal de osheito_o"},
    "marugg":         {"emoji": "🎮", "label": "Soporte — marushansito",       "desc": "Dudas o consultas relacionadas con el canal de marushansito"},
    "verificacion":   {"emoji": "🔐", "label": "Problema de verificación",    "desc": "No puedes verificarte o tuviste un problema con el acceso"},
    "reporte":        {"emoji": "🚨", "label": "Reportar usuario",            "desc": "Reporta a un miembro que incumple las normas"},
    "otro":           {"emoji": "📩", "label": "Otro",                        "desc": "Cualquier otra consulta que no encaje en las categorías anteriores"},
}


# ──────────────────────────────────────────────────────────────
# Función para crear el canal del ticket
# ──────────────────────────────────────────────────────────────
async def crear_canal_ticket(interaction: discord.Interaction, tipo_key: str):
    guild     = interaction.guild
    member    = interaction.user
    tipo      = TIPOS_TICKET[tipo_key]
    categoria = guild.get_channel(config.CATEGORIA_TICKETS_ID)

    nombre_canal = f"{tipo['emoji'].encode('ascii', 'ignore').decode() or tipo_key}-{member.name.lower().replace(' ', '-')}"
    nombre_canal = f"ticket-{tipo_key}-{member.name.lower().replace(' ', '-')}"

    existente = discord.utils.get(guild.text_channels, name=nombre_canal)
    if existente:
        await interaction.response.send_message(
            f"⚠️ Ya tienes un ticket de este tipo abierto: {existente.mention}", ephemeral=True
        )
        return

    overwrites = {
        guild.default_role: discord.PermissionOverwrite(view_channel=False),
        member: discord.PermissionOverwrite(view_channel=True, send_messages=True, read_message_history=True),
        guild.me: discord.PermissionOverwrite(view_channel=True, send_messages=True, manage_channels=True, manage_messages=True),
    }
    rol_staff = guild.get_role(config.ROL_STAFF_ID)
    if rol_staff:
        overwrites[rol_staff] = discord.PermissionOverwrite(
            view_channel=True, send_messages=True, read_message_history=True, manage_messages=True
        )

    canal = await guild.create_text_channel(
        name=nombre_canal,
        category=categoria,
        overwrites=overwrites,
        topic=f"{tipo['label']} | {member} ({member.id})"
    )

    embed = discord.Embed(
        title=f"{tipo['emoji']} Ticket — {tipo['label']}",
        description=(
            f"Hola {member.mention}, el staff estará contigo en breve.\n\n"
            f"**Motivo:** {tipo['desc']}\n\n"
            "Describe tu situación con el mayor detalle posible."
        ),
        color=config.COLOR_LOG,
        timestamp=datetime.now(timezone.utc)
    )
    embed.set_footer(text=f"{config.NOMBRE_SERVIDOR} • Soporte")

    mención_staff = rol_staff.mention if rol_staff else ""
    await canal.send(content=f"{member.mention} {mención_staff}", embed=embed, view=TicketControlView())

    await interaction.response.send_message(f"✅ Tu ticket fue creado: {canal.mention}", ephemeral=True)

    canal_log = interaction.client.get_channel(config.CANAL_LOGS_ID)
    if canal_log:
        log = discord.Embed(
            title="🎫 Ticket creado",
            color=config.COLOR_LOG,
            timestamp=datetime.now(timezone.utc)
        )
        log.add_field(name="Usuario", value=f"{member.mention} (`{member.id}`)", inline=True)
        log.add_field(name="Tipo", value=f"{tipo['emoji']} {tipo['label']}", inline=True)
        log.add_field(name="Canal", value=canal.mention, inline=True)
        log.set_thumbnail(url=member.display_avatar.url)
        await canal_log.send(embed=log)


# ──────────────────────────────────────────────────────────────
# Dropdown de selección de tipo de ticket
# ──────────────────────────────────────────────────────────────
# ──────────────────────────────────────────────────────────────
# Modal para tipo "Otro" — pide descripción del problema
# ──────────────────────────────────────────────────────────────
class OtroModal(discord.ui.Modal, title="Describe tu problema"):
    descripcion = discord.ui.TextInput(
        label="¿Cuál es tu consulta?",
        style=discord.TextStyle.paragraph,
        placeholder="Explica tu problema con el mayor detalle posible...",
        min_length=10,
        max_length=1000,
        custom_id="otro_descripcion"
    )

    async def on_submit(self, interaction: discord.Interaction):
        # Sobrescribir la descripción del tipo "otro" con lo que escribió el usuario
        TIPOS_TICKET["otro"]["desc"] = self.descripcion.value
        await crear_canal_ticket(interaction, "otro")


class TicketSelect(discord.ui.Select):
    def __init__(self):
        opciones = [
            discord.SelectOption(
                label=data["label"],
                value=key,
                emoji=data["emoji"],
                description=data["desc"][:100]
            )
            for key, data in TIPOS_TICKET.items()
        ]
        super().__init__(
            placeholder="📋  Selecciona el tipo de ticket...",
            options=opciones,
            custom_id="ticket_select"
        )

    async def callback(self, interaction: discord.Interaction):
        if self.values[0] == "otro":
            await interaction.response.send_modal(OtroModal())
        else:
            await crear_canal_ticket(interaction, self.values[0])


class TicketPanelView(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=None)
        self.add_item(TicketSelect())


# ──────────────────────────────────────────────────────────────
# Vista dentro del ticket (cerrar / reclamar)
# ──────────────────────────────────────────────────────────────
class TicketControlView(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=None)

    @discord.ui.button(label="🔒  Cerrar ticket", style=discord.ButtonStyle.danger, custom_id="ticket_cerrar")
    async def cerrar(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.send_message(
            "¿Seguro que quieres cerrar el ticket?",
            view=ConfirmarCierreView(),
            ephemeral=True
        )

    @discord.ui.button(label="✋  Reclamar", style=discord.ButtonStyle.secondary, custom_id="ticket_reclamar")
    async def reclamar(self, interaction: discord.Interaction, button: discord.ui.Button):
        rol_staff = interaction.guild.get_role(config.ROL_STAFF_ID)
        if rol_staff and rol_staff not in interaction.user.roles:
            await interaction.response.send_message("❌ Solo el staff puede reclamar tickets.", ephemeral=True)
            return
        embed = discord.Embed(
            description=f"✋ **{interaction.user.mention}** ha reclamado este ticket.",
            color=config.COLOR_VERIFICADO,
            timestamp=datetime.now(timezone.utc)
        )
        await interaction.channel.send(embed=embed)
        await interaction.response.send_message("✅ Ticket reclamado.", ephemeral=True)


# ──────────────────────────────────────────────────────────────
# Confirmación de cierre
# ──────────────────────────────────────────────────────────────
class ConfirmarCierreView(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=None)

    @discord.ui.button(label="Sí, cerrar", style=discord.ButtonStyle.danger, custom_id="ticket_confirmar_cierre")
    async def confirmar(self, interaction: discord.Interaction, button: discord.ui.Button):
        canal = interaction.channel
        canal_log = interaction.client.get_channel(config.CANAL_LOGS_ID)
        if canal_log:
            log = discord.Embed(
                title="🔒 Ticket cerrado",
                description=f"Canal: **{canal.name}**\nCerrado por: {interaction.user.mention}",
                color=config.COLOR_ERROR,
                timestamp=datetime.now(timezone.utc)
            )
            await canal_log.send(embed=log)
        await interaction.response.send_message("Cerrando ticket...")
        await canal.delete(reason=f"Ticket cerrado por {interaction.user}")

    @discord.ui.button(label="Cancelar", style=discord.ButtonStyle.secondary, custom_id="ticket_cancelar_cierre")
    async def cancelar(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.send_message("Cancelado.", ephemeral=True)


# ──────────────────────────────────────────────────────────────
# Sistema de Alianzas
# ──────────────────────────────────────────────────────────────
class AlianzaModal(discord.ui.Modal, title="📋 Solicitud de Alianza"):
    nombre_servidor = discord.ui.TextInput(
        label="Nombre del servidor",
        placeholder="Ej: El servidor de ejemplo",
        max_length=100,
        custom_id="alianza_nombre"
    )
    link_invitacion = discord.ui.TextInput(
        label="Link de invitación",
        placeholder="https://discord.gg/...",
        max_length=100,
        custom_id="alianza_link"
    )
    miembros = discord.ui.TextInput(
        label="Cantidad de miembros",
        placeholder="Ej: 500",
        max_length=20,
        custom_id="alianza_miembros"
    )
    tematica = discord.ui.TextInput(
        label="Temática del servidor",
        placeholder="Ej: Gaming, Minecraft, comunidad de YouTuber...",
        max_length=200,
        custom_id="alianza_tematica"
    )
    motivo = discord.ui.TextInput(
        label="¿Por qué quieren aliarse con nosotros?",
        style=discord.TextStyle.paragraph,
        placeholder="Explica brevemente el motivo de la alianza...",
        max_length=500,
        custom_id="alianza_motivo"
    )

    async def on_submit(self, interaction: discord.Interaction):
        guild     = interaction.guild
        member    = interaction.user
        categoria = guild.get_channel(config.CATEGORIA_TICKETS_ID)

        nombre_canal = f"alianza-{member.name.lower().replace(' ', '-')}"
        existente = discord.utils.get(guild.text_channels, name=nombre_canal)
        if existente:
            await interaction.response.send_message(
                f"⚠️ Ya tienes una solicitud de alianza abierta: {existente.mention}", ephemeral=True
            )
            return

        overwrites = {
            guild.default_role: discord.PermissionOverwrite(view_channel=False),
            member: discord.PermissionOverwrite(view_channel=True, send_messages=True, read_message_history=True),
            guild.me: discord.PermissionOverwrite(view_channel=True, send_messages=True, manage_channels=True, manage_messages=True),
        }
        rol_staff = guild.get_role(config.ROL_STAFF_ID)
        if rol_staff:
            overwrites[rol_staff] = discord.PermissionOverwrite(
                view_channel=True, send_messages=True, read_message_history=True, manage_messages=True
            )

        canal = await guild.create_text_channel(
            name=nombre_canal,
            category=categoria,
            overwrites=overwrites,
            topic=f"Solicitud de alianza — {member} ({member.id})"
        )

        embed = discord.Embed(
            title="🤝 Nueva solicitud de alianza",
            description=f"**{member.mention}** ha enviado una solicitud de alianza.",
            color=0x7F77DD,
            timestamp=datetime.now(timezone.utc)
        )
        embed.add_field(name="🏷️ Servidor",          value=self.nombre_servidor.value, inline=True)
        embed.add_field(name="👥 Miembros",           value=self.miembros.value,        inline=True)
        embed.add_field(name="🎮 Temática",           value=self.tematica.value,        inline=False)
        embed.add_field(name="🔗 Link de invitación", value=self.link_invitacion.value, inline=False)
        embed.add_field(name="📝 Motivo",             value=self.motivo.value,          inline=False)
        embed.set_thumbnail(url=member.display_avatar.url)
        embed.set_footer(text=f"{config.NOMBRE_SERVIDOR} • Alianzas")

        mención_staff = rol_staff.mention if rol_staff else ""
        await canal.send(content=f"{member.mention} {mención_staff}", embed=embed, view=TicketControlView())

        await interaction.response.send_message(
            f"✅ Tu solicitud fue enviada: {canal.mention}\nEl staff la revisará en breve.", ephemeral=True
        )

        canal_log = interaction.client.get_channel(config.CANAL_LOGS_ID)
        if canal_log:
            log = discord.Embed(
                title="🤝 Solicitud de alianza",
                color=0x7F77DD,
                timestamp=datetime.now(timezone.utc)
            )
            log.add_field(name="Usuario", value=f"{member.mention} (`{member.id}`)", inline=True)
            log.add_field(name="Servidor", value=self.nombre_servidor.value, inline=True)
            log.add_field(name="Canal", value=canal.mention, inline=True)
            log.set_thumbnail(url=member.display_avatar.url)
            await canal_log.send(embed=log)


class AlianzaPanelView(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=None)

    @discord.ui.button(
        label="🤝  Solicitar Alianza",
        style=discord.ButtonStyle.primary,
        custom_id="alianza_solicitar"
    )
    async def solicitar(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.send_modal(AlianzaModal())


# ──────────────────────────────────────────────────────────────
# Cog principal
# ──────────────────────────────────────────────────────────────
class Tickets(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        bot.add_view(TicketPanelView())
        bot.add_view(TicketControlView())
        bot.add_view(ConfirmarCierreView())
        bot.add_view(AlianzaPanelView())

    @discord.app_commands.default_permissions(administrator=True)
    @discord.app_commands.command(name="setup_tickets", description="Publica el panel de tickets")
    @discord.app_commands.checks.has_permissions(administrator=True)
    async def setup_tickets(self, interaction: discord.Interaction):
        embed = discord.Embed(
            title="🎫 Sistema de Tickets",
            description=(
                f"¿Necesitas ayuda? Selecciona el tipo de ticket en el menú de abajo.\n\n"
                "📝 Describe tu problema con detalle\n🚫 No abuses del sistema de tickets\n🤝 Sé respetuoso con el staff"
            ),
            color=config.COLOR_LOG
        )
        embed.set_image(url="https://media2.giphy.com/media/wKWxuUOcp9fdvckBty/giphy.gif")
        embed.set_footer(text=f"{config.NOMBRE_SERVIDOR} • Soporte")

        await interaction.channel.send(embed=embed, view=TicketPanelView())
        await interaction.response.send_message("✅ Panel de tickets publicado.", ephemeral=True)

    @discord.app_commands.default_permissions(administrator=True)
    @discord.app_commands.command(name="setup_alianzas", description="Publica el panel de solicitud de alianzas")
    @discord.app_commands.checks.has_permissions(administrator=True)
    async def setup_alianzas(self, interaction: discord.Interaction):
        embed = discord.Embed(
            title="🤝 Alianzas — El calabozo",
            description=(
                f"¿Quieres unir tu servidor con **{config.NOMBRE_SERVIDOR}**?\n\n"
                "Pulsa el botón de abajo para enviar tu solicitud de alianza. "
                "Completa el formulario con los datos de tu servidor y el staff se pondrá en contacto contigo.\n\n"
                "📌 **Requisitos mínimos:**\n"
                "• Servidor activo y organizado\n"
                "• Temática compatible con la comunidad\n"
                "• Respeto mutuo entre servidores"
            ),
            color=0x7F77DD
        )
        embed.set_image(url="https://media0.giphy.com/media/q0s0NVKnLk5WGvsLh3/giphy.gif")
        embed.set_footer(text=f"{config.NOMBRE_SERVIDOR} • Alianzas")

        await interaction.channel.send(embed=embed, view=AlianzaPanelView())
        await interaction.response.send_message("✅ Panel de alianzas publicado.", ephemeral=True)

    @discord.app_commands.default_permissions(administrator=True)
    @discord.app_commands.command(name="cerrar_ticket", description="Cierra el ticket actual")
    @discord.app_commands.checks.has_permissions(manage_channels=True)
    async def cerrar_ticket(self, interaction: discord.Interaction):
        if not interaction.channel.name.startswith("ticket-"):
            await interaction.response.send_message("❌ Este comando solo funciona dentro de un ticket.", ephemeral=True)
            return
        await interaction.response.send_message(
            "¿Seguro que quieres cerrar el ticket?",
            view=ConfirmarCierreView(),
            ephemeral=True
        )


async def setup(bot):
    await bot.add_cog(Tickets(bot))
