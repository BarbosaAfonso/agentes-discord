import logging

import discord
from discord.ext import commands

from bot.calendar_client import CalendarClient
from bot.cogs.natacao import NatacaoCog
from bot.cogs.uni import UniCog
from bot.config import Settings, load_settings

log = logging.getLogger(__name__)


class AgentBot(commands.Bot):
    def __init__(self, settings: Settings) -> None:
        super().__init__(command_prefix=commands.when_mentioned, intents=discord.Intents.default())
        self.settings = settings
        self.calendar = CalendarClient(settings.token_file, settings.calendar_id, settings.timezone)

    async def setup_hook(self) -> None:
        await self.add_cog(UniCog(self, self.settings.uni_channel_id))
        await self.add_cog(NatacaoCog(self, self.settings.natacao_channel_id))

        guild = discord.Object(id=self.settings.guild_id)
        self.tree.copy_global_to(guild=guild)
        synced = await self.tree.sync(guild=guild)
        log.info("Synced %d commands: %s", len(synced), ", ".join(c.name for c in synced))

    async def on_ready(self) -> None:
        log.info("Logged in as %s", self.user)


def main() -> None:
    settings = load_settings()
    AgentBot(settings).run(settings.discord_token, root_logger=True)


if __name__ == "__main__":
    main()
