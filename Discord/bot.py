# Copyright (c) 2026 Quello. All rights reserved.
import logging
import asyncio

import disnake
from disnake.ext import commands

from config import TOKEN, BOT_OWNER_ID, dashboard_guild_url
from database import (
    init_database,
    get_qotd_by_thread_id,
    get_qotd_by_message_id,
    record_qotd_answer,
    is_primary_qotd_answer,
    delete_qotd_answer_by_message,
    update_qotd_thread_id,
    clear_qotd_thread_id,
    get_qotds_pending_thread_recovery,
    create_rotating_backup,
    cleanup_old_records,
    get_settings,
    settings_exist,
)
from locales import get_text, get_interaction_language
from commands.help import setup_commands as setup_help
from commands.setup import setup_commands as setup_setup
from commands.qotd import setup_commands as setup_qotd
from commands.counter_reset import setup_commands as setup_counter_reset
from commands.stats import setup_commands as setup_stats
from commands.me import setup_commands as setup_me
from commands.question_week import setup_commands as setup_question_week
from commands.suggest import setup_commands as setup_suggest
from commands.leaderboard import setup_commands as setup_leaderboard
from commands.global_leaderboard import setup_commands as setup_global_leaderboard
from commands.history import setup_commands as setup_history
from commands.config import setup_commands as setup_config
from commands.logs import setup_commands as setup_logs
from commands.edit import setup_commands as setup_edit
from commands.delete import setup_commands as setup_delete
from commands.info import setup_commands as setup_info
from commands.reset_logs import setup_commands as setup_reset_logs
from commands.audit_log import setup_commands as setup_audit_log
from commands.maintenance import setup_commands as setup_maintenance
from commands.lock import setup_commands as setup_lock
from commands.diagnostics import setup_commands as setup_diagnostics
from commands.schedule_qotds import setup_commands as setup_schedule_qotds
from commands.schedule_config import setup_commands as setup_schedule_config
from commands.random_qotd import setup_commands as setup_random_qotd
from commands.categories import setup_commands as setup_categories
from commands.force_leave import setup_force_leave
from commands.wipe_data import setup_wipe_commands
from commands.achievements import setup_commands as setup_achievements
from scheduled_qotd import scheduler_loop, init_schedule_storage
from dashboard_api import start_dashboard, load_technical_work_state, get_developer_team_role
from core.developer_authorization import has_console_access
from developer_authorization import log_developer_team_diagnostics
from audit import (
    record_event,
    record_error,
    record_denied,
    record_interaction,
    get_slash_name,
    start_audit_worker,
    stop_audit_worker,
    backup_audit_spool,
)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s"
)
logger = logging.getLogger("qotd.bot")

intents = disnake.Intents.default()
# Required to resolve all members of the configured suggestion-manager role.
intents.members = True
# The answer archive (TZ 4.8) stores the answer text (qotd_answer_messages.content),
# which requires the privileged Message Content intent. This must ALSO be enabled
# in the Discord Developer Portal (Bot → Privileged Gateway Intents), otherwise
# the bot fails to start with PrivilegedIntentsRequired.
intents.message_content = True


class QuelloBot(commands.InteractionBot):
    async def close(self):
        # Real shutdown only. on_disconnect fires on EVERY gateway drop (network
        # blip, Discord asking for a reconnect) and is not a shutdown signal.
        await _stop_background_tasks()
        await super().close()


bot = QuelloBot(intents=intents)


@bot.event
async def on_connect():
    await init_database()
    await load_technical_work_state(force=True)
    start_audit_worker()


async def _stop_background_tasks():
    await stop_audit_worker()
    scheduler_task = getattr(bot, "_scheduled_qotd_task", None)
    if scheduler_task is not None and not scheduler_task.done():
        scheduler_task.cancel()
        try:
            await scheduler_task
        except asyncio.CancelledError:
            pass
    bot._scheduled_qotd_task = None
    task = getattr(bot, "_database_backup_task", None)
    if task is not None and not task.done():
        task.cancel()
        try:
            await task
        except asyncio.CancelledError:
            pass
    bot._database_backup_task = None
    cleanup_task = getattr(bot, "_database_cleanup_task", None)
    if cleanup_task is not None and not cleanup_task.done():
        cleanup_task.cancel()
        try:
            await cleanup_task
        except asyncio.CancelledError:
            pass
    bot._database_cleanup_task = None


@bot.event
async def on_disconnect():
    # Do NOT stop workers here: after a RESUME neither on_connect nor on_ready
    # fires again, so the audit worker, scheduler and backup loops stayed dead.
    logger.warning("Gateway disconnected; background tasks keep running while it reconnects")


@bot.event
async def on_resumed():
    await _ensure_background_tasks()


async def _ensure_background_tasks():
    """Start any background task that is not running. Safe to call repeatedly."""
    start_audit_worker()
    await init_schedule_storage()
    scheduler_task = getattr(bot, "_scheduled_qotd_task", None)
    if scheduler_task is None or scheduler_task.done():
        bot._scheduled_qotd_task = asyncio.create_task(scheduler_loop(bot))
    backup_task = getattr(bot, "_database_backup_task", None)
    if backup_task is None or backup_task.done():
        bot._database_backup_task = asyncio.create_task(_database_backup_loop())
    cleanup_task = getattr(bot, "_database_cleanup_task", None)
    if cleanup_task is None or cleanup_task.done():
        bot._database_cleanup_task = asyncio.create_task(_database_cleanup_loop())
    inactivity_task = getattr(bot, "_inactivity_leave_task", None)
    if inactivity_task is None or inactivity_task.done():
        from inactivity_leave import inactivity_loop
        bot._inactivity_leave_task = asyncio.create_task(inactivity_loop(bot))


@bot.event
async def on_ready():
    await log_developer_team_diagnostics(bot, logger, BOT_OWNER_ID)
    await _ensure_background_tasks()
    await _recover_qotd_threads()
    try:
        await start_dashboard(bot)
    except Exception:
        logger.exception("Dashboard API could not start; the bot keeps running without it")
    logger.info(
        "QOTD BOT is running | bot=%s | id=%s | servers=%s",
        bot.user,
        bot.user.id,
        len(bot.guilds),
    )


async def _database_cleanup_loop():
    """Run retention cleanup once per day while the gateway is connected."""
    while True:
        try:
            await cleanup_old_records()
        except Exception:
            logger.exception("Periodic database cleanup failed")
        await asyncio.sleep(24 * 60 * 60)


async def _database_backup_loop():
    """Run an automatic SQLite backup once per day, retaining seven copies."""
    while True:
        try:
            path = await create_rotating_backup(keep=7)
            spool_path = await asyncio.to_thread(backup_audit_spool)
            logger.info("Database backup completed: %s | audit spool backup: %s", path, spool_path or "no spool yet")
        except Exception:
            logger.exception("Automatic database backup failed")
        await asyncio.sleep(24 * 60 * 60)


async def _recover_qotd_threads():
    """Relink missing QOTD thread IDs and recreate threads only when absent."""
    if getattr(bot, "_qotd_recovery_running", False):
        return
    bot._qotd_recovery_running = True
    try:
        for guild in list(bot.guilds):
            try:
                pending = await get_qotds_pending_thread_recovery(guild.id, limit=100)
            except Exception:
                logger.exception("Could not load QOTDs for thread recovery | guild=%s", guild.id)
                continue
            for row in pending:
                parent = guild.get_channel(row["channel_id"]) if row["channel_id"] else None
                if not isinstance(parent, disnake.TextChannel):
                    continue
                try:
                    # Message-based thread IDs equal their starter message IDs.
                    try:
                        existing = await guild.fetch_channel(int(row["message_id"]))
                    except disnake.NotFound:
                        existing = None
                    if isinstance(existing, disnake.Thread):
                        await update_qotd_thread_id(row["id"], existing.id)
                        continue
                    starter = await parent.fetch_message(int(row["message_id"]))
                    thread = await starter.create_thread(
                        name=f"QOTD {row['qotd_number'] or row['id']}"
                    )
                    await update_qotd_thread_id(row["id"], thread.id)
                    await record_event(
                        guild_id=guild.id, interaction_type="thread", name="recovered",
                        status="success", user_id=getattr(bot.user, "id", None),
                        channel_id=thread.id, target_id=thread.id,
                        details=f"Recovered discussion thread for QOTD #{row['qotd_number'] or row['id']}."
                    )
                    logger.info("Recovered QOTD thread | guild=%s | qotd=%s | thread=%s", guild.id, row["id"], thread.id)
                except disnake.Forbidden:
                    logger.warning("Cannot recover QOTD thread due to missing permissions | guild=%s | qotd=%s", guild.id, row["id"])
                except disnake.NotFound:
                    logger.warning("QOTD starter message no longer exists | guild=%s | qotd=%s", guild.id, row["id"])
                except disnake.HTTPException:
                    logger.exception("Discord API error during QOTD thread recovery | guild=%s | qotd=%s", guild.id, row["id"])
                except Exception:
                    logger.exception("Unexpected QOTD thread recovery error | guild=%s | qotd=%s", guild.id, row["id"])
    finally:
        bot._qotd_recovery_running = False


async def _get_qotd_thread(guild_id, channel):
    if guild_id is None or not isinstance(channel, disnake.Thread):
        return None
    try:
        return await get_qotd_by_thread_id(guild_id, channel.id)
    except Exception:
        logger.exception("Failed to resolve QOTD thread %s", getattr(channel, "id", None))
        return None


@bot.event
async def on_guild_join(guild):
    """Welcome the server owner and inviter, and notify the Quello creator."""
    dashboard_url = dashboard_guild_url(guild.id)
    inviter = None
    try:
        async for entry in guild.audit_logs(limit=8, action=disnake.AuditLogAction.bot_add):
            if getattr(getattr(entry, "target", None), "id", None) == getattr(bot.user, "id", None):
                inviter = entry.user
                break
    except (disnake.Forbidden, disnake.HTTPException):
        logger.info("Could not identify the inviter for guild %s; View Audit Log may be unavailable", guild.id)

    owner = guild.owner
    if owner is None:
        try:
            owner = await bot.fetch_user(guild.owner_id)
        except disnake.HTTPException:
            owner = None

    notified_ids = set()
    if owner is not None:
        try:
            await owner.send(
                f"Quello has joined **{guild.name}**. You and your administrators can configure it "
                f"with `/setup` or through the [Dashboard]({dashboard_url})."
            )
            notified_ids.add(owner.id)
        except (disnake.Forbidden, disnake.HTTPException):
            logger.info("Could not send Quello welcome DM to owner of guild %s", guild.id)

    if inviter is not None and inviter.id not in notified_ids:
        try:
            await inviter.send(
                f"Quello has joined **{guild.name}**. You can configure it with `/setup` "
                f"or through the [Dashboard]({dashboard_url})."
            )
            notified_ids.add(inviter.id)
        except (disnake.Forbidden, disnake.HTTPException):
            logger.info("Could not send Quello welcome DM to inviter for guild %s", guild.id)

    if BOT_OWNER_ID not in notified_ids:
        try:
            creator = await bot.fetch_user(BOT_OWNER_ID)
            await creator.send(
                f"Quello was added to **{guild.name}** (`{guild.id}`). "
                f"Server owner: <@{guild.owner_id}>. "
                f"Invited by: {('<@' + str(inviter.id) + '>') if inviter is not None else 'unknown'}. "
                f"Dashboard: {dashboard_url}"
            )
        except (disnake.Forbidden, disnake.HTTPException):
            logger.info("Could not send the Quello creator notification for guild %s", guild.id)


@bot.event
async def on_thread_create(thread):
    """Link a newly-created QOTD discussion thread and audit the event."""
    try:
        if thread.guild is None:
            return

        qotd = await get_qotd_by_thread_id(thread.guild.id, thread.id)
        if qotd is None:
            return

        await update_qotd_thread_id(qotd["id"], thread.id)
        await record_event(
            guild_id=thread.guild.id,
            interaction_type="thread",
            name="created",
            status="success",
            user_id=getattr(getattr(thread, "owner", None), "id", None) or getattr(bot.user, "id", None),
            channel_id=thread.id,
            target_id=thread.id,
            details=f"QOTD #{qotd['qotd_number'] or qotd['id']} discussion thread created.",
        )
        logger.info(
            "Linked QOTD %s to thread %s in guild %s",
            qotd["id"],
            thread.id,
            thread.guild.id,
        )
    except Exception:
        logger.exception("Failed to link QOTD thread %s", getattr(thread, "id", None))


@bot.event
async def on_thread_delete(thread):
    """Audit deletion of a QOTD discussion thread when its QOTD is known."""
    try:
        if thread.guild is None:
            return
        qotd = await get_qotd_by_thread_id(thread.guild.id, thread.id)
        if qotd is None:
            return
        cleared = await clear_qotd_thread_id(qotd["id"], expected_thread_id=thread.id)
        if not cleared:
            return
        await record_event(
            guild_id=thread.guild.id,
            interaction_type="thread",
            name="deleted",
            status="success",
            user_id=None,
            channel_id=thread.id,
            target_id=thread.id,
            details=f"QOTD #{qotd['qotd_number'] or qotd['id']} discussion thread deleted; queued for recovery.",
        )
        await _recover_qotd_threads()
    except Exception:
        logger.exception("Failed to audit deleted thread %s", getattr(thread, "id", None))


@bot.event
async def on_raw_thread_delete(payload):
    """Handle deletion even when Discord did not have the thread cached."""
    try:
        guild_id = getattr(payload, "guild_id", None)
        thread_id = getattr(payload, "thread_id", None)
        if guild_id is None or thread_id is None:
            return
        qotd = await get_qotd_by_thread_id(guild_id, thread_id)
        if qotd is None:
            return
        cleared = await clear_qotd_thread_id(qotd["id"], expected_thread_id=thread_id)
        if not cleared:
            return
        await record_event(
            guild_id=guild_id, interaction_type="thread", name="deleted",
            status="success", user_id=None, channel_id=thread_id, target_id=thread_id,
            details=f"QOTD #{qotd['qotd_number'] or qotd['id']} discussion thread deleted; queued for recovery.",
        )
        await _recover_qotd_threads()
    except Exception:
        logger.exception("Failed to process raw deleted thread event")


@bot.event
async def on_thread_update(before, after):
    try:
        if after.guild is None or before.archived == after.archived:
            return
        qotd = await get_qotd_by_thread_id(after.guild.id, after.id)
        if qotd is None:
            return
        state = "archived" if after.archived else "unarchived"
        await record_event(
            guild_id=after.guild.id, interaction_type="thread", name=state,
            status="success", user_id=None, channel_id=after.id, target_id=after.id,
            details=f"QOTD #{qotd['qotd_number'] or qotd['id']} discussion thread {state}.",
        )
    except Exception:
        logger.exception("Failed to audit thread update %s", getattr(after, "id", None))


@bot.event
async def on_message(message):
    """Count QOTD answers and audit every user message in a QOTD thread."""
    try:
        if message.guild is None or message.author.bot:
            return

        channel = message.channel
        qotd = await _get_qotd_thread(message.guild.id, channel)
        if qotd is None:
            # Fallback: when the discussion thread could not be created (or was
            # unregistered), a direct reply to the published QOTD message in the
            # channel still counts as an answer.
            reference = getattr(message, "reference", None)
            referenced_id = getattr(reference, "message_id", None) if reference else None
            if referenced_id is None or not isinstance(channel, disnake.TextChannel):
                return
            try:
                qotd = await get_qotd_by_message_id(message.guild.id, referenced_id)
            except Exception:
                logger.exception("Failed to resolve replied-to QOTD message %s", referenced_id)
                return
            if qotd is None:
                return

        is_new_message = await record_qotd_answer(
            guild_id=message.guild.id,
            qotd_id=qotd["id"],
            user_id=message.author.id,
            message_id=message.id,
            content=message.content or "",
        )
        if not is_new_message:
            return

        # Leaderboard counts one participant per QOTD, while the audit stream
        # records every distinct message event for full activity history.
        await record_event(
            guild_id=message.guild.id,
            interaction_type="message",
            name="qotd_answer",
            status="success",
            user_id=message.author.id,
            channel_id=channel.id,
            target_id=message.id,
            details=f"Answer posted in QOTD #{qotd['qotd_number'] or qotd['id']} thread.",
        )
        if await is_primary_qotd_answer(message.guild.id, qotd["id"], message.author.id, message.id):
            try:
                from achievement_service import sync_user_achievements
                from commands.achievements import _notify_unlocks
                achievement_state = await sync_user_achievements(message.guild.id, message.author.id)
                # DMs never depend on the server language: unlock notifications are always English.
                await _notify_unlocks(message.author, message.guild.id, "en", achievement_state["newly_unlocked"])
            except Exception:
                logger.exception("Achievement progress update failed for user %s in guild %s", message.author.id, message.guild.id)
    except Exception:
        logger.exception(
            "Failed to process QOTD answer message %s",
            getattr(message, "id", None),
        )


@bot.event
async def on_raw_message_edit(payload):
    try:
        guild = bot.get_guild(payload.guild_id) if payload.guild_id else None
        if guild is None:
            return
        channel = guild.get_channel(payload.channel_id)
        if channel is None and hasattr(guild, "get_thread"):
            channel = guild.get_thread(payload.channel_id)
        if not isinstance(channel, disnake.Thread):
            return
        qotd = await _get_qotd_thread(guild.id, channel)
        if qotd is None:
            return
        author_data = (payload.data or {}).get("author", {})
        if author_data.get("bot") is True:
            return
        user_id = author_data.get("id")
        await record_event(
            guild_id=guild.id, interaction_type="message",
            name="qotd_answer_edited", status="success",
            user_id=int(user_id) if user_id else None,
            channel_id=channel.id, target_id=payload.message_id,
            details=f"QOTD #{qotd['qotd_number'] or qotd['id']} answer message edited (raw gateway event).",
        )
    except Exception:
        logger.exception("Failed to audit raw edited message %s", getattr(payload, "message_id", None))


@bot.event
async def on_raw_message_delete(payload):
    try:
        guild = bot.get_guild(payload.guild_id) if payload.guild_id else None
        if guild is None:
            return
        channel = guild.get_channel(payload.channel_id)
        if channel is None and hasattr(guild, "get_thread"):
            channel = guild.get_thread(payload.channel_id)
        if not isinstance(channel, disnake.Thread):
            return
        qotd = await _get_qotd_thread(guild.id, channel)
        if qotd is None:
            return
        await delete_qotd_answer_by_message(guild.id, payload.message_id)
        await record_event(
            guild_id=guild.id, interaction_type="message",
            name="qotd_answer_deleted", status="success",
            user_id=None, channel_id=channel.id, target_id=payload.message_id,
            details=f"QOTD #{qotd['qotd_number'] or qotd['id']} answer message deleted (raw gateway event).",
        )
    except Exception:
        logger.exception("Failed to audit raw deleted message %s", getattr(payload, "message_id", None))


@bot.event
async def on_slash_command(inter):
    command_name = get_slash_name(inter)
    # Viewing the audit log itself and navigating its buttons are intentionally
    # excluded to keep the security log from generating endless audit noise.
    if command_name != "audit_log":
        await record_interaction(
            inter,
            "slash_command",
            command_name,
            status="attempt",
        )


@bot.event
async def on_button_click(inter):
    custom_id = getattr(inter.component, "custom_id", None) or "unknown"
    if not str(custom_id).startswith("audit_"):
        await record_interaction(
            inter,
            "button",
            custom_id,
            status="attempt",
        )


@bot.event
async def on_dropdown(inter):
    custom_id = getattr(inter.component, "custom_id", None) or "unknown"
    await record_interaction(
        inter,
        "dropdown",
        custom_id,
        status="attempt",
    )


@bot.event
async def on_modal_submit(inter):
    custom_id = getattr(inter, "custom_id", None) or "unknown"
    await record_interaction(
        inter,
        "modal",
        custom_id,
        status="attempt",
    )


@bot.event
async def on_error(event_method, *args, **kwargs):
    logger.exception("Unhandled exception in Discord event handler: %s", event_method)


@bot.event
async def on_slash_command_error(inter, error):
    if isinstance(error, SetupRequired):
        return  # the user was already told how to set the server up
    command_name = get_slash_name(inter)
    if command_name != "audit_log":
        await record_error(inter, name=command_name, error=error)

    logger.exception(
        "Command error in %s",
        getattr(inter, "application_command", None),
        exc_info=error,
    )
    try:
        ui_language = await get_interaction_language(inter)
        error_text = get_text(ui_language, "command_error")
        if inter.response.is_done():
            await inter.followup.send(error_text, ephemeral=True)
        else:
            await inter.response.send_message(error_text, ephemeral=True)
    except Exception:
        logger.exception("Could not send command error response")


class SetupRequired(commands.CheckFailure):
    """Raised (after replying) when a command is used on a server that is not set up."""


# Commands that must keep working before the server is configured.
SETUP_EXEMPT_COMMANDS = {"setup", "help", "info", "diagnostics", "audit_log", "global_leaderboard", "force_leave", "wipe_server_data", "wipe_all_data"}


async def require_setup(inter):
    # Global Technical Work Mode. Admin Panel roles (Bot Owner, Team Owner,
    # Team Admin/Developer) and diagnostics stay available; all ordinary
    # commands are paused across every server.
    work = await load_technical_work_state()
    if work.get("enabled") and inter.guild is not None and inter.data.name not in {"help", "diagnostics", "audit_log", "logs"}:
        author_id = getattr(inter.author, "id", None)
        role = "bot_owner" if author_id == BOT_OWNER_ID else await get_developer_team_role(bot, author_id or 0)
        if not has_console_access(role):
            reason = work.get("reason") or "Quello is temporarily unavailable for technical work."
            await inter.response.send_message(
                f"Quello is currently undergoing technical work. {reason}", ephemeral=True
            )
            raise SetupRequired("Technical Work Mode is enabled.")
    if inter.guild is None or inter.data.name in SETUP_EXEMPT_COMMANDS:
        return True
    # Cheap TTL-cached existence check: the setup gate must not spend the
    # 3-second ack window on storage I/O (full get_settings is not needed here).
    if await settings_exist(inter.guild.id):
        return True
    language = await get_interaction_language(inter)
    await inter.response.send_message(
        get_text(language, "setup_required", url=dashboard_guild_url(inter.guild.id)),
        ephemeral=True,
    )
    await record_denied(inter, name=inter.data.name, details="Server is not set up.")
    raise SetupRequired("Server is not set up.")


_register_global_check = getattr(bot, "slash_command_check", None)
if _register_global_check is not None:
    _register_global_check(require_setup)
else:
    bot.add_app_command_check(require_setup, slash_commands=True)


setup_help(bot)
setup_setup(bot)
setup_qotd(bot)
setup_counter_reset(bot)
setup_leaderboard(bot)
setup_global_leaderboard(bot)
setup_stats(bot)
setup_me(bot)
setup_question_week(bot)
setup_suggest(bot)
setup_history(bot)
setup_config(bot)
setup_logs(bot)
setup_delete(bot)
setup_edit(bot)
setup_info(bot)
setup_reset_logs(bot)
setup_audit_log(bot)
setup_maintenance(bot)
setup_lock(bot)
setup_diagnostics(bot)
setup_schedule_qotds(bot)
setup_schedule_config(bot)
setup_random_qotd(bot)
setup_categories(bot)
setup_force_leave(bot)
setup_wipe_commands(bot)
setup_achievements(bot)

if not TOKEN:
    raise RuntimeError("DISCORD_TOKEN is not set. Set the DISCORD_TOKEN environment variable.")

logger.info("Starting Discord bot")
bot.run(TOKEN)
