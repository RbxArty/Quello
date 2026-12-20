# Copyright (c) 2026 Quello. All rights reserved.
import disnake
from disnake.ext import commands
from locales import get_interaction_language, get_text
from permissions import is_bot_owner_or_server_owner
from scheduled_qotd import get_schedule, save_schedule
from database import get_settings, get_qotd_category, list_qotd_categories
from audit import record_event, record_denied


def setup_commands(bot):
    @bot.slash_command(
        name="schedule_qotds",
        description="Configure recurring AI-generated QOTDs",
        contexts=disnake.InteractionContextTypes(guild=True),
    )
    async def schedule_qotds(
        inter: disnake.ApplicationCommandInteraction,
        enabled: bool = commands.Param(description="Enable or disable recurring AI-generated QOTDs", default=None),
        time: str = commands.Param(description="First publication time in HH:MM (24-hour format)", default=None),
        timezone: str = commands.Param(description="IANA timezone, e.g. Europe/Helsinki", default=None),
        interval: int = commands.Param(description="Publication interval in hours: 1, 6, 12 or 24", choices=[disnake.OptionChoice("Every 1 hour", 1), disnake.OptionChoice("Every 6 hours", 6), disnake.OptionChoice("Every 12 hours", 12), disnake.OptionChoice("Every 24 hours", 24)], default=None),
        category: str = commands.Param(description="Optional category for scheduled questions", default=None),
    ):
        await inter.response.defer(ephemeral=True)
        ui_language = await get_interaction_language(inter)
        if inter.guild is None:
            await inter.edit_original_response(content=get_text(ui_language, "server_only"))
            return
        if not (is_bot_owner_or_server_owner(inter) or getattr(inter.author.guild_permissions, "administrator", False)):
            await record_denied(inter, name="schedule_qotds", details="Administrator permission required.")
            await inter.edit_original_response(content=get_text(ui_language, "schedule_permission"))
            return
        try:
            current = await get_schedule(inter.guild.id)
            if enabled is None and time is None and timezone is None and interval is None and category is None:
                category_name = None
                if current.get("category_id"):
                    category_name = next((item["name"] for item in await list_qotd_categories(inter.guild.id) if item["id"] == current["category_id"]), None)
                content = get_text(
                    ui_language, "schedule_status",
                    status=get_text(ui_language, "schedule_enabled" if current["enabled"] else "schedule_disabled"),
                    time=current["local_time"], timezone=current["timezone"],
                    interval=current.get("interval_hours", 24),
                )
                content += f"\n{get_text(ui_language, 'category_label')}: **{category_name or get_text(ui_language, 'category_none')}**"
                await inter.edit_original_response(content=content)
                return
            if enabled is True and await get_settings(inter.guild.id) is None:
                await inter.edit_original_response(content=get_text(ui_language, "qotd_not_configured"))
                return
            clear_category = bool(category and category.strip().lower() in ("none", "clear"))
            category_row = await get_qotd_category(inter.guild.id, category) if category and not clear_category else None
            if category and not clear_category and category_row is None:
                names = [item["name"] for item in await list_qotd_categories(inter.guild.id)]
                await inter.edit_original_response(content=get_text(ui_language, "category_not_found", categories=", ".join(names) or "—"))
                return
            updated = await save_schedule(inter.guild.id, enabled=enabled, local_time=time, timezone_name=timezone, interval_hours=interval, category_id=0 if clear_category else (category_row["id"] if category_row else None), configured_by_user_id=inter.author.id)
        except ValueError as exc:
            await inter.edit_original_response(content=get_text(ui_language, "schedule_invalid", error=str(exc)))
            return
        await record_event(guild_id=inter.guild.id, interaction_type="scheduled_qotd", name="settings_updated", status="success", user_id=inter.author.id, details=f"enabled={updated['enabled']}; time={updated['local_time']}; timezone={updated['timezone']}; interval_hours={updated['interval_hours']}; category_id={updated.get('category_id')}")
        category_name = category_row["name"] if category_row else None
        if updated.get("category_id") and category_name is None:
            category_name = next((item["name"] for item in await list_qotd_categories(inter.guild.id) if item["id"] == updated["category_id"]), None)
        content = get_text(
            ui_language, "schedule_updated",
            status=get_text(ui_language, "schedule_enabled" if updated["enabled"] else "schedule_disabled"),
            time=updated["local_time"], timezone=updated["timezone"],
            interval=updated["interval_hours"],
        )
        content += f"\n{get_text(ui_language, 'category_label')}: **{category_name or get_text(ui_language, 'category_none')}**"
        await inter.edit_original_response(content=content)
