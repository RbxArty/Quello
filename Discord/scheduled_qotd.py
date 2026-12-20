# Copyright (c) 2026 Quello. All rights reserved.
"""Per-guild AI-powered scheduled QOTD publishing.

The scheduler is deliberately independent of the web API: Discord commands,
Dashboard and the background worker all use the same SQLite rows.
"""
import asyncio
import json
import logging
import os
import re
import time
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfoNotFoundError
from timezone_utils import load_timezone

import aiohttp
import aiosqlite

from config import DATABASE
from database import get_settings, get_qotd_history
from qotd_service import publish_qotd
from audit import record_event
from qotd_prompt import build_qotd_prompt
from qotd_validation import QuestionRejected, validate_question

log = logging.getLogger("qotd.scheduled")
GROQ_API_KEY = os.getenv("GROQ_API_KEY", "").strip()
GROQ_MODEL = os.getenv("GROQ_MODEL", "openai/gpt-oss-120b").strip() or "openai/gpt-oss-120b"
LLM_API_URL = os.getenv("LLM_API_URL", "https://polza.ai/api/v1/chat/completions").strip()
# Reasoning models spend part of this budget on hidden "thinking"; 256 left nothing for the answer.
LLM_MAX_TOKENS = int(os.getenv("LLM_MAX_TOKENS", "2000"))
RETRY_SECONDS = 5 * 60
MAX_RETRY_SECONDS = 60 * 60


async def init_schedule_storage():
    if not GROQ_API_KEY:
        log.warning("GROQ_API_KEY is empty: scheduled QOTDs cannot generate questions")
    async with aiosqlite.connect(DATABASE) as db:
        await db.execute("""CREATE TABLE IF NOT EXISTS scheduled_qotd (
            guild_id INTEGER PRIMARY KEY,
            enabled INTEGER NOT NULL DEFAULT 0,
            local_time TEXT NOT NULL DEFAULT '10:00',
            timezone TEXT NOT NULL DEFAULT 'UTC',
            last_success_date TEXT,
            attempt_date TEXT,
            attempt_started_at TEXT,
            next_attempt_at TEXT,
            retry_count INTEGER NOT NULL DEFAULT 0,
            pending_question TEXT,
            pending_language TEXT,
            notified_date TEXT,
            interval_hours INTEGER NOT NULL DEFAULT 24,
            next_run_at TEXT,
            attempt_slot TEXT,
            last_success_slot TEXT,
            category_id INTEGER,
            configured_by_user_id INTEGER,
            updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
        )""")
        # Safe migration for databases created before pending-question retries.
        cur = await db.execute("PRAGMA table_info(scheduled_qotd)")
        columns = {row[1] for row in await cur.fetchall()}
        if "pending_question" not in columns:
            await db.execute("ALTER TABLE scheduled_qotd ADD COLUMN pending_question TEXT")
        if "pending_language" not in columns:
            await db.execute("ALTER TABLE scheduled_qotd ADD COLUMN pending_language TEXT")
        if "interval_hours" not in columns:
            await db.execute("ALTER TABLE scheduled_qotd ADD COLUMN interval_hours INTEGER NOT NULL DEFAULT 24")
        if "next_run_at" not in columns:
            await db.execute("ALTER TABLE scheduled_qotd ADD COLUMN next_run_at TEXT")
        if "attempt_slot" not in columns:
            await db.execute("ALTER TABLE scheduled_qotd ADD COLUMN attempt_slot TEXT")
        if "last_success_slot" not in columns:
            await db.execute("ALTER TABLE scheduled_qotd ADD COLUMN last_success_slot TEXT")
        if "category_id" not in columns:
            await db.execute("ALTER TABLE scheduled_qotd ADD COLUMN category_id INTEGER")
        if "configured_by_user_id" not in columns:
            await db.execute("ALTER TABLE scheduled_qotd ADD COLUMN configured_by_user_id INTEGER")
        await db.commit()


async def get_schedule(guild_id):
    await init_schedule_storage()
    async with aiosqlite.connect(DATABASE) as db:
        db.row_factory = aiosqlite.Row
        cur = await db.execute("SELECT * FROM scheduled_qotd WHERE guild_id=?", (int(guild_id),))
        row = await cur.fetchone()
        return dict(row) if row else {"guild_id": int(guild_id), "enabled": 0, "local_time": "10:00", "timezone": "UTC", "interval_hours": 24, "next_run_at": None, "retry_count": 0, "pending_question": None, "pending_language": None, "configured_by_user_id": None}


def _next_run_time(local_time, timezone_name):
    tz = load_timezone(timezone_name)
    now_local = datetime.now(timezone.utc).astimezone(tz)
    hour, minute = map(int, local_time.split(":"))
    candidate = now_local.replace(hour=hour, minute=minute, second=0, microsecond=0)
    if candidate <= now_local:
        candidate += timedelta(days=1)
    return candidate.astimezone(timezone.utc).isoformat()


def _advance_slot(slot, interval_hours, tz):
    """Advance a slot; 24-hour schedules preserve their configured local wall time across DST."""
    if int(interval_hours) == 24:
        return (slot.astimezone(tz) + timedelta(days=1)).astimezone(timezone.utc)
    return slot.astimezone(timezone.utc) + timedelta(hours=int(interval_hours))


def _initial_run_time(schedule, tz):
    """Create a first slot for an older database row that has no next_run_at yet."""
    now_local = datetime.now(timezone.utc).astimezone(tz)
    hour, minute = map(int, schedule.get("local_time", "10:00").split(":"))
    candidate = now_local.replace(hour=hour, minute=minute, second=0, microsecond=0)
    has_active_attempt = bool(schedule.get("attempt_started_at")) and schedule.get("attempt_date") == now_local.date().isoformat()
    already_succeeded_today = schedule.get("last_success_date") == now_local.date().isoformat()
    if candidate <= now_local and already_succeeded_today and not has_active_attempt:
        candidate += timedelta(days=1)
    return candidate.astimezone(timezone.utc).isoformat()


async def save_schedule(guild_id, *, enabled=None, local_time=None, timezone_name=None, interval_hours=None, category_id=None, configured_by_user_id=None):
    current = await get_schedule(guild_id)
    enabled_value = int(bool(current["enabled"])) if enabled is None else int(bool(enabled))
    local_time_value = current["local_time"] if local_time is None else str(local_time)
    timezone_value = current["timezone"] if timezone_name is None else str(timezone_name).strip()
    interval_value = int(current.get("interval_hours") or 24) if interval_hours is None else int(interval_hours)
    category_value = current.get("category_id") if category_id is None else (int(category_id) if int(category_id) > 0 else None)
    if not re.fullmatch(r"(?:[01]\d|2[0-3]):[0-5]\d", local_time_value):
        raise ValueError("Time must use HH:MM (24-hour format).")
    if interval_value not in (1, 6, 12, 24):
        raise ValueError("Interval must be 1, 6, 12 or 24 hours.")
    try:
        load_timezone(timezone_value)
    except (ZoneInfoNotFoundError, ValueError, OSError, ModuleNotFoundError):
        raise ValueError("Use a valid IANA timezone, for example Asia/Yekaterinburg or Europe/Helsinki.") from None

    timing_changed = (
        local_time_value != current.get("local_time", "10:00")
        or timezone_value != current.get("timezone", "UTC")
        or interval_value != int(current.get("interval_hours") or 24)
        or category_value != current.get("category_id")
        or (enabled_value and not int(current.get("enabled") or 0))
    )
    next_run = _next_run_time(local_time_value, timezone_value) if enabled_value and timing_changed else current.get("next_run_at")
    async with aiosqlite.connect(DATABASE) as db:
        await db.execute("""INSERT INTO scheduled_qotd (guild_id,enabled,local_time,timezone,interval_hours,next_run_at,category_id,configured_by_user_id)
            VALUES (?,?,?,?,?,?,?,?) ON CONFLICT(guild_id) DO UPDATE SET
            enabled=excluded.enabled, local_time=excluded.local_time,
            timezone=excluded.timezone, interval_hours=excluded.interval_hours,
            category_id=excluded.category_id,
            configured_by_user_id=COALESCE(excluded.configured_by_user_id, scheduled_qotd.configured_by_user_id),
            next_run_at=CASE WHEN ? THEN excluded.next_run_at ELSE scheduled_qotd.next_run_at END,
            attempt_slot=CASE WHEN ? THEN NULL ELSE scheduled_qotd.attempt_slot END,
            attempt_started_at=CASE WHEN ? THEN NULL ELSE scheduled_qotd.attempt_started_at END,
            next_attempt_at=CASE WHEN ? THEN NULL ELSE scheduled_qotd.next_attempt_at END,
            retry_count=CASE WHEN ? THEN 0 ELSE scheduled_qotd.retry_count END,
            pending_question=CASE WHEN ? THEN NULL ELSE scheduled_qotd.pending_question END,
            pending_language=CASE WHEN ? THEN NULL ELSE scheduled_qotd.pending_language END,
            updated_at=CURRENT_TIMESTAMP""",
            (int(guild_id), enabled_value, local_time_value, timezone_value, interval_value, next_run, category_value, (int(configured_by_user_id) if configured_by_user_id is not None else None),
             int(timing_changed), int(timing_changed), int(timing_changed), int(timing_changed), int(timing_changed), int(timing_changed), int(timing_changed)))
        await db.commit()
    return await get_schedule(guild_id)


async def _update_attempt(guild_id, **fields):
    allowed = {"last_success_date", "attempt_date", "attempt_started_at", "next_attempt_at", "retry_count", "pending_question", "pending_language", "notified_date", "attempt_slot", "last_success_slot", "next_run_at"}
    if set(fields) - allowed:
        raise ValueError("Invalid scheduler field")
    async with aiosqlite.connect(DATABASE) as db:
        await db.execute("INSERT OR IGNORE INTO scheduled_qotd (guild_id) VALUES (?)", (int(guild_id),))
        if fields:
            sql = ",".join(f"{key}=?" for key in fields)
            await db.execute(f"UPDATE scheduled_qotd SET {sql}, updated_at=CURRENT_TIMESTAMP WHERE guild_id=?", (*fields.values(), int(guild_id)))
        await db.commit()


async def _already_published_today(guild_id, local_now, tz):
    start_local = local_now.replace(hour=0, minute=0, second=0, microsecond=0)
    end_local = start_local + timedelta(days=1)
    start_utc = start_local.astimezone(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")
    end_utc = end_local.astimezone(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")
    async with aiosqlite.connect(DATABASE) as db:
        cur = await db.execute("SELECT 1 FROM qotd WHERE guild_id=? AND created_at>=? AND created_at<? LIMIT 1", (int(guild_id), start_utc, end_utc))
        return await cur.fetchone() is not None


async def _recent_questions(guild_id):
    rows = await get_qotd_history(guild_id, language="all", limit=60)
    return [str(row["question"]) for row in rows]


async def _request_question_text(prompt):
    timeout = aiohttp.ClientTimeout(total=25)
    async with aiohttp.ClientSession(timeout=timeout) as session:
        async with session.post(
            LLM_API_URL,
            headers={"Authorization": f"Bearer {GROQ_API_KEY}", "Content-Type": "application/json"},
            json={"model": GROQ_MODEL, "messages": [{"role": "user", "content": prompt}], "temperature": 0.9, "max_completion_tokens": LLM_MAX_TOKENS, "reasoning_effort": "low"},
        ) as response:
            raw = await response.text()
            try:
                payload = json.loads(raw) if raw else {}
            except ValueError:
                payload = {}
            if not isinstance(payload, dict):
                payload = {}
            if response.status >= 400:
                error = payload.get("error")
                message = error.get("message") if isinstance(error, dict) else error
                message = message or payload.get("message") or raw[:200] or f"HTTP {response.status}"
                raise RuntimeError(f"LLM API error (HTTP {response.status}): {str(message)[:300]}")
    choices = payload.get("choices") or [{}]
    content = (choices[0].get("message") or {}).get("content") or ""
    if isinstance(content, list):  # some providers return content parts
        content = "".join(part.get("text", "") for part in content if isinstance(part, dict))
    return str(content)


async def generate_question(language, recent_questions, attempts=3, category_name=None):
    """Generate exactly one QOTD in the server language.

    Used by Scheduled QOTD, /random_qotd and the Dashboard. The text comes from
    the single ``qotd_ai_prompt`` locale entry. A reply that is empty, in the
    wrong language, multi-paragraph or a repeat of a recent question is asked
    for again (HTTP/provider errors are not retried here).
    """
    if not GROQ_API_KEY:
        raise RuntimeError("GROQ_API_KEY is not configured")
    language = language if language in ("en", "ru", "de", "fr", "it") else "en"
    prompt = build_qotd_prompt(language, recent_questions, category_name=category_name)
    last_error = None
    for _ in range(max(1, attempts)):
        try:
            return validate_question(await _request_question_text(prompt), language, recent_questions)
        except QuestionRejected as exc:
            last_error = exc
            log.info("Rejected generated QOTD: %s", exc)
    raise last_error


async def _notify_owner(bot, guild, slot_key):
    schedule = await get_schedule(guild.id)
    if schedule.get("notified_date") == slot_key:
        return
    message = (
        "**Automatic QOTD Failed**\n\n"
        f"Quello was unable to generate or publish the scheduled QOTD for your server **{guild.name}**.\n\n"
        "Multiple attempts were made every 5 minutes over the past hour, but all of them failed.\n\n"
        "This scheduled publication was skipped. The next attempt will take place according to your configured interval."
    )
    try:
        owner = guild.owner or await bot.fetch_user(guild.owner_id)
        await owner.send(message)
        status = "success"
        details = "Scheduled QOTD failed after one hour; the server owner was notified by DM."
    except Exception as exc:
        status = "error"
        details = f"Scheduled QOTD failed after one hour; owner DM could not be delivered ({type(exc).__name__})."
    await _update_attempt(guild.id, notified_date=slot_key, pending_question=None, pending_language=None)
    await record_event(guild_id=guild.id, interaction_type="scheduled_qotd", name="failure_notification", status=status, user_id=getattr(guild.owner, "id", guild.owner_id), details=details)


async def _scheduled_slot_was_published(guild_id, publisher_user_id, slot):
    """Detect a scheduled QOTD saved under its configured publisher identity (crash recovery)."""
    slot_text = slot.astimezone(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")
    async with aiosqlite.connect(DATABASE) as db:
        cur = await db.execute(
            "SELECT 1 FROM qotd WHERE guild_id=? AND author_id=? AND created_at>=? LIMIT 1",
            (int(guild_id), int(publisher_user_id), slot_text),
        )
        return await cur.fetchone() is not None


async def process_guild_schedule(bot, guild):
    schedule = await get_schedule(guild.id)
    if not schedule.get("enabled"):
        return
    try:
        tz = load_timezone(schedule["timezone"])
        interval_hours = int(schedule.get("interval_hours") or 24)
        if interval_hours not in (1, 6, 12, 24):
            raise ValueError("Invalid interval")
    except Exception:
        log.error("Invalid saved schedule settings for guild %s", guild.id)
        return

    now_utc = datetime.now(timezone.utc)
    next_run_raw = schedule.get("next_run_at")
    if not next_run_raw:
        next_run_raw = _initial_run_time(schedule, tz)
        # Preserve an in-flight daily retry from a pre-interval database.
        has_active_attempt = bool(schedule.get("attempt_started_at")) and schedule.get("attempt_date") == datetime.now(tz).date().isoformat()
        if has_active_attempt:
            await _update_attempt(guild.id, next_run_at=next_run_raw, attempt_slot=next_run_raw)
        else:
            await _update_attempt(guild.id, next_run_at=next_run_raw)
    try:
        slot = datetime.fromisoformat(next_run_raw)
        if slot.tzinfo is None:
            slot = slot.replace(tzinfo=timezone.utc)
    except (TypeError, ValueError):
        log.error("Invalid next_run_at for guild %s", guild.id)
        return
    if now_utc < slot:
        return

    slot_key = slot.astimezone(timezone.utc).isoformat()
    if schedule.get("attempt_slot") != slot_key:
        if await _scheduled_slot_was_published(guild.id, (schedule.get("configured_by_user_id") or guild.owner_id), slot):
            next_slot = _advance_slot(slot, interval_hours, tz).isoformat()
            await _update_attempt(guild.id, last_success_slot=slot_key, next_run_at=next_slot,
                                  attempt_slot=None, attempt_started_at=None, next_attempt_at=None,
                                  retry_count=0, pending_question=None, pending_language=None)
            return
        await _update_attempt(
            guild.id, attempt_slot=slot_key, attempt_date=slot.astimezone(tz).date().isoformat(),
            attempt_started_at=now_utc.isoformat(), next_attempt_at=now_utc.isoformat(),
            retry_count=0, pending_question=None, pending_language=None, notified_date=None,
        )
        schedule = await get_schedule(guild.id)

    if schedule.get("last_success_slot") == slot_key:
        return
    next_attempt = schedule.get("next_attempt_at")
    if next_attempt:
        try:
            if now_utc < datetime.fromisoformat(next_attempt):
                return
        except ValueError:
            pass

    started = datetime.fromisoformat(schedule["attempt_started_at"]) if schedule.get("attempt_started_at") else now_utc
    if (now_utc - started).total_seconds() >= MAX_RETRY_SECONDS:
        await _notify_owner(bot, guild, slot_key)
        next_slot = _advance_slot(slot, interval_hours, tz).isoformat()
        await _update_attempt(guild.id, next_run_at=next_slot, attempt_slot=None,
                              attempt_started_at=None, next_attempt_at=None, retry_count=0,
                              pending_question=None, pending_language=None)
        return

    if await _scheduled_slot_was_published(guild.id, (schedule.get("configured_by_user_id") or guild.owner_id), slot):
        next_slot = _advance_slot(slot, interval_hours, tz).isoformat()
        await _update_attempt(guild.id, last_success_slot=slot_key, next_run_at=next_slot,
                              attempt_slot=None, attempt_started_at=None, next_attempt_at=None,
                              retry_count=0, pending_question=None, pending_language=None)
        return

    settings = await get_settings(guild.id)
    if settings is None:
        return
    language = settings["bot_language"] if settings["bot_language"] in ("en", "ru", "de", "fr", "it") else "en"
    question = schedule.get("pending_question")
    pending_language = schedule.get("pending_language")
    if question:
        language = pending_language if pending_language in ("en", "ru", "de", "fr", "it") else language
    else:
        try:
            category_name = None
            if schedule.get("category_id"):
                async with aiosqlite.connect(DATABASE) as category_db:
                    category_db.row_factory = aiosqlite.Row
                    category_cur = await category_db.execute("SELECT name FROM qotd_categories WHERE id=? AND guild_id=?", (int(schedule["category_id"]), int(guild.id)))
                    category_row = await category_cur.fetchone()
                    category_name = category_row["name"] if category_row else None
            question = await generate_question(language, await _recent_questions(guild.id), category_name=category_name)
            if await _scheduled_slot_was_published(guild.id, (schedule.get("configured_by_user_id") or guild.owner_id), slot):
                next_slot = _advance_slot(slot, interval_hours, tz).isoformat()
                await _update_attempt(guild.id, last_success_slot=slot_key, next_run_at=next_slot,
                                      attempt_slot=None, attempt_started_at=None, next_attempt_at=None,
                                      retry_count=0, pending_question=None, pending_language=None)
                return
            await _update_attempt(guild.id, pending_question=question, pending_language=language)
        except Exception as exc:
            count = int(schedule.get("retry_count") or 0) + 1
            retry_at = min(now_utc + timedelta(seconds=RETRY_SECONDS), started + timedelta(seconds=MAX_RETRY_SECONDS))
            await _update_attempt(guild.id, retry_count=count, next_attempt_at=retry_at.isoformat())
            log.warning("Scheduled QOTD generation attempt %s failed for guild %s: %s", count, guild.id, exc)
            await record_event(guild_id=guild.id, interaction_type="scheduled_qotd", name="generation_retry", status="error", user_id=getattr(bot.user, "id", None), details=f"Attempt {count} failed: {str(exc)[:300]}")
            return

    try:
        await publish_qotd(guild=guild, settings=settings, author_id=(schedule.get("configured_by_user_id") or guild.owner_id), question=question, language=language, category_id=schedule.get("category_id"))
    except Exception as exc:
        count = int(schedule.get("retry_count") or 0) + 1
        retry_at = min(now_utc + timedelta(seconds=RETRY_SECONDS), started + timedelta(seconds=MAX_RETRY_SECONDS))
        log.exception("Scheduled QOTD publication attempt %s failed for guild %s; retry scheduled at %s", count, guild.id, retry_at.isoformat())
        await _update_attempt(guild.id, retry_count=count, next_attempt_at=retry_at.isoformat())
        await record_event(guild_id=guild.id, interaction_type="scheduled_qotd", name="publication_retry", status="error", user_id=bot.user.id, details=f"Publication attempt {count} failed; the same generated question will be retried. {str(exc)[:250]}")
        return

    next_slot = _advance_slot(slot, interval_hours, tz).isoformat()
    await _update_attempt(guild.id, last_success_date=slot.astimezone(tz).date().isoformat(),
                          last_success_slot=slot_key, next_run_at=next_slot,
                          attempt_slot=None, attempt_started_at=None, next_attempt_at=None,
                          retry_count=0, pending_question=None, pending_language=None)


async def scheduler_loop(bot):
    await init_schedule_storage()
    while not bot.is_closed():
        # Global Technical Work Mode pauses scheduled publishing as well as
        # interactive commands. The persisted state survives process restarts.
        from database import get_global_state
        work = await get_global_state("technical_work", {}) or {}
        if work.get("enabled") and work.get("ends_at") and int(work["ends_at"]) <= int(time.time()):
            work.update(enabled=False, reason="", ends_at=None, updated_at=int(time.time()))
            from database import set_global_state
            await set_global_state("technical_work", work)
        if work.get("enabled"):
            await asyncio.sleep(30)
            continue
        for guild in list(bot.guilds):
            try:
                await process_guild_schedule(bot, guild)
            except asyncio.CancelledError:
                raise
            except Exception:
                log.exception("Scheduled QOTD scheduler failed for guild %s", guild.id)
        # Weekly digests ride the same loop (their own 7-day/once-per-week guard).
        try:
            from weekly_summary import weekly_summary_sweep
            await weekly_summary_sweep(bot)
        except asyncio.CancelledError:
            raise
        except Exception:
            log.exception("Weekly summary sweep failed")
        await asyncio.sleep(30)
