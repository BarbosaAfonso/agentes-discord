import asyncio
import time
from types import SimpleNamespace

import aiohttp
import pytest

from bot.cogs import base
from bot.cogs.base import (
    GENERIC_MESSAGE,
    NETWORK_MESSAGE,
    TIMEOUT_MESSAGE,
    OwnerChannelCog,
)


class FakeResponse:
    def __init__(self) -> None:
        self.deferred = False

    def is_done(self) -> bool:
        return self.deferred

    async def defer(self, **kwargs) -> None:
        self.deferred = True

    async def send_message(self, content, **kwargs) -> None:
        raise AssertionError("send_message should not be called after defer")


class FakeFollowup:
    def __init__(self, failures: int = 0) -> None:
        self.failures = failures
        self.sent: list[str] = []
        self.attempts = 0

    async def send(self, content, **kwargs) -> None:
        self.attempts += 1
        if self.attempts <= self.failures:
            raise aiohttp.ClientConnectionError("network down")
        self.sent.append(content)


def make_interaction(failures: int = 0):
    return SimpleNamespace(id=1, response=FakeResponse(), followup=FakeFollowup(failures))


@pytest.fixture
def cog(monkeypatch):
    monkeypatch.setattr(base, "SEND_RETRY_DELAYS", (0, 0, 0))
    return OwnerChannelCog(bot=SimpleNamespace(), channel_id=1)


def run(coro):
    return asyncio.run(coro)


def test_sends_work_result(cog):
    interaction = make_interaction()

    async def work():
        return "ok"

    run(cog.respond(interaction, work))
    assert interaction.response.deferred
    assert interaction.followup.sent == ["ok"]


@pytest.mark.parametrize(
    "error, expected",
    [
        (ValueError("Data inválida"), "⚠️ Data inválida"),
        (TimeoutError(), TIMEOUT_MESSAGE),
        (OSError("getaddrinfo failed"), NETWORK_MESSAGE),
        (RuntimeError("boom"), GENERIC_MESSAGE),
    ],
)
def test_always_replies_on_error(cog, error, expected):
    interaction = make_interaction()

    async def work():
        raise error

    run(cog.respond(interaction, work))
    assert interaction.followup.sent == [expected]


def test_no_extra_reply_when_work_already_answered(cog):
    interaction = make_interaction()

    async def work():
        return None

    run(cog.respond(interaction, work))
    assert interaction.followup.sent == []


def test_retries_reply_when_discord_is_unreachable(cog):
    interaction = make_interaction(failures=2)

    async def work():
        return "ok"

    run(cog.respond(interaction, work))
    assert interaction.followup.attempts == 3
    assert interaction.followup.sent == ["ok"]


def test_gives_up_after_all_retries(cog):
    interaction = make_interaction(failures=10)

    async def work():
        return "ok"

    run(cog.respond(interaction, work))
    assert interaction.followup.attempts == 4
    assert interaction.followup.sent == []


def test_slow_google_call_times_out(cog, monkeypatch):
    monkeypatch.setattr(base, "CALL_TIMEOUT_SECONDS", 0.1)
    interaction = make_interaction()

    async def work():
        return await cog.run_blocking(time.sleep, 1)

    run(cog.respond(interaction, work))
    assert interaction.followup.sent == [TIMEOUT_MESSAGE]
