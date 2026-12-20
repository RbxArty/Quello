# Copyright (c) 2026 Quello. All rights reserved.
import logging
import disnake

from disnake.ext import commands

from permissions import is_bot_owner_or_server_owner

from commands.config import INACTIVITY_OPTION_KEYS
from database import save_settings, add_log, get_settings
from locales import (
    get_text,
    get_interaction_language,
    _invalidate_language_cache,
)


from audit import record_success, record_denied
from confirm import ConfirmView

logger = logging.getLogger(__name__)

def setup_commands(bot):

    @bot.slash_command(
        name="setup",
        contexts=disnake.InteractionContextTypes(guild=True),
        description="Configure the QOTD roles and channels"
    )
    async def setup(
        inter: disnake.ApplicationCommandInteraction,

        qotd_manager_role: disnake.Role = commands.Param(description="Required role allowed to manage QOTDs"),

        ping_role: disnake.Role = commands.Param(
            description="Optional role to mention for QOTD",
            default=None
        ),

        qotd_channel: disnake.TextChannel = commands.Param(
            description="Channel for all QOTDs",
            default=None
        ),

        announcement_channel: disnake.TextChannel = commands.Param(
            description="Optional channel for Quello announcements",
            default=None
        ),

        mention_everyone: bool = commands.Param(description="Allow @everyone mentions in QOTD posts", default=None),
        mention_here: bool = commands.Param(description="Allow @here mentions in QOTD posts", default=None),

        bot_language: str = commands.Param(
            description="Bot interface language",
            choices={
                "English": "en",
                "Russian": "ru",
                "German": "de",
                "French": "fr",
                "Italian": "it"
            },
            default=None
        ),

        inactivity_leave: str = commands.Param(
            description="Leave this server automatically when no QOTD is posted for the chosen period",
            choices={
                "Never leave": "0",
                "12 months": "12",
                "6 months": "6",
                "3 months": "3",
                "1 month": "1"
            },
            default=None
        )
    ):
        await inter.response.defer()

        ui_language = await get_interaction_language(inter)

        # ==========================================
        # SERVER CHECK
        # ==========================================

        if inter.guild is None:
            await inter.edit_original_response(
                content=get_text(ui_language, "server_only")
            )
            return

        guild_id = inter.guild.id
        announcement_channel_was_provided = announcement_channel is not None

        # ==========================================
        # PERMISSION CHECK
        # ==========================================

        if not (is_bot_owner_or_server_owner(inter) or getattr(inter.author.guild_permissions, "administrator", False)):
            await record_denied(inter, name="setup", details="Permission denied.")
            await inter.edit_original_response(
                content=get_text(ui_language, "setup_permission_denied")
            )
            return

        # Preserve optional values when omitted. allowed_role is intentionally
        # required on every invocation and is never silently inherited.
        existing_settings = await get_settings(guild_id)
        if existing_settings is not None:
            if ping_role is None and existing_settings["role_id"] is not None:
                ping_role = inter.guild.get_role(int(existing_settings["role_id"]))
            if qotd_channel is None and existing_settings["qotd_channel_id"] is not None:
                try:
                    qotd_channel = await inter.guild.fetch_channel(int(existing_settings["qotd_channel_id"]))
                except disnake.HTTPException:
                    qotd_channel = None
            if announcement_channel is None and existing_settings["announcement_channel_id"] is not None:
                announcement_channel = inter.guild.get_channel(int(existing_settings["announcement_channel_id"]))
                if announcement_channel is None:
                    try:
                        announcement_channel = await inter.guild.fetch_channel(int(existing_settings["announcement_channel_id"]))
                    except disnake.HTTPException:
                        announcement_channel = None
            if bot_language is None:
                bot_language = existing_settings["bot_language"] or "en"
            if mention_everyone is None:
                mention_everyone = bool(existing_settings["mention_everyone"])
            if mention_here is None:
                mention_here = bool(existing_settings["mention_here"])
            if inactivity_leave is None:
                inactivity_leave = str(existing_settings["inactivity_leave_months"]
                                       if existing_settings["inactivity_leave_months"] is not None else 3)
        else:
            bot_language = bot_language or "en"
            mention_everyone = bool(mention_everyone)
            mention_here = bool(mention_here)
            inactivity_leave = inactivity_leave or "3"

        # ==========================================
        # ROLE VALIDATION
        # ==========================================

        if ping_role is not None and ping_role.guild.id != guild_id:
            await inter.edit_original_response(
                content=get_text(ui_language, "invalid_mention_role")
            )
            return

        if qotd_manager_role is None:
            await inter.edit_original_response(content=get_text(ui_language, "allowed_role_not_configured"))
            return
        if qotd_manager_role.guild.id != guild_id:
            await inter.edit_original_response(content=get_text(ui_language, "invalid_allowed_role"))
            return

        # ==========================================
        # CHANNEL VALIDATION
        # ==========================================

        if qotd_channel is not None and qotd_channel.guild.id != guild_id:
            await inter.edit_original_response(content=get_text(ui_language, "invalid_qotd_channel"))
            return

        if announcement_channel is not None and announcement_channel.guild.id != guild_id:
            await inter.edit_original_response(content=get_text(ui_language, "invalid_announcement_channel"))
            return
        if announcement_channel is not None and announcement_channel_was_provided:
            permissions = announcement_channel.permissions_for(inter.guild.me)
            if not permissions.view_channel or not permissions.send_messages or not permissions.embed_links:
                await inter.edit_original_response(content=get_text(ui_language, "announcement_channel_permissions"))
                return

        # ==========================================
        # PREVIEW + CONFIRMATION
        # ==========================================

        language_label = get_text(bot_language, f"setup_language_{bot_language}")

        qotd_channel_text = (
            qotd_channel.mention
            if qotd_channel
            else get_text(bot_language, "not_configured_command_channel")
        )
        saved_announcement_channel_id = (
            announcement_channel.id if announcement_channel else
            int(existing_settings["announcement_channel_id"])
            if existing_settings is not None and existing_settings["announcement_channel_id"] is not None
            else None
        )
        announcement_text = (
            announcement_channel.mention if announcement_channel else
            f"<#{saved_announcement_channel_id}>" if saved_announcement_channel_id else
            get_text(bot_language, "not_configured")
        )

        configuration_text = (
            f"{get_text(bot_language, 'mention_role')}: {ping_role.mention if ping_role else get_text(bot_language, 'not_configured')}\n"
            f"{get_text(bot_language, 'allowed_role')}: {qotd_manager_role.mention}\n"
            f"@everyone: {get_text(bot_language, 'setting_on' if mention_everyone else 'setting_off')} | @here: {get_text(bot_language, 'setting_on' if mention_here else 'setting_off')}\n\n"
            f"{get_text(bot_language, 'qotd_channel')}: {qotd_channel_text}\n"
            f"{get_text(bot_language, 'announcement_channel')}: {announcement_text}\n"
            f"{get_text(bot_language, 'config_bot_language')}: {language_label}\n"
            f"{get_text(bot_language, 'inactivity_leave_label')}: {get_text(bot_language, INACTIVITY_OPTION_KEYS.get(int(inactivity_leave or 3), 'inactivity_opt_3'))}"
        )

        async def apply_setup(button_inter):
            # ==========================================
            # SAVE CONFIGURATION (only after "Confirm")
            # ==========================================

            previous_settings = existing_settings
            previous_summary = (
                f"old_role={previous_settings['role_id']}, "
                f"old_allowed_role={previous_settings['allowed_role_id']}, "
                f"old_qotd_channel={previous_settings['qotd_channel_id']}, "
                f"old_language={previous_settings['bot_language']}"
                if previous_settings else "old_configuration=none"
            )

            await save_settings(
                guild_id=guild_id,
                role_id=ping_role.id if ping_role else None,
                allowed_role_id=qotd_manager_role.id,
                mention_everyone=mention_everyone,
                mention_here=mention_here,
                qotd_channel_id=qotd_channel.id if qotd_channel else None,
                announcement_channel_id=saved_announcement_channel_id,
                bot_language=bot_language,
                inactivity_leave_months=int(inactivity_leave or 3)
            )

            # The saved language must be visible immediately, not after the cache TTL.
            _invalidate_language_cache(guild_id)

            await add_log(
                guild_id=guild_id,
                action="config",
                user_id=inter.author.id,
                details=get_text(
                    bot_language,
                    "log_detail_setup",
                    mention_role=ping_role.mention if ping_role else get_text(bot_language, "not_configured"),
                    allowed_role=qotd_manager_role.mention,
                    qotd_channel=qotd_channel.mention if qotd_channel else get_text(bot_language, "not_configured"),
                    announcement_channel=announcement_text,
                    bot_language=language_label,
                    mention_everyone=get_text(bot_language, "setting_on" if mention_everyone else "setting_off"),
                    mention_here=get_text(bot_language, "setting_on" if mention_here else "setting_off"),
                )
            )

            # ==========================================
            # DEBUG
            # ==========================================

            logger.info("================================")
            logger.info("SETUP SAVED")
            logger.info("Guild ID: %s", guild_id)
            logger.info("Mention role: %s", f"{ping_role.name} ({ping_role.id})" if ping_role else "Not configured")
            logger.info("Allowed role: %s (%s)", qotd_manager_role.name, qotd_manager_role.id)
            logger.info("QOTD channel: %s", qotd_channel.name if qotd_channel else "Not configured")
            logger.info("Announcement channel: %s", announcement_channel.name if announcement_channel else "Not configured")
            logger.info("================================")

            await record_success(
                inter, name="setup",
                details=(
                    f"QOTD configuration updated; {previous_summary}; "
                    f"new_role={ping_role.id if ping_role else None}; new_allowed_role={qotd_manager_role.id}; "
                    f"new_qotd_channel={qotd_channel.id if qotd_channel else None}; "
                    f"new_language={bot_language}"
                ),
            )

            await button_inter.edit_original_response(
                content=f"{get_text(bot_language, 'setup_saved')}\n\n{configuration_text}",
                view=None,
                allowed_mentions=disnake.AllowedMentions.none(),
            )

        view = ConfirmView(
            inter,
            bot_language,
            on_confirm=apply_setup,
            cancelled_key="setup_cancelled",
            action_id="setup",
        )

        await inter.edit_original_response(
            content=f"{get_text(bot_language, 'setup_confirm')}\n\n{configuration_text}",
            view=view,
            allowed_mentions=disnake.AllowedMentions.none(),
        )
