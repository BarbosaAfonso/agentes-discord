from datetime import datetime, time, timedelta

import discord
from discord import app_commands

from bot.cogs.base import OwnerChannelCog
from bot.core.models import Event
from bot.core.parsing import parse_date, parse_time
from bot.core.schedule import (
    conflicts_with,
    find_conflicts,
    format_day,
    format_event_line,
    format_week,
    week_start,
)


class ConfirmView(discord.ui.View):
    def __init__(self, owner_id: int) -> None:
        super().__init__(timeout=60)
        self.owner_id = owner_id
        self.confirmed: bool | None = None

    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        return interaction.user.id == self.owner_id

    @discord.ui.button(label="Criar mesmo assim", style=discord.ButtonStyle.danger)
    async def confirm(self, interaction: discord.Interaction, button: discord.ui.Button):
        self.confirmed = True
        await interaction.response.edit_message(view=None)
        self.stop()

    @discord.ui.button(label="Cancelar", style=discord.ButtonStyle.secondary)
    async def cancel(self, interaction: discord.Interaction, button: discord.ui.Button):
        self.confirmed = False
        await interaction.response.edit_message(view=None)
        self.stop()


class UniCog(OwnerChannelCog):
    def _conflict_lines(self, events: list[Event]) -> list[str]:
        return [
            f"⚠️ Conflito: {format_event_line(a, self.tz)} × {format_event_line(b, self.tz)}"
            for a, b in find_conflicts(events)
        ]

    async def _events_between(self, start_day, days: int) -> list[Event]:
        start = datetime.combine(start_day, time.min, self.tz)
        end = datetime.combine(start_day + timedelta(days=days), time.min, self.tz)
        return await self.run_blocking(self.bot.calendar.list_events, start, end)

    @app_commands.command(name="hoje", description="Agenda de hoje")
    async def today_command(self, interaction: discord.Interaction):
        async def work() -> str:
            day = self.today()
            events = await self._events_between(day, 1)
            return "\n".join([format_day(events, day, self.tz), *self._conflict_lines(events)])

        await self.respond(interaction, work)

    @app_commands.command(name="semana", description="Agenda da semana (segunda a domingo)")
    @app_commands.describe(data="Um dia da semana a mostrar (DD/MM); por omissão, esta semana")
    async def week_command(self, interaction: discord.Interaction, data: str | None = None):
        async def work() -> str:
            day = parse_date(data, self.today()) if data else self.today()
            events = await self._events_between(week_start(day), 7)
            return "\n".join([format_week(events, day, self.tz), *self._conflict_lines(events)])

        await self.respond(interaction, work)

    @app_commands.command(name="criar", description="Criar um evento no calendário")
    @app_commands.describe(
        titulo="Ex.: Uni · AED [T1] ou Teste · AED",
        data="DD/MM, DD/MM/AAAA, hoje ou amanhã",
        inicio="HH:MM",
        fim="HH:MM",
        local="Local (opcional)",
    )
    async def create_command(
        self,
        interaction: discord.Interaction,
        titulo: str,
        data: str,
        inicio: str,
        fim: str,
        local: str | None = None,
    ):
        async def work() -> str | None:
            day = parse_date(data, self.today())
            start = datetime.combine(day, parse_time(inicio), self.tz)
            end = datetime.combine(day, parse_time(fim), self.tz)
            if end <= start:
                raise ValueError("A hora de fim tem de ser depois da hora de início.")

            new_event = Event(title=titulo, start=start, end=end)
            existing = await self._events_between(day, 1)
            clashes = conflicts_with(new_event, existing)

            if clashes:
                view = ConfirmView(self.bot.settings.owner_id)
                lines = [f"⚠️ {format_event_line(new_event, self.tz)} choca com:"]
                lines.extend(f"- {format_event_line(e, self.tz)}" for e in clashes)
                message = await interaction.followup.send("\n".join(lines), view=view, wait=True)
                await view.wait()
                if not view.confirmed:
                    await message.edit(content=message.content + "\nNão criado.", view=None)
                    return None

            created = await self.run_blocking(
                self.bot.calendar.create_event, titulo, start, end, local
            )
            return f"✅ Criado: {day:%d/%m} {format_event_line(created, self.tz)}"

        await self.respond(interaction, work)
