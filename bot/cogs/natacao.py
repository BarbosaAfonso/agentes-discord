from datetime import date, datetime, time, timedelta
from typing import Literal

import discord
from discord import app_commands

from bot.cogs.base import OwnerChannelCog
from bot.core.models import Event
from bot.core.parsing import parse_date, parse_month
from bot.core.schedule import format_event_line
from bot.core.swim_hours import (
    cancelled_title,
    format_report,
    is_cancelled,
    monthly_report,
    substitute_name,
    substituted_title,
    swim_events_on_day,
)


class NatacaoCog(OwnerChannelCog):
    async def _events_on(self, day: date, block: int | None) -> list[Event]:
        start = datetime.combine(day, time.min, self.tz)
        end = start + timedelta(days=1)
        events = await self.run_blocking(self.bot.calendar.list_events, start, end)
        return swim_events_on_day(events, day, block, self.tz)

    @app_commands.command(name="horas", description="Horas de natação de um mês")
    @app_commands.describe(mes="MM, MM/AAAA ou nome do mês; por omissão, o mês atual")
    async def hours_command(self, interaction: discord.Interaction, mes: str | None = None):
        today = self.today()
        year, month = parse_month(mes, today) if mes else (today.year, today.month)
        await interaction.response.defer()

        start = datetime(year, month, 1, tzinfo=self.tz)
        end = datetime(year + month // 12, month % 12 + 1, 1, tzinfo=self.tz)
        events = await self.run_blocking(self.bot.calendar.list_events, start, end)
        report = monthly_report(events, year, month, self.tz)
        await self.reply(interaction, format_report(report, self.tz))

    async def _mark_events(
        self,
        interaction: discord.Interaction,
        day: date,
        block: int | None,
        new_title,
        skip_reason,
        verb: str,
    ) -> None:
        await interaction.response.defer()
        events = await self._events_on(day, block)
        if not events:
            await self.reply(interaction, f"Não há aulas de natação a {day:%d/%m}.")
            return

        lines = []
        for event in events:
            reason = skip_reason(event)
            if reason:
                lines.append(f"↷ {format_event_line(event, self.tz)} ({reason})")
                continue
            updated = await self.run_blocking(
                self.bot.calendar.rename_event, event.id, new_title(event.title)
            )
            lines.append(f"✅ {verb}: {format_event_line(updated, self.tz)}")
        await self.reply(interaction, f"**{day:%d/%m}**\n" + "\n".join(lines))

    @app_commands.command(name="cancelar", description="Marcar aulas de natação como CANCELADA")
    @app_commands.describe(data="DD/MM, DD/MM/AAAA, hoje ou amanhã", bloco="Só um dos blocos")
    async def cancel_command(
        self,
        interaction: discord.Interaction,
        data: str,
        bloco: Literal[1, 2] | None = None,
    ):
        day = parse_date(data, self.today())

        def skip_reason(event: Event) -> str | None:
            return "já cancelada" if is_cancelled(event) else None

        await self._mark_events(interaction, day, bloco, cancelled_title, skip_reason, "Cancelada")

    @app_commands.command(name="subst", description="Registar um substituto numa aula de natação")
    @app_commands.describe(
        data="DD/MM, DD/MM/AAAA, hoje ou amanhã",
        nome="Nome do substituto",
        bloco="Só um dos blocos",
    )
    async def subst_command(
        self,
        interaction: discord.Interaction,
        data: str,
        nome: str,
        bloco: Literal[1, 2] | None = None,
    ):
        day = parse_date(data, self.today())
        if not nome.strip():
            raise ValueError("Indica o nome do substituto.")

        def skip_reason(event: Event) -> str | None:
            if is_cancelled(event):
                return "cancelada"
            current = substitute_name(event)
            return f"já tem substituto: {current}" if current else None

        await self._mark_events(
            interaction,
            day,
            bloco,
            lambda title: substituted_title(title, nome),
            skip_reason,
            "Substituto",
        )
