import asyncio
import logging
from collections.abc import Awaitable, Callable
from datetime import date, datetime
from typing import TYPE_CHECKING

import aiohttp
import discord
from discord import app_commands
from discord.ext import commands

if TYPE_CHECKING:
    from bot.main import AgentBot

log = logging.getLogger(__name__)
MESSAGE_LIMIT = 2000
CALL_TIMEOUT_SECONDS = 30
SEND_RETRY_DELAYS = (2, 5, 10)

TIMEOUT_MESSAGE = "⚠️ O Google Calendar não respondeu a tempo. Tenta outra vez."
NETWORK_MESSAGE = "⚠️ Sem ligação ao Google Calendar. Tenta outra vez daqui a pouco."
GENERIC_MESSAGE = "⚠️ Ocorreu um erro ao executar o comando."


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
        return await asyncio.wait_for(asyncio.to_thread(func, *args), CALL_TIMEOUT_SECONDS)

    async def reply(self, interaction: discord.Interaction, text: str, ephemeral: bool = False):
        chunks = [text[i : i + MESSAGE_LIMIT] for i in range(0, len(text), MESSAGE_LIMIT)] or [""]
        for chunk in chunks:
            if interaction.response.is_done():
                await interaction.followup.send(chunk, ephemeral=ephemeral)
            else:
                await interaction.response.send_message(chunk, ephemeral=ephemeral)

    async def _reply_with_retry(
        self, interaction: discord.Interaction, text: str, ephemeral: bool = False
    ) -> None:
        for attempt, delay in enumerate((0, *SEND_RETRY_DELAYS)):
            if delay:
                await asyncio.sleep(delay)
            try:
                await self.reply(interaction, text, ephemeral=ephemeral)
                return
            except (discord.HTTPException, aiohttp.ClientError, OSError) as error:
                log.warning("Reply failed (attempt %d): %s", attempt + 1, error)
        log.error("Could not reply to interaction %s", interaction.id)

    async def respond(
        self,
        interaction: discord.Interaction,
        work: Callable[[], Awaitable[str | None]],
    ) -> None:
        if not interaction.response.is_done():
            await interaction.response.defer()
        text: str | None = GENERIC_MESSAGE
        try:
            text = await work()
        except ValueError as error:
            text = f"⚠️ {error}"
        except TimeoutError:
            log.warning("Google Calendar call timed out")
            text = TIMEOUT_MESSAGE
        except OSError:
            log.exception("Network error")
            text = NETWORK_MESSAGE
        except Exception:
            log.exception("Command failed")
            text = GENERIC_MESSAGE
        finally:
            if text is not None:
                await self._reply_with_retry(interaction, text)

    async def cog_app_command_error(
        self, interaction: discord.Interaction, error: app_commands.AppCommandError
    ) -> None:
        if isinstance(error, AccessDenied):
            message = str(error)
        else:
            log.exception("Command failed", exc_info=getattr(error, "original", error))
            message = GENERIC_MESSAGE
        await self._reply_with_retry(interaction, message, ephemeral=True)
