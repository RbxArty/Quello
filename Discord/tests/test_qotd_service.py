# Copyright (c) 2026 Quello. All rights reserved.
"""The website's QOTD publishing, editing and suggestion review, with Discord and SQLite faked."""
import asyncio
import sys
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock

import disnake
import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import qotd_service as service  # noqa: E402

GUILD_ID = 100


def _settings(**overrides):
    row = {
        "role_id": None, "allowed_role_id": 11, "english_channel_id": 500, "russian_channel_id": None, "qotd_channel_id": 500,
        "bot_language": "en", "mention_everyone": 0, "mention_here": 1,
        "maintenance_enabled": 0, "lock_enabled": 0,
    }
    row.update(overrides)
    return row


def _channel(channel_id=500, missing=()):
    channel = MagicMock(spec=disnake.TextChannel)
    channel.id = channel_id
    channel.name = "qotd"
    permissions = SimpleNamespace(**{
        name: name not in missing
        for name in service.REQUIRED_PERMISSIONS + service.THREAD_PERMISSIONS
    })
    channel.permissions_for.return_value = permissions
    message = MagicMock()
    message.id = 900
    message.create_thread = AsyncMock(return_value=SimpleNamespace(id=901))
    message.delete = AsyncMock()
    channel.send = AsyncMock(return_value=message)
    channel.message = message
    return channel


def _guild(channel=None):
    guild = MagicMock()
    guild.id = GUILD_ID
    guild.name = "Test server"
    guild.me = object()
    channels = {500: channel} if channel is not None else {}
    guild.get_channel.side_effect = channels.get
    guild.get_role.return_value = None
    return guild


@pytest.fixture
def calls(monkeypatch):
    log = SimpleNamespace(deleted=[], saved=[], logs=[], events=[], threads=[], finished=[], notified=[])

    async def get_next_qotd_number(guild_id, language):
        return 7

    async def create_qotd(guild_id, author_id, question, language, number, suggested_by_id=None, category_id=None, allow_daily_limit_bypass=False):
        return {"id": 42, "number": number}

    async def delete_qotd(guild_id, qotd_id):
        log.deleted.append(qotd_id)

    async def update_qotd_message(qotd_id, channel_id, message_id):
        log.saved.append((qotd_id, channel_id, message_id))

    async def update_qotd_thread_id(qotd_id, thread_id):
        log.threads.append((qotd_id, thread_id))

    async def add_log(*args, **kwargs):
        log.logs.append(kwargs or args)

    async def record_event(*args, **kwargs):
        log.events.append(kwargs or args)

    async def claim(guild_id, suggestion_id, reviewer_id):
        return log.claimable

    async def finish(guild_id, suggestion_id, reviewer_id, status, reason=None):
        log.finished.append((status, reason))
        return True

    async def notify(bot, guild, user_id, language, key, **kwargs):
        log.notified.append(key)
        return True

    log.claimable = True
    for name, value in {
        "get_next_qotd_number": get_next_qotd_number, "create_qotd": create_qotd,
        "delete_qotd": delete_qotd, "update_qotd_message": update_qotd_message,
        "update_qotd_thread_id": update_qotd_thread_id, "add_log": add_log,
        "record_event": record_event, "claim_suggestion_review": claim,
        "finish_suggestion_review": finish, "_notify": notify,
        "_quote": lambda text, limit=400: "> " + text,
    }.items():
        monkeypatch.setattr(service, name, value)
    return log


def _error(coro):
    with pytest.raises(service.QotdServiceError) as caught:
        asyncio.run(coro)
    return caught.value


def _publish(guild, settings=None, **kwargs):
    kwargs.setdefault("question", "What made you smile today?")
    return service.publish_qotd(
        guild=guild, settings=settings or _settings(), author_id=7, language="en", **kwargs
    )


def test_publish_posts_saves_ids_and_opens_the_thread(calls):
    channel = _channel()
    result = asyncio.run(_publish(_guild(channel)))
    assert result["number"] == 7 and result["message_id"] == 900 and result["thread_created"] is True
    sent = channel.send.call_args.args[0]
    assert "What made you smile today?" in sent and sent.startswith("@here")
    assert calls.saved == [(42, 500, 900)]
    assert calls.threads == [(42, 901)]
    assert calls.deleted == []


@pytest.mark.parametrize("override,code", [
    ({"maintenance_enabled": 1}, "maintenance"),
    ({"lock_enabled": 1}, "locked"),
    ({"qotd_channel_id": None, "english_channel_id": None, "russian_channel_id": None}, "no_channel"),
])
def test_publish_is_refused_before_touching_anything(calls, override, code):
    channel = _channel()
    error = _error(_publish(_guild(channel), _settings(**override)))
    assert error.code == code
    channel.send.assert_not_called()
    assert calls.saved == [] and calls.deleted == []


def test_publish_checks_the_bots_channel_permissions_first(calls):
    channel = _channel(missing=("send_messages",))
    error = _error(_publish(_guild(channel)))
    assert error.code == "channel_no_access" and error.status == 403
    assert "send_messages" in error.message
    channel.send.assert_not_called()


def test_missing_thread_permissions_only_skip_the_thread(calls):
    channel = _channel(missing=("create_public_threads",))
    channel.message.create_thread = AsyncMock(side_effect=disnake.Forbidden(MagicMock(status=403, reason="x"), "no"))
    result = asyncio.run(_publish(_guild(channel)))
    assert result["thread_created"] is False
    assert calls.saved == [(42, 500, 900)]


@pytest.mark.parametrize("question,code", [("", "empty_question"), ("   ", "empty_question"), ("x" * 1501, "too_long"), (None, "empty_question")])
def test_bad_questions_are_refused(calls, question, code):
    assert _error(_publish(_guild(_channel()), question=question)).code == code


def test_discord_refusing_to_send_rolls_the_row_back(calls):
    channel = _channel()
    channel.send = AsyncMock(side_effect=disnake.Forbidden(MagicMock(status=403, reason="x"), "no"))
    error = _error(_publish(_guild(channel)))
    assert error.code == "send_forbidden"
    assert calls.deleted == [42]


def test_failing_to_save_the_message_id_removes_the_post(calls, monkeypatch):
    channel = _channel()

    async def broken(*args):
        raise RuntimeError("disk full")

    monkeypatch.setattr(service, "update_qotd_message", broken)
    error = _error(_publish(_guild(channel)))
    assert error.code == "database"
    assert calls.deleted == [42]
    channel.message.delete.assert_awaited()


# --- suggestions ------------------------------------------------------------

def _suggestion(**overrides):
    row = {"id": 5, "user_id": 77, "question": "What is your favourite season and why?", "language": "en", "status": "pending"}
    row.update(overrides)
    return row


def test_approving_publishes_finishes_and_notifies(calls):
    result = asyncio.run(service.approve_suggestion(
        bot=MagicMock(), guild=_guild(_channel()), settings=_settings(), suggestion=_suggestion(), reviewer_id=7,
    ))
    assert result["qotd"]["number"] == 7 and result["dm_delivered"] is True
    assert calls.finished == [("approved", None)]
    assert calls.notified == ["suggestion_dm_approved"]


def test_failed_publish_puts_the_suggestion_back(calls):
    error = _error(service.approve_suggestion(
        bot=MagicMock(), guild=_guild(_channel(missing=("view_channel",))), settings=_settings(),
        suggestion=_suggestion(), reviewer_id=7,
    ))
    assert error.code == "channel_no_access"
    assert calls.finished == [("pending", None)]
    assert calls.notified == []


def test_already_reviewed_suggestion_is_not_published_twice(calls):
    calls.claimable = False
    channel = _channel()
    error = _error(service.approve_suggestion(
        bot=MagicMock(), guild=_guild(channel), settings=_settings(), suggestion=_suggestion(), reviewer_id=7,
    ))
    assert error.code == "already_reviewed"
    channel.send.assert_not_called()


def test_rejection_needs_a_reason_and_tells_the_author(calls):
    error = _error(service.reject_suggestion(bot=MagicMock(), guild=_guild(), suggestion=_suggestion(), reviewer_id=7, reason="  "))
    assert error.code == "invalid_reason" and calls.finished == []

    result = asyncio.run(service.reject_suggestion(
        bot=MagicMock(), guild=_guild(), suggestion=_suggestion(), reviewer_id=7, reason="Already asked last week",
    ))
    assert result["reason"] == "Already asked last week"
    assert calls.finished == [("rejected", "Already asked last week")]
    assert calls.notified == ["suggestion_dm_rejected"]


# --- editing ----------------------------------------------------------------

def _qotd(**overrides):
    row = {
        "id": 42, "question": "Old question here?", "language": "en", "qotd_number": 7,
        "channel_id": 500, "message_id": 900, "suggested_by_id": None,
    }
    row.update(overrides)
    return row


def test_edit_updates_database_and_message(calls, monkeypatch):
    stored = []

    async def edit_qotd(guild_id, qotd_id, question):
        stored.append(question)
        return True

    monkeypatch.setattr(service, "edit_qotd", edit_qotd)
    channel = _channel()
    channel.fetch_message = AsyncMock(return_value=MagicMock(edit=AsyncMock()))
    result = asyncio.run(service.edit_published_qotd(
        bot=MagicMock(), guild=_guild(channel), settings=_settings(), qotd=_qotd(),
        new_question="A better question?", editor_id=7,
    ))
    assert result["question"] == "A better question?" and stored == ["A better question?"]


def test_edit_rolls_the_database_back_when_discord_refuses(calls, monkeypatch):
    stored = []

    async def edit_qotd(guild_id, qotd_id, question):
        stored.append(question)
        return True

    monkeypatch.setattr(service, "edit_qotd", edit_qotd)
    channel = _channel()
    message = MagicMock(edit=AsyncMock(side_effect=disnake.Forbidden(MagicMock(status=403, reason="x"), "no")))
    channel.fetch_message = AsyncMock(return_value=message)
    error = _error(service.edit_published_qotd(
        bot=MagicMock(), guild=_guild(channel), settings=_settings(), qotd=_qotd(),
        new_question="A better question?", editor_id=7,
    ))
    assert error.code == "message_edit_denied"
    assert stored == ["A better question?", "Old question here?"]


def test_qotd_without_a_saved_message_cannot_be_edited(calls):
    error = _error(service.edit_published_qotd(
        bot=MagicMock(), guild=_guild(_channel()), settings=_settings(), qotd=_qotd(message_id=None),
        new_question="A better question?", editor_id=7,
    ))
    assert error.code == "no_saved_message"


# --- deleting a QOTD from the website ------------------------------------------

def _delete_setup(monkeypatch, calls, delete_result=True):
    removed = []

    async def delete_qotd(guild_id, qotd_id):
        removed.append(qotd_id)
        return delete_result

    monkeypatch.setattr(service, "delete_qotd", delete_qotd)
    return removed


def test_delete_removes_the_message_and_the_row(calls, monkeypatch):
    removed = _delete_setup(monkeypatch, calls)
    channel = _channel()
    message = MagicMock(delete=AsyncMock())
    channel.fetch_message = AsyncMock(return_value=message)
    result = asyncio.run(service.delete_published_qotd(
        bot=MagicMock(), guild=_guild(channel), qotd=_qotd(), deleter_id=7,
    ))
    message.delete.assert_awaited_once()
    assert removed == [_qotd()["id"]]
    assert result["discord_message_deleted"] is True
    assert calls.logs and calls.events


def test_delete_treats_an_already_deleted_message_as_deleted(calls, monkeypatch):
    removed = _delete_setup(monkeypatch, calls)
    channel = _channel()
    channel.fetch_message = AsyncMock(side_effect=disnake.NotFound(MagicMock(status=404, reason="x"), "gone"))
    result = asyncio.run(service.delete_published_qotd(
        bot=MagicMock(), guild=_guild(channel), qotd=_qotd(), deleter_id=7,
    ))
    assert removed and result["discord_message_deleted"] is True


def test_delete_still_removes_the_row_when_discord_refuses_but_says_so(calls, monkeypatch):
    removed = _delete_setup(monkeypatch, calls)
    channel = _channel()
    message = MagicMock(delete=AsyncMock(side_effect=disnake.Forbidden(MagicMock(status=403, reason="x"), "no")))
    channel.fetch_message = AsyncMock(return_value=message)
    result = asyncio.run(service.delete_published_qotd(
        bot=MagicMock(), guild=_guild(channel), qotd=_qotd(), deleter_id=7,
    ))
    assert removed and result["discord_message_deleted"] is False


def test_delete_works_for_a_qotd_that_was_never_posted(calls, monkeypatch):
    removed = _delete_setup(monkeypatch, calls)
    result = asyncio.run(service.delete_published_qotd(
        bot=MagicMock(), guild=_guild(), qotd=_qotd(message_id=None, channel_id=None), deleter_id=7,
    ))
    assert removed and result["discord_message_deleted"] is True


def test_delete_reports_a_database_failure(calls, monkeypatch):
    _delete_setup(monkeypatch, calls, delete_result=False)
    channel = _channel()
    channel.fetch_message = AsyncMock(return_value=MagicMock(delete=AsyncMock()))
    error = _error(service.delete_published_qotd(
        bot=MagicMock(), guild=_guild(channel), qotd=_qotd(), deleter_id=7,
    ))
    assert error.code == "database"
