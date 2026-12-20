# Copyright (c) 2026 Quello. All rights reserved.
import asyncio

import audit


def test_audit_spool_persists_until_main_database_accepts(tmp_path, monkeypatch):
    monkeypatch.setattr(audit, "DATABASE", str(tmp_path / "main.db"))
    audit._sequence_seeded = False
    stored = []
    attempts = {"count": 0}

    async def fake_add_audit_logs(rows):
        attempts["count"] += 1
        if attempts["count"] == 1:
            raise OSError("temporary database outage")
        stored.extend(rows)

    monkeypatch.setattr(audit, "add_audit_logs", fake_add_audit_logs)
    audit._enqueue(123, 456, "slash_command", "test", "success", 789, 999, "durable")
    assert audit.get_audit_worker_status()["pending"] == 1

    async def scenario():
        audit.start_audit_worker()
        assert await audit.flush_audit_queue(timeout=8) is True
        status = audit.get_audit_worker_status()
        assert status["pending"] == 0
        assert status["worker_running"] is True
        assert stored and stored[0][0] == 123
        await audit.stop_audit_worker()

    asyncio.run(scenario())


def test_spool_recreation_seeds_ids_above_main_audit_log(tmp_path, monkeypatch):
    import sqlite3
    from pathlib import Path

    main_db = tmp_path / "main.db"
    with sqlite3.connect(main_db) as connection:
        connection.execute("CREATE TABLE audit_logs (spool_id INTEGER UNIQUE)")
        connection.execute("INSERT INTO audit_logs(spool_id) VALUES (500)")
    monkeypatch.setattr(audit, "DATABASE", str(main_db))
    audit._sequence_seeded = False

    audit._enqueue(123, 456, "slash_command", "before_recreate", "success")
    spool = Path(audit._spool_path())
    for suffix in ("", "-wal", "-shm"):
        candidate = Path(str(spool) + suffix)
        if candidate.exists():
            candidate.unlink()

    audit._enqueue(123, 456, "slash_command", "after_recreate", "success")
    audit._seed_spool_sequence()
    rows = audit._read_batch()
    assert rows
    assert rows[0][0] > 500
