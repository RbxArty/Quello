# Copyright (c) 2026 Quello. All rights reserved.
import logging
import time
from pathlib import Path

import aiosqlite

from config import DATABASE, BACKUP_DIR

logger = logging.getLogger(__name__)

LANGUAGE_COUNTER_COLUMNS = {
    "en": "en_count", "ru": "ru_count", "de": "de_count",
    "fr": "fr_count", "it": "it_count",
}


# SQLite is accessed through aiosqlite everywhere in this module.
# There are no blocked synchronous SQLite calls and no asyncio.to_thread wrappers.


from contextlib import asynccontextmanager


@asynccontextmanager
async def _connection():
    """Yield one started aiosqlite connection and close it exactly once."""
    db = aiosqlite.connect(DATABASE)
    await db
    db.row_factory = aiosqlite.Row
    # WAL readers never block on writers; busy_timeout keeps concurrent
    # writers waiting politely instead of erroring mid-transaction.
    await db.execute("PRAGMA busy_timeout = 5000")
    try:
        yield db
    finally:
        await db.close()




async def init_database():
    async with _connection() as connection:
        # WAL mode reduces lock contention between the frequent small
        # audit/log writes and longer QOTD transactions.
        await connection.execute("PRAGMA journal_mode=WAL")

        # Durable global operations state and Dashboard session registry.
        # These tables deliberately live in the existing Quello database so
        # restarts do not silently disable maintenance or invalidate sessions.
        await connection.execute("""
            CREATE TABLE IF NOT EXISTS global_state (
                state_key TEXT PRIMARY KEY,
                state_json TEXT NOT NULL,
                updated_at INTEGER NOT NULL
            )
        """)
        await connection.execute("""
            CREATE TABLE IF NOT EXISTS dashboard_sessions (
                sid TEXT PRIMARY KEY,
                user_id TEXT NOT NULL,
                display_name TEXT NOT NULL,
                avatar TEXT,
                created_at INTEGER NOT NULL,
                expires_at INTEGER NOT NULL,
                revoked INTEGER NOT NULL DEFAULT 0
            )
        """)
        await connection.execute("CREATE INDEX IF NOT EXISTS idx_dashboard_sessions_expiry ON dashboard_sessions(expires_at)")

        await connection.execute("""
            CREATE TABLE IF NOT EXISTS settings (
                guild_id INTEGER PRIMARY KEY,
                role_id INTEGER,
                allowed_role_id INTEGER NOT NULL,
                english_channel_id INTEGER,
                russian_channel_id INTEGER,
                qotd_channel_id INTEGER,
                bot_language TEXT NOT NULL DEFAULT 'en',
                maintenance_enabled INTEGER NOT NULL DEFAULT 0,
                lock_enabled INTEGER NOT NULL DEFAULT 0,
                allowed_role_ids TEXT,
                mention_everyone INTEGER NOT NULL DEFAULT 0,
                mention_here INTEGER NOT NULL DEFAULT 0,
                announcement_channel_id INTEGER,
                inactivity_leave_months INTEGER NOT NULL DEFAULT 3,
                weekly_summary INTEGER NOT NULL DEFAULT 0,
                weekly_summary_channel_id INTEGER
            )
        """)

        cursor = await connection.execute("PRAGMA table_info(settings)")
        settings_columns = {row["name"] for row in await cursor.fetchall()}

        if "english_channel_id" not in settings_columns:
            await connection.execute(
                "ALTER TABLE settings ADD COLUMN english_channel_id INTEGER"
            )

        if "russian_channel_id" not in settings_columns:
            await connection.execute(
                "ALTER TABLE settings ADD COLUMN russian_channel_id INTEGER"
            )

        if "qotd_channel_id" not in settings_columns:
            await connection.execute("ALTER TABLE settings ADD COLUMN qotd_channel_id INTEGER")

        if "bot_language" not in settings_columns:
            await connection.execute(
                "ALTER TABLE settings ADD COLUMN bot_language TEXT NOT NULL DEFAULT 'en'"
            )
        await connection.execute("""
            UPDATE settings
            SET qotd_channel_id = COALESCE(
                qotd_channel_id,
                CASE WHEN bot_language = 'ru' THEN russian_channel_id ELSE english_channel_id END,
                english_channel_id, russian_channel_id
            )
            WHERE qotd_channel_id IS NULL
        """)

        if "allowed_role_ids" not in settings_columns:
            await connection.execute("ALTER TABLE settings ADD COLUMN allowed_role_ids TEXT")
        if "mention_everyone" not in settings_columns:
            await connection.execute("ALTER TABLE settings ADD COLUMN mention_everyone INTEGER NOT NULL DEFAULT 0")
        if "mention_here" not in settings_columns:
            await connection.execute("ALTER TABLE settings ADD COLUMN mention_here INTEGER NOT NULL DEFAULT 0")
        if "announcement_channel_id" not in settings_columns:
            await connection.execute("ALTER TABLE settings ADD COLUMN announcement_channel_id INTEGER")
        await connection.execute("UPDATE settings SET allowed_role_ids = CAST(allowed_role_id AS TEXT) WHERE allowed_role_ids IS NULL AND allowed_role_id IS NOT NULL")

        # These columns were added for the per-server QOTD maintenance/lock system.
        # Keep this migration here so existing qotd.db files continue to work.
        if "maintenance_enabled" not in settings_columns:
            await connection.execute(
                "ALTER TABLE settings ADD COLUMN maintenance_enabled INTEGER NOT NULL DEFAULT 0"
            )

        if "lock_enabled" not in settings_columns:
            await connection.execute(
                "ALTER TABLE settings ADD COLUMN lock_enabled INTEGER NOT NULL DEFAULT 0"
            )

        if "inactivity_leave_months" not in settings_columns:
            await connection.execute(
                "ALTER TABLE settings ADD COLUMN inactivity_leave_months INTEGER NOT NULL DEFAULT 3"
            )

        if "weekly_summary" not in settings_columns:
            await connection.execute(
                "ALTER TABLE settings ADD COLUMN weekly_summary INTEGER NOT NULL DEFAULT 0"
            )

        if "weekly_summary_channel_id" not in settings_columns:
            await connection.execute(
                "ALTER TABLE settings ADD COLUMN weekly_summary_channel_id INTEGER"
            )

        # Older databases declared role_id NOT NULL. Rebuild the table once
        # so a server can disable QOTD role mentions without losing settings.
        cursor = await connection.execute("PRAGMA table_info(settings)")
        settings_info = await cursor.fetchall()
        role_info = next((row for row in settings_info if row["name"] == "role_id"), None)
        if role_info is not None and role_info["notnull"]:
            await connection.execute("""
                CREATE TABLE settings_new (
                    guild_id INTEGER PRIMARY KEY,
                    role_id INTEGER,
                    allowed_role_id INTEGER NOT NULL,
                    english_channel_id INTEGER,
                    russian_channel_id INTEGER,
                    qotd_channel_id INTEGER,
                    bot_language TEXT NOT NULL DEFAULT 'en',
                    maintenance_enabled INTEGER NOT NULL DEFAULT 0,
                    lock_enabled INTEGER NOT NULL DEFAULT 0,
                    allowed_role_ids TEXT,
                    mention_everyone INTEGER NOT NULL DEFAULT 0,
                    mention_here INTEGER NOT NULL DEFAULT 0,
                    announcement_channel_id INTEGER,
                    inactivity_leave_months INTEGER NOT NULL DEFAULT 3,
                    weekly_summary INTEGER NOT NULL DEFAULT 0,
                    weekly_summary_channel_id INTEGER
                )
            """)
            await connection.execute("""
                INSERT INTO settings_new (
                    guild_id, role_id, allowed_role_id, english_channel_id,
                    russian_channel_id, qotd_channel_id, bot_language, maintenance_enabled, lock_enabled,
                    allowed_role_ids, mention_everyone, mention_here, announcement_channel_id,
                    inactivity_leave_months, weekly_summary, weekly_summary_channel_id
                )
                SELECT guild_id, role_id, allowed_role_id, english_channel_id,
                       russian_channel_id, qotd_channel_id, bot_language,
                       COALESCE(maintenance_enabled, 0), COALESCE(lock_enabled, 0),
                       CAST(allowed_role_id AS TEXT), 0, 0, announcement_channel_id, 3,
                       COALESCE(weekly_summary, 0), weekly_summary_channel_id
                FROM settings
            """)
            await connection.execute("DROP TABLE settings")
            await connection.execute("ALTER TABLE settings_new RENAME TO settings")


        await connection.execute("""
            CREATE TABLE IF NOT EXISTS announcements (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                payload_json TEXT NOT NULL,
                created_by INTEGER NOT NULL,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                updated_at TEXT
            )
        """)
        await connection.execute("""
            CREATE TABLE IF NOT EXISTS announcement_deliveries (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                announcement_id INTEGER NOT NULL,
                guild_id INTEGER NOT NULL,
                channel_id INTEGER,
                message_id INTEGER,
                status TEXT NOT NULL DEFAULT 'pending',
                error TEXT,
                updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                UNIQUE(announcement_id, guild_id),
                FOREIGN KEY(announcement_id) REFERENCES announcements(id) ON DELETE CASCADE
            )
        """)
        await connection.execute("CREATE INDEX IF NOT EXISTS idx_announcement_deliveries_campaign ON announcement_deliveries(announcement_id)")

        await connection.execute("""
            CREATE TABLE IF NOT EXISTS qotd (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                guild_id INTEGER NOT NULL,
                author_id INTEGER NOT NULL,
                question TEXT NOT NULL,
                language TEXT NOT NULL,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                qotd_number INTEGER,
                channel_id INTEGER,
                message_id INTEGER,
                suggested_by_id INTEGER,
                posted_at TEXT
            )
        """)

        cursor = await connection.execute("PRAGMA table_info(qotd)")
        qotd_columns = {row["name"] for row in await cursor.fetchall()}

        if "created_at" not in qotd_columns:
            await connection.execute("ALTER TABLE qotd ADD COLUMN created_at TEXT")

        if "posted_at" not in qotd_columns:
            await connection.execute("ALTER TABLE qotd ADD COLUMN posted_at TEXT")

        await connection.execute(
            "UPDATE qotd SET created_at = CURRENT_TIMESTAMP WHERE created_at IS NULL"
        )

        if "qotd_number" not in qotd_columns:
            await connection.execute("ALTER TABLE qotd ADD COLUMN qotd_number INTEGER")

        if "channel_id" not in qotd_columns:
            await connection.execute("ALTER TABLE qotd ADD COLUMN channel_id INTEGER")

        if "message_id" not in qotd_columns:
            await connection.execute("ALTER TABLE qotd ADD COLUMN message_id INTEGER")

        if "suggested_by_id" not in qotd_columns:
            await connection.execute("ALTER TABLE qotd ADD COLUMN suggested_by_id INTEGER")
        if "category_id" not in qotd_columns:
            await connection.execute("ALTER TABLE qotd ADD COLUMN category_id INTEGER")

        await connection.execute("""
            CREATE TABLE IF NOT EXISTS qotd_categories (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                guild_id INTEGER NOT NULL,
                name TEXT NOT NULL COLLATE NOCASE,
                created_by INTEGER,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                UNIQUE(guild_id, name)
            )
        """)
        await connection.execute("CREATE INDEX IF NOT EXISTS idx_qotd_categories_guild ON qotd_categories(guild_id)")
        await connection.execute("CREATE INDEX IF NOT EXISTS idx_qotd_guild_category ON qotd(guild_id, category_id)")

        # Numbers may repeat after an intentional counter reset. QOTD rows,
        # messages and answer history remain uniquely addressable by qotd.id;
        # the non-unique index keeps language/number lookups efficient.
        # Drop the legacy UNIQUE index on existing databases before recreating
        # it as a normal index, otherwise a reset would fail on the next QOTD.
        await connection.execute("DROP INDEX IF EXISTS idx_qotd_guild_lang_number")
        await connection.execute("""
            CREATE INDEX IF NOT EXISTS idx_qotd_guild_lang_number
            ON qotd(guild_id, language, qotd_number)
        """)

        # Thread ID is stored separately so responder activity can be matched
        # to the exact QOTD discussion thread.
        if "thread_id" not in qotd_columns:
            await connection.execute(
                "ALTER TABLE qotd ADD COLUMN thread_id INTEGER"
            )

        await connection.execute("""
            CREATE TABLE IF NOT EXISTS qotd_answers (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                guild_id INTEGER NOT NULL,
                qotd_id INTEGER NOT NULL,
                user_id INTEGER NOT NULL,
                message_id INTEGER NOT NULL,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                UNIQUE(guild_id, user_id, qotd_id)
            )
        """)
        await connection.execute("""CREATE TABLE IF NOT EXISTS user_profile_settings (
            user_id INTEGER PRIMARY KEY,
            is_public INTEGER NOT NULL DEFAULT 0,
            show_answers INTEGER NOT NULL DEFAULT 1,
            show_questions INTEGER NOT NULL DEFAULT 1,
            show_achievements INTEGER NOT NULL DEFAULT 1,
            show_identity INTEGER NOT NULL DEFAULT 1,
            show_avatar_banner INTEGER NOT NULL DEFAULT 1,
            show_stats INTEGER NOT NULL DEFAULT 1,
            show_activity INTEGER NOT NULL DEFAULT 1,
            leaderboard_opt_out INTEGER NOT NULL DEFAULT 0,
            updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
        )""")
        # Shared-database privacy toggles (TZ 4.6); leaderboard queries reference
        # this table, so it must exist even when only the bot is running.
        await connection.execute(
            "CREATE INDEX IF NOT EXISTS idx_qotd_answers_user_date ON qotd_answers(user_id, created_at)"
        )
        # Discovery listings (TZ 7): the portal logic toggles these rows, so the
        # table must exist even when only the bot is running.
        await connection.execute("""CREATE TABLE IF NOT EXISTS server_discovery (
            guild_id INTEGER PRIMARY KEY,
            enabled INTEGER NOT NULL DEFAULT 0,
            description TEXT NOT NULL DEFAULT '',
            category TEXT NOT NULL DEFAULT 'community',
            invite_url TEXT NOT NULL DEFAULT '',
            updated_by INTEGER NOT NULL DEFAULT 0,
            updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
        )""")
        await connection.execute("CREATE INDEX IF NOT EXISTS idx_discovery_enabled ON server_discovery(enabled, updated_at DESC)")
        # Weekly summary: one row per enabled guild, remembers the last sent ISO week.
        await connection.execute("""
            CREATE TABLE IF NOT EXISTS weekly_summary_state (
                guild_id INTEGER PRIMARY KEY,
                last_sent TEXT NOT NULL DEFAULT '',
                updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            )
        """)
        # Server Portal (TZ 6): public per-server page, OFF by default.
        await connection.execute("""CREATE TABLE IF NOT EXISTS server_portal_settings (
            guild_id INTEGER PRIMARY KEY,
            enabled INTEGER NOT NULL DEFAULT 0,
            description TEXT NOT NULL DEFAULT '',
            show_statistics INTEGER NOT NULL DEFAULT 1,
            show_leaderboard INTEGER NOT NULL DEFAULT 1,
            show_archive INTEGER NOT NULL DEFAULT 1,
            show_achievements INTEGER NOT NULL DEFAULT 1,
            show_invite INTEGER NOT NULL DEFAULT 1,
            allow_indexing INTEGER NOT NULL DEFAULT 0,
            updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
        )""")
        # Keep every message separately, while the leaderboard's participant
        # table remains unique per user/QOTD. This lets deletes remove one message
        # without removing a participant who still has another message.
        await connection.execute("""CREATE TABLE IF NOT EXISTS qotd_answer_messages (
            id INTEGER PRIMARY KEY AUTOINCREMENT, guild_id INTEGER NOT NULL,
            qotd_id INTEGER NOT NULL, user_id INTEGER NOT NULL, message_id INTEGER NOT NULL,
            content TEXT,
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
            UNIQUE(guild_id, message_id))""")
        # Answer archive (TZ 4.8): keep the answer text with each message.
        cursor = await connection.execute("PRAGMA table_info(qotd_answer_messages)")
        _qam_cols = {row[1] for row in await cursor.fetchall()}
        if "content" not in _qam_cols:
            await connection.execute("ALTER TABLE qotd_answer_messages ADD COLUMN content TEXT")
        cursor = await connection.execute("PRAGMA index_info(sqlite_autoindex_qotd_answers_1)")
        unique_cols = [row[2] for row in await cursor.fetchall()]
        if unique_cols != ["guild_id", "user_id", "qotd_id"]:
            await connection.execute("""INSERT OR IGNORE INTO qotd_answer_messages
                (guild_id,qotd_id,user_id,message_id,created_at)
                SELECT guild_id,qotd_id,user_id,message_id,created_at FROM qotd_answers""")
            await connection.execute("ALTER TABLE qotd_answers RENAME TO qotd_answers_old")
            await connection.execute("""CREATE TABLE qotd_answers (
                id INTEGER PRIMARY KEY AUTOINCREMENT, guild_id INTEGER NOT NULL,
                qotd_id INTEGER NOT NULL, user_id INTEGER NOT NULL, message_id INTEGER NOT NULL,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                UNIQUE(guild_id, user_id, qotd_id))""")
            await connection.execute("""INSERT OR IGNORE INTO qotd_answers
                (guild_id,qotd_id,user_id,message_id,created_at)
                SELECT guild_id,qotd_id,user_id,MIN(message_id),MIN(created_at)
                FROM qotd_answers_old GROUP BY guild_id,qotd_id,user_id""")
            await connection.execute("DROP TABLE qotd_answers_old")
        await connection.execute("""INSERT OR IGNORE INTO qotd_answer_messages
            (guild_id,qotd_id,user_id,message_id,created_at)
            SELECT guild_id,qotd_id,user_id,message_id,created_at FROM qotd_answers""")

        await connection.execute("""
            CREATE INDEX IF NOT EXISTS idx_qotd_answers_qotd
            ON qotd_answers(guild_id, qotd_id)
        """)
        await connection.execute("""CREATE INDEX IF NOT EXISTS idx_qotd_answer_messages_participant
            ON qotd_answer_messages(guild_id,qotd_id,user_id)""")
        await connection.execute("""CREATE INDEX IF NOT EXISTS idx_qotd_answer_messages_message
            ON qotd_answer_messages(guild_id,message_id)""")

        await connection.execute("""
            CREATE INDEX IF NOT EXISTS idx_qotd_answers_user
            ON qotd_answers(guild_id, user_id)
        """)

        await connection.execute("""
            CREATE INDEX IF NOT EXISTS idx_qotd_answers_created
            ON qotd_answers(guild_id, created_at)
        """)

        await connection.execute("""
            CREATE TABLE IF NOT EXISTS counters (
                guild_id INTEGER PRIMARY KEY,
                en_count INTEGER NOT NULL DEFAULT 0,
                ru_count INTEGER NOT NULL DEFAULT 0,
                de_count INTEGER NOT NULL DEFAULT 0,
                fr_count INTEGER NOT NULL DEFAULT 0,
                it_count INTEGER NOT NULL DEFAULT 0
            )
        """)

        cursor = await connection.execute("PRAGMA table_info(counters)")
        counter_columns = {row["name"] for row in await cursor.fetchall()}

        if "count" in counter_columns:
            await connection.execute("""
                CREATE TABLE counters_new (
                    guild_id INTEGER PRIMARY KEY,
                    en_count INTEGER NOT NULL DEFAULT 0,
                    ru_count INTEGER NOT NULL DEFAULT 0,
                    de_count INTEGER NOT NULL DEFAULT 0,
                    fr_count INTEGER NOT NULL DEFAULT 0,
                    it_count INTEGER NOT NULL DEFAULT 0
                )
            """)
            await connection.execute("""
                INSERT INTO counters_new (guild_id, en_count, ru_count, de_count, fr_count, it_count)
                SELECT guild_id, count, 0, 0, 0, 0 FROM counters
            """)
            await connection.execute("DROP TABLE counters")
            await connection.execute("ALTER TABLE counters_new RENAME TO counters")
            counter_columns = {"guild_id", "en_count", "ru_count", "de_count", "fr_count", "it_count"}

        for column in ("de_count", "fr_count", "it_count"):
            if column not in counter_columns:
                await connection.execute(
                    f"ALTER TABLE counters ADD COLUMN {column} INTEGER NOT NULL DEFAULT 0"
                )

        # Initialize counters for existing guilds that have QOTD history but
        # no counter row. Do not overwrite existing rows: a zero can represent
        # an intentional reset that keeps the historical QOTDs intact.
        await connection.execute("""
            INSERT OR IGNORE INTO counters (
                guild_id, en_count, ru_count, de_count, fr_count, it_count
            )
            SELECT guild_id,
                MAX(CASE WHEN language = 'en' THEN COALESCE(qotd_number, 0) ELSE 0 END),
                MAX(CASE WHEN language = 'ru' THEN COALESCE(qotd_number, 0) ELSE 0 END),
                MAX(CASE WHEN language = 'de' THEN COALESCE(qotd_number, 0) ELSE 0 END),
                MAX(CASE WHEN language = 'fr' THEN COALESCE(qotd_number, 0) ELSE 0 END),
                MAX(CASE WHEN language = 'it' THEN COALESCE(qotd_number, 0) ELSE 0 END)
            FROM qotd GROUP BY guild_id
        """)

        await connection.execute("""
            CREATE TABLE IF NOT EXISTS logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                guild_id INTEGER NOT NULL,
                action TEXT NOT NULL,
                user_id INTEGER,
                qotd_id INTEGER,
                details TEXT,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            )
        """)

        await connection.execute("""
            CREATE INDEX IF NOT EXISTS idx_logs_guild_created
            ON logs(guild_id, id DESC)
        """)
        await connection.execute("""
            CREATE INDEX IF NOT EXISTS idx_logs_guild_action
            ON logs(guild_id, action)
        """)
        await connection.execute("""
            CREATE INDEX IF NOT EXISTS idx_logs_guild_user
            ON logs(guild_id, user_id)
        """)

        # Detailed interaction audit log. This is intentionally separate from
        # the normal QOTD logs so /reset_logs cannot erase the security/audit history.
        await connection.execute("""
            CREATE TABLE IF NOT EXISTS processed_interactions (
                interaction_id INTEGER PRIMARY KEY,
                guild_id INTEGER NOT NULL,
                command_name TEXT NOT NULL,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            )
        """)

        await connection.execute(
            "DELETE FROM processed_interactions WHERE created_at < datetime('now', '-30 days')"
        )

        await connection.execute("""
            CREATE TABLE IF NOT EXISTS suggestions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                guild_id INTEGER NOT NULL,
                user_id INTEGER NOT NULL,
                question TEXT NOT NULL,
                language TEXT NOT NULL DEFAULT 'en',
                status TEXT NOT NULL DEFAULT 'pending',
                reviewed_by INTEGER,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                reviewed_at TEXT,
                reject_reason TEXT
            )
        """)
        cursor = await connection.execute("PRAGMA table_info(suggestions)")
        suggestion_columns = {row["name"] for row in await cursor.fetchall()}
        if "reject_reason" not in suggestion_columns:
            await connection.execute("ALTER TABLE suggestions ADD COLUMN reject_reason TEXT")
        await connection.execute("""
            CREATE INDEX IF NOT EXISTS idx_suggestions_pending
            ON suggestions(guild_id, status, id)
        """)

        # A process crash during approval must not strand a suggestion forever.
        await connection.execute("""
            UPDATE suggestions SET status='pending', reviewed_by=NULL, reviewed_at=NULL
            WHERE status='processing'
        """)

        await connection.execute("""
            CREATE TABLE IF NOT EXISTS audit_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                guild_id INTEGER NOT NULL,
                user_id INTEGER,
                interaction_type TEXT NOT NULL,
                name TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'attempt',
                channel_id INTEGER,
                target_id TEXT,
                details TEXT,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                spool_id INTEGER
            )
        """)

        cursor = await connection.execute("PRAGMA table_info(audit_logs)")
        audit_columns = {row["name"] for row in await cursor.fetchall()}
        if "spool_id" not in audit_columns:
            await connection.execute("ALTER TABLE audit_logs ADD COLUMN spool_id INTEGER")
        await connection.execute("CREATE UNIQUE INDEX IF NOT EXISTS idx_audit_spool_id ON audit_logs(spool_id)")
        await connection.execute("DELETE FROM audit_logs WHERE created_at < datetime('now','-365 days')")
        await connection.execute("DELETE FROM logs WHERE created_at < datetime('now','-365 days')")
        await connection.execute("DELETE FROM qotd_answers WHERE created_at < datetime('now','-365 days')")
        await connection.execute("DELETE FROM qotd_answer_messages WHERE created_at < datetime('now','-365 days')")

        await connection.execute("""
            CREATE INDEX IF NOT EXISTS idx_audit_guild_created
            ON audit_logs(guild_id, id DESC)
        """)
        await connection.execute("""
            CREATE INDEX IF NOT EXISTS idx_audit_guild_user
            ON audit_logs(guild_id, user_id)
        """)
        await connection.execute("""
            CREATE INDEX IF NOT EXISTS idx_audit_guild_name
            ON audit_logs(guild_id, name)
        """)

        await connection.commit()


async def get_global_state(state_key, default=None):
    import json
    async with _connection() as connection:
        cursor = await connection.execute(
            "SELECT state_json FROM global_state WHERE state_key=?", (str(state_key),)
        )
        row = await cursor.fetchone()
        if row is None:
            return default
        try:
            return json.loads(row["state_json"])
        except (TypeError, ValueError):
            logger.exception("Invalid JSON in global state %s", state_key)
            return default


async def set_global_state(state_key, value):
    import json
    async with _connection() as connection:
        await connection.execute(
            """INSERT INTO global_state(state_key,state_json,updated_at) VALUES(?,?,?)
               ON CONFLICT(state_key) DO UPDATE SET state_json=excluded.state_json,
               updated_at=excluded.updated_at""",
            (str(state_key), json.dumps(value, separators=(",", ":")), int(time.time())),
        )
        await connection.commit()


async def upsert_dashboard_session(session):
    async with _connection() as connection:
        # Housekeeping on every sign-in: ended and expired sessions are never
        # valid again, so their rows can go.
        await connection.execute(
            "DELETE FROM dashboard_sessions WHERE expires_at<=? OR revoked=1", (int(time.time()),)
        )
        await connection.execute(
            """INSERT INTO dashboard_sessions(sid,user_id,display_name,avatar,created_at,expires_at,revoked)
               VALUES(?,?,?,?,?,?,0) ON CONFLICT(sid) DO UPDATE SET
               user_id=excluded.user_id, display_name=excluded.display_name, avatar=excluded.avatar,
               created_at=excluded.created_at, expires_at=excluded.expires_at, revoked=0""",
            (session["sid"], str(session["uid"]), session["name"], session.get("avatar"),
             int(session["created_at"]), int(session["expires_at"])),
        )
        await connection.commit()


async def list_dashboard_sessions(now=None):
    now = int(time.time()) if now is None else int(now)
    async with _connection() as connection:
        await connection.execute("DELETE FROM dashboard_sessions WHERE expires_at<=? OR revoked=1", (now,))
        cursor = await connection.execute(
            "SELECT sid,user_id AS uid,display_name AS name,avatar,created_at,expires_at,revoked "
            "FROM dashboard_sessions WHERE revoked=0 AND expires_at>? ORDER BY created_at DESC", (now,)
        )
        rows = await cursor.fetchall()
        await connection.commit()
        return [dict(row) for row in rows]


async def dashboard_session_is_active(sid, now=None):
    now = int(time.time()) if now is None else int(now)
    async with _connection() as connection:
        cursor = await connection.execute(
            "SELECT 1 FROM dashboard_sessions WHERE sid=? AND revoked=0 AND expires_at>?",
            (str(sid), now),
        )
        return await cursor.fetchone() is not None


async def revoke_dashboard_session(sid):
    async with _connection() as connection:
        cursor = await connection.execute(
            "UPDATE dashboard_sessions SET revoked=1 WHERE sid=? AND revoked=0", (str(sid),)
        )
        await connection.commit()
        return cursor.rowcount > 0


async def revoke_dashboard_sessions_for_user(user_id):
    """End every active Dashboard session of one user; returns how many ended."""
    async with _connection() as connection:
        cursor = await connection.execute(
            "UPDATE dashboard_sessions SET revoked=1 WHERE user_id=? AND revoked=0", (str(user_id),)
        )
        await connection.commit()
        return cursor.rowcount

async def revoke_all_dashboard_sessions():
    """End every active Dashboard session across all users; returns the count."""
    async with _connection() as connection:
        cursor = await connection.execute(
            "UPDATE dashboard_sessions SET revoked=1 WHERE revoked=0"
        )
        await connection.commit()
        return cursor.rowcount


async def get_last_qotd_posted_at(guild_id):
    """UTC datetime of the most recent actually published QOTD, or None.

    Rows created before the posted_at column existed fall back to their
    created_at when the message was really sent (message_id is set).
    """
    async with _connection() as connection:
        cursor = await connection.execute("""
            SELECT MAX(COALESCE(posted_at, CASE WHEN message_id IS NOT NULL THEN created_at END)) AS last_posted
            FROM qotd WHERE guild_id = ?
        """, (int(guild_id),))
        row = await cursor.fetchone()
    raw = row["last_posted"] if row else None
    if not raw:
        return None
    from datetime import datetime, timezone
    try:
        return datetime.fromisoformat(str(raw)).replace(tzinfo=timezone.utc)
    except ValueError:
        return None


async def get_settings(guild_id):
    async with _connection() as connection:
        cursor = await connection.execute("""
            SELECT role_id, allowed_role_id, allowed_role_ids, mention_everyone, mention_here,
                   english_channel_id, russian_channel_id, qotd_channel_id, announcement_channel_id,
                   bot_language, maintenance_enabled, lock_enabled, inactivity_leave_months,
                   weekly_summary, weekly_summary_channel_id
            FROM settings
            WHERE guild_id = ?
        """, (guild_id,))
        return await cursor.fetchone()


# Cheap "is this guild set up?" gate for require_setup: a fresh connection per
# interaction costs more than the answer is worth, and the setup gate must
# NEVER eat into the 3-second ack window before a command's defer.
_SETTINGS_EXIST_CACHE = {}
_SETTINGS_EXIST_TTL = 15.0  # seconds


async def settings_exist(guild_id):
    """TTL-cached existence check for the /setup gate (NOT a full settings read)."""
    key = int(guild_id)
    now = time.monotonic()
    cached = _SETTINGS_EXIST_CACHE.get(key)
    if cached is not None and now - cached[0] < _SETTINGS_EXIST_TTL:
        return cached[1]
    async with _connection() as connection:
        cursor = await connection.execute("SELECT 1 FROM settings WHERE guild_id = ?", (key,))
        row = await cursor.fetchone()
    exists = row is not None
    _SETTINGS_EXIST_CACHE[key] = (now, exists)
    return exists


async def save_settings(
    guild_id, role_id=None, allowed_role_id=None, english_channel_id=None,
    russian_channel_id=None, qotd_channel_id=None, announcement_channel_id=None, bot_language="en", maintenance_enabled=None,
    lock_enabled=None, allowed_role_ids=None, mention_everyone=None, mention_here=None, inactivity_leave_months=None, weekly_summary=None,
        weekly_summary_channel_id=None
):
    """Save editable settings while preserving lock/maintenance unless explicitly changed."""
    import json
    if allowed_role_ids is None and allowed_role_id is not None:
        allowed_role_ids = [int(allowed_role_id)]
    encoded_roles = json.dumps([int(x) for x in (allowed_role_ids or [])]) if allowed_role_ids is not None else None
    if qotd_channel_id is None:
        qotd_channel_id = (
            russian_channel_id if bot_language == "ru" and russian_channel_id is not None
            else english_channel_id if english_channel_id is not None
            else russian_channel_id
        )
    english_channel_id = qotd_channel_id
    russian_channel_id = qotd_channel_id
    async with _connection() as connection:
        await connection.execute("""
            INSERT INTO settings (
                guild_id, role_id, allowed_role_id, english_channel_id,
                russian_channel_id, qotd_channel_id, bot_language, maintenance_enabled, lock_enabled,
                allowed_role_ids, mention_everyone, mention_here, announcement_channel_id,
                inactivity_leave_months, weekly_summary, weekly_summary_channel_id
            ) VALUES (?, ?, ?, ?, ?, ?, ?, COALESCE(?,0), COALESCE(?,0), ?, COALESCE(?,0), COALESCE(?,0), ?, COALESCE(?,3), COALESCE(?,0), ?)
            ON CONFLICT(guild_id) DO UPDATE SET
                role_id=excluded.role_id,
                allowed_role_id=COALESCE(excluded.allowed_role_id, settings.allowed_role_id),
                english_channel_id=excluded.english_channel_id,
                russian_channel_id=excluded.russian_channel_id,
                qotd_channel_id=excluded.qotd_channel_id,
                bot_language=excluded.bot_language,
                maintenance_enabled=COALESCE(?, settings.maintenance_enabled),
                lock_enabled=COALESCE(?, settings.lock_enabled),
                allowed_role_ids=COALESCE(excluded.allowed_role_ids, settings.allowed_role_ids),
                mention_everyone=COALESCE(?, settings.mention_everyone),
                mention_here=COALESCE(?, settings.mention_here),
                announcement_channel_id=excluded.announcement_channel_id,
                inactivity_leave_months=COALESCE(?, settings.inactivity_leave_months),
                weekly_summary=COALESCE(?, settings.weekly_summary),
                weekly_summary_channel_id=COALESCE(?, settings.weekly_summary_channel_id)
        """, (guild_id, role_id, allowed_role_id, english_channel_id, russian_channel_id, qotd_channel_id,
              bot_language, maintenance_enabled, lock_enabled, encoded_roles,
              mention_everyone, mention_here, announcement_channel_id, inactivity_leave_months,
              maintenance_enabled, lock_enabled, mention_everyone, mention_here, inactivity_leave_months,
              weekly_summary, weekly_summary, weekly_summary_channel_id, weekly_summary_channel_id))
        await connection.commit()
    _SETTINGS_EXIST_CACHE.pop(int(guild_id), None)


EDITABLE_SETTINGS_FIELDS = (
    "role_id", "allowed_role_id", "qotd_channel_id",
    "announcement_channel_id", "bot_language", "mention_everyone", "mention_here",
    "inactivity_leave_months",
    "weekly_summary",
    "weekly_summary_channel_id",
)


async def update_settings_fields(guild_id, fields):
    """Change only the given settings columns; everything else stays as it was.

    Returns False when the server has no saved configuration yet. The allowed
    manager role can be replaced but never cleared.
    """
    import json
    values = dict(fields)
    unknown = set(values) - set(EDITABLE_SETTINGS_FIELDS)
    if unknown:
        raise ValueError(f"Unknown settings fields: {sorted(unknown)}")
    if not values:
        return False
    if "allowed_role_id" in values:
        if values["allowed_role_id"] is None:
            raise ValueError("allowed_role_id cannot be cleared")
        values["allowed_role_id"] = int(values["allowed_role_id"])
        values["allowed_role_ids"] = json.dumps([values["allowed_role_id"]])
    if "qotd_channel_id" in values:
        values["english_channel_id"] = values["qotd_channel_id"]
        values["russian_channel_id"] = values["qotd_channel_id"]
    for flag in ("mention_everyone", "mention_here", "weekly_summary"):
        if flag in values:
            values[flag] = int(bool(values[flag]))
    assignments = ", ".join(f"{column}=?" for column in values)
    async with _connection() as connection:
        cursor = await connection.execute(
            f"UPDATE settings SET {assignments} WHERE guild_id=?",
            (*values.values(), guild_id),
        )
        await connection.commit()
        return cursor.rowcount > 0


async def set_server_qotd_state(guild_id, *, maintenance_enabled=None, lock_enabled=None):
    """Update maintenance/lock flags without changing other server settings."""
    updates = []
    params = []
    if maintenance_enabled is not None:
        updates.append("maintenance_enabled = ?")
        params.append(int(bool(maintenance_enabled)))
    if lock_enabled is not None:
        updates.append("lock_enabled = ?")
        params.append(int(bool(lock_enabled)))
    if not updates:
        return

    params.append(guild_id)
    async with _connection() as connection:
        await connection.execute(
            f"UPDATE settings SET {', '.join(updates)} WHERE guild_id = ?",
            params
        )
        await connection.commit()


async def reset_qotd_counter(guild_id, language="both"):
    async with _connection() as connection:
        await connection.execute("""
            INSERT OR IGNORE INTO counters (
                guild_id, en_count, ru_count, de_count, fr_count, it_count
            ) VALUES (?, 0, 0, 0, 0, 0)
        """, (guild_id,))
        column = LANGUAGE_COUNTER_COLUMNS.get(language)
        if column:
            await connection.execute(
                f"UPDATE counters SET {column} = 0 WHERE guild_id = ?", (guild_id,)
            )
        else:
            columns = ", ".join(f"{name} = 0" for name in LANGUAGE_COUNTER_COLUMNS.values())
            await connection.execute(f"UPDATE counters SET {columns} WHERE guild_id = ?", (guild_id,))
        await connection.commit()


async def get_next_qotd_number(guild_id, language):
    """Reserve the next number from the resettable per-language counter."""
    column = LANGUAGE_COUNTER_COLUMNS.get(language, "en_count")
    language = language if language in LANGUAGE_COUNTER_COLUMNS else "en"
    async with _connection() as connection:
        await connection.execute("BEGIN IMMEDIATE")
        await connection.execute("""
            INSERT OR IGNORE INTO counters (
                guild_id, en_count, ru_count, de_count, fr_count, it_count
            ) VALUES (?, 0, 0, 0, 0, 0)
        """, (guild_id,))
        cursor = await connection.execute(
            f"SELECT {column} AS counter FROM counters WHERE guild_id = ?", (guild_id,)
        )
        counter = int((await cursor.fetchone())["counter"] or 0)
        number = counter + 1
        await connection.execute(
            f"UPDATE counters SET {column} = ? WHERE guild_id = ?", (number, guild_id)
        )
        await connection.commit()
        return number


class DailyQotdLimitError(Exception):
    """Raised when this Discord server already published a QOTD today (UTC)."""


async def create_qotd(guild_id, author_id, question, language, qotd_number=None, suggested_by_id=None, category_id=None, allow_daily_limit_bypass=False):
    """Insert a QOTD row; each Discord server may publish once per UTC day.

    The transaction is acquired with BEGIN IMMEDIATE before checking the quota,
    so simultaneous requests (including requests from different members) are
    serialized by SQLite. date('now') is evaluated in UTC by SQLite.
    ``allow_daily_limit_bypass`` is reserved for explicitly authorized callers.
    """
    async with _connection() as connection:
        await connection.execute("BEGIN IMMEDIATE")
        cursor = await connection.execute(
            "SELECT 1 FROM qotd WHERE guild_id=? AND date(created_at)=date('now') LIMIT 1",
            (int(guild_id),),
        )
        if await cursor.fetchone() and not allow_daily_limit_bypass:
            await connection.rollback()
            raise DailyQotdLimitError("This Discord server has already published a QOTD today (UTC).")
        if qotd_number is None:
            cursor = await connection.execute(
                "SELECT COALESCE(MAX(qotd_number),0)+1 AS number FROM qotd WHERE guild_id=? AND language=?",
                (guild_id, language),
            )
            qotd_number = int((await cursor.fetchone())["number"])
        try:
            cursor = await connection.execute("""
                INSERT INTO qotd (guild_id,author_id,question,language,created_at,qotd_number,suggested_by_id,category_id)
                VALUES (?,?,?,?,CURRENT_TIMESTAMP,?,?,?)
            """, (guild_id,author_id,question,language,qotd_number,suggested_by_id,category_id))
        except aiosqlite.IntegrityError:
            cursor = await connection.execute(
                "SELECT COALESCE(MAX(qotd_number),0)+1 AS number FROM qotd WHERE guild_id=? AND language=?",
                (guild_id, language),
            )
            qotd_number = int((await cursor.fetchone())["number"])
            cursor = await connection.execute("""
                INSERT INTO qotd (guild_id,author_id,question,language,created_at,qotd_number,suggested_by_id,category_id)
                VALUES (?,?,?,?,CURRENT_TIMESTAMP,?,?,?)
            """, (guild_id,author_id,question,language,qotd_number,suggested_by_id,category_id))
        qotd_id = cursor.lastrowid
        await connection.commit()
        return {"id": qotd_id, "number": qotd_number}


async def list_qotd_categories(guild_id):
    async with _connection() as connection:
        cursor = await connection.execute(
            "SELECT id, guild_id, name, created_by, created_at FROM qotd_categories WHERE guild_id=? ORDER BY name COLLATE NOCASE",
            (int(guild_id),),
        )
        return [dict(row) for row in await cursor.fetchall()]


async def create_qotd_category(guild_id, name, created_by=None):
    name = " ".join(str(name or "").split()).strip()
    if not name or len(name) > 40:
        raise ValueError("Category name must contain 1–40 characters.")
    if any(ord(ch) < 32 for ch in name):
        raise ValueError("Category name contains unsupported characters.")
    async with _connection() as connection:
        count_cursor = await connection.execute("SELECT COUNT(*) AS total FROM qotd_categories WHERE guild_id=?", (int(guild_id),))
        if int((await count_cursor.fetchone())["total"] or 0) >= 24:
            raise ValueError("A server can have at most 24 categories.")
        try:
            cursor = await connection.execute(
                "INSERT INTO qotd_categories (guild_id,name,created_by) VALUES (?,?,?)",
                (int(guild_id), name, int(created_by) if created_by is not None else None),
            )
        except aiosqlite.IntegrityError:
            raise ValueError("A category with this name already exists.") from None
        await connection.commit()
        return {"id": cursor.lastrowid, "guild_id": int(guild_id), "name": name}


async def delete_qotd_category(guild_id, name):
    async with _connection() as connection:
        cursor = await connection.execute(
            "SELECT id FROM qotd_categories WHERE guild_id=? AND name=? COLLATE NOCASE",
            (int(guild_id), str(name).strip()),
        )
        row = await cursor.fetchone()
        if row is None:
            return False
        category_id = int(row["id"])
        await connection.execute("UPDATE qotd SET category_id=NULL WHERE guild_id=? AND category_id=?", (int(guild_id), category_id))
        table_cursor = await connection.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='scheduled_qotd'")
        if await table_cursor.fetchone():
            await connection.execute("UPDATE scheduled_qotd SET category_id=NULL WHERE guild_id=? AND category_id=?", (int(guild_id), category_id))
        await connection.execute("DELETE FROM qotd_categories WHERE id=?", (category_id,))
        await connection.commit()
        return True


async def get_qotd_category(guild_id, name):
    async with _connection() as connection:
        cursor = await connection.execute(
            "SELECT id, guild_id, name FROM qotd_categories WHERE guild_id=? AND name=? COLLATE NOCASE LIMIT 1",
            (int(guild_id), str(name).strip()),
        )
        row = await cursor.fetchone()
        return dict(row) if row else None


async def get_random_qotd_category(guild_id):
    async with _connection() as connection:
        cursor = await connection.execute(
            "SELECT id, guild_id, name FROM qotd_categories WHERE guild_id=? ORDER BY RANDOM() LIMIT 1",
            (int(guild_id),),
        )
        row = await cursor.fetchone()
        return dict(row) if row else None


async def update_qotd_message(qotd_id, channel_id, message_id):
    async with _connection() as connection:
        await connection.execute("""
            UPDATE qotd
            SET channel_id = ?, message_id = ?, posted_at = CURRENT_TIMESTAMP
            WHERE id = ?
        """, (channel_id, message_id, qotd_id))
        await connection.commit()


async def get_qotd_by_message_id(guild_id, message_id):
    async with _connection() as connection:
        cursor = await connection.execute("""
            SELECT id, guild_id, author_id, question, language, created_at,
                   qotd_number, channel_id, message_id, thread_id, suggested_by_id,
                   category_id, (SELECT name FROM qotd_categories c WHERE c.id=qotd.category_id AND c.guild_id=qotd.guild_id) AS category_name
            FROM qotd
            WHERE guild_id = ? AND message_id = ?
            LIMIT 1
        """, (guild_id, message_id))
        return await cursor.fetchone()


async def get_qotd_by_id(guild_id, qotd_id):
    async with _connection() as connection:
        cursor = await connection.execute("""
            SELECT id, guild_id, author_id, question, language, created_at,
                   qotd_number, channel_id, message_id, thread_id, suggested_by_id
            FROM qotd
            WHERE guild_id = ? AND id = ?
        """, (guild_id, qotd_id))
        return await cursor.fetchone()


async def edit_qotd(guild_id, qotd_id, question, expected_question=None):
    """Update a QOTD's question.

    When `expected_question` is given, the write only applies if the stored
    question still matches it (optimistic concurrency: the row's current
    value is the condition, not a separate lookup, so there is no gap
    between checking and writing). This stops two concurrent /edit
    confirmations on the same QOTD from silently clobbering each other —
    without it, whichever moderator confirms last always wins and the
    other's edit (and the message update it already sent to Discord)
    disappears with no error.
    """
    async with _connection() as connection:
        if expected_question is None:
            cursor = await connection.execute("""
                UPDATE qotd
                SET question = ?
                WHERE guild_id = ? AND id = ?
            """, (question, guild_id, qotd_id))
        else:
            cursor = await connection.execute("""
                UPDATE qotd
                SET question = ?
                WHERE guild_id = ? AND id = ? AND question = ?
            """, (question, guild_id, qotd_id, expected_question))
        await connection.commit()
        return cursor.rowcount > 0


async def delete_qotd(guild_id, qotd_id):
    async with _connection() as connection:
        cursor = await connection.execute(
            "DELETE FROM qotd WHERE id = ? AND guild_id = ?",
            (qotd_id, guild_id)
        )
        deleted = cursor.rowcount > 0

        if deleted:
            # TZ (leaderboards): keep the answer records as historical facts so
            # members do not disappear from leaderboards when a QOTD is removed.
            # The question row itself is gone from /history; the answers stay.
            pass

        await connection.commit()
        return deleted


async def get_qotd_stats_for_language(guild_id, language):
    """Return QOTD totals limited to one configured server language."""
    if language not in ("en", "ru", "de", "fr", "it"):
        language = "en"
    async with _connection() as connection:
        cursor = await connection.execute("""
            SELECT COUNT(*) AS total
            FROM qotd
            WHERE guild_id = ? AND language = ?
        """, (guild_id, language))
        total_result = await cursor.fetchone()

        cursor = await connection.execute("""
            SELECT COUNT(*) AS total
            FROM qotd
            WHERE guild_id = ? AND language = ?
              AND strftime('%Y-%m', created_at) = strftime('%Y-%m', 'now')
        """, (guild_id, language))
        month_result = await cursor.fetchone()

        cursor = await connection.execute("""
            SELECT COUNT(*) AS total
            FROM qotd
            WHERE guild_id = ? AND language = ?
              AND date(created_at) >= date('now', 'weekday 0', '-6 days')
        """, (guild_id, language))
        week_result = await cursor.fetchone()

        return {
            "total": total_result["total"] or 0,
            "month_total": month_result["total"] or 0,
            "week_total": week_result["total"] or 0,
        }


async def get_qotd_stats(guild_id):
    async with _connection() as connection:
        cursor = await connection.execute("""
            SELECT
                COUNT(*) AS total,
                SUM(CASE WHEN language = 'en' THEN 1 ELSE 0 END) AS english,
                SUM(CASE WHEN language = 'ru' THEN 1 ELSE 0 END) AS russian,
                SUM(CASE WHEN language = 'de' THEN 1 ELSE 0 END) AS german,
                SUM(CASE WHEN language = 'fr' THEN 1 ELSE 0 END) AS french,
                SUM(CASE WHEN language = 'it' THEN 1 ELSE 0 END) AS italian
            FROM qotd
            WHERE guild_id = ?
        """, (guild_id,))
        total_result = await cursor.fetchone()

        cursor = await connection.execute("""
            SELECT
                COUNT(*) AS total,
                SUM(CASE WHEN language = 'en' THEN 1 ELSE 0 END) AS english,
                SUM(CASE WHEN language = 'ru' THEN 1 ELSE 0 END) AS russian,
                SUM(CASE WHEN language = 'de' THEN 1 ELSE 0 END) AS german,
                SUM(CASE WHEN language = 'fr' THEN 1 ELSE 0 END) AS french,
                SUM(CASE WHEN language = 'it' THEN 1 ELSE 0 END) AS italian
            FROM qotd
            WHERE guild_id = ?
              AND strftime('%Y-%m', created_at) = strftime('%Y-%m', 'now')
        """, (guild_id,))
        month_result = await cursor.fetchone()

        cursor = await connection.execute("""
            SELECT COUNT(*) AS total
            FROM qotd
            WHERE guild_id = ?
              AND date(created_at) >= date('now', 'weekday 0', '-6 days')
        """, (guild_id,))
        week_result = await cursor.fetchone()

        # The counters hold the number of the latest QOTD issued in each
        # language; a counter reset sets them back to zero.
        cursor = await connection.execute("""
            SELECT en_count, ru_count, de_count, fr_count, it_count
            FROM counters
            WHERE guild_id = ?
        """, (guild_id,))
        counter_result = await cursor.fetchone()
        counters = dict(counter_result) if counter_result else {}

        return {
            "total": total_result["total"] or 0,
            "english": total_result["english"] or 0,
            "russian": total_result["russian"] or 0,
            "german": total_result["german"] or 0,
            "french": total_result["french"] or 0,
            "italian": total_result["italian"] or 0,
            "current_english": counters.get("en_count") or 0,
            "current_russian": counters.get("ru_count") or 0,
            "current_german": counters.get("de_count") or 0,
            "current_french": counters.get("fr_count") or 0,
            "current_italian": counters.get("it_count") or 0,
            "month_total": month_result["total"] or 0,
            "month_english": month_result["english"] or 0,
            "month_russian": month_result["russian"] or 0,
            "month_german": month_result["german"] or 0,
            "month_french": month_result["french"] or 0,
            "month_italian": month_result["italian"] or 0,
            "week_total": week_result["total"] or 0,
        }


async def get_qotd_leaderboard(guild_id, language="all", limit=10):
    """Return the top QOTD creators for one server."""
    async with _connection() as connection:
        sql = "SELECT author_id, COUNT(*) AS questions FROM qotd WHERE guild_id = ?"
        params = [guild_id]
        if language in LANGUAGE_COUNTER_COLUMNS:
            sql += " AND language = ?"
            params.append(language)
        sql += (" AND author_id NOT IN"
                " (SELECT user_id FROM user_profile_settings WHERE leaderboard_opt_out=1)")
        sql += " GROUP BY author_id ORDER BY questions DESC, author_id ASC LIMIT ?"
        params.append(limit)
        cursor = await connection.execute(sql, params)
        return await cursor.fetchall()


async def update_qotd_thread_id(qotd_id, thread_id):
    """Save the Discord thread ID belonging to a QOTD."""
    async with _connection() as connection:
        await connection.execute(
            "UPDATE qotd SET thread_id = ? WHERE id = ?",
            (thread_id, qotd_id)
        )
        await connection.commit()


async def clear_qotd_thread_id(qotd_id, expected_thread_id=None):
    """Clear a deleted discussion link so startup recovery can recreate it."""
    async with _connection() as connection:
        if expected_thread_id is None:
            cursor = await connection.execute(
                "UPDATE qotd SET thread_id = NULL WHERE id = ? AND thread_id IS NOT NULL",
                (qotd_id,),
            )
        else:
            cursor = await connection.execute(
                "UPDATE qotd SET thread_id = NULL WHERE id = ? AND thread_id = ?",
                (qotd_id, expected_thread_id),
            )
        await connection.commit()
        return cursor.rowcount > 0


async def get_qotd_by_thread_id(guild_id, thread_id):
    """Find a QOTD by its discussion thread ID.

    The message-based Discord thread ID normally matches the starter message
    ID, so message_id is kept as a fallback for QOTDs created before the
    thread_id column was introduced.
    """
    async with _connection() as connection:
        cursor = await connection.execute("""
            SELECT id, guild_id, author_id, question, language, created_at,
                   qotd_number, channel_id, message_id, thread_id, suggested_by_id
            FROM qotd
            WHERE guild_id = ?
              AND (thread_id = ? OR message_id = ?)
            LIMIT 1
        """, (guild_id, thread_id, thread_id))
        return await cursor.fetchone()


async def record_qotd_answer(guild_id, qotd_id, user_id, message_id, content=None):
    """Store every message but count each participant only once per QOTD."""
    content = (content or "").strip()[:2000] or None
    async with _connection() as connection:
        await connection.execute("BEGIN IMMEDIATE")
        cursor = await connection.execute("""INSERT OR IGNORE INTO qotd_answer_messages
            (guild_id,qotd_id,user_id,message_id,content,created_at)
            VALUES (?,?,?,?,?,CURRENT_TIMESTAMP)""", (guild_id,qotd_id,user_id,message_id,content))
        inserted_message = cursor.rowcount > 0
        await connection.execute("""INSERT OR IGNORE INTO qotd_answers
            (guild_id,qotd_id,user_id,message_id,created_at)
            VALUES (?,?,?,?,CURRENT_TIMESTAMP)""", (guild_id,qotd_id,user_id,message_id))
        await connection.commit()
        return inserted_message


async def is_primary_qotd_answer(guild_id, qotd_id, user_id, message_id):
    """True only for the one message that created the unique participant/QOTD row."""
    async with _connection() as connection:
        cursor = await connection.execute("""SELECT 1 FROM qotd_answers
            WHERE guild_id=? AND qotd_id=? AND user_id=? AND message_id=? LIMIT 1""",
            (int(guild_id), int(qotd_id), int(user_id), int(message_id)))
        return await cursor.fetchone() is not None


async def delete_qotd_answer_by_message(guild_id, message_id):
    async with _connection() as connection:
        await connection.execute("BEGIN IMMEDIATE")
        cursor = await connection.execute("""SELECT qotd_id,user_id FROM qotd_answer_messages
            WHERE guild_id=? AND message_id=?""", (guild_id,message_id))
        row = await cursor.fetchone()
        if row is None:
            await connection.commit()
            return False
        await connection.execute("DELETE FROM qotd_answer_messages WHERE guild_id=? AND message_id=?", (guild_id,message_id))
        cursor = await connection.execute("""SELECT 1 FROM qotd_answer_messages
            WHERE guild_id=? AND qotd_id=? AND user_id=? LIMIT 1""", (guild_id,row["qotd_id"],row["user_id"]))
        if await cursor.fetchone() is None:
            await connection.execute("DELETE FROM qotd_answers WHERE guild_id=? AND qotd_id=? AND user_id=?", (guild_id,row["qotd_id"],row["user_id"]))
        await connection.commit()
        return True


async def get_qotd_responder_leaderboard(guild_id, language="all", limit=10):
    """Return the top QOTD responders for one server."""
    async with _connection() as connection:
        # Language filter is the only reason to touch the qotd table; without it
        # deleted QOTDs must not hide members' answers.
        sql = "SELECT user_id, COUNT(*) AS answers FROM qotd_answers WHERE guild_id = ?"
        params = [guild_id]

        if language in LANGUAGE_COUNTER_COLUMNS:
            sql += " AND qotd_id IN (SELECT id FROM qotd WHERE guild_id = ? AND language = ?)"
            params.extend([guild_id, language])

        sql += (" AND user_id NOT IN"
                " (SELECT user_id FROM user_profile_settings WHERE leaderboard_opt_out=1)")

        sql += """
            GROUP BY user_id
            ORDER BY answers DESC, user_id ASC
            LIMIT ?
        """
        params.append(limit)

        cursor = await connection.execute(sql, params)
        return await cursor.fetchall()


async def get_global_qotd_creator_leaderboard(limit=10):
    """Return the most prolific QOTD creators across every server in this database."""
    async with _connection() as connection:
        cursor = await connection.execute("""
            SELECT author_id, COUNT(*) AS questions
            FROM qotd
            GROUP BY author_id
            ORDER BY questions DESC, author_id ASC
            LIMIT ?
        """, (int(limit),))
        return await cursor.fetchall()


async def get_global_qotd_responder_leaderboard(limit=10):
    """Return the most active QOTD responders across every server in this database."""
    async with _connection() as connection:
        cursor = await connection.execute("""
            SELECT answers.user_id, COUNT(*) AS answers
            FROM qotd_answers AS answers
            INNER JOIN qotd
              ON qotd.id = answers.qotd_id
             AND qotd.guild_id = answers.guild_id
            WHERE answers.user_id NOT IN
                (SELECT user_id FROM user_profile_settings WHERE leaderboard_opt_out=1)
            GROUP BY answers.user_id
            ORDER BY answers DESC, answers.user_id ASC
            LIMIT ?
        """, (int(limit),))
        return await cursor.fetchall()


async def get_global_qotd_streak_leaderboard(limit=10):
    """Return users with the longest current consecutive UTC-day QOTD streak.

    A day counts when the user answered at least one QOTD on any server.
    Computed fully in SQL (gaps-and-islands) so large answer tables stay fast.
    """
    async with _connection() as connection:
        cursor = await connection.execute("""
            WITH days AS (
                SELECT user_id, date(created_at) AS d
                FROM qotd_answers
                WHERE created_at IS NOT NULL
                  AND user_id NOT IN
                      (SELECT user_id FROM user_profile_settings WHERE leaderboard_opt_out=1)
                GROUP BY user_id, date(created_at)
            ),
            seq AS (
                SELECT user_id, d,
                       ROW_NUMBER() OVER (PARTITION BY user_id ORDER BY d DESC) AS rn
                FROM days
            ),
            islands AS (
                SELECT user_id, d, CAST(julianday(d) AS INTEGER) + rn AS island FROM seq
            ),
            streaks AS (
                SELECT user_id, island, COUNT(*) AS streak, MAX(d) AS last_day
                FROM islands GROUP BY user_id, island
            )
            SELECT user_id, streak
            FROM streaks
            WHERE last_day >= date('now', '-1 day')
            ORDER BY streak DESC, user_id ASC
            LIMIT ?
        """, (int(limit),))
        return await cursor.fetchall()


async def create_suggestion(guild_id, user_id, question, language="en"):
    """Store a suggestion; return None if the member already has one waiting.

    Each member may have only one unreviewed suggestion (pending, or being
    published right now) per server. The check and the insert share one
    transaction, so two quick /suggest calls cannot both succeed.
    """
    async with _connection() as connection:
        await connection.execute("BEGIN IMMEDIATE")
        cursor = await connection.execute("""
            SELECT 1 FROM suggestions
            WHERE guild_id=? AND user_id=? AND status IN ('pending','processing')
            LIMIT 1
        """, (guild_id, user_id))
        if await cursor.fetchone() is not None:
            await connection.rollback()
            return None
        cursor = await connection.execute("""
            INSERT INTO suggestions (guild_id,user_id,question,language)
            VALUES (?,?,?,?)
        """, (guild_id, user_id, question, language))
        await connection.commit()
        return cursor.lastrowid


async def get_next_suggestion(guild_id):
    async with _connection() as connection:
        cursor = await connection.execute("""
            SELECT id,guild_id,user_id,question,language,created_at
            FROM suggestions WHERE guild_id=? AND status='pending'
            ORDER BY id ASC LIMIT 1
        """, (guild_id,))
        return await cursor.fetchone()


async def review_suggestion(guild_id, suggestion_id, reviewer_id, approved):
    async with _connection() as connection:
        cursor = await connection.execute("""
            UPDATE suggestions
            SET status=?, reviewed_by=?, reviewed_at=CURRENT_TIMESTAMP
            WHERE guild_id=? AND id=? AND status='pending'
        """, ("approved" if approved else "rejected", reviewer_id, guild_id, suggestion_id))
        await connection.commit()
        return cursor.rowcount > 0


async def claim_suggestion_review(guild_id, suggestion_id, reviewer_id):
    async with _connection() as connection:
        cursor = await connection.execute("""
            UPDATE suggestions SET status='processing', reviewed_by=?
            WHERE guild_id=? AND id=? AND status='pending'
        """, (reviewer_id, guild_id, suggestion_id))
        await connection.commit()
        return cursor.rowcount > 0


async def finish_suggestion_review(guild_id, suggestion_id, reviewer_id, status, reason=None):
    if status not in ("approved", "rejected", "pending"):
        raise ValueError("Invalid suggestion status")
    reject_reason = reason if status == "rejected" else None
    async with _connection() as connection:
        cursor = await connection.execute("""
            UPDATE suggestions SET status=?, reviewed_by=?, reject_reason=?,
                reviewed_at=CASE WHEN ?='pending' THEN NULL ELSE CURRENT_TIMESTAMP END
            WHERE guild_id=? AND id=? AND status='processing'
        """, (status, reviewer_id, reject_reason, status, guild_id, suggestion_id))
        await connection.commit()
        return cursor.rowcount > 0


async def get_active_suggestion(guild_id, user_id):
    """Return the member's unreviewed suggestion (pending or being published), if any."""
    async with _connection() as connection:
        cursor = await connection.execute("""
            SELECT id,guild_id,user_id,question,language,status,created_at
            FROM suggestions
            WHERE guild_id=? AND user_id=? AND status IN ('pending','processing')
            ORDER BY id DESC LIMIT 1
        """, (guild_id, user_id))
        return await cursor.fetchone()


async def withdraw_suggestion(guild_id, user_id, suggestion_id):
    """Let an author delete their own suggestion while it is still waiting.

    Only a 'pending' suggestion can be withdrawn: once a moderator has started
    reviewing it ('processing') or decided on it, it is left alone. Returns True
    when the suggestion was withdrawn, which frees the member's slot.
    """
    async with _connection() as connection:
        cursor = await connection.execute("""
            UPDATE suggestions
            SET status='withdrawn', reviewed_at=CURRENT_TIMESTAMP
            WHERE guild_id=? AND user_id=? AND id=? AND status='pending'
        """, (guild_id, user_id, suggestion_id))
        await connection.commit()
        return cursor.rowcount > 0


async def count_pending_suggestions(guild_id):
    async with _connection() as connection:
        cursor = await connection.execute(
            "SELECT COUNT(*) AS total FROM suggestions WHERE guild_id=? AND status='pending'",
            (guild_id,),
        )
        row = await cursor.fetchone()
        return int(row["total"])


async def list_pending_suggestions(guild_id, limit=1, offset=0):
    """Pending suggestions, oldest first, for the paginated review queue."""
    async with _connection() as connection:
        cursor = await connection.execute("""
            SELECT id,guild_id,user_id,question,language,created_at
            FROM suggestions WHERE guild_id=? AND status='pending'
            ORDER BY id ASC LIMIT ? OFFSET ?
        """, (guild_id, int(limit), int(offset)))
        return await cursor.fetchall()


async def get_member_qotd_stats(guild_id, user_id):
    """Return personal QOTD participation, authorship and active-day streak."""
    from datetime import date, timedelta, datetime, timezone

    async with _connection() as connection:
        cursor = await connection.execute(
            "SELECT COUNT(*) AS total FROM qotd_answers WHERE guild_id=? AND user_id=?",
            (guild_id, user_id),
        )
        answers = int((await cursor.fetchone())["total"] or 0)
        cursor = await connection.execute(
            "SELECT COUNT(*) AS total FROM qotd WHERE guild_id=? AND author_id=?",
            (guild_id, user_id),
        )
        created = int((await cursor.fetchone())["total"] or 0)
        cursor = await connection.execute("""
            SELECT DISTINCT date(answers.created_at) AS answer_date
            FROM qotd_answers answers
            JOIN qotd ON qotd.id=answers.qotd_id AND qotd.guild_id=answers.guild_id
            WHERE answers.guild_id=? AND answers.user_id=?
            ORDER BY answer_date DESC
        """, (guild_id, user_id))
        dates = [date.fromisoformat(row["answer_date"]) for row in await cursor.fetchall()
                 if row["answer_date"]]
    streak = 0
    if dates:
        today = datetime.now(timezone.utc).date()
        if dates[0] == today:
            expected = today
        elif dates[0] == today - timedelta(days=1):
            expected = today - timedelta(days=1)
        else:
            expected = None
        for item in dates:
            if expected is None:
                break
            if item == expected:
                streak += 1
                expected -= timedelta(days=1)
            elif item < expected:
                break
    return {"answers": answers, "created": created, "current_streak": streak}


async def get_question_of_week(guild_id):
    """Return the most answered QOTD from the last seven UTC calendar days."""
    async with _connection() as connection:
        cursor = await connection.execute("""
            SELECT q.id, q.question, q.language, q.qotd_number, q.created_at,
                   COUNT(a.user_id) AS responses
            FROM qotd q
            LEFT JOIN qotd_answers a
              ON a.guild_id=q.guild_id AND a.qotd_id=q.id
            WHERE q.guild_id=? AND date(q.created_at) >= date('now','-6 days')
            GROUP BY q.id
            ORDER BY responses DESC, q.id DESC
            LIMIT 1
        """, (guild_id,))
        return await cursor.fetchone()


async def get_qotd_history(guild_id, language="all", limit=20):
    async with _connection() as connection:
        sql = """
            SELECT id, question, language, created_at, qotd_number
            FROM qotd
            WHERE guild_id = ?
        """
        params = [guild_id]
        if language in LANGUAGE_COUNTER_COLUMNS:
            sql += " AND language = ?"
            params.append(language)
        sql += " ORDER BY id DESC LIMIT ?"
        params.append(limit)
        cursor = await connection.execute(sql, params)
        return await cursor.fetchall()


async def list_recent_qotds(guild_id, limit=20, offset=0):
    """Newest QOTDs first, with the Discord ids needed to link and edit them."""
    async with _connection() as connection:
        cursor = await connection.execute("""
            SELECT id, author_id, question, language, created_at, qotd_number,
                   channel_id, message_id, thread_id, suggested_by_id
            FROM qotd WHERE guild_id = ?
            ORDER BY id DESC LIMIT ? OFFSET ?
        """, (guild_id, int(limit), int(offset)))
        return await cursor.fetchall()


async def get_suggestion(guild_id, suggestion_id):
    async with _connection() as connection:
        cursor = await connection.execute("""
            SELECT id, guild_id, user_id, question, language, status, created_at
            FROM suggestions WHERE guild_id = ? AND id = ?
        """, (guild_id, suggestion_id))
        return await cursor.fetchone()


async def add_log(guild_id, action, user_id=None, qotd_id=None, details=None):
    async with _connection() as connection:
        await connection.execute("""
            INSERT INTO logs (
                guild_id, action, user_id, qotd_id, details, created_at
            )
            VALUES (?, ?, ?, ?, ?, CURRENT_TIMESTAMP)
        """, (guild_id, action, user_id, qotd_id, details))
        await connection.commit()


async def get_logs(
    guild_id,
    limit=20,
    action=None,
    user_id=None,
    qotd_id=None,
    offset=0
):
    conditions = ["logs.guild_id = ?"]
    params = [guild_id]

    if action and action != "all":
        conditions.append("LOWER(logs.action) = ?")
        params.append(action.lower())
    if user_id is not None:
        conditions.append("logs.user_id = ?")
        params.append(user_id)
    if qotd_id is not None:
        conditions.append("logs.qotd_id = ?")
        params.append(qotd_id)

    where_clause = " AND ".join(conditions)

    async with _connection() as connection:
        cursor = await connection.execute(f"""
            SELECT
                logs.id,
                logs.action,
                logs.user_id,
                logs.qotd_id,
                logs.details,
                logs.created_at,
                qotd.question,
                qotd.language,
                qotd.qotd_number
            FROM logs
            LEFT JOIN qotd
                ON qotd.id = logs.qotd_id
                AND qotd.guild_id = logs.guild_id
            WHERE {where_clause}
            ORDER BY logs.id DESC
            LIMIT ? OFFSET ?
        """, (*params, limit, offset))
        return await cursor.fetchall()


async def get_logs_count(guild_id, action=None, user_id=None, qotd_id=None):
    conditions = ["guild_id = ?"]
    params = [guild_id]

    if action and action != "all":
        conditions.append("LOWER(action) = ?")
        params.append(action.lower())
    if user_id is not None:
        conditions.append("user_id = ?")
        params.append(user_id)
    if qotd_id is not None:
        conditions.append("qotd_id = ?")
        params.append(qotd_id)

    where_clause = " AND ".join(conditions)

    async with _connection() as connection:
        cursor = await connection.execute(
            f"SELECT COUNT(*) AS total FROM logs WHERE {where_clause}",
            params
        )
        result = await cursor.fetchone()
        return result["total"] or 0


async def delete_logs(guild_id):
    async with _connection() as connection:
        cursor = await connection.execute(
            "DELETE FROM logs WHERE guild_id = ?",
            (guild_id,)
        )
        deleted = cursor.rowcount
        await connection.commit()
        return deleted


async def add_audit_log(
    guild_id,
    user_id=None,
    interaction_type="unknown",
    name="unknown",
    status="attempt",
    channel_id=None,
    target_id=None,
    details=None,
):
    await add_audit_logs([(
        guild_id, user_id, interaction_type, name, status,
        channel_id, target_id, details
    )])


async def add_audit_logs(rows):
    """Insert many audit rows in one transaction.

    Each row is a tuple:
    (guild_id, user_id, interaction_type, name, status, channel_id, target_id, details)
    """
    if not rows:
        return

    # The durable spool adds a ninth idempotency field. Keep compatibility
    # with callers that still submit the original eight-field tuple.
    normalized_rows = [tuple(row) if len(row) == 9 else tuple(row) + (None,) for row in rows]
    try:
        await _insert_audit_rows(normalized_rows)
    except aiosqlite.OperationalError as error:
        # A queued audit batch can reach the database before init_database()
        # created the schema (e.g. during a reconnect cycle). Recover instead
        # of silently dropping the batch: ensure the schema, then retry once.
        if "no such table" not in str(error).lower():
            raise
        logger.warning("audit_logs missing, running lazy schema init")
        await init_database()
        await _insert_audit_rows(normalized_rows)


async def _insert_audit_rows(rows):
    async with _connection() as connection:
        await connection.executemany("""
            INSERT OR IGNORE INTO audit_logs (
                guild_id, user_id, interaction_type, name, status,
                channel_id, target_id, details, created_at, spool_id
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP, ?)
        """, rows)
        await connection.commit()


async def get_audit_logs(guild_id, limit=20, offset=0, status=None, name=None, user_id=None):
    conditions = ["guild_id = ?"]
    params = [guild_id]
    if status and status != "all":
        conditions.append("LOWER(status) = ?")
        params.append(str(status).lower())
    if name and name != "all":
        conditions.append("LOWER(name) = ?")
        params.append(str(name).lower())
    if user_id is not None:
        conditions.append("user_id = ?")
        params.append(int(user_id))
    where = " AND ".join(conditions)
    async with _connection() as connection:
        cursor = await connection.execute(f"""
            SELECT id, guild_id, user_id, interaction_type, name, status,
                   channel_id, target_id, details, created_at
            FROM audit_logs WHERE {where}
            ORDER BY id DESC LIMIT ? OFFSET ?
        """, (*params, limit, offset))
        return await cursor.fetchall()


async def get_audit_logs_count(guild_id, status=None, name=None, user_id=None):
    conditions = ["guild_id = ?"]
    params = [guild_id]
    if status and status != "all":
        conditions.append("LOWER(status) = ?")
        params.append(str(status).lower())
    if name and name != "all":
        conditions.append("LOWER(name) = ?")
        params.append(str(name).lower())
    if user_id is not None:
        conditions.append("user_id = ?")
        params.append(int(user_id))
    where = " AND ".join(conditions)
    async with _connection() as connection:
        cursor = await connection.execute(
            f"SELECT COUNT(*) AS total FROM audit_logs WHERE {where}", params
        )
        result = await cursor.fetchone()
        return result["total"] or 0


async def get_qotds_pending_thread_recovery(guild_id, limit=50):
    """Return published QOTDs whose discussion thread has not been linked."""
    async with _connection() as connection:
        cursor = await connection.execute(
            """
            SELECT id, guild_id, qotd_number, channel_id, message_id, thread_id, suggested_by_id
            FROM qotd
            WHERE guild_id = ? AND message_id IS NOT NULL AND thread_id IS NULL
            ORDER BY id DESC LIMIT ?
            """,
            (guild_id, max(1, min(int(limit), 200))),
        )
        return await cursor.fetchall()


async def cleanup_old_records():
    """Bound transient and historical tables without touching QOTD history or pending audit spool."""
    async with _connection() as connection:
        await connection.execute("DELETE FROM processed_interactions WHERE created_at < datetime('now','-30 days')")
        await connection.execute("DELETE FROM logs WHERE created_at < datetime('now','-365 days')")
        await connection.execute("DELETE FROM audit_logs WHERE created_at < datetime('now','-365 days')")
        await connection.execute("DELETE FROM qotd_answers WHERE created_at < datetime('now','-365 days')")
        await connection.execute("DELETE FROM qotd_answer_messages WHERE created_at < datetime('now','-365 days')")
        await connection.execute("DELETE FROM suggestions WHERE status != 'pending' AND created_at < datetime('now','-365 days')")
        await connection.commit()


async def database_health_check():
    """Return a compact, safe-to-display SQLite health report."""
    async with _connection() as connection:
        cursor = await connection.execute("PRAGMA integrity_check")
        integrity_rows = await cursor.fetchall()
        integrity = integrity_rows[0][0] if integrity_rows else "unknown"
        cursor = await connection.execute("PRAGMA journal_mode")
        journal_row = await cursor.fetchone()
        cursor = await connection.execute("SELECT COUNT(*) FROM qotd")
        qotd_count = (await cursor.fetchone())[0]
        cursor = await connection.execute("SELECT COUNT(*) FROM audit_logs")
        audit_count = (await cursor.fetchone())[0]
        cursor = await connection.execute("SELECT COUNT(*) FROM logs")
        log_count = (await cursor.fetchone())[0]
    return {
        "ok": str(integrity).lower() == "ok",
        "integrity": str(integrity),
        "journal_mode": journal_row[0] if journal_row else "unknown",
        "qotd_count": qotd_count,
        "audit_count": audit_count,
        "log_count": log_count,
        "database_path": str(DATABASE),
        "database_exists": Path(DATABASE).is_file(),
    }


async def backup_database(destination=None):
    """Create a consistent SQLite backup using SQLite's online backup API."""
    from datetime import datetime, timezone

    source_path = Path(DATABASE)
    if not source_path.exists():
        raise FileNotFoundError(f"Database does not exist: {source_path}")
    if destination is None:
        stamp = datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S")
        destination = source_path.with_name(f"{source_path.stem}-backup-{stamp}{source_path.suffix or '.db'}")
    destination_path = Path(destination)
    destination_path.parent.mkdir(parents=True, exist_ok=True)
    if source_path.resolve() == destination_path.resolve():
        raise ValueError("Backup destination must differ from the database path")
    async with aiosqlite.connect(str(source_path)) as source:
        async with aiosqlite.connect(str(destination_path)) as target:
            await source.backup(target)
    return str(destination_path)


async def create_rotating_backup(keep=7):
    """Create a daily backup and retain only the newest `keep` backup files."""
    from datetime import datetime, timezone

    source = Path(DATABASE)
    backup_dir = Path(BACKUP_DIR) if BACKUP_DIR else source.parent / "backups"
    backup_dir.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%d")
    destination = backup_dir / f"{source.stem}-backup-{stamp}{source.suffix or '.db'}"
    if not destination.exists():
        await backup_database(destination)
    backups = sorted(
        backup_dir.glob(f"{source.stem}-backup-*{source.suffix or '.db'}"),
        key=lambda item: item.name,
        reverse=True,
    )
    for old_backup in backups[max(1, int(keep)) :]:
        try:
            old_backup.unlink()
        except OSError:
            logger.exception("Could not remove old database backup: %s", old_backup)
    return str(destination)


async def get_database_backup_status():
    """Return the newest backup file and its age/size, if one exists."""
    source = Path(DATABASE)
    backup_dir = Path(BACKUP_DIR) if BACKUP_DIR else source.parent / "backups"
    candidates = list(backup_dir.glob(f"{source.stem}-backup-*{source.suffix or '.db'}")) if backup_dir.exists() else []
    if not candidates:
        return {"exists": False, "name": None, "size_bytes": 0}
    latest = max(candidates, key=lambda item: item.stat().st_mtime)
    result = {"exists": True, "name": latest.name, "size_bytes": latest.stat().st_size,
              "valid": False, "integrity": "not_checked"}
    if result["size_bytes"] <= 0:
        result["integrity"] = "empty_file"
        return result
    try:
        async with aiosqlite.connect(f"file:{latest.resolve()}?mode=ro", uri=True) as backup_db:
            cursor = await backup_db.execute("PRAGMA integrity_check")
            rows = await cursor.fetchall()
            integrity = rows[0][0] if rows else "unknown"
        result["integrity"] = str(integrity)
        result["valid"] = integrity == "ok"
    except Exception as exc:
        result["integrity"] = f"{type(exc).__name__}: {exc}"
    return result


async def get_qotd_thread_recovery_count(guild_id):
    async with _connection() as connection:
        cursor = await connection.execute(
            "SELECT COUNT(*) AS total FROM qotd WHERE guild_id = ? AND message_id IS NOT NULL AND thread_id IS NULL",
            (guild_id,),
        )
        row = await cursor.fetchone()
        return row["total"] or 0


async def claim_command_interaction(interaction_id, guild_id, command_name):
    """Atomically claim an interaction ID so a retried mutation cannot run twice."""
    async with _connection() as connection:
        cursor = await connection.execute(
            "INSERT OR IGNORE INTO processed_interactions (interaction_id, guild_id, command_name) VALUES (?, ?, ?)",
            (int(interaction_id), int(guild_id), str(command_name)),
        )
        await connection.commit()
        return cursor.rowcount == 1


# ---------------------------------------------------------------------------
# Global announcements (published to each configured server)
# ---------------------------------------------------------------------------

async def create_announcement(payload, created_by):
    import json
    async with _connection() as connection:
        cursor = await connection.execute(
            "INSERT INTO announcements (payload_json, created_by) VALUES (?, ?)",
            (json.dumps(payload, ensure_ascii=False), int(created_by)),
        )
        await connection.commit()
        return int(cursor.lastrowid)


async def update_announcement(announcement_id, payload):
    import json
    async with _connection() as connection:
        cursor = await connection.execute(
            "UPDATE announcements SET payload_json=?, updated_at=CURRENT_TIMESTAMP WHERE id=?",
            (json.dumps(payload, ensure_ascii=False), int(announcement_id)),
        )
        await connection.commit()
        return cursor.rowcount > 0


def _delivery_json(row):
    """Deliveries carry snowflake columns: always serialize them as strings."""
    item = dict(row)
    for key in ("guild_id", "channel_id", "message_id"):
        if item.get(key) is not None:
            item[key] = str(item[key])
    return item


async def get_announcement(announcement_id):
    import json
    async with _connection() as connection:
        cursor = await connection.execute("SELECT * FROM announcements WHERE id=?", (int(announcement_id),))
        row = await cursor.fetchone()
        if row is None:
            return None
        result = dict(row)
        result["payload"] = json.loads(result.pop("payload_json"))
        dc = await connection.execute(
            "SELECT guild_id, channel_id, message_id, status, error FROM announcement_deliveries WHERE announcement_id=? ORDER BY guild_id",
            (int(announcement_id),),
        )
        result["deliveries"] = [_delivery_json(x) for x in await dc.fetchall()]
        return result


async def list_announcements(limit=100):
    import json
    async with _connection() as connection:
        cursor = await connection.execute(
            "SELECT * FROM announcements ORDER BY id DESC LIMIT ?", (max(1, min(int(limit), 200)),)
        )
        rows = await cursor.fetchall()
        result = []
        for row in rows:
            item = dict(row)
            item["payload"] = json.loads(item.pop("payload_json"))
            dc = await connection.execute(
                "SELECT guild_id, channel_id, message_id, status, error FROM announcement_deliveries WHERE announcement_id=? ORDER BY guild_id",
                (item["id"],),
            )
            item["deliveries"] = [_delivery_json(x) for x in await dc.fetchall()]
            result.append(item)
        return result


async def upsert_announcement_delivery(announcement_id, guild_id, channel_id=None, message_id=None, status="pending", error=None):
    async with _connection() as connection:
        await connection.execute(
            "INSERT INTO announcement_deliveries (announcement_id,guild_id,channel_id,message_id,status,error,updated_at) VALUES (?,?,?,?,?,?,CURRENT_TIMESTAMP) "
            "ON CONFLICT(announcement_id,guild_id) DO UPDATE SET channel_id=excluded.channel_id,message_id=excluded.message_id,status=excluded.status,error=excluded.error,updated_at=CURRENT_TIMESTAMP",
            (int(announcement_id), int(guild_id), channel_id, message_id, status, error),
        )
        await connection.commit()


async def delete_announcement(announcement_id):
    async with _connection() as connection:
        await connection.execute("PRAGMA foreign_keys=ON")
        await connection.execute("DELETE FROM announcement_deliveries WHERE announcement_id=?", (int(announcement_id),))
        cursor = await connection.execute("DELETE FROM announcements WHERE id=?", (int(announcement_id),))
        await connection.commit()
        return cursor.rowcount > 0


async def get_global_logs(limit=50, offset=0, action=None):
    """Read normal activity logs across all guilds; never includes audit_logs."""
    conditions = []
    params = []
    if action and action != "all":
        conditions.append("LOWER(logs.action) = ?")
        params.append(str(action).lower())
    where = f"WHERE {' AND '.join(conditions)}" if conditions else ""
    async with _connection() as connection:
        cursor = await connection.execute(f"""
            SELECT logs.id, logs.guild_id, logs.action, logs.user_id,
                   logs.qotd_id, logs.details, logs.created_at,
                   qotd.question, qotd.language, qotd.qotd_number
            FROM logs
            LEFT JOIN qotd
              ON qotd.id = logs.qotd_id AND qotd.guild_id = logs.guild_id
            {where}
            ORDER BY logs.id DESC
            LIMIT ? OFFSET ?
        """, (*params, limit, offset))
        return await cursor.fetchall()


async def get_global_logs_count(action=None):
    conditions = []
    params = []
    if action and action != "all":
        conditions.append("LOWER(action) = ?")
        params.append(str(action).lower())
    where = f"WHERE {' AND '.join(conditions)}" if conditions else ""
    async with _connection() as connection:
        cursor = await connection.execute(f"SELECT COUNT(*) AS total FROM logs {where}", params)
        row = await cursor.fetchone()
        return row["total"] or 0


async def get_global_audit_logs(limit=50, offset=0, status=None):
    """Read detailed audit events across all guilds, separately from normal logs."""
    conditions = []
    params = []
    if status and status != "all":
        conditions.append("LOWER(status) = ?")
        params.append(str(status).lower())
    where = f"WHERE {' AND '.join(conditions)}" if conditions else ""
    async with _connection() as connection:
        cursor = await connection.execute(f"""
            SELECT id, guild_id, user_id, interaction_type, name, status,
                   channel_id, target_id, details, created_at
            FROM audit_logs {where}
            ORDER BY id DESC
            LIMIT ? OFFSET ?
        """, (*params, limit, offset))
        return await cursor.fetchall()


async def get_global_audit_logs_count(status=None):
    conditions = []
    params = []
    if status and status != "all":
        conditions.append("LOWER(status) = ?")
        params.append(str(status).lower())
    where = f"WHERE {' AND '.join(conditions)}" if conditions else ""
    async with _connection() as connection:
        cursor = await connection.execute(f"SELECT COUNT(*) AS total FROM audit_logs {where}", params)
        row = await cursor.fetchone()
        return row["total"] or 0


# ---------------------------------------------------------------------------
# Server data wipe (owner-only): drop ALL per-guild data except /setup config.
# Kept: settings (channel/roles/language), scheduled_qotd (publish schedule),
# qotd_categories (posting configuration) and audit_logs. The audit trail is
# untouchable under any circumstances: wipes never delete audit history.
# Everything else about the guild is erased: questions, answers, answer texts,
# suggestions, normal logs, counters, discovery listing, portal settings,
# announcement deliveries. Achievements stay GLOBAL per user (guild_id=0
# bucket) and are never touched.
# ---------------------------------------------------------------------------
_WIPE_GUILD_TABLES = (
    "qotd_answer_messages",
    "qotd_answers",
    "qotd",
    "suggestions",
    "logs",
    "processed_interactions",
    "counters",
    "server_discovery",
    "server_portal_settings",
    "announcement_deliveries",
)


# Tables whose rows are copied into the wipe trash before deletion. Logs and
# processed_interactions stay OUT of the trash: they are operational noise, and
# the audit trail is untouchable anyway.
_TRASHABLE_TABLES = (
    "qotd_answer_messages",
    "qotd_answers",
    "qotd",
    "suggestions",
    "counters",
    "server_discovery",
    "server_portal_settings",
    "announcement_deliveries",
)
_WIPE_TRASH_RETENTION_DAYS = 7


async def _ensure_wipe_trash(connection):
    await connection.execute("""
        CREATE TABLE IF NOT EXISTS wipe_trash (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            batch_id INTEGER NOT NULL,
            table_name TEXT NOT NULL,
            guild_id INTEGER NOT NULL,
            row_json TEXT NOT NULL,
            trashed_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
        )
    """)
    await connection.execute("CREATE INDEX IF NOT EXISTS idx_wipe_trash_batch ON wipe_trash(batch_id)")


async def wipe_guild_data(guild_id, batch_id=None):
    """Delete every per-guild row except /setup config. Returns {table: deleted}.

    Rows of the data tables are first copied into wipe_trash (7-day retention)
    so the bot owner can undo a wipe with /undo_wipe.
    """
    summary = {}
    guild_id = int(guild_id)
    import json
    if batch_id is None:
        async with _connection() as connection:
            await _ensure_wipe_trash(connection)
            cursor = await connection.execute("SELECT COALESCE(MAX(batch_id), 0) + 1 AS next FROM wipe_trash")
            row = await cursor.fetchone()
            batch_id = int(row["next"] or 1) if row else 1
    async with _connection() as connection:
        await _ensure_wipe_trash(connection)
        for table in _WIPE_GUILD_TABLES:
            if table in _TRASHABLE_TABLES:
                cursor = await connection.execute(f"SELECT * FROM {table} WHERE guild_id = ?", (guild_id,))
                rows = await cursor.fetchall()
                for row in rows:
                    await connection.execute(
                        "INSERT INTO wipe_trash(batch_id, table_name, guild_id, row_json) VALUES (?, ?, ?, ?)",
                        (batch_id, table, guild_id, json.dumps(dict(row), ensure_ascii=False)),
                    )
            cursor = await connection.execute(f"DELETE FROM {table} WHERE guild_id = ?", (guild_id,))
            summary[table] = cursor.rowcount if cursor.rowcount and cursor.rowcount > 0 else 0
        await connection.execute(
            "DELETE FROM wipe_trash WHERE trashed_at < datetime('now', ?)",
            (f"-{_WIPE_TRASH_RETENTION_DAYS} days",),
        )
        await connection.commit()
    logger.info("wipe_guild_data: guild %s wiped into batch %s: %s", guild_id, batch_id, summary)
    return summary


async def weekly_summary_candidates(week_key):
    """Guild ids with weekly_summary on that have not received this week's digest."""
    async with _connection() as connection:
        cursor = await connection.execute("""
            SELECT s.guild_id, COALESCE(w.last_sent, '') AS last_sent
            FROM settings s
            LEFT JOIN weekly_summary_state w ON w.guild_id = s.guild_id
            WHERE s.weekly_summary = 1 AND COALESCE(w.last_sent, '') != ?
        """, (week_key,))
        return [int(row["guild_id"]) for row in await cursor.fetchall()]


async def mark_weekly_summary_sent(guild_id, week_key):
    async with _connection() as connection:
        await connection.execute(
            "INSERT INTO weekly_summary_state(guild_id, last_sent, updated_at) VALUES (?, ?, CURRENT_TIMESTAMP)"
            " ON CONFLICT(guild_id) DO UPDATE SET last_sent=excluded.last_sent, updated_at=CURRENT_TIMESTAMP",
            (int(guild_id), week_key))
        await connection.commit()


async def weekly_summary_stats(guild_id):
    """QOTD/answers totals for the last 7 days + top-3 responders (user ids)."""
    async with _connection() as connection:
        connection.row_factory = aiosqlite.Row
        cur = await connection.execute(
            "SELECT COUNT(*) AS n FROM qotd WHERE guild_id=? AND created_at >= datetime('now', '-7 day')",
            (int(guild_id),))
        qotds = int((await cur.fetchone())["n"] or 0)
        cur = await connection.execute(
            "SELECT COUNT(*) AS n FROM qotd_answers WHERE guild_id=? AND created_at >= datetime('now', '-7 day')",
            (int(guild_id),))
        answers = int((await cur.fetchone())["n"] or 0)
        cur = await connection.execute(
            """SELECT user_id, COUNT(*) AS answers FROM qotd_answers
               WHERE guild_id=? AND created_at >= datetime('now', '-7 day')
                 AND user_id NOT IN (SELECT user_id FROM user_profile_settings WHERE leaderboard_opt_out=1)
               GROUP BY user_id ORDER BY answers DESC, user_id ASC LIMIT 3""",
            (int(guild_id),))
        top = [{"user_id": str(r["user_id"]), "answers": int(r["answers"])} for r in await cur.fetchall()]
        return {"qotds": qotds, "answers": answers, "top": top}


async def count_configured_guilds():
    """How many guilds have /setup configuration (shown in wipe confirmations)."""
    async with _connection() as connection:
        cursor = await connection.execute("SELECT COUNT(*) AS total FROM settings")
        row = await cursor.fetchone()
        return int(row["total"] or 0)


async def list_wipe_batches():
    """Undo candidates: one row per batch, newest first (7-day retention)."""
    async with _connection() as connection:
        await _ensure_wipe_trash(connection)
        cursor = await connection.execute("""
            SELECT batch_id, COUNT(*) AS rows_count,
                   COUNT(DISTINCT guild_id) AS guilds_count,
                   MIN(trashed_at) AS trashed_at
            FROM wipe_trash GROUP BY batch_id ORDER BY batch_id DESC LIMIT 20
        """)
        return [dict(row) for row in await cursor.fetchall()]


async def undo_wipe_batch(batch_id):
    """Restore a wiped batch. Returns {table: restored} or None if unknown."""
    import json
    batch_id = int(batch_id)
    async with _connection() as connection:
        await _ensure_wipe_trash(connection)
        cursor = await connection.execute("SELECT COUNT(*) AS total FROM wipe_trash WHERE batch_id = ?", (batch_id,))
        if int((await cursor.fetchone())["total"]) == 0:
            return None
        cursor = await connection.execute("SELECT table_name, row_json FROM wipe_trash WHERE batch_id = ? ORDER BY id", (batch_id,))
        rows = await cursor.fetchall()
        summary = {}
        for row in rows:
            table = row["table_name"]
            data = json.loads(row["row_json"])
            columns = ", ".join(data.keys())
            placeholders = ", ".join("?" for _ in data)
            await connection.execute(
                f"INSERT OR IGNORE INTO {table} ({columns}) VALUES ({placeholders})",
                tuple(data.values()),
            )
            summary[table] = summary.get(table, 0) + 1
        await connection.execute("DELETE FROM wipe_trash WHERE batch_id = ?", (batch_id,))
        await connection.commit()
    logger.info("undo_wipe_batch: batch %s restored: %s", batch_id, summary)
    return summary


async def wipe_all_guilds_data():
    """Wipe every configured guild (except /setup config). Returns totals."""
    async with _connection() as connection:
        cursor = await connection.execute("SELECT COALESCE(MAX(batch_id), 0) + 1 AS next FROM wipe_trash")
        row = await cursor.fetchone()
        batch_id = int(row["next"] or 1) if row else 1
        cursor = await connection.execute("SELECT guild_id FROM settings")
        guild_ids = [row[0] for row in await cursor.fetchall()]
    totals = {}
    for guild_id in guild_ids:
        summary = await wipe_guild_data(guild_id, batch_id=batch_id)
        for table, count in summary.items():
            totals[table] = totals.get(table, 0) + count
    # wipe_all_data is the TOTAL reset: even global achievements (the
    # guild_id=0 bucket) are erased, unlike /wipe_server_data which keeps them.
    import json as _json
    async with _connection() as connection:
        await _ensure_wipe_trash(connection)
        try:
            cursor = await connection.execute("SELECT * FROM user_achievements")
            rows = await cursor.fetchall()
            for row in rows:
                await connection.execute(
                    "INSERT INTO wipe_trash(batch_id, table_name, guild_id, row_json) VALUES (?, ?, ?, ?)",
                    (batch_id, "user_achievements", 0, _json.dumps(dict(row), ensure_ascii=False)),
                )
            cursor = await connection.execute("DELETE FROM user_achievements")
            totals["user_achievements"] = cursor.rowcount if cursor.rowcount and cursor.rowcount > 0 else 0
        except aiosqlite.OperationalError:
            # Table not created yet — no achievements to wipe.
            totals["user_achievements"] = 0
        await connection.commit()
    totals["guilds"] = len(guild_ids)
    totals["batch_id"] = batch_id
    logger.info("wipe_all_guilds_data: %s guilds wiped into batch %s (achievements included): %s", len(guild_ids), batch_id, totals)
    return totals
