# Copyright (c) 2026 Quello. All rights reserved.
"""Durable audit-event spool and asynchronous SQLite writer.

Events are first committed to a small local SQLite spool. They therefore
survive bot restarts and temporary outages of the main database.
"""
import asyncio
import logging
import sqlite3
import threading
from contextlib import contextmanager
from pathlib import Path
from typing import Any

from config import DATABASE, BACKUP_DIR
from database import add_audit_logs

logger = logging.getLogger(__name__)
_BATCH_SIZE = 50
_POLL_INTERVAL = 1.0
_STOP_TIMEOUT = 15.0
_MAX_DETAILS_LENGTH = 1000
_flusher_task = None
_seed_task = None
_sequence_seeded = False
_seeded_spool_identity = None
_sequence_seed_lock = threading.Lock()
_last_error = None


def _spool_path():
    db_path = Path(DATABASE)
    return db_path.with_name(f"{db_path.stem}.audit-spool.sqlite3")


def _spool_connection():
    path = _spool_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(str(path), timeout=10)
    connection.execute("PRAGMA journal_mode=WAL")
    connection.execute("PRAGMA synchronous=FULL")
    connection.execute("""
        CREATE TABLE IF NOT EXISTS pending_audit (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            guild_id INTEGER NOT NULL,
            user_id INTEGER,
            interaction_type TEXT NOT NULL,
            name TEXT NOT NULL,
            status TEXT NOT NULL,
            channel_id INTEGER,
            target_id TEXT,
            details TEXT,
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
        )
    """)
    return connection


@contextmanager
def _spool_db():
    connection = _spool_connection()
    try:
        yield connection
        connection.commit()
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()



def _seed_spool_sequence():
    """Prevent spool ID reuse if the local spool file was recreated."""
    with _spool_db() as spool:
        current = spool.execute("SELECT COALESCE(MAX(id),0) FROM pending_audit").fetchone()[0]
        sequence = spool.execute("SELECT seq FROM sqlite_sequence WHERE name='pending_audit'").fetchone()
        main_path = Path(DATABASE)
        if main_path.exists():
            main = sqlite3.connect(str(main_path), timeout=10)
            try:
                row = main.execute(
                    "SELECT COALESCE(MAX(spool_id),0) FROM audit_logs"
                ).fetchone()
                main_max = int(row[0] or 0)
            finally:
                main.close()
        else:
            main_max = 0
        target = max(int(current or 0), main_max, int(sequence[0]) if sequence else 0)
        spool.execute("DELETE FROM sqlite_sequence WHERE name='pending_audit'")
        spool.execute("INSERT INTO sqlite_sequence(name,seq) VALUES('pending_audit',?)", (target,))


def _ensure_spool_sequence_seeded():
    global _sequence_seeded, _seeded_spool_identity
    path = _spool_path()
    identity = None
    try:
        stat = path.stat()
        identity = (stat.st_dev, stat.st_ino)
    except FileNotFoundError:
        pass
    if _sequence_seeded and identity is not None and identity == _seeded_spool_identity:
        return
    with _sequence_seed_lock:
        path = _spool_path()
        try:
            stat = path.stat()
            identity = (stat.st_dev, stat.st_ino)
        except FileNotFoundError:
            identity = None
        if not _sequence_seeded or identity is None or identity != _seeded_spool_identity:
            _seed_spool_sequence()
            stat = path.stat()
            _seeded_spool_identity = (stat.st_dev, stat.st_ino)
            _sequence_seeded = True


def backup_audit_spool(destination=None):
    """Create a consistent backup of queued audit events, including unflushed rows."""
    import datetime
    source_path = _spool_path()
    if not source_path.exists():
        return None
    if destination is None:
        backup_dir = Path(BACKUP_DIR) if BACKUP_DIR else source_path.parent / "backups"
        backup_dir.mkdir(parents=True, exist_ok=True)
        stamp = datetime.datetime.now(datetime.timezone.utc).strftime("%Y%m%d")
        destination = backup_dir / f"{source_path.stem}-backup-{stamp}.sqlite3"
    destination = Path(destination)
    destination.parent.mkdir(parents=True, exist_ok=True)
    if source_path.resolve() == destination.resolve():
        raise ValueError("Audit spool backup destination must differ from source")
    with sqlite3.connect(str(source_path), timeout=10) as source:
        with sqlite3.connect(str(destination), timeout=10) as target:
            source.backup(target)
    candidates = sorted(
        destination.parent.glob(f"{source_path.stem}-backup-*.sqlite3"),
        key=lambda item: item.name,
        reverse=True,
    )
    for old_backup in candidates[7:]:
        try:
            old_backup.unlink()
        except OSError:
            logger.exception("Could not rotate old audit spool backup: %s", old_backup)
    return str(destination)


def _guild_id(inter):
    return getattr(getattr(inter, "guild", None), "id", None)


def _user_id(inter):
    return getattr(getattr(inter, "author", None), "id", None)


def _channel_id(inter):
    return getattr(getattr(inter, "channel", None), "id", None)


def _clean_details(details: Any):
    if details is None:
        return None
    value = str(details).strip()
    if not value:
        return None
    return value if len(value) <= _MAX_DETAILS_LENGTH else value[:_MAX_DETAILS_LENGTH - 3] + "..."


def _enqueue(guild_id, user_id, interaction_type, name, status="attempt",
             channel_id=None, target_id=None, details=None):
    global _last_error
    if guild_id is None:
        return True
    row = (
        int(guild_id), int(user_id) if user_id is not None else None,
        str(interaction_type), str(name), str(status),
        int(channel_id) if channel_id is not None else None,
        str(target_id) if target_id is not None else None,
        _clean_details(details),
    )
    try:
        _ensure_spool_sequence_seeded()
        # This is a short local transaction with FULL synchronous durability.
        # It intentionally happens before returning so a process crash cannot
        # silently discard an event that was only held in RAM.
        with _spool_db() as connection:
            connection.execute("""
                INSERT INTO pending_audit
                (guild_id,user_id,interaction_type,name,status,channel_id,target_id,details)
                VALUES (?,?,?,?,?,?,?,?)
            """, row)
        _last_error = None
        return True
    except Exception as exc:
        _last_error = f"spool write failed: {type(exc).__name__}: {exc}"
        logger.exception("Could not persist audit event | guild=%s | name=%s", guild_id, name)
        return False


def _read_batch():
    with _spool_db() as connection:
        rows = connection.execute("""
            SELECT id,guild_id,user_id,interaction_type,name,status,channel_id,target_id,details
            FROM pending_audit ORDER BY id LIMIT ?
        """, (_BATCH_SIZE,)).fetchall()
    return rows


def _delete_batch(ids):
    if not ids:
        return
    with _spool_db() as connection:
        connection.executemany("DELETE FROM pending_audit WHERE id = ?", [(item,) for item in ids])


def _pending_count():
    with _spool_db() as connection:
        return int(connection.execute("SELECT COUNT(*) FROM pending_audit").fetchone()[0])


def get_audit_worker_status():
    """Synchronous snapshot used by diagnostics."""
    try:
        pending = _pending_count()
        spool_ok = True
        spool_error = None
    except Exception as exc:
        pending = -1
        spool_ok = False
        spool_error = f"{type(exc).__name__}: {exc}"
    running = ((_flusher_task is not None and not _flusher_task.done())
               or (_seed_task is not None and not _seed_task.done()))
    return {
        "worker_running": running,
        "pending": pending,
        "spool_ok": spool_ok,
        "last_error": _last_error or spool_error,
    }


async def get_audit_worker_status_async():
    """Non-blocking status snapshot for commands running on the event loop."""
    try:
        pending = await asyncio.to_thread(_pending_count)
        spool_ok = True
        spool_error = None
    except Exception as exc:
        pending = -1
        spool_ok = False
        spool_error = f"{type(exc).__name__}: {exc}"
    running = ((_flusher_task is not None and not _flusher_task.done())
               or (_seed_task is not None and not _seed_task.done()))
    return {
        "worker_running": running,
        "pending": pending,
        "spool_ok": spool_ok,
        "last_error": _last_error or spool_error,
    }


def start_audit_worker():
    global _seed_task
    worker_running = _flusher_task is not None and not _flusher_task.done()
    seed_running = _seed_task is not None and not _seed_task.done()
    if not worker_running and not seed_running:
        # Sequence seeding runs off-loop; the spool remains durable across restarts.
        _seed_task = asyncio.create_task(_seed_before_start(), name="quello-audit-seed")
        logger.info("Durable audit worker initialization scheduled")


async def _seed_before_start():
    """Initialize the durable spool with retry; never leave auditing disabled."""
    global _flusher_task, _seed_task, _last_error
    backoff = 1.0
    try:
        while True:
            try:
                await asyncio.to_thread(_ensure_spool_sequence_seeded)
                if _flusher_task is None or _flusher_task.done():
                    _flusher_task = asyncio.create_task(
                        _flush_loop(), name="quello-audit-writer"
                    )
                    logger.info("Durable audit worker started")
                _last_error = None
                return
            except asyncio.CancelledError:
                raise
            except Exception as exc:
                _last_error = f"audit spool initialization failed: {type(exc).__name__}: {exc}"
                logger.exception("Could not initialize durable audit spool; retrying")
                await asyncio.sleep(backoff)
                backoff = min(backoff * 2, 60.0)
    finally:
        _seed_task = None


async def flush_audit_queue(timeout=10.0):
    """Wait for durable pending events to reach the main audit table."""
    deadline = asyncio.get_running_loop().time() + timeout
    while asyncio.get_running_loop().time() < deadline:
        try:
            if await asyncio.to_thread(_pending_count) == 0:
                return True
        except Exception:
            logger.exception("Could not inspect durable audit spool")
            return False
        await asyncio.sleep(0.1)
    status = await get_audit_worker_status_async()
    logger.warning("Audit flush timed out | pending=%s", status["pending"])
    return False


async def stop_audit_worker():
    global _flusher_task, _seed_task
    seed_task = _seed_task
    if seed_task is not None and not seed_task.done():
        seed_task.cancel()
        try:
            await seed_task
        except asyncio.CancelledError:
            pass
    task = _flusher_task
    if task is None:
        return
    try:
        await flush_audit_queue(timeout=_STOP_TIMEOUT)
    finally:
        task.cancel()
        try:
            await task
        except asyncio.CancelledError:
            pass
        _flusher_task = None


async def _flush_loop():
    global _last_error
    backoff = 1.0
    while True:
        try:
            rows = await asyncio.to_thread(_read_batch)
            if not rows:
                await asyncio.sleep(_POLL_INTERVAL)
                continue
            ids = [row[0] for row in rows]
            payload = [tuple(row[1:]) + (row[0],) for row in rows]
            await add_audit_logs(payload)
            await asyncio.to_thread(_delete_batch, ids)
            _last_error = None
            backoff = 1.0
        except asyncio.CancelledError:
            # Pending events remain on disk and will be retried after restart.
            raise
        except Exception as exc:
            _last_error = f"{type(exc).__name__}: {exc}"
            logger.exception("Durable audit batch write failed; retaining events for retry")
            await asyncio.sleep(backoff)
            backoff = min(backoff * 2, 60.0)


async def _persist_event_with_retry(*args):
    """Retry transient spool failures without blocking the Discord event loop."""
    delays = (0.0, 0.1, 0.5)
    for attempt, delay in enumerate(delays, start=1):
        if delay:
            await asyncio.sleep(delay)
        stored = await asyncio.to_thread(_enqueue, *args)
        if stored:
            return True
        logger.error(
            "Audit event could not be persisted after attempt %s/%s; "
            "the audit spool/database may be unavailable",
            attempt, len(delays),
        )
    return False


async def record_interaction(inter, interaction_type, name, status="attempt",
                             details=None, target_id=None, channel_id=None):
    return await _persist_event_with_retry(
        _guild_id(inter), _user_id(inter), interaction_type, name, status,
        _channel_id(inter) if channel_id is None else channel_id, target_id, details,
    )


async def record_event(guild_id, interaction_type, name, status="success",
                       user_id=None, channel_id=None, target_id=None, details=None):
    return await _persist_event_with_retry(
        guild_id, user_id, interaction_type, name, status,
        channel_id, target_id, details,
    )


def get_slash_name(inter):
    command = getattr(inter, "application_command", None)
    return (
        getattr(command, "qualified_name", None)
        or getattr(command, "name", None)
        or "unknown"
    )


async def record_success(inter, name=None, details=None, target_id=None):
    await record_interaction(inter, "slash_command", name or get_slash_name(inter),
                             status="success", details=details, target_id=target_id)


async def record_denied(inter, name=None, details=None, target_id=None):
    await record_interaction(inter, "slash_command", name or get_slash_name(inter),
                             status="denied", details=details, target_id=target_id)


async def record_error(inter, name=None, error=None, details=None):
    message = details or (type(error).__name__ if error is not None else "Unknown error")
    await record_interaction(inter, "slash_command", name or get_slash_name(inter),
                             status="error", details=message)
