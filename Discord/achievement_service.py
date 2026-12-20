# Copyright (c) 2026 Quello. All rights reserved.
"""Persistent achievement progress, unlocks, settings and anti-duplicate logic."""
from datetime import datetime, timedelta, timezone

from achievement_catalog import ACHIEVEMENTS, BY_KEY, CATEGORIES
from database import _connection

_UTC = timezone.utc


async def init_achievement_storage():
    async with _connection() as db:
        await db.execute("""CREATE TABLE IF NOT EXISTS user_achievements (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            guild_id INTEGER NOT NULL,
            user_id INTEGER NOT NULL,
            achievement_key TEXT NOT NULL,
            unlocked_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
            UNIQUE(guild_id, user_id, achievement_key)
        )""")
        await db.execute("CREATE INDEX IF NOT EXISTS idx_user_achievements_board ON user_achievements(guild_id, user_id)")
        await db.execute("""CREATE TABLE IF NOT EXISTS achievement_category_settings (
            guild_id INTEGER NOT NULL,
            category TEXT NOT NULL,
            enabled INTEGER NOT NULL DEFAULT 1,
            updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
            PRIMARY KEY(guild_id, category)
        )""")
        await db.execute("""CREATE TABLE IF NOT EXISTS achievement_user_settings (
            guild_id INTEGER NOT NULL,
            user_id INTEGER NOT NULL,
            notifications_enabled INTEGER NOT NULL DEFAULT 1,
            updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
            PRIMARY KEY(guild_id, user_id)
        )""")
        # Achievements are per USER across every server: fold any legacy
        # per-guild unlock rows into the single global bucket (guild_id = 0).
        cur = await db.execute("SELECT COUNT(*) FROM user_achievements WHERE guild_id != 0")
        if int((await cur.fetchone())[0] or 0) > 0:
            await db.execute("""
                INSERT OR IGNORE INTO user_achievements (guild_id, user_id, achievement_key, unlocked_at)
                SELECT 0, user_id, achievement_key, MIN(unlocked_at)
                FROM user_achievements WHERE guild_id != 0
                GROUP BY user_id, achievement_key
            """)
            await db.execute("DELETE FROM user_achievements WHERE guild_id != 0")
        await db.commit()


async def get_category_settings(guild_id):
    await init_achievement_storage()
    async with _connection() as db:
        cur = await db.execute("SELECT category, enabled FROM achievement_category_settings WHERE guild_id=?", (int(guild_id),))
        rows = await cur.fetchall()
    result = {category: True for category in CATEGORIES}
    result.update({row["category"]: bool(row["enabled"]) for row in rows if row["category"] in CATEGORIES})
    return result


async def set_category_enabled(guild_id, category, enabled):
    if category not in CATEGORIES:
        raise ValueError("Unknown achievement category.")
    await init_achievement_storage()
    async with _connection() as db:
        await db.execute("""INSERT INTO achievement_category_settings (guild_id,category,enabled)
            VALUES (?,?,?) ON CONFLICT(guild_id,category) DO UPDATE SET
            enabled=excluded.enabled, updated_at=CURRENT_TIMESTAMP""",
            (int(guild_id), category, int(bool(enabled))))
        await db.commit()
    return bool(enabled)


async def get_notifications_enabled(guild_id, user_id):
    await init_achievement_storage()
    async with _connection() as db:
        cur = await db.execute("SELECT notifications_enabled FROM achievement_user_settings WHERE guild_id=? AND user_id=?", (int(guild_id), int(user_id)))
        row = await cur.fetchone()
        return bool(row[0]) if row else True


async def set_notifications_enabled(guild_id, user_id, enabled):
    await init_achievement_storage()
    async with _connection() as db:
        await db.execute("""INSERT INTO achievement_user_settings (guild_id,user_id,notifications_enabled)
            VALUES (?,?,?) ON CONFLICT(guild_id,user_id) DO UPDATE SET
            notifications_enabled=excluded.notifications_enabled, updated_at=CURRENT_TIMESTAMP""",
            (int(guild_id), int(user_id), int(bool(enabled))))
        await db.commit()
    return bool(enabled)


def _parse_utc(raw):
    """SQLite CURRENT_TIMESTAMP ('YYYY-MM-DD HH:MM:SS', UTC) -> aware datetime."""
    if not raw:
        return None
    try:
        return datetime.strptime(str(raw), "%Y-%m-%d %H:%M:%S").replace(tzinfo=_UTC)
    except ValueError:
        try:
            return datetime.fromisoformat(str(raw)).replace(tzinfo=_UTC)
        except ValueError:
            return None


def _in_window(local, start_minutes, end_minutes):
    minutes = local.hour * 60 + local.minute
    if start_minutes <= end_minutes:
        return start_minutes <= minutes <= end_minutes
    return minutes >= start_minutes or minutes <= end_minutes


EARLY_WINDOW = (4 * 60, 11 * 60 + 59)      # 04:00 .. 11:59 server time
NIGHT_WINDOW = (23 * 60, 3 * 60 + 59)      # 23:00 .. 03:59 server time
QUICK_THINKER_WINDOW = timedelta(minutes=10)


async def _guild_timezone_name(guild_id):
    """The timezone configured for scheduled QOTDs; UTC when not configured."""
    try:
        async with _connection() as db:
            cur = await db.execute("SELECT timezone FROM scheduled_qotd WHERE guild_id=?", (int(guild_id),))
            row = await cur.fetchone()
        name = row["timezone"] if row else None
        return name or "UTC"
    except Exception:
        return "UTC"


async def _member_metrics(db, user_id, tz):
    """Achievement progress is counted across ALL servers for the user."""
    cur = await db.execute("""SELECT COUNT(*) FROM qotd_answers answers
        INNER JOIN qotd ON qotd.id=answers.qotd_id AND qotd.guild_id=answers.guild_id
        WHERE answers.user_id=?""", (int(user_id),))
    answers = int((await cur.fetchone())[0] or 0)

    cur = await db.execute("""SELECT DISTINCT date(answers.created_at) AS answer_date
        FROM qotd_answers answers
        INNER JOIN qotd ON qotd.id=answers.qotd_id AND qotd.guild_id=answers.guild_id
        WHERE answers.user_id=? AND answers.created_at IS NOT NULL
        ORDER BY answer_date DESC""", (int(user_id),))
    dates = []
    for row in await cur.fetchall():
        raw = str(row[0] or "")[:10]
        try:
            dates.append(datetime.strptime(raw, "%Y-%m-%d").date())
        except ValueError:
            continue

    today = datetime.now(_UTC).date()
    streak = 0
    if dates and dates[0] >= today - timedelta(days=1):
        expected = dates[0]
        for activity_date in dates:
            if activity_date != expected:
                break
            streak += 1
            expected -= timedelta(days=1)

    cur = await db.execute("""SELECT COUNT(DISTINCT qotd.category_id)
        FROM qotd_answers answers
        INNER JOIN qotd ON qotd.id=answers.qotd_id AND qotd.guild_id=answers.guild_id
        WHERE answers.user_id=? AND qotd.category_id IS NOT NULL""", (int(user_id),))
    categories = int((await cur.fetchone())[0] or 0)

    # Special achievements need the exact answer/publish timestamps.
    cur = await db.execute("""SELECT answers.created_at AS answer_at, qotd.posted_at AS posted_at
        FROM qotd_answers answers
        INNER JOIN qotd ON qotd.id=answers.qotd_id AND qotd.guild_id=answers.guild_id
        WHERE answers.user_id=?""", (int(user_id),))
    quick_thinker = 0
    early_bird = 0
    night_owl = 0
    for row in await cur.fetchall():
        answered_at = _parse_utc(row["answer_at"])
        posted_at = _parse_utc(row["posted_at"])
        if answered_at is None:
            continue
        if posted_at is not None and timedelta(0) <= (answered_at - posted_at) <= QUICK_THINKER_WINDOW:
            quick_thinker = 1
        local_answered = answered_at.astimezone(tz)
        local_posted = posted_at.astimezone(tz) if posted_at else None
        # "Today's post": the answer and the QOTD publication share a local date.
        if local_posted is None or local_posted.date() != local_answered.date():
            continue
        if _in_window(local_answered, *EARLY_WINDOW):
            early_bird = 1
        if _in_window(local_answered, *NIGHT_WINDOW):
            night_owl = 1

    cur = await db.execute("SELECT COUNT(DISTINCT guild_id) FROM qotd_answers WHERE user_id=?", (int(user_id),))
    explorer = int((await cur.fetchone())[0] or 0)

    return {
        "answers": answers, "streak": streak, "categories": categories,
        "quick_thinker": quick_thinker, "early_bird": early_bird,
        "night_owl": night_owl, "explorer": explorer,
    }


async def sync_user_achievements(guild_id, user_id):
    """Reconcile the user's global progress and atomically award achievements.

    Progress and unlocks are per USER across every server; ``guild_id`` only
    provides the category gate and the timezone for time-window achievements.
    """
    await init_achievement_storage()
    category_settings = await get_category_settings(guild_id)
    from timezone_utils import load_timezone
    tz = load_timezone(await _guild_timezone_name(guild_id))
    newly_unlocked = []
    async with _connection() as db:
        await db.execute("BEGIN IMMEDIATE")
        metrics = await _member_metrics(db, user_id, tz)
        cur = await db.execute("SELECT achievement_key FROM user_achievements WHERE user_id=?", (int(user_id),))
        unlocked = {row["achievement_key"] for row in await cur.fetchall()}
        for achievement in ACHIEVEMENTS:
            key = achievement["key"]
            target = achievement["target"]
            metric = achievement["metric"]
            if key in unlocked or target is None or not category_settings.get(achievement["category"], True):
                continue
            current = len(unlocked) if metric == "unlocked" else metrics.get(metric, 0)
            if current < target:
                continue
            cur = await db.execute("""INSERT OR IGNORE INTO user_achievements
                (guild_id,user_id,achievement_key) VALUES (?,?,?)""", (0, int(user_id), key))
            if cur.rowcount > 0:
                newly_unlocked.append(key)
                unlocked.add(key)

        # This milestone is based on other unlocked achievements, not itself.
        milestone = BY_KEY["ten_achievements"]
        if "ten_achievements" not in unlocked and category_settings.get("milestones", True):
            if len(unlocked) >= int(milestone["target"]):
                cur = await db.execute("INSERT OR IGNORE INTO user_achievements (guild_id,user_id,achievement_key) VALUES (?,?,?)", (0, int(user_id), "ten_achievements"))
                if cur.rowcount > 0:
                    newly_unlocked.append("ten_achievements")
                    unlocked.add("ten_achievements")
        await db.commit()

    progress = []
    for achievement in ACHIEVEMENTS:
        metric = achievement["metric"]
        target = achievement["target"]
        current = len(unlocked) if metric == "unlocked" else metrics.get(metric, 0)
        if metric == "unlocked" and "ten_achievements" in unlocked:
            current -= 1
        progress.append({
            "key": achievement["key"], "category": achievement["category"],
            "rarity": achievement["rarity"], "target": target,
            "current": current, "unlocked": achievement["key"] in unlocked,
            "active": target is not None and category_settings.get(achievement["category"], True),
        })
    return {"metrics": metrics, "unlocked": unlocked, "newly_unlocked": newly_unlocked, "progress": progress, "category_settings": category_settings}


async def get_user_achievement_unlocks(guild_id, user_id):
    await init_achievement_storage()
    async with _connection() as db:
        cur = await db.execute("SELECT achievement_key, unlocked_at FROM user_achievements WHERE user_id=? ORDER BY unlocked_at, id", (int(user_id),))
        return [dict(row) for row in await cur.fetchall()]


async def get_achievement_info(guild_id, user_id, key):
    if key not in BY_KEY:
        return None
    state = await sync_user_achievements(guild_id, user_id)
    return next((item for item in state["progress"] if item["key"] == key), None)
