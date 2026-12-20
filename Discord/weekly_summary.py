# Copyright (c) 2026 Quello. All rights reserved.
"""Weekly digest for server owners: QOTDs published, answers and the top-3
responders of the last 7 days, posted to the server's announcement channel
(fallback: QOTD channel). Runs from the scheduler loop; the once-per-week
guard lives in weekly_summary_state (ISO week key), so restarts never double
post."""
import asyncio
import logging
from datetime import datetime, timezone

import disnake

from database import (
    get_settings,
    mark_weekly_summary_sent,
    weekly_summary_candidates,
    weekly_summary_stats,
)
from locales import get_guild_language, get_text

logger = logging.getLogger(__name__)


def _week_key(now):
    iso = now.isocalendar()
    return "{}-W{:02d}".format(iso[0], iso[1])


async def weekly_summary_sweep(bot):
    """Send the digest to every enabled guild once per ISO week (Mon–Sun)."""
    now = datetime.now(timezone.utc)
    week = _week_key(now)
    # Send window: Monday 12:00–23:59 UTC — after the week's first QOTDs have
    # a chance to land, but forgiving to restarts during the day.
    if now.weekday() != 0 or now.hour < 12:
        return
    guild_ids = await weekly_summary_candidates(week)
    for guild_id in guild_ids:
        guild = bot.get_guild(guild_id)
        if guild is None:
            continue
        try:
            await send_weekly_summary(bot, guild, week)
        except asyncio.CancelledError:
            raise
        except Exception:
            logger.exception("Weekly summary failed for guild %s", guild_id)


async def send_weekly_summary(bot, guild, week):
    language = await get_guild_language(guild.id)
    stats = await weekly_summary_stats(guild.id)
    if stats["qotds"] <= 0 and stats["answers"] <= 0:
        # Nothing happened this week: mark sent without posting noise.
        await mark_weekly_summary_sent(guild.id, week)
        return
    top_lines = []
    for index, entry in enumerate(stats["top"], start=1):
        member = guild.get_member(int(entry["user_id"]))
        name = member.display_name if member else "…" + str(entry["user_id"])[-4:]
        top_lines.append(get_text(language, "weekly_top_line", place=index, name=name, answers=entry["answers"]))
    settings = await get_settings(guild.id)
    channel = None
    # Configured weekly-summary channel first, then the QOTD channel fallback.
    for channel_id in (settings["weekly_summary_channel_id"] if settings else None,
                       settings["qotd_channel_id"] if settings else None):
        if channel_id:
            channel = guild.get_channel(int(channel_id))
            if channel is not None:
                break
    if channel is None:
        # Nowhere to post: mark sent so we don't retry every 30 seconds.
        await mark_weekly_summary_sent(guild.id, week)
        return
    try:
        await channel.send(get_text(
            language, "weekly_summary",
            qotds=stats["qotds"], answers=stats["answers"],
            top="\n".join(top_lines) if top_lines else get_text(language, "weekly_top_none"),
        ))
    except (disnake.Forbidden, disnake.HTTPException):
        logger.info("weekly summary: could not post in guild %s", guild.id)
    await mark_weekly_summary_sent(guild.id, week)
