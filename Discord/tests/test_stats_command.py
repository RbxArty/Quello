# Copyright (c) 2026 Quello. All rights reserved.
"""The /stats command: totals and the current QOTD number of every language."""
import asyncio
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import commands.stats as stats_command  # noqa: E402
import database  # noqa: E402
from locales import get_text  # noqa: E402

GUILD_ID = 555


class _Bot:
    """Keeps the slash command instead of registering it with Discord."""

    def slash_command(self, **options):
        def register(command):
            self.command = command
            return command

        return register


@pytest.fixture
def stats_bot(tmp_path, monkeypatch):
    """A temporary database and stubs for everything that would need Discord."""
    monkeypatch.setattr(database, "DATABASE", str(tmp_path / "stats.db"))
    asyncio.run(database.init_database())

    async def language(inter):
        return "en"

    async def record_success(inter, **kwargs):
        return None

    monkeypatch.setattr(stats_command, "get_interaction_language", language)
    monkeypatch.setattr(stats_command, "record_success", record_success)
    bot = _Bot()
    stats_command.setup_commands(bot)
    return bot


def _ask_stats(bot):
    """Run /stats on the guild and return the keyword arguments of its reply."""
    sent = []

    async def defer():
        return None

    async def edit(**kwargs):
        sent.append(kwargs)

    inter = SimpleNamespace(
        guild=SimpleNamespace(id=GUILD_ID, name="Probe"),
        response=SimpleNamespace(defer=defer),
        edit_original_response=edit,
    )
    asyncio.run(bot.command(inter))
    assert len(sent) == 1, "/stats must answer with exactly one message"
    return sent[0]


def _language_lines(total, month, current):
    return [
        get_text("en", "stat_total", value=total),
        get_text("en", "stat_this_month", value=month),
        get_text("en", "stat_current_counter", value=current),
    ]


def test_stats_shows_totals_and_current_number_for_every_language(stats_bot):
    async def prepare():
        await database.get_next_qotd_number(GUILD_ID, "en")
        await database.get_next_qotd_number(GUILD_ID, "en")
        await database.get_next_qotd_number(GUILD_ID, "ru")
        await database.create_qotd(GUILD_ID, 10, "Question?", "en", 1)

    asyncio.run(prepare())
    embed = _ask_stats(stats_bot)["embed"]

    # Numbers are counted per language; a language that has never been used
    # (no QOTD created in it) is skipped entirely.
    assert embed.fields[0].value.splitlines() == _language_lines(1, 1, 2)
    assert len(embed.fields) == 2, "only the used language and the total are shown"
    # The server total keeps the overall figures; it has no single number.
    assert embed.fields[1].name == get_text("en", "total")
    assert embed.fields[1].value.splitlines() == [
        get_text("en", "stat_all_questions", value=1),
        get_text("en", "stat_this_month", value=1),
        get_text("en", "stat_this_week", value=1),
    ]


def test_stats_shows_a_counter_reset_for_its_language_only(stats_bot):
    async def prepare():
        await database.get_next_qotd_number(GUILD_ID, "en")
        await database.create_qotd(GUILD_ID, 10, "Question?", "en", 1)
        # Backdate the English QOTD so the Russian one fits into today.
        async with database._connection() as connection:
            await connection.execute("UPDATE qotd SET created_at = date('now', '-1 day')")
            await connection.commit()
        await database.get_next_qotd_number(GUILD_ID, "ru")
        await database.create_qotd(GUILD_ID, 20, "Вопрос?", "ru", 1)
        # Resetting English zeroes its totals, so /stats hides the language.
        await database.reset_qotd_counter(GUILD_ID, "en")

    asyncio.run(prepare())
    embed = _ask_stats(stats_bot)["embed"]

    # The reset zeroes only the English counter; Russian keeps its own.
    en_field = next(f for f in embed.fields if f.name == get_text("en", "english"))
    ru_field = next(f for f in embed.fields if f.name == get_text("en", "russian"))
    assert en_field.value.splitlines()[-1] == get_text("en", "stat_current_counter", value=0)
    assert ru_field.value.splitlines()[-1] == get_text("en", "stat_current_counter", value=1)


def test_stats_reports_a_database_error_instead_of_crashing(stats_bot, monkeypatch):
    async def broken(guild_id):
        raise RuntimeError("database is closed")

    monkeypatch.setattr(stats_command, "get_qotd_stats", broken)
    reply = _ask_stats(stats_bot)

    assert reply == {"content": get_text("en", "stats_failed")}
