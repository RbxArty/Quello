# Copyright (c) 2026 Quello. All rights reserved.
import logging
import disnake

from disnake.ext import commands

from permissions import is_bot_owner_or_server_owner, get_allowed_role_ids, can_manage_qotd

from database import (
    get_settings,
    claim_command_interaction,
    get_qotd_category,
    list_qotd_categories,
)

from locales import get_text, get_interaction_language

from audit import record_denied

logger = logging.getLogger(__name__)

def setup_commands(bot):

    @bot.slash_command(
        name="qotd",
        description="Create a new question of the day"
    )
    async def qotd(
        inter: disnake.ApplicationCommandInteraction,

        question: str = commands.Param(description="The question of the day", max_length=1500),

        suggested_by: disnake.Member = commands.Param(
            description="User who suggested the question",
            default=None
        ),
        category: str = commands.Param(
            description="Optional server QOTD category",
            default=None,
        ),
    ):
        await inter.response.defer(ephemeral=True)
        ui_language = await get_interaction_language(inter)
        # QOTD language always follows this server's configured bot language.
        language = ui_language
        # ========================================
        # SERVER CHECK
        # ========================================

        if inter.guild is None:
            await inter.edit_original_response(
                content=get_text(ui_language, "server_only")
            )
            return

        guild = inter.guild

        try:
            claimed = await claim_command_interaction(inter.id, guild.id, "qotd")
        except Exception:
            logger.exception("Could not claim QOTD interaction idempotency key")
            await inter.edit_original_response(content=get_text(ui_language, "database_save_failed"))
            return
        if not claimed:
            await inter.edit_original_response(content=get_text(ui_language, "qotd_duplicate_interaction"))
            return

        # ========================================
        # GET SETTINGS
        # ========================================

        settings = await get_settings(guild.id)

        if settings is None:
            await inter.edit_original_response(
                content=get_text(ui_language, "qotd_not_configured")
            )
            return

        if settings["maintenance_enabled"]:
            await inter.edit_original_response(content=get_text(ui_language, "qotd_maintenance"))
            return

        if settings["lock_enabled"]:
            await inter.edit_original_response(content=get_text(ui_language, "qotd_locked"))
            return

        # aiosqlite.Row does NOT have .get()
        allowed_role_ids = get_allowed_role_ids(settings)
        if not allowed_role_ids and not is_bot_owner_or_server_owner(inter):
            await inter.edit_original_response(
                content=get_text(ui_language, "allowed_role_not_configured")
            )
            return

        if not can_manage_qotd(inter, settings):

            await record_denied(inter, name="qotd", details="QOTD manager role/owner permission denied.")

            await inter.edit_original_response(
                content=get_text(ui_language, "no_permission_qotd")
            )
            return

        selected_category = await get_qotd_category(guild.id, category) if category else None
        if category and selected_category is None:
            names = [item["name"] for item in await list_qotd_categories(guild.id)]
            await inter.edit_original_response(content=get_text(ui_language, "category_not_found", categories=", ".join(names) or "—"))
            return

        # ========================================
        # GET QOTD MENTION ROLE
        # ========================================

        role_id = settings["role_id"]
        role = guild.get_role(int(role_id)) if role_id is not None else None
        if role_id is not None and role is None:
            await inter.edit_original_response(
                content=get_text(ui_language, "invalid_qotd_role")
            )
            return

        # ========================================
        # DETERMINE CHANNEL
        # ========================================

        # Select the destination automatically from the server setup.
        # If no QOTD channel is configured yet, fall back to the command channel.
        configured_channel_id = settings["qotd_channel_id"]
        if configured_channel_id is not None:
            target_channel = guild.get_channel(int(configured_channel_id))
            if target_channel is None:
                try:
                    target_channel = await guild.fetch_channel(int(configured_channel_id))
                except disnake.HTTPException:
                    target_channel = None
        else:
            target_channel = inter.channel

        # ========================================
        # CHANNEL VALIDATION
        # ========================================

        if not isinstance(
            target_channel,
            disnake.TextChannel
        ):
            await inter.edit_original_response(
                content=get_text(ui_language, "invalid_qotd_channel")
            )
            return

        # ========================================
        # PREVIEW (confirm / cancel / edit one parameter)
        # ========================================
        member_permissions = getattr(inter.author, "guild_permissions", None)
        allow_daily_limit_bypass = (
            is_bot_owner_or_server_owner(inter)
            or bool(getattr(member_permissions, "administrator", False))
        )
        from commands.qotd_preview import open_preview
        pending = {
            "question": question,
            "language": language,
            "channel": target_channel,
            "ping": "default",
            "suggested_by": suggested_by,
            "category_name": selected_category["name"] if selected_category else None,
            "category_id": selected_category["id"] if selected_category else None,
        }
        await open_preview(
            inter, pending=pending, settings=settings, role=role,
            bypass=allow_daily_limit_bypass, ui_language=ui_language,
        )

