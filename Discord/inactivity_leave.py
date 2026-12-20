# Copyright (c) 2026 Quello. All rights reserved.
"""Automatically leave servers that have not published a QOTD within the configured period.

The period is a server setting (inactivity_leave_months): 0 disables the
check entirely ("never leave"), any other value is the number of months of
inactivity after which Quello announces the reason (same flow as
/force_leave: community updates channel + a DM to the server owner) and
leaves. Inactivity is measured against the last actually published QOTD,
or the bot's join time when nothing was ever published.
"""
import asyncio
import logging
from datetime import datetime, timedelta, timezone

from audit import record_event
from commands.force_leave import announce_and_leave
from database import get_last_qotd_posted_at, get_settings
from locales import get_guild_language, get_text

logger = logging.getLogger(__name__)

INACTIVITY_OPTIONS = (0, 1, 3, 6, 12)
PERIOD_KEYS = {
    1: "inactivity_period_1",
    3: "inactivity_period_3",
    6: "inactivity_period_6",
    12: "inactivity_period_12",
}
_CHECK_INTERVAL_SECONDS = 6 * 3600


def is_inactive(months, last_activity, now):
    """Pure cutoff check so the rule stays unit-testable."""
    if not months or months <= 0 or last_activity is None:
        return False
    if last_activity.tzinfo is None:
        last_activity = last_activity.replace(tzinfo=timezone.utc)
    if now.tzinfo is None:
        now = now.replace(tzinfo=timezone.utc)
    return (now - last_activity) >= timedelta(days=int(months) * 30)


async def configured_months(guild_id):
    """The effective period for a guild; 0 means "never leave"."""
    settings = await get_settings(guild_id)
    raw = settings["inactivity_leave_months"] if settings else None
    if raw is None:
        raw = 3
    try:
        months = int(raw)
    except (TypeError, ValueError):
        months = 12
    return months if months in INACTIVITY_OPTIONS else 3


async def check_guild_inactivity(bot, guild):
    """Leave the guild when it has been inactive for its configured period."""
    months = await configured_months(guild.id)
    if months == 0:
        return {"left": False, "channel": False, "owner": False}

    last_posted = await get_last_qotd_posted_at(guild.id)
    joined = getattr(getattr(guild, "me", None), "joined_at", None)
    if joined is not None and joined.tzinfo is None:
        joined = joined.replace(tzinfo=timezone.utc)
    last_activity = last_posted
    if last_activity is None or (joined is not None and joined > last_activity):
        last_activity = joined
    if last_activity is None:
        return {"left": False, "channel": False, "owner": False}

    now = datetime.now(timezone.utc)
    if not is_inactive(months, last_activity, now):
        return {"left": False, "channel": False, "owner": False}

    language = await get_guild_language(guild.id)
    period_text = get_text(language, PERIOD_KEYS.get(int(months), "inactivity_period_3"))
    reason = get_text(language, "inactivity_leave_reason", period=period_text)
    # DMs never depend on the server language: the owner's copy is always English.
    owner_reason = get_text("en", "inactivity_leave_reason", period=get_text("en", PERIOD_KEYS.get(int(months), "inactivity_period_3")))
    await record_event(
        guild_id=guild.id, interaction_type="system", name="inactivity_leave",
        status="success", user_id=None,
        details=f"Inactivity leave after {months} month(s); last activity {last_activity.isoformat()}.",
    )
    result = await announce_and_leave(
        bot, guild, reason, owner_reason=owner_reason,
        announce_key="inactivity_leave_announce",
        owner_dm_key="inactivity_leave_owner_dm",
    )
    return {"left": True, "channel": result["channel"], "owner": result["owner"]}


async def inactivity_loop(bot):
    """Periodic sweep; failures are logged per guild and never stop the loop."""
    await bot.wait_until_ready()
    while not bot.is_closed():
        for guild in list(bot.guilds):
            try:
                await check_guild_inactivity(bot, guild)
            except asyncio.CancelledError:
                raise
            except Exception:
                logger.exception("Inactivity check failed for guild %s", guild.id)
        await asyncio.sleep(_CHECK_INTERVAL_SECONDS)
