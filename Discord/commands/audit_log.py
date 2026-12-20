# Copyright (c) 2026 Quello. All rights reserved.
import logging

import disnake
from disnake.ext import commands

from database import get_audit_logs, get_audit_logs_count
from audit import flush_audit_queue
from locales import get_text, get_interaction_language
from permissions import is_bot_owner_or_server_owner


AUDIT_PER_PAGE = 10
logger = logging.getLogger(__name__)


def setup_commands(bot):
    @bot.slash_command(
        name="audit_log",
        contexts=disnake.InteractionContextTypes(guild=True),
        description="Show the detailed interaction audit log for this server"
    )
    async def audit_log(
        inter: disnake.ApplicationCommandInteraction,
        page: int = commands.Param(
            default=1, description="Page number", ge=1
        ),
        status: str = commands.Param(
            default="all", description="Filter by event status",
            choices={"All": "all", "Attempt": "attempt", "Success": "success", "Error": "error", "Denied": "denied"}
        ),
        command_name: str = commands.Param(
            default=None, description="Exact command or event name"
        ),
        user: disnake.Member = commands.Param(
            default=None, description="Filter by user"
        ),
    ):
        await inter.response.defer()
        ui_language = await get_interaction_language(inter)

        if inter.guild is None:
            await inter.edit_original_response(
                content=get_text(ui_language, "server_only")
            )
            return

        if not is_bot_owner_or_server_owner(inter):
            await inter.edit_original_response(
                content=get_text(ui_language, "owner_only")
            )
            return

        try:
            # The writer is asynchronous, so make /audit_log wait for all
            # currently queued events before reading the database. This keeps
            # a freshly executed action from appearing to be "missing".
            await flush_audit_queue()
            total = await get_audit_logs_count(inter.guild.id, status=status, name=command_name, user_id=user.id if user else None)
            total_pages = max(1, (total + AUDIT_PER_PAGE - 1) // AUDIT_PER_PAGE)
            current_page = min(page, total_pages)
            rows = await get_audit_logs(
                inter.guild.id,
                limit=AUDIT_PER_PAGE,
                offset=(current_page - 1) * AUDIT_PER_PAGE,
                status=status, name=command_name, user_id=user.id if user else None
            )
        except Exception as error:
            logger.exception("Audit log load failed", exc_info=error)
            await inter.edit_original_response(
                content=get_text(ui_language, "audit_failed")
            )
            return

        embed = _build_embed(inter, ui_language, rows, current_page, total, total_pages)
        filters = get_text(
            ui_language, "audit_filters", status=status,
            name=command_name or "all", user=user.id if user else "all"
        )
        embed.add_field(name=get_text(ui_language, "audit_filters_title"), value=filters, inline=False)

        async def guard(button_inter):
            if button_inter.author.id != inter.author.id:
                await button_inter.response.send_message(
                    get_text(ui_language, "buttons_owner"),
                    ephemeral=True
                )
                return False
            return True

        async def update(button_inter, requested_page):
            if not await guard(button_inter):
                return

            await button_inter.response.defer()
            try:
                await flush_audit_queue()
                fresh_total = await get_audit_logs_count(
                    inter.guild.id, status=status, name=command_name,
                    user_id=user.id if user else None
                )
                fresh_pages = max(1, (fresh_total + AUDIT_PER_PAGE - 1) // AUDIT_PER_PAGE)
                fresh_page = min(max(1, requested_page), fresh_pages)
                fresh_rows = await get_audit_logs(
                    inter.guild.id,
                    limit=AUDIT_PER_PAGE,
                    offset=(fresh_page - 1) * AUDIT_PER_PAGE,
                    status=status, name=command_name, user_id=user.id if user else None
                )
                fresh_embed = _build_embed(
                    inter, ui_language, fresh_rows, fresh_page, fresh_total, fresh_pages
                )

                fresh_embed.add_field(
                    name=get_text(ui_language, "audit_filters_title"),
                    value=get_text(
                        ui_language, "audit_filters", status=status,
                        name=command_name or "all", user=user.id if user else "all"
                    ),
                    inline=False,
                )
                view = disnake.ui.View(timeout=300)
                make_buttons(view, fresh_page, fresh_pages, update, ui_language)
                await button_inter.edit_original_response(embed=fresh_embed, view=view)
            except Exception as error:
                logger.exception("Audit log update failed", exc_info=error)
                await button_inter.edit_original_response(
                    content=get_text(ui_language, "audit_update_failed")
                )

        view = disnake.ui.View(timeout=300)
        make_buttons(view, current_page, total_pages, update, ui_language)
        await inter.edit_original_response(embed=embed, view=view)


def make_buttons(view, current_page, total_pages, update_callback, language):
    previous = disnake.ui.Button(
        label=get_text(language, "previous"),
        emoji="◀️",
        style=disnake.ButtonStyle.secondary,
        disabled=current_page <= 1,
        custom_id=f"audit_prev_{current_page}"
    )
    next_button = disnake.ui.Button(
        label=get_text(language, "next"),
        emoji="▶️",
        style=disnake.ButtonStyle.secondary,
        disabled=current_page >= total_pages,
        custom_id=f"audit_next_{current_page}"
    )
    refresh = disnake.ui.Button(
        label=get_text(language, "refresh"),
        emoji="🔄",
        style=disnake.ButtonStyle.primary,
        custom_id=f"audit_refresh_{current_page}"
    )

    async def previous_callback(button_inter):
        await update_callback(button_inter, current_page - 1)

    async def next_callback(button_inter):
        await update_callback(button_inter, current_page + 1)

    async def refresh_callback(button_inter):
        await update_callback(button_inter, current_page)

    previous.callback = previous_callback
    next_button.callback = next_callback
    refresh.callback = refresh_callback

    view.add_item(previous)
    view.add_item(next_button)
    view.add_item(refresh)


def _build_embed(inter, language, rows, page, total, total_pages):
    start = (page - 1) * AUDIT_PER_PAGE + 1 if total else 0
    end = min(start + len(rows) - 1, total) if total else 0

    description = (
        get_text(language, "audit_showing", start=start, end=end, total=total)
        if total
        else get_text(language, "audit_empty")
    )

    embed = disnake.Embed(
        title=get_text(language, "audit_title"),
        description=description
    )

    if rows:
        for row in rows:
            user = f"<@{row['user_id']}>" if row["user_id"] else get_text(language, "unknown")
            channel = f"<#${row['channel_id']}>".replace("#$", "#") if row["channel_id"] else "—"
            status = _status_display(language, row["status"])
            interaction_type = str(row["interaction_type"]).upper()
            name = str(row["name"])

            lines = [
                f"{status} **{interaction_type}** `{name}`",
                f"👤 {user}",
                f"📍 {channel}",
            ]

            if row["target_id"]:
                lines.append(f"🎯 `{row['target_id']}`")

            if row["details"]:
                details = str(row["details"])
                if len(details) > 220:
                    details = details[:217] + "..."
                lines.append(f"📝 {details}")

            lines.append(f"🕒 `{row['created_at']}`")

            embed.add_field(
                name=get_text(language, "audit_entry", id=row['id']),
                value="\n".join(lines),
                inline=False
            )
    else:
        embed.add_field(
            name=get_text(language, "audit_empty_field"),
            value=get_text(language, "audit_empty"),
            inline=False
        )

    embed.set_footer(
        text=get_text(language, "audit_page", page=page, total=total_pages)
    )
    return embed


def _status_display(language, status):
    mapping = {
        "attempt": "🟡",
        "success": "🟢",
        "error": "🔴",
        "denied": "🚫",
    }
    return mapping.get(str(status).lower(), "🔹")
