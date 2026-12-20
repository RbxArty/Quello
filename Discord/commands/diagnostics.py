# Copyright (c) 2026 Quello. All rights reserved.
import logging
import time

import disnake
from disnake.ext import commands

from audit import get_audit_worker_status_async, flush_audit_queue, record_success, record_denied
from database import (
    database_health_check,
    get_database_backup_status,
    get_qotd_thread_recovery_count,
)
from config import APP_VERSION
from locales import get_interaction_language, get_text
from permissions import is_bot_owner_or_server_owner

logger = logging.getLogger(__name__)


async def build_diagnostics_embed(bot, guild, target, language):
    """Run the diagnostics checks and return a localized report embed."""
    started = time.perf_counter()
    parent = target.parent if isinstance(target, disnake.Thread) else target
    me = guild.me
    if me is None and bot.user is not None:
        me = guild.get_member(bot.user.id)
    checks = []

    def add(label, passed, detail=None):
        checks.append((
            label,
            bool(passed),
            str(detail if detail is not None else (
                get_text(language, "diag_check_ok") if passed
                else get_text(language, "diag_check_unavailable")
            )),
        ))

    bot_ready = bot.is_ready()
    add(
        get_text(language, "diag_bot_connected"),
        bot_ready,
        get_text(language, "diag_latency", value=bot.latency * 1000)
        if bot_ready else get_text(language, "diag_gateway_not_ready"),
    )

    same_guild = getattr(getattr(target, "guild", None), "id", None) == guild.id
    add(
        get_text(language, "diag_target_channel"),
        same_guild,
        f"#{getattr(target, 'name', 'unknown')} · {getattr(target, 'id', 'unknown')}",
    )

    is_text_parent = isinstance(parent, disnake.TextChannel)
    perms = (
        parent.permissions_for(me)
        if same_guild and me and hasattr(parent, "permissions_for") else None
    )
    thread_perms = (
        target.permissions_for(me)
        if same_guild and me and isinstance(target, disnake.Thread) else perms
    )
    add(get_text(language, "diag_view_channel"), bool(perms and perms.view_channel))
    add(get_text(language, "diag_send_messages"), bool(perms and perms.send_messages))
    add(get_text(language, "diag_text_channel"), is_text_parent, type(parent).__name__)
    add(
        get_text(language, "diag_create_threads"),
        bool(is_text_parent and perms and perms.create_public_threads),
    )
    add(
        get_text(language, "diag_send_thread_messages"),
        bool(is_text_parent and thread_perms and thread_perms.send_messages_in_threads),
    )
    everyone_perms = (
        parent.permissions_for(guild.default_role)
        if same_guild and is_text_parent else None
    )
    everyone_can_reply = bool(
        everyone_perms
        and everyone_perms.view_channel
        and everyone_perms.send_messages_in_threads
    )
    add(
        get_text(language, "diag_everyone_thread_replies"),
        everyone_can_reply,
        None if everyone_can_reply
        else get_text(language, "diag_everyone_thread_replies_denied"),
    )

    db = None
    db_started = time.perf_counter()
    try:
        db = await database_health_check()
        db_ms = (time.perf_counter() - db_started) * 1000
        add(get_text(language, "diag_db_connection"), True, f"{db_ms:.0f} ms")
        add(
            get_text(language, "diag_db_integrity"),
            db.get("ok", False),
            db.get("integrity", "unknown"),
        )
        journal = str(db.get("journal_mode", "unknown")).upper()
        add(get_text(language, "diag_sqlite_journal"), journal == "WAL", journal)

        backup = await get_database_backup_status()
        backup_ok = bool(backup.get("exists") and backup.get("valid"))
        backup_detail = (
            f"{backup.get('name')} · {backup.get('integrity', 'unknown')} · "
            f"{backup.get('size_bytes', 0)} bytes"
            if backup.get("exists") else get_text(language, "diag_no_backup")
        )
        add(get_text(language, "diag_latest_backup"), backup_ok, backup_detail)
        pending_threads = await get_qotd_thread_recovery_count(guild.id)
        add(
            get_text(language, "diag_unlinked_threads"),
            pending_threads == 0,
            str(pending_threads),
        )
    except Exception as exc:
        logger.exception("Diagnostics database check failed")
        add(get_text(language, "diag_db_connection"), False, type(exc).__name__)
        add(
            get_text(language, "diag_db_integrity"),
            False,
            get_text(language, "diag_integrity_unavailable"),
        )

    # Flush first, then report the actual worker/spool state.
    try:
        flushed = await flush_audit_queue(timeout=5.0)
        audit = await get_audit_worker_status_async()
        worker_ok = bool(
            audit["worker_running"] and audit["spool_ok"]
            and flushed and audit["pending"] == 0
        )
        audit_detail = (
            f"{get_text(language, 'diag_pending')}: {audit['pending']} · "
            f"{get_text(language, 'diag_worker_running')}: "
            f"{get_text(language, 'diag_yes') if audit['worker_running'] else get_text(language, 'diag_no')}"
        )
        if audit.get("last_error"):
            audit_detail += f" · {audit['last_error']}"
        add(get_text(language, "diag_audit_worker"), worker_ok, audit_detail)
    except Exception as exc:
        logger.exception("Diagnostics audit check failed")
        add(get_text(language, "diag_audit_worker"), False, type(exc).__name__)

    if db:
        add(get_text(language, "diag_qotd_records"), True, str(db["qotd_count"]))
        add(get_text(language, "diag_audit_records"), True, str(db["audit_count"]))
        add(get_text(language, "diag_action_logs"), True, str(db["log_count"]))

    embed = disnake.Embed(
        title=get_text(language, "diagnostics_title"),
        description=get_text(
            language,
            "diagnostics_description",
            channel=getattr(target, "mention", str(target)),
        ),
        color=(
            disnake.Color.green()
            if checks and all(item[1] for item in checks)
            else disnake.Color.orange()
        ),
    )
    for label, passed, detail in checks:
        embed.add_field(
            name=f"{'✅' if passed else '❌'} {label}",
            value=detail[:900],
            inline=True,
        )
    embed.add_field(
        name=get_text(language, "diag_version"),
        value=APP_VERSION,
        inline=False,
    )
    embed.set_footer(text=get_text(
        language,
        "diagnostics_footer",
        elapsed=(time.perf_counter() - started) * 1000,
    ))
    return embed


class DiagnosticsView(disnake.ui.View):
    """Public diagnostics report with an owner-only refresh button."""

    def __init__(self, bot, target, language="en"):
        super().__init__(timeout=1800)
        self.bot = bot
        self.target = target
        self.children[0].label = get_text(language, "refresh")

    @disnake.ui.button(
        style=disnake.ButtonStyle.primary,
        custom_id="quello:diagnostics:refresh",
    )
    async def refresh_button(self, button, interaction: disnake.MessageInteraction):
        language = await get_interaction_language(interaction)
        if interaction.guild is None:
            await interaction.response.send_message(
                get_text(language, "server_only"), ephemeral=True
            )
            return
        if not is_bot_owner_or_server_owner(interaction):
            await interaction.response.send_message(
                get_text(language, "owner_only"), ephemeral=True
            )
            await record_denied(
                interaction,
                name="diagnostics_refresh",
                details="Owner permission required.",
            )
            return

        self.children[0].label = get_text(language, "refresh")
        await interaction.response.defer()
        try:
            embed = await build_diagnostics_embed(
                self.bot,
                interaction.guild,
                self.target,
                language,
            )
            await interaction.edit_original_response(embed=embed, view=self)
        except Exception:
            logger.exception("Failed to refresh diagnostics report")
            await interaction.edit_original_response(
                content=get_text(language, "diagnostics_refresh_failed"),
                embed=None,
                view=self,
            )
            return

        try:
            await record_success(
                interaction,
                name="diagnostics_refresh",
                details="Diagnostics report refreshed.",
            )
        except Exception:
            logger.exception("Could not write diagnostics refresh audit event")


def setup_commands(bot):
    @bot.slash_command(
        name="diagnostics",
        contexts=disnake.InteractionContextTypes(guild=True),
        description="Check Quello bot, channel permissions and database health",
    )
    async def diagnostics(
        inter: disnake.ApplicationCommandInteraction,
        channel: disnake.TextChannel = commands.Param(
            default=None,
            description="Text channel to check (defaults to this channel)",
        ),
    ):
        # Intentionally public: diagnostics output is a normal server message.
        await inter.response.defer()
        language = await get_interaction_language(inter)
        if inter.guild is None:
            await inter.edit_original_response(
                content=get_text(language, "server_only")
            )
            return
        if not is_bot_owner_or_server_owner(inter):
            await record_denied(
                inter,
                name="diagnostics",
                details="Owner permission required.",
            )
            await inter.edit_original_response(content=get_text(language, "owner_only"))
            return

        target = channel or inter.channel
        try:
            embed = await build_diagnostics_embed(bot, inter.guild, target, language)
            await record_success(
                inter,
                name="diagnostics",
                details="Diagnostics report generated.",
            )
            await inter.edit_original_response(
                embed=embed,
                view=DiagnosticsView(bot, target, language),
            )
        except Exception:
            logger.exception("Diagnostics report generation failed")
            await inter.edit_original_response(
                content=get_text(language, "diagnostics_refresh_failed")
            )
