import asyncio
import logging
from datetime import date, datetime
from typing import TYPE_CHECKING

import discord
from discord import app_commands
from discord.ext import commands

if TYPE_CHECKING:
    from bot.main import AgentBot

log = logging.getLogger(__name__)
MESSAGE_LIMIT = 2000


class AccessDenied(app_commands.CheckFailure):
    pass


class OwnerChannelCog(commands.Cog):
    def __init__(self, bot: "AgentBot", channel_id: int) -> None:
        self.bot = bot
        self.channel_id = channel_id

    @property
    def tz(self):
        return self.bot.settings.timezone

    def today(self) -> date:
        return datetime.now(self.tz).date()

    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        if interaction.user.id != self.bot.settings.owner_id:
            raise AccessDenied("Só o dono do bot pode usar estes comandos.")
        if interaction.channel_id != self.channel_id:
            raise AccessDenied(f"Usa este comando em <#{self.channel_id}>.")
        return True

    async def run_blocking(self, func, *args):
        return await asyncio.to_thread(func, *args)

    async def reply(self, interaction: discord.Interaction, text: str, ephemeral: bool = False):
        chunks = [text[i : i + MESSAGE_LIMIT] for i in range(0, len(text), MESSAGE_LIMIT)] or [""]
        for chunk in chunks:
            if interaction.response.is_done():
                await interaction.followup.send(chunk, ephemeral=ephemeral)
            else:
                await interaction.response.send_message(chunk, ephemeral=ephemeral)

    async def cog_app_command_error(
        self, interaction: discord.Interaction, error: app_commands.AppCommandError
    ) -> None:
        original = getattr(error, "original", error)
        if isinstance(error, AccessDenied):
            message = str(error)
        elif isinstance(original, ValueError):
            message = str(original)
        else:
            log.exception("Command failed", exc_info=original)
            message = "Ocorreu um erro ao executar o comando."
        await self.reply(interaction, message, ephemeral=True)
