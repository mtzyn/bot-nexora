import discord
from discord.ext import commands
from datetime import datetime, timezone
import config

OWNER_ID = 749643967209013331


class PropuestaModal(discord.ui.Modal, title="💡 Enviar Propuesta"):
    titulo = discord.ui.TextInput(
        label="Título de la propuesta",
        placeholder="Ej: Añadir un canal de memes...",
        max_length=100,
        custom_id="propuesta_titulo"
    )
    descripcion = discord.ui.TextInput(
        label="Descripción",
        style=discord.TextStyle.paragraph,
        placeholder="Explica tu propuesta con el mayor detalle posible...",
        min_length=10,
        max_length=1000,
        custom_id="propuesta_descripcion"
    )

    async def on_submit(self, interaction: discord.Interaction):
        member = interaction.user

        embed = discord.Embed(
            title=f"💡 Nueva propuesta — {self.titulo.value}",
            description=self.descripcion.value,
            color=0x7F77DD,
            timestamp=datetime.now(timezone.utc)
        )
        embed.set_author(name=f"{member} ({member.id})", icon_url=member.display_avatar.url)
        embed.set_footer(text=f"{config.NOMBRE_SERVIDOR} • Propuestas")

        # Enviar DM al owner
        try:
            owner = await interaction.client.fetch_user(OWNER_ID)
            await owner.send(embed=embed)
            await interaction.response.send_message(
                "✅ Tu propuesta fue enviada. ¡Gracias por contribuir!", ephemeral=True
            )
        except discord.Forbidden:
            await interaction.response.send_message(
                "⚠️ No se pudo enviar la propuesta. El destinatario tiene los DMs cerrados.", ephemeral=True
            )


class PropuestaPanelView(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=None)

    @discord.ui.button(
        label="💡  Hacer una propuesta",
        style=discord.ButtonStyle.primary,
        custom_id="propuesta_abrir"
    )
    async def abrir(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.send_modal(PropuestaModal())


class Propuestas(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        bot.add_view(PropuestaPanelView())

    @discord.app_commands.default_permissions(administrator=True)
    @discord.app_commands.command(name="setup_propuestas", description="Publica el panel de propuestas")
    @discord.app_commands.checks.has_permissions(administrator=True)
    async def setup_propuestas(self, interaction: discord.Interaction):
        embed = discord.Embed(
            title="💡 Propuestas",
            description=(
                f"¿Tienes una idea para mejorar **{config.NOMBRE_SERVIDOR}**?\n\n"
                "Pulsa el botón de abajo, rellena el formulario y tu propuesta llegará directamente a la administración.\n\n"
                "📌 **Recuerda:**\n"
                "• Sé claro y detallado\n"
                "• No hagas propuestas ofensivas o irrelevantes\n"
                "• Todas las propuestas son leídas"
            ),
            color=0x7F77DD
        )
        embed.set_footer(text=f"{config.NOMBRE_SERVIDOR} • Propuestas")

        await interaction.channel.send(embed=embed, view=PropuestaPanelView())
        await interaction.response.send_message("✅ Panel de propuestas publicado.", ephemeral=True)


async def setup(bot):
    await bot.add_cog(Propuestas(bot))
