# Copyright (c) 2026 Quello. All rights reserved.
import asyncio
from pathlib import Path

import database


def test_database_integrity_backup_and_idempotent_answers(tmp_path, monkeypatch):
    db_path = tmp_path / "test-qotd.db"
    monkeypatch.setattr(database, "DATABASE", str(db_path))

    async def scenario():
        await database.init_database()
        first_claim = await database.claim_command_interaction(999001, 123, "qotd")
        duplicate_claim = await database.claim_command_interaction(999001, 123, "qotd")
        assert first_claim is True
        assert duplicate_claim is False
        created = await database.create_qotd(123, 456, "Test question", "en", 1)
        assert created["id"]
        await database.update_qotd_message(created["id"], 789, 111)
        pending = await database.get_qotds_pending_thread_recovery(123)
        assert len(pending) == 1
        assert pending[0]["message_id"] == 111
        first = await database.record_qotd_answer(123, created["id"], 456, 222)
        second = await database.record_qotd_answer(123, created["id"], 456, 222)
        assert first is True
        assert second is False
        health = await database.database_health_check()
        assert health["ok"] is True
        backup = await database.backup_database(tmp_path / "backup.db")
        assert Path(backup).is_file()
        rotating = await database.create_rotating_backup(keep=2)
        assert Path(rotating).is_file()
        backup_status = await database.get_database_backup_status()
        assert backup_status["exists"] is True
        assert backup_status["valid"] is True

    asyncio.run(scenario())


def test_legacy_settings_migration_allows_optional_mention_role(tmp_path, monkeypatch):
    import sqlite3

    db_path = tmp_path / "legacy-qotd.db"
    with sqlite3.connect(db_path) as connection:
        connection.execute("""
            CREATE TABLE settings (
                guild_id INTEGER PRIMARY KEY,
                role_id INTEGER NOT NULL,
                allowed_role_id INTEGER NOT NULL,
                english_channel_id INTEGER,
                russian_channel_id INTEGER,
                bot_language TEXT NOT NULL DEFAULT 'en'
            )
        """)
        connection.execute(
            "INSERT INTO settings VALUES (?,?,?,?,?,?)",
            (123, 456, 789, 111, 222, "ru"),
        )
    monkeypatch.setattr(database, "DATABASE", str(db_path))

    async def scenario():
        await database.init_database()
        migrated = await database.get_settings(123)
        assert migrated["role_id"] == 456
        assert migrated["allowed_role_id"] == 789
        assert migrated["english_channel_id"] == 111
        assert migrated["russian_channel_id"] == 222
        assert migrated["qotd_channel_id"] == 222
        assert migrated["bot_language"] == "ru"
        await database.save_settings(
            guild_id=123, role_id=None, allowed_role_id=789,
            english_channel_id=111, russian_channel_id=222, bot_language="ru",
        )
        updated = await database.get_settings(123)
        assert updated["role_id"] is None
        assert updated["allowed_role_id"] == 789

    asyncio.run(scenario())


def test_deleted_thread_is_marked_for_recovery(tmp_path, monkeypatch):
    monkeypatch.setattr(database, "DATABASE", str(tmp_path / "threads.db"))

    async def scenario():
        await database.init_database()
        created = await database.create_qotd(123, 456, "Thread recovery", "en", 1)
        await database.update_qotd_message(created["id"], 789, 111)
        await database.update_qotd_thread_id(created["id"], 111)
        assert await database.get_qotd_thread_recovery_count(123) == 0
        assert await database.clear_qotd_thread_id(created["id"], 111) is True
        assert await database.clear_qotd_thread_id(created["id"], 111) is False
        assert await database.get_qotd_thread_recovery_count(123) == 1

    asyncio.run(scenario())


def test_audit_spool_id_is_idempotent(tmp_path, monkeypatch):
    monkeypatch.setattr(database, "DATABASE", str(tmp_path / "audit-idempotency.db"))

    async def scenario():
        await database.init_database()
        event = (123, 456, "slash_command", "diagnostics", "success", 789, "111", "ok", 9001)
        await database.add_audit_logs([event])
        await database.add_audit_logs([event])
        assert await database.get_audit_logs_count(123) == 1

    asyncio.run(scenario())


def test_setup_preserves_lock_and_maintenance_and_keeps_single_role(tmp_path, monkeypatch):
    monkeypatch.setattr(database, "DATABASE", str(tmp_path / "settings.db"))

    async def scenario():
        await database.init_database()
        await database.save_settings(
            guild_id=42, role_id=7, allowed_role_id=10,
            english_channel_id=100, russian_channel_id=200, bot_language="ru",
        )
        await database.set_server_qotd_state(42, lock_enabled=True, maintenance_enabled=True)
        await database.save_settings(
            guild_id=42, role_id=8, allowed_role_id=10,
            english_channel_id=101, russian_channel_id=201, bot_language="en",
        )
        settings = await database.get_settings(42)
        assert settings["lock_enabled"] == 1
        assert settings["maintenance_enabled"] == 1
        assert settings["allowed_role_ids"] == "[10]"

    asyncio.run(scenario())


def test_qotd_number_restarts_after_reset_without_deleting_history(tmp_path, monkeypatch):
    monkeypatch.setattr(database, "DATABASE", str(tmp_path / "numbers.db"))

    async def scenario():
        await database.init_database()
        first = await database.get_next_qotd_number(77, "en")
        row = await database.create_qotd(77, 5, "first", "en", first, suggested_by_id=99)
        assert row["number"] == 1
        await database.reset_qotd_counter(77, "en")
        # The publication quota is daily; move the prior record outside today
        # so this test isolates counter-reset behaviour.
        async with database._connection() as connection:
            await connection.execute("UPDATE qotd SET created_at=datetime('now','-1 day') WHERE id=?", (row["id"],))
            await connection.commit()
        second = await database.get_next_qotd_number(77, "en")
        assert second == 1
        second_row = await database.create_qotd(77, 5, "second", "en", second)
        saved = await database.get_qotd_by_id(77, row["id"])
        assert saved["suggested_by_id"] == 99
        assert saved["question"] == "first"
        assert second_row["number"] == 1
        history = await database.get_qotd_history(77, limit=10)
        assert len(history) == 2
        assert {item["question"] for item in history} == {"first", "second"}

    asyncio.run(scenario())


def test_answers_count_unique_people_per_qotd(tmp_path, monkeypatch):
    monkeypatch.setattr(database, "DATABASE", str(tmp_path / "answers.db"))

    async def scenario():
        await database.init_database()
        row = await database.create_qotd(88, 5, "question", "en", 1)
        assert await database.record_qotd_answer(88, row["id"], 10, 1001) is True
        assert await database.record_qotd_answer(88, row["id"], 10, 1002) is True
        assert await database.record_qotd_answer(88, row["id"], 11, 1003) is True
        board = await database.get_qotd_responder_leaderboard(88)
        assert len(board) == 2
        assert sum(item["answers"] for item in board) == 2
        assert await database.delete_qotd_answer_by_message(88, 1001) is True
        assert len(await database.get_qotd_responder_leaderboard(88)) == 2
        assert await database.delete_qotd_answer_by_message(88, 1002) is True
        assert len(await database.get_qotd_responder_leaderboard(88)) == 1

    asyncio.run(scenario())


def test_suggestion_review_and_personal_stats(tmp_path, monkeypatch):
    monkeypatch.setattr(database, "DATABASE", str(tmp_path / "suggestions.db"))

    async def scenario():
        await database.init_database()
        suggestion_id = await database.create_suggestion(99, 1234, "A community question?", "en")
        suggestion = await database.get_next_suggestion(99)
        assert suggestion["id"] == suggestion_id
        assert await database.claim_suggestion_review(99, suggestion_id, 55) is True
        assert await database.claim_suggestion_review(99, suggestion_id, 56) is False
        assert await database.finish_suggestion_review(99, suggestion_id, 55, "approved") is True
        assert await database.get_next_suggestion(99) is None

        qotd = await database.create_qotd(99, 1234, "Personal stats question", "en", 1)
        await database.record_qotd_answer(99, qotd["id"], 1234, 998877)
        stats = await database.get_member_qotd_stats(99, 1234)
        assert stats["answers"] == 1
        assert stats["created"] == 1
        assert stats["current_streak"] == 1
        weekly = await database.get_question_of_week(99)
        assert weekly["id"] == qotd["id"]
        assert weekly["responses"] == 1

    asyncio.run(scenario())


def test_update_settings_fields_changes_only_requested_columns(tmp_path, monkeypatch):
    monkeypatch.setattr(database, "DATABASE", str(tmp_path / "partial.db"))

    async def scenario():
        await database.init_database()
        assert await database.update_settings_fields(77, {"bot_language": "ru"}) is False
        await database.save_settings(
            guild_id=77, role_id=7, allowed_role_id=10,
            english_channel_id=100, russian_channel_id=200, bot_language="en",
        )
        await database.set_server_qotd_state(77, lock_enabled=True)
        assert await database.update_settings_fields(77, {"mention_here": True, "qotd_channel_id": None}) is True
        settings = await database.get_settings(77)
        assert settings["mention_here"] == 1
        assert settings["mention_everyone"] == 0
        assert settings["qotd_channel_id"] is None
        assert settings["russian_channel_id"] is None
        assert settings["english_channel_id"] is None
        assert settings["role_id"] == 7
        assert settings["bot_language"] == "en"
        assert settings["lock_enabled"] == 1
        await database.update_settings_fields(77, {"allowed_role_id": 55})
        settings = await database.get_settings(77)
        assert settings["allowed_role_id"] == 55
        assert settings["allowed_role_ids"] == "[55]"
        for bad in ({"allowed_role_id": None}, {"lock_enabled": 1}):
            try:
                await database.update_settings_fields(77, bad)
            except ValueError:
                pass
            else:
                raise AssertionError(f"{bad} should be rejected")

    asyncio.run(scenario())


def test_one_active_suggestion_per_member(tmp_path, monkeypatch):
    monkeypatch.setattr(database, "DATABASE", str(tmp_path / "limit.db"))

    async def scenario():
        await database.init_database()
        first = await database.create_suggestion(5, 111, "First idea?", "en")
        assert first
        assert await database.create_suggestion(5, 111, "Second idea?", "en") is None
        # Other members and other servers are not affected.
        assert await database.create_suggestion(5, 222, "Another member?", "ru")
        assert await database.create_suggestion(6, 111, "Other server?", "en")
        # Still blocked while the suggestion is being published.
        assert await database.claim_suggestion_review(5, first, 9) is True
        assert await database.create_suggestion(5, 111, "Third idea?", "en") is None
        # A rejected suggestion frees the slot, and so does a failed publish.
        assert await database.finish_suggestion_review(5, first, 9, "rejected") is True
        again = await database.create_suggestion(5, 111, "After rejection?", "en")
        assert again
        assert await database.claim_suggestion_review(5, again, 9) is True
        assert await database.finish_suggestion_review(5, again, 9, "approved") is True
        assert await database.create_suggestion(5, 111, "After approval?", "en")

    asyncio.run(scenario())


def test_withdraw_frees_the_slot_only_while_pending(tmp_path, monkeypatch):
    monkeypatch.setattr(database, "DATABASE", str(tmp_path / "withdraw.db"))

    async def scenario():
        await database.init_database()
        first = await database.create_suggestion(5, 111, "First idea here?", "en")
        active = await database.get_active_suggestion(5, 111)
        assert active["id"] == first and active["status"] == "pending"
        assert await database.get_active_suggestion(5, 222) is None
        assert await database.get_active_suggestion(6, 111) is None

        # Only the author can delete it, and only in their own server.
        assert await database.withdraw_suggestion(5, 222, first) is False
        assert await database.withdraw_suggestion(6, 111, first) is False
        assert await database.withdraw_suggestion(5, 111, first) is True
        assert await database.withdraw_suggestion(5, 111, first) is False
        assert await database.get_active_suggestion(5, 111) is None
        assert await database.get_next_suggestion(5) is None

        # The slot is free again.
        second = await database.create_suggestion(5, 111, "Second idea here?", "en")
        assert second and second != first

        # Once a moderator has claimed it, the author can no longer delete it.
        assert await database.claim_suggestion_review(5, second, 9) is True
        assert (await database.get_active_suggestion(5, 111))["status"] == "processing"
        assert await database.withdraw_suggestion(5, 111, second) is False
        assert await database.finish_suggestion_review(5, second, 9, "approved") is True
        assert await database.withdraw_suggestion(5, 111, second) is False

    asyncio.run(scenario())


def test_rejection_reason_is_stored_and_cleared_on_restore(tmp_path, monkeypatch):
    monkeypatch.setattr(database, "DATABASE", str(tmp_path / "reason.db"))

    async def scenario():
        await database.init_database()
        sid = await database.create_suggestion(5, 111, "Rejected idea here?", "en")
        assert await database.claim_suggestion_review(5, sid, 9) is True
        assert await database.finish_suggestion_review(
            5, sid, 9, "rejected", reason="Too similar to an earlier question"
        ) is True
        async with database._connection() as connection:
            cursor = await connection.execute(
                "SELECT status, reject_reason FROM suggestions WHERE id=?", (sid,)
            )
            row = await cursor.fetchone()
        assert row["status"] == "rejected"
        assert row["reject_reason"] == "Too similar to an earlier question"

        # A reason is only ever kept for a rejection.
        other = await database.create_suggestion(5, 222, "Approved idea here?", "en")
        assert await database.claim_suggestion_review(5, other, 9) is True
        assert await database.finish_suggestion_review(5, other, 9, "approved", reason="ignored") is True
        async with database._connection() as connection:
            cursor = await connection.execute(
                "SELECT reject_reason FROM suggestions WHERE id=?", (other,)
            )
            assert (await cursor.fetchone())["reject_reason"] is None

    asyncio.run(scenario())


def test_pending_queue_is_paginated_oldest_first(tmp_path, monkeypatch):
    monkeypatch.setattr(database, "DATABASE", str(tmp_path / "queue.db"))

    async def scenario():
        await database.init_database()
        assert await database.count_pending_suggestions(5) == 0
        assert await database.list_pending_suggestions(5, 1, 0) == []
        ids = [
            await database.create_suggestion(5, user, f"Question number {user}?", "en")
            for user in (11, 12, 13)
        ]
        await database.create_suggestion(6, 11, "Other server question?", "en")
        assert await database.count_pending_suggestions(5) == 3
        assert [r["id"] for r in await database.list_pending_suggestions(5, 1, 0)] == [ids[0]]
        assert [r["id"] for r in await database.list_pending_suggestions(5, 1, 2)] == [ids[2]]
        assert [r["id"] for r in await database.list_pending_suggestions(5, 2, 1)] == ids[1:]
        assert await database.list_pending_suggestions(5, 1, 3) == []
        # Suggestions being reviewed or withdrawn leave the queue.
        assert await database.claim_suggestion_review(5, ids[0], 9) is True
        assert await database.withdraw_suggestion(5, 12, ids[1]) is True
        assert await database.count_pending_suggestions(5) == 1
        assert [r["id"] for r in await database.list_pending_suggestions(5, 5, 0)] == [ids[2]]

    asyncio.run(scenario())


def test_suggestions_table_is_migrated_with_reject_reason(tmp_path, monkeypatch):
    import sqlite3

    db_path = tmp_path / "old.db"
    monkeypatch.setattr(database, "DATABASE", str(db_path))
    old = sqlite3.connect(db_path)
    old.execute("""
        CREATE TABLE suggestions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            guild_id INTEGER NOT NULL,
            user_id INTEGER NOT NULL,
            question TEXT NOT NULL,
            language TEXT NOT NULL DEFAULT 'en',
            status TEXT NOT NULL DEFAULT 'pending',
            reviewed_by INTEGER,
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
            reviewed_at TEXT
        )
    """)
    old.execute("INSERT INTO suggestions (guild_id,user_id,question) VALUES (5,111,'Old pending question?')")
    old.commit()
    old.close()

    async def scenario():
        await database.init_database()
        await database.init_database()  # running twice must stay harmless
        active = await database.get_active_suggestion(5, 111)
        assert active["question"] == "Old pending question?"
        assert await database.create_suggestion(5, 111, "Another question?", "en") is None
        assert await database.claim_suggestion_review(5, active["id"], 9) is True
        assert await database.finish_suggestion_review(5, active["id"], 9, "rejected", reason="Not a fit") is True

    asyncio.run(scenario())


def test_announcement_campaign_and_delivery_storage(tmp_path, monkeypatch):
    monkeypatch.setattr(database, "DATABASE", str(tmp_path / "announcements.db"))

    async def scenario():
        await database.init_database()
        campaign_id = await database.create_announcement({"title": "Release", "fields": []}, 12345)
        await database.upsert_announcement_delivery(campaign_id, 10, 20, 30, "sent")
        stored = await database.get_announcement(campaign_id)
        assert stored["payload"]["title"] == "Release"
        # Delivery snowflakes serialize as strings (Discord IDs exceed 2**53).
        assert stored["deliveries"][0]["message_id"] == "30"
        assert stored["deliveries"][0]["guild_id"] == "10"
        assert stored["deliveries"][0]["channel_id"] == "20"
        await database.update_announcement(campaign_id, {"title": "Updated"})
        listed = await database.list_announcements()
        assert listed[0]["payload"]["title"] == "Updated"
        assert await database.delete_announcement(campaign_id) is True
        assert await database.get_announcement(campaign_id) is None

    asyncio.run(scenario())


def test_weekly_summary_state_and_stats(tmp_path, monkeypatch):
    monkeypatch.setattr(database, "DATABASE", str(tmp_path / "weekly.db"))

    async def scenario():
        await database.init_database()
        G = 1254316337052909579
        U = 111111111111111111
        await database.save_settings(G, role_id=555, allowed_role_id=789, qotd_channel_id=222, bot_language="en")
        # Disabled by default; the dashboard PATCH is the only way it turns on.
        row = await database.get_settings(G)
        assert row["weekly_summary"] == 0
        await database.update_settings_fields(G, {"weekly_summary": 1, "weekly_summary_channel_id": 987654321987654321})
        row = await database.get_settings(G)
        assert row["weekly_summary"] == 1
        assert row["weekly_summary_channel_id"] == 987654321987654321

        # No data yet: nothing is a candidate until the flag is on AND the
        # week was not sent; stats return zeros safely.
        assert await database.weekly_summary_stats(G) == {"qotds": 0, "answers": 0, "top": []}
        candidates = await database.weekly_summary_candidates("2026-W52")
        assert G in candidates
        await database.mark_weekly_summary_sent(G, "2026-W52")
        assert G not in await database.weekly_summary_candidates("2026-W52")
        # A different week is still unsent.
        assert G in await database.weekly_summary_candidates("2027-W01")

    import asyncio
    asyncio.run(scenario())


def test_wipe_guild_data_keeps_setup_and_schedule(tmp_path, monkeypatch):
    monkeypatch.setattr(database, "DATABASE", str(tmp_path / "wipe.db"))

    async def scenario():
        await database.init_database()
        G, U = 1254316337052909579, 111111111111111111
        # /setup config + schedule + categories exist...
        await database.save_settings(G, role_id=555, allowed_role_id=789, qotd_channel_id=222, bot_language="ru")
        from scheduled_qotd import save_schedule, get_schedule
        await save_schedule(G, enabled=True, local_time="09:00")
        async with database._connection() as c:
            await c.execute(
                "INSERT OR IGNORE INTO qotd(id,guild_id,author_id,question,language,created_at,qotd_number,channel_id,message_id)"
                " VALUES (1,?,?,'Q?','en',CURRENT_TIMESTAMP,1,222,333)", (G, U))
            await c.execute(
                "INSERT OR REPLACE INTO qotd_answer_messages(guild_id,qotd_id,user_id,message_id,content) VALUES (?,?,?,?,?)",
                (G, 1, U, 999, "answer text"))
            await c.commit()
        await database.create_suggestion(G, U, "A question?", "en")
        await database.add_log(G, action="publish", user_id=U, details="x")
        # The audit trail must survive every wipe (row inserted directly —
        # record_event lives in the audit spool module, not database.py).
        async with database._connection() as c:
            await c.execute(
                "INSERT INTO audit_logs(guild_id,user_id,interaction_type,name,status,created_at)"
                " VALUES (?,?,?,?,?,CURRENT_TIMESTAMP)", (G, U, "command", "pre_wipe", "success"))
            await c.commit()

        summary = await database.wipe_guild_data(G)
        assert summary["qotd"] == 1 and summary["qotd_answer_messages"] == 1
        assert summary["suggestions"] == 1 and summary["logs"] == 1
        assert "audit_logs" not in summary

        # ...and survives the wipe.
        assert await database.get_settings(G) is not None
        assert (await get_schedule(G))["local_time"] == "09:00"
        async with database._connection() as c:
            for table in ("qotd", "qotd_answer_messages", "suggestions", "logs",
                          "counters", "server_discovery", "server_portal_settings"):
                cur = await c.execute(f"SELECT COUNT(*) AS n FROM {table} WHERE guild_id=?", (G,))
                assert (await cur.fetchone())["n"] == 0, table
            cur = await c.execute("SELECT COUNT(*) AS n FROM audit_logs WHERE guild_id=?", (G,))
            # Audit logs are untouchable: the pre-wipe row is still there.
            assert (await cur.fetchone())["n"] == 1
        # Trash: the pre-wipe rows are recoverable for 7 days.
        batches = await database.list_wipe_batches()
        assert batches and batches[0]["rows_count"] > 0
        restored = await database.undo_wipe_batch(batches[0]["batch_id"])
        assert restored["qotd"] == 1 and restored["qotd_answer_messages"] == 1
        async with database._connection() as c:
            cur = await c.execute("SELECT COUNT(*) AS n FROM qotd WHERE guild_id=?", (G,))
            assert (await cur.fetchone())["n"] == 1
        # Undo consumes the batch: a second undo finds nothing.
        assert await database.undo_wipe_batch(batches[0]["batch_id"]) is None
        # Wipe-all reports the same result set across every configured guild.
        totals = await database.wipe_all_guilds_data()
        assert totals["guilds"] >= 1
        assert await database.count_configured_guilds() >= 1

    asyncio.run(scenario())


def test_dashboard_sessions_can_be_ended_one_by_one_or_per_user(tmp_path, monkeypatch):
    monkeypatch.setattr(database, "DATABASE", str(tmp_path / "sessions.db"))

    async def scenario():
        await database.init_database()
        import time as _time
        now = int(_time.time())
        for sid, uid in (("s1", "42"), ("s2", "42"), ("s3", "7")):
            await database.upsert_dashboard_session(
                {"sid": sid, "uid": uid, "name": f"user{uid}", "avatar": None, "created_at": now, "expires_at": now + 1000}
            )
        assert await database.dashboard_session_is_active("s1")
        assert await database.revoke_dashboard_session("s1") is True
        assert await database.revoke_dashboard_session("s1") is False  # already ended
        assert not await database.dashboard_session_is_active("s1")
        assert await database.dashboard_session_is_active("s2")  # same user, other login
        assert await database.revoke_dashboard_sessions_for_user("42") == 1
        assert not await database.dashboard_session_is_active("s2")
        assert await database.dashboard_session_is_active("s3")
        assert await database.revoke_dashboard_sessions_for_user("42") == 0
        assert [row["sid"] for row in await database.list_dashboard_sessions()] == ["s3"]

    asyncio.run(scenario())


def test_five_language_counters_and_stats(tmp_path, monkeypatch):
    monkeypatch.setattr(database, "DATABASE", str(tmp_path / "five-languages.db"))

    async def scenario():
        await database.init_database()
        languages = ("en", "ru", "de", "fr", "it")
        for language in languages:
            # Every language counts its own questions and starts at 1.
            assert await database.get_next_qotd_number(77, language) == 1
            await database.create_qotd(77, 10, f"Question {language}", language, 1)
            async with database._connection() as connection:
                await connection.execute("UPDATE qotd SET created_at=datetime('now','-1 day') WHERE guild_id=77")
                await connection.commit()
        # The same language continues its own sequence.
        assert await database.get_next_qotd_number(77, "ru") == 2
        # A reset with a language touches that language only.
        await database.reset_qotd_counter(77, "de")
        assert await database.get_next_qotd_number(77, "de") == 1
        assert await database.get_next_qotd_number(77, "it") == 2
        # Without a language every counter starts again.
        await database.reset_qotd_counter(77)
        assert [await database.get_next_qotd_number(77, language) for language in languages] == [1, 1, 1, 1, 1]
        stats = await database.get_qotd_stats(77)
        assert [stats[key] for key in ("english", "russian", "german", "french", "italian")] == [1, 1, 1, 1, 1]

    asyncio.run(scenario())


def test_legacy_language_counters_are_kept_and_continue_per_language(tmp_path, monkeypatch):
    import asyncio
    import sqlite3

    db_path = tmp_path / "legacy-language-counters.db"
    with sqlite3.connect(db_path) as connection:
        connection.execute("""CREATE TABLE counters (
            guild_id INTEGER PRIMARY KEY, en_count INTEGER NOT NULL DEFAULT 0,
            ru_count INTEGER NOT NULL DEFAULT 0, de_count INTEGER NOT NULL DEFAULT 0,
            fr_count INTEGER NOT NULL DEFAULT 0, it_count INTEGER NOT NULL DEFAULT 0
        )""")
        connection.execute("INSERT INTO counters VALUES (321, 4, 3, 0, 0, 0)")
        connection.execute("""CREATE TABLE qotd (
            id INTEGER PRIMARY KEY AUTOINCREMENT, guild_id INTEGER NOT NULL,
            author_id INTEGER NOT NULL, question TEXT NOT NULL, language TEXT NOT NULL,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP, qotd_number INTEGER
        )""")
        connection.executemany(
            "INSERT INTO qotd (guild_id, author_id, question, language, qotd_number) VALUES (321, 1, ?, ?, ?)",
            [(f"Old {i}", "en" if i % 2 else "ru", i) for i in range(1, 9)],
        )
    monkeypatch.setattr(database, "DATABASE", str(db_path))

    async def scenario():
        await database.init_database()
        async with database._connection() as connection:
            cursor = await connection.execute(
                "SELECT en_count, ru_count, de_count, fr_count, it_count FROM counters WHERE guild_id=321"
            )
            # The stored counters survive. They can be lower than the numbers in
            # the history after an intentional reset that kept the old questions.
            assert tuple(await cursor.fetchone()) == (4, 3, 0, 0, 0)
        # Each language continues its own sequence.
        assert await database.get_next_qotd_number(321, "en") == 5
        assert await database.get_next_qotd_number(321, "ru") == 4
        assert await database.get_next_qotd_number(321, "fr") == 1

    asyncio.run(scenario())


def test_legacy_single_counter_migrates_to_five_language_schema(tmp_path, monkeypatch):
    import sqlite3

    db_path = tmp_path / "legacy-counters.db"
    with sqlite3.connect(db_path) as connection:
        connection.execute("CREATE TABLE counters (guild_id INTEGER PRIMARY KEY, count INTEGER NOT NULL DEFAULT 0)")
        connection.execute("INSERT INTO counters (guild_id, count) VALUES (123, 9)")
    monkeypatch.setattr(database, "DATABASE", str(db_path))

    async def scenario():
        await database.init_database()
        async with database._connection() as connection:
            cursor = await connection.execute("PRAGMA table_info(counters)")
            columns = {row["name"] for row in await cursor.fetchall()}
            assert {"en_count", "ru_count", "de_count", "fr_count", "it_count"} <= columns
            cursor = await connection.execute("SELECT * FROM counters WHERE guild_id = 123")
            row = await cursor.fetchone()
            assert row["en_count"] == 9
            assert row["de_count"] == row["fr_count"] == row["it_count"] == 0

    asyncio.run(scenario())


def test_legacy_unique_qotd_number_index_is_migrated_for_counter_resets(tmp_path, monkeypatch):
    db_path = tmp_path / "legacy-qotd-number-index.db"
    monkeypatch.setattr(database, "DATABASE", str(db_path))

    async def scenario():
        await database.init_database()
        async with database._connection() as connection:
            await connection.execute("DROP INDEX IF EXISTS idx_qotd_guild_lang_number")
            await connection.execute("""
                CREATE UNIQUE INDEX idx_qotd_guild_lang_number
                ON qotd(guild_id, language, qotd_number)
            """)
            await connection.commit()

        # Startup migration must convert the old unique index to a normal one.
        await database.init_database()
        async with database._connection() as connection:
            cursor = await connection.execute("PRAGMA index_list(qotd)")
            indexes = {row["name"]: row["unique"] for row in await cursor.fetchall()}
        assert indexes["idx_qotd_guild_lang_number"] == 0

        first_number = await database.get_next_qotd_number(90210, "en")
        first_row = await database.create_qotd(90210, 1, "first", "en", first_number)
        await database.reset_qotd_counter(90210, "en")
        async with database._connection() as connection:
            await connection.execute("UPDATE qotd SET created_at=datetime('now','-1 day') WHERE id=?", (first_row["id"],))
            await connection.commit()
        second_number = await database.get_next_qotd_number(90210, "en")
        assert second_number == 1
        second = await database.create_qotd(90210, 1, "second", "en", second_number)
        assert second["number"] == 1
        assert len(await database.get_qotd_history(90210, limit=10)) == 2

    import asyncio
    asyncio.run(scenario())


def test_global_logs_keep_normal_and_audit_records_separate(tmp_path, monkeypatch):
    import asyncio

    monkeypatch.setattr(database, "DATABASE", str(tmp_path / "global-logs.db"))

    async def scenario():
        await database.init_database()
        qotd = await database.create_qotd(111, 222, "Global test question", "en", 1)
        await database.add_log(111, "create", 222, qotd_id=qotd["id"], details="created")
        await database.add_audit_logs([
            (111, 222, "slash_command", "qotd", "success", 333, None, "audit only")
        ])

        normal = await database.get_global_logs(limit=10, offset=0)
        audit = await database.get_global_audit_logs(limit=10, offset=0)
        assert len(normal) == 1
        assert normal[0]["action"] == "create"
        assert len(audit) == 1
        assert audit[0]["name"] == "qotd"
        assert await database.get_global_logs_count() == 1
        assert await database.get_global_audit_logs_count() == 1

    asyncio.run(scenario())


def test_create_qotd_numbers_each_language_separately(tmp_path, monkeypatch):
    monkeypatch.setattr(database, "DATABASE", str(tmp_path / "per-language-stats.db"))

    async def scenario():
        await database.init_database()

        async def publish(author_id, question, language):
            row = await database.create_qotd(707, author_id, question, language)
            # A server may publish one question per day: move the row back so
            # that the next one is accepted.
            async with database._connection() as connection:
                await connection.execute("UPDATE qotd SET created_at=datetime('now','-1 day') WHERE id=?", (row["id"],))
                await connection.commit()
            return row

        first = await publish(1, "English question?", "en")
        second = await publish(2, "Russian question?", "ru")
        third = await publish(1, "Another English question?", "en")
        stats = await database.get_qotd_stats(707)

        # A question without a number continues the sequence of its own language.
        assert first["number"] == 1
        assert second["number"] == 1
        assert third["number"] == 2
        assert stats["total"] == 3
        assert stats["english"] == 2
        assert stats["russian"] == 1

    asyncio.run(scenario())


def test_qotd_stats_reports_the_current_number_of_each_language(tmp_path, monkeypatch):
    monkeypatch.setattr(database, "DATABASE", str(tmp_path / "current-numbers.db"))

    async def scenario():
        await database.init_database()

        async def current_numbers():
            stats = await database.get_qotd_stats(555)
            return [stats[key] for key in (
                "current_english", "current_russian", "current_german", "current_french", "current_italian"
            )]

        # A server without a counter row reports zero for every language.
        assert await current_numbers() == [0, 0, 0, 0, 0]
        await database.get_next_qotd_number(555, "en")
        await database.get_next_qotd_number(555, "en")
        await database.get_next_qotd_number(555, "ru")
        assert await current_numbers() == [2, 1, 0, 0, 0]
        # A reset shows on its language only.
        await database.reset_qotd_counter(555, "en")
        assert await current_numbers() == [0, 1, 0, 0, 0]

    asyncio.run(scenario())


def test_global_leaderboards_aggregate_across_servers_and_use_answer_dates(tmp_path, monkeypatch):
    from datetime import datetime, timedelta, timezone

    monkeypatch.setattr(database, "DATABASE", str(tmp_path / "global-leaderboard.db"))

    async def scenario():
        await database.init_database()
        first = await database.create_qotd(101, 5001, "First global question", "en", 1)
        second = await database.create_qotd(202, 5001, "Second global question", "en", 1)
        async with database._connection() as connection:
            await connection.execute("UPDATE qotd SET created_at=datetime('now','-1 day') WHERE id=?", (second["id"],))
            await connection.commit()
        third = await database.create_qotd(202, 5002, "Third global question", "en", 2)

        await database.record_qotd_answer(101, first["id"], 7001, 81001)
        await database.record_qotd_answer(202, second["id"], 7001, 81002)
        await database.record_qotd_answer(202, third["id"], 7002, 81003)

        today = datetime.now(timezone.utc).date()
        yesterday = today - timedelta(days=1)
        two_days_ago = today - timedelta(days=2)
        async with database._connection() as connection:
            await connection.execute(
                "UPDATE qotd_answers SET created_at=? WHERE message_id=?",
                (f"{today.isoformat()} 12:00:00", 81001),
            )
            await connection.execute(
                "UPDATE qotd_answers SET created_at=? WHERE message_id=?",
                (f"{yesterday.isoformat()} 12:00:00", 81002),
            )
            await connection.execute(
                "UPDATE qotd_answers SET created_at=? WHERE message_id=?",
                (f"{two_days_ago.isoformat()} 12:00:00", 81003),
            )
            await connection.commit()

        creators = await database.get_global_qotd_creator_leaderboard()
        responders = await database.get_global_qotd_responder_leaderboard()
        streaks = await database.get_global_qotd_streak_leaderboard()

        assert creators[0]["author_id"] == 5001
        assert creators[0]["questions"] == 2
        assert responders[0]["user_id"] == 7001
        assert responders[0]["answers"] == 2
        assert streaks[0]["user_id"] == 7001
        assert streaks[0]["streak"] == 2

    asyncio.run(scenario())


def test_daily_qotd_limit_is_per_server_utc_and_atomic(tmp_path, monkeypatch):
    monkeypatch.setattr(database, "DATABASE", str(tmp_path / "server-daily-limit.db"))

    async def scenario():
        await database.init_database()
        first = await database.create_qotd(7001, 100, "First member", "en")
        assert first["id"]
        try:
            await database.create_qotd(7001, 200, "Second member", "en")
        except database.DailyQotdLimitError:
            pass
        else:
            raise AssertionError("A second member must share the server's daily quota")

        # A different server has an independent quota, even for the same author.
        other_server = await database.create_qotd(7002, 100, "Other server", "en")
        assert other_server["id"]

        # Simulate UTC midnight by moving the first server's record to yesterday.
        async with database._connection() as connection:
            await connection.execute("UPDATE qotd SET created_at=datetime('now','-1 day') WHERE id=?", (first["id"],))
            await connection.commit()
        after_midnight = await database.create_qotd(7001, 200, "After UTC midnight", "en")
        assert after_midnight["id"]

        # Simultaneous requests from different members: exactly one insert wins.
        import asyncio
        async def attempt(author_id):
            try:
                await database.create_qotd(7003, author_id, f"Concurrent {author_id}", "en")
                return True
            except database.DailyQotdLimitError:
                return False
        results = await asyncio.gather(attempt(301), attempt(302), attempt(303))
        assert sum(results) == 1, results

    asyncio.run(scenario())
