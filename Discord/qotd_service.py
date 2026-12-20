# Copyright (c) 2026 Quello. All rights reserved.
"""Publishing, editing and reviewing QOTDs outside of slash commands.

The website API uses this module. It follows the same steps as /qotd, /edit and
the /suggestions review buttons (reserve the number, post, save the Discord
ids, create the thread, write the log), and rolls back the same way when
Discord or the database fails part-way.
"""
import logging

import disnake

from audit import record_event
from database import (
    add_log,
    claim_suggestion_review,
    create_qotd,
    get_next_qotd_number,
    delete_qotd,
    edit_qotd,
    finish_suggestion_review,
    update_qotd_message,
    update_qotd_thread_id,
    DailyQotdLimitError,
)
from locales import get_text
from qotd_message import build_qotd_message
from suggestion_rules import MIN_REASON_LENGTH, clean_reason

logger = logging.getLogger(__name__)

MAX_QUESTION_LENGTH = 1500
REQUIRED_PERMISSIONS = ("view_channel", "send_messages")
THREAD_PERMISSIONS = ("create_public_threads", "send_messages_in_threads")


class QotdServiceError(Exception):
    """A failure the website can show to the person (code is machine readable)."""

    def __init__(self, code, message, status=400):
        super().__init__(message)
        self.code = code
        self.message = message
        self.status = status


def missing_permissions(guild, channel, names=REQUIRED_PERMISSIONS + THREAD_PERMISSIONS):
    """Names of the permissions the bot lacks in a channel (empty when unknown)."""
    me = getattr(guild, "me", None)
    if me is None:
        return []
    permissions = channel.permissions_for(me)
    return [name for name in names if not getattr(permissions, name, True)]


def clean_question(question):
    question = (question or "").strip() if isinstance(question, str) else ""
    if not question:
        raise QotdServiceError("empty_question", "Write the question first.", 400)
    if len(question) > MAX_QUESTION_LENGTH:
        raise QotdServiceError("too_long", f"The question is longer than {MAX_QUESTION_LENGTH} characters.", 400)
    return question


def _mention_role(guild, settings):
    role_id = settings["role_id"]
    role = guild.get_role(int(role_id)) if role_id is not None else None
    if role_id is not None and role is None:
        raise QotdServiceError("invalid_role", "The configured mention role no longer exists. Fix it in Settings.", 409)
    return role


def pick_channel(guild, settings, language, channel_id=None):
    if channel_id is None:
        try:
            configured = settings["qotd_channel_id"]
        except (KeyError, IndexError):
            configured = None
        if configured is None:  # compatibility with legacy rows and test fixtures
            configured = settings["english_channel_id"] or settings["russian_channel_id"]
        if configured is None:
            raise QotdServiceError(
                "no_channel", "No QOTD channel is configured. Choose a channel or set one in Settings.", 409
            )
        channel_id = int(configured)
    channel = guild.get_channel(int(channel_id))
    if not isinstance(channel, disnake.TextChannel):
        raise QotdServiceError("invalid_channel", "That text channel was not found in this server.", 400)
    blocked = missing_permissions(guild, channel, REQUIRED_PERMISSIONS)
    if blocked:
        raise QotdServiceError(
            "channel_no_access",
            f"Quello cannot post in #{channel.name}: missing {', '.join(blocked)}.",
            403,
        )
    return channel


async def publish_qotd(*, guild, settings, author_id, question, language, channel_id=None, suggested_by_id=None, category_id=None, allow_daily_limit_bypass=False):
    """Post a new numbered QOTD and open its thread. Returns a summary dict."""
    # The legacy bypass argument is intentionally ignored: the daily quota
    # is shared by every member and role on this server.
    if settings["maintenance_enabled"]:
        raise QotdServiceError("maintenance", "Maintenance mode is on, so QOTDs cannot be published right now.", 409)
    if settings["lock_enabled"]:
        raise QotdServiceError("locked", "QOTD creation is locked on this server.", 409)
    question = clean_question(question)
    channel = pick_channel(guild, settings, language, channel_id)
    role = _mention_role(guild, settings)
    log_language = settings["bot_language"] or "en"

    try:
        number = await get_next_qotd_number(guild.id, language)
        created = await create_qotd(
            guild.id, author_id, question, language, number, suggested_by_id=suggested_by_id, category_id=category_id,
            allow_daily_limit_bypass=allow_daily_limit_bypass,
        )
    except DailyQotdLimitError:
        raise QotdServiceError("daily_limit", "A QOTD has already been published on this server today. The next publication will be available after 00:00 UTC.", 429) from None
    except Exception:
        logger.exception("Could not reserve a QOTD row for the website")
        raise QotdServiceError("database", "Could not save the QOTD. Try again.", 500) from None
    qotd_id, number = created["id"], created["number"]

    try:
        content, allowed_mentions = build_qotd_message(
            language=language, number=number, question=question, role=role,
            suggested_by_id=suggested_by_id,
            mention_everyone=bool(settings["mention_everyone"]),
            mention_here=bool(settings["mention_here"]),
        )
    except ValueError:
        await delete_qotd(guild.id, qotd_id)
        raise QotdServiceError("too_long", "The finished message is longer than Discord allows. Shorten the question.", 400) from None

    try:
        message = await channel.send(content, allowed_mentions=allowed_mentions)
    except disnake.Forbidden:
        await delete_qotd(guild.id, qotd_id)
        raise QotdServiceError("send_forbidden", "Discord refused to let Quello post in that channel.", 403) from None
    except disnake.HTTPException:
        logger.exception("Discord send failed for a website QOTD")
        await delete_qotd(guild.id, qotd_id)
        raise QotdServiceError("publish_failed", "Discord could not publish the QOTD. Try again.", 502) from None

    try:
        await update_qotd_message(qotd_id, channel.id, message.id)
    except Exception:
        logger.exception("Could not save the Discord message id; rolling the QOTD back")
        try:
            await delete_qotd(guild.id, qotd_id)
        except Exception:
            logger.exception("Could not roll back the QOTD row")
        try:
            await message.delete()
        except Exception:
            logger.exception("Could not roll back the QOTD message")
        raise QotdServiceError("database", "Could not save the QOTD. Try again.", 500) from None

    try:
        await add_log(
            guild_id=guild.id, action="create", user_id=author_id, qotd_id=qotd_id,
            details=get_text(log_language, "log_detail_created", number=number, message_id=message.id, question=question) + " (web)",
        )
    except Exception:
        logger.exception("Failed to write the QOTD create log")

    thread_created = False
    try:
        thread = await message.create_thread(name=get_text(language, "thread_name", number=number))
        await update_qotd_thread_id(qotd_id, thread.id)
        thread_created = True
    except Exception:
        logger.warning("Could not create the discussion thread for QOTD #%s", number, exc_info=True)
        await record_event(
            guild_id=guild.id, interaction_type="thread", name="create_failed", status="error",
            user_id=author_id, channel_id=channel.id, details="Discussion thread could not be created (website).",
        )

    await record_event(
        guild_id=guild.id, interaction_type="dashboard", name="qotd", status="success",
        user_id=author_id, channel_id=channel.id, target_id=message.id,
        details=f"QOTD #{number} published from the website.",
    )
    return {
        "id": qotd_id,
        "number": number,
        "language": language,
        "channel_id": channel.id,
        "channel_name": channel.name,
        "message_id": message.id,
        "thread_created": thread_created,
    }


async def edit_published_qotd(*, bot, guild, settings, qotd, new_question, editor_id):
    """Change the question of an existing QOTD, in the database and on Discord."""
    new_question = clean_question(new_question)
    channel_id = qotd["channel_id"]
    message_id = qotd["message_id"]
    if not channel_id or not message_id:
        raise QotdServiceError("no_saved_message", "This QOTD has no saved Discord message, so it cannot be edited.", 409)

    channel = guild.get_channel(int(channel_id))
    if channel is None:
        try:
            channel = await bot.fetch_channel(int(channel_id))
        except Exception:
            channel = None
    if channel is None:
        raise QotdServiceError("channel_not_found", "The channel of this QOTD no longer exists.", 404)

    try:
        message = await channel.fetch_message(int(message_id))
    except disnake.NotFound:
        raise QotdServiceError("message_not_found", "The Discord message no longer exists.", 404) from None
    except disnake.Forbidden:
        raise QotdServiceError("message_access_denied", "Quello cannot read that message.", 403) from None
    except Exception:
        logger.exception("Could not fetch the QOTD message for editing")
        raise QotdServiceError("message_fetch_failed", "Discord could not load the message. Try again.", 502) from None

    role = _mention_role(guild, settings)
    language = qotd["language"] or "en"
    number = qotd["qotd_number"] or qotd["id"]
    old_question = qotd["question"]
    try:
        content, allowed_mentions = build_qotd_message(
            language=language, number=number, question=new_question, role=role,
            suggested_by_id=qotd["suggested_by_id"],
            mention_everyone=bool(settings["mention_everyone"]),
            mention_here=bool(settings["mention_here"]),
        )
    except ValueError:
        raise QotdServiceError("too_long", "The finished message is longer than Discord allows. Shorten the question.", 400) from None

    if not await edit_qotd(guild.id, qotd["id"], new_question):
        raise QotdServiceError("database", "Could not save the change. Try again.", 500)
    try:
        await message.edit(content=content, allowed_mentions=allowed_mentions)
    except Exception as error:
        try:
            await edit_qotd(guild.id, qotd["id"], old_question)
        except Exception:
            logger.exception("Could not roll back the QOTD question after a failed Discord edit")
        if isinstance(error, disnake.Forbidden):
            raise QotdServiceError("message_edit_denied", "Discord refused the edit.", 403) from None
        if isinstance(error, disnake.NotFound):
            raise QotdServiceError("message_not_found", "The Discord message no longer exists.", 404) from None
        logger.exception("Discord edit failed for a website QOTD edit")
        raise QotdServiceError("message_edit_failed", "Discord could not edit the message. Try again.", 502) from None

    try:
        await add_log(
            guild_id=guild.id, action="edit", user_id=editor_id, qotd_id=qotd["id"],
            details=get_text(
                settings["bot_language"] or "en", "log_detail_edited",
                old_question=old_question, question=new_question, message_id=message_id,
            ) + " (web)",
        )
    except Exception:
        logger.exception("Failed to write the QOTD edit log")
    await record_event(
        guild_id=guild.id, interaction_type="dashboard", name="edit", status="success",
        user_id=editor_id, channel_id=int(channel_id), target_id=int(message_id),
        details=f"QOTD #{number} edited from the website.",
    )
    return {"id": qotd["id"], "number": number, "question": new_question}


async def delete_published_qotd(*, bot, guild, qotd, deleter_id):
    """Delete a QOTD from the database and, when possible, from Discord.

    Mirrors /delete: a Discord message that is already gone counts as deleted;
    if Discord refuses (missing permission, outage) the database row is still
    removed and ``discord_message_deleted`` is False so the website can say so.
    """
    qotd_id = qotd["id"]
    number = qotd["qotd_number"] or qotd_id
    channel_id = qotd["channel_id"]
    message_id = qotd["message_id"]
    discord_message_deleted = False

    if channel_id and message_id:
        channel = guild.get_channel(int(channel_id))
        if channel is None:
            try:
                channel = await bot.fetch_channel(int(channel_id))
            except Exception:
                channel = None
        if channel is not None:
            try:
                message = await channel.fetch_message(int(message_id))
                await message.delete()
                discord_message_deleted = True
            except disnake.NotFound:
                discord_message_deleted = True
            except disnake.Forbidden:
                logger.info("QOTD delete (web): no permission to delete the Discord message.")
            except Exception:
                logger.exception("Could not delete the Discord message of a QOTD deleted from the website")
        else:
            # The whole channel is gone, so there is no message left to remove.
            discord_message_deleted = True
    else:
        discord_message_deleted = True  # nothing was ever posted

    if not await delete_qotd(guild.id, qotd_id):
        raise QotdServiceError("database", "Could not delete the QOTD. Try again.", 500)

    try:
        await add_log(
            guild_id=guild.id, action="delete", user_id=deleter_id, qotd_id=qotd_id,
            details=get_text(
                "en", "log_detail_deleted",
                number=number, message_id=message_id, question=qotd["question"],
                deleted=discord_message_deleted,
            ) + " (web)",
        )
    except Exception:
        logger.exception("Failed to write the QOTD delete log")
    await record_event(
        guild_id=guild.id, interaction_type="dashboard", name="delete", status="success",
        user_id=deleter_id, channel_id=int(channel_id) if channel_id else None,
        target_id=int(message_id) if message_id else None,
        details=f"QOTD #{number} deleted from the website."
        + ("" if discord_message_deleted else " The Discord message could not be deleted."),
    )
    return {"id": qotd_id, "number": number, "discord_message_deleted": discord_message_deleted}


def _quote(text, limit=400):
    from commands.suggest import _quote as quote  # shared formatting of quoted user text

    return quote(text, limit)


async def _notify(bot, guild, user_id, language, key, **kwargs):
    from commands.suggest import notify_author

    try:
        return await notify_author(bot, guild, user_id, language, key, **kwargs)
    except Exception:
        logger.exception("Could not notify the suggestion author")
        return False


async def _restore_pending(guild_id, suggestion_id, reviewer_id):
    try:
        await finish_suggestion_review(guild_id, suggestion_id, reviewer_id, "pending")
    except Exception:
        logger.exception("Could not restore suggestion %s to pending", suggestion_id)


async def approve_suggestion(*, bot, guild, settings, suggestion, reviewer_id):
    """Publish a pending suggestion as the next QOTD (same steps as the Approve button)."""
    if not await claim_suggestion_review(guild.id, suggestion["id"], reviewer_id):
        raise QotdServiceError("already_reviewed", "Someone already reviewed this suggestion.", 409)
    language = suggestion["language"] or "en"
    try:
        published = await publish_qotd(
            guild=guild, settings=settings, author_id=reviewer_id, question=suggestion["question"],
            language=language, suggested_by_id=suggestion["user_id"],
        )
    except BaseException:
        await _restore_pending(guild.id, suggestion["id"], reviewer_id)
        raise

    try:
        await finish_suggestion_review(guild.id, suggestion["id"], reviewer_id, "approved")
        await add_log(
            guild.id, "suggestion_approved", reviewer_id, published["id"],
            get_text(language, "suggestion_approved_log", id=suggestion["id"]) + " (web)",
        )
    except Exception:
        # The QOTD is already public; do not undo it because bookkeeping failed.
        logger.exception("Suggestion %s was published but its status could not be saved", suggestion["id"])

    url = f"https://discord.com/channels/{guild.id}/{published['channel_id']}/{published['message_id']}"
    delivered = await _notify(
        bot, guild, suggestion["user_id"], language, "suggestion_dm_approved",
        id=suggestion["id"], server=guild.name, number=published["number"], url=url,
        question=_quote(suggestion["question"]),
    )
    return {"qotd": published, "dm_delivered": bool(delivered)}


async def reject_suggestion(*, bot, guild, suggestion, reviewer_id, reason):
    """Reject a pending suggestion with a reason and tell its author."""
    cleaned = clean_reason(reason)
    if cleaned is None:
        raise QotdServiceError("invalid_reason", f"Write a reason of at least {MIN_REASON_LENGTH} characters.", 400)
    if not await claim_suggestion_review(guild.id, suggestion["id"], reviewer_id):
        raise QotdServiceError("already_reviewed", "Someone already reviewed this suggestion.", 409)
    try:
        await finish_suggestion_review(guild.id, suggestion["id"], reviewer_id, "rejected", reason=cleaned)
    except Exception:
        logger.exception("Failed to reject suggestion %s", suggestion["id"])
        await _restore_pending(guild.id, suggestion["id"], reviewer_id)
        raise QotdServiceError("database", "Could not save the decision. Try again.", 500) from None

    await record_event(
        guild.id, "suggestion", "rejected", user_id=reviewer_id, target_id=suggestion["id"],
        details=f"Participant suggestion rejected from the website: {cleaned}",
    )
    delivered = await _notify(
        bot, guild, suggestion["user_id"], suggestion["language"] or "en", "suggestion_dm_rejected",
        id=suggestion["id"], server=guild.name, reason=cleaned, question=_quote(suggestion["question"]),
    )
    return {"reason": cleaned, "dm_delivered": bool(delivered)}
