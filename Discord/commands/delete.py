# Copyright (c) 2026 Quello. All rights reserved.
import logging
import disnake
from disnake.ext import commands

from permissions import is_bot_owner_or_server_owner, get_allowed_role_ids, can_manage_qotd
from discord_links import parse_discord_message_link


from database import (
    get_settings,
    get_qotd_by_message_id,
    delete_qotd,
    add_log,
)
from locales import get_text, get_interaction_language


from audit import record_success, record_denied
from confirm import ConfirmView, shorten

logger = logging.getLogger(__name__)

def setup_commands(bot):

    @bot.slash_command(
        name="delete",
        description="Delete an existing QOTD using its Discord message link"
    )
    async def qotd_delete(
        inter: disnake.ApplicationCommandInteraction,
        message_link: str = commands.Param(
            description="Link to the Discord QOTD message"
        ),
    ):

        # A Discord interaction must be acknowledged within 3 seconds.
        await inter.response.defer()
        ui_language = await get_interaction_language(inter)

        if inter.guild is None:
            await inter.edit_original_response(
                content=get_text(ui_language, "server_only")
            )
            return

        guild_id = inter.guild.id
        settings = await get_settings(guild_id)

        if not settings:
            await inter.edit_original_response(
                content=get_text(ui_language, "bot_not_configured")
            )
            return

        if not can_manage_qotd(inter, settings):
            await record_denied(inter, name="delete", details="Permission denied.")
            await inter.edit_original_response(
                content=get_text(ui_language, "delete_permission")
            )
            return

        link_parts = parse_discord_message_link(message_link)
        if link_parts is None:
            await inter.edit_original_response(
                content=get_text(ui_language, "invalid_message_link")
            )
            return

        link_guild_id, link_channel_id, message_id = link_parts
        if link_guild_id != guild_id:
            await inter.edit_original_response(
                content=get_text(ui_language, "invalid_message_link")
            )
            return

        qotd = await get_qotd_by_message_id(guild_id, message_id)

        if not qotd:
            await inter.edit_original_response(
                content=get_text(ui_language, "qotd_not_found_message")
            )
            return

        qotd_id = qotd["id"]
        qotd_number = qotd["qotd_number"] or qotd_id
        old_question = qotd["question"]
        channel_id = qotd["channel_id"]

        if not channel_id or int(channel_id) != link_channel_id:
            await inter.edit_original_response(
                content=get_text(ui_language, "invalid_message_link")
            )
            return

        async def apply_delete(button_inter):
            discord_message_deleted = False
            discord_thread_deleted = False

            # A message-created QOTD thread normally shares the starter message ID.
            # Prefer the explicitly stored thread ID, but retain this fallback for
            # older QOTDs created before thread_id was persisted.
            thread_id = qotd["thread_id"] or message_id
            if thread_id:
                thread = inter.guild.get_thread(int(thread_id))
                if thread is None:
                    try:
                        fetched = await bot.fetch_channel(int(thread_id))
                        # Never delete a regular channel if stale data points to one.
                        if getattr(fetched, "parent_id", None) is not None:
                            thread = fetched
                        else:
                            # No discussion thread was ever created for this QOTD.
                            discord_thread_deleted = True
                    except disnake.NotFound:
                        discord_thread_deleted = True  # Already absent.
                    except disnake.Forbidden:
                        logger.info("QOTD THREAD DELETE ERROR: no permission to access thread.")
                    except Exception as e:
                        logger.info(f"QOTD THREAD FETCH ERROR: {e}")

                if thread is not None:
                    try:
                        await thread.delete(reason=f"QOTD #{qotd_number} deleted by {inter.author}")
                        discord_thread_deleted = True
                    except disnake.NotFound:
                        discord_thread_deleted = True  # Already absent.
                    except disnake.Forbidden:
                        logger.info("QOTD THREAD DELETE ERROR: no permission to delete thread.")
                    except Exception as e:
                        logger.info(f"QOTD THREAD DELETE ERROR: {e}")

            if channel_id:
                channel = inter.guild.get_channel(channel_id)

                if channel is None:
                    try:
                        channel = await bot.fetch_channel(channel_id)
                    except Exception as e:
                        logger.info(f"QOTD DELETE CHANNEL ERROR: {e}")
                        channel = None

                if channel is not None:
                    try:
                        message = await channel.fetch_message(message_id)
                        await message.delete()
                        discord_message_deleted = True

                    except disnake.NotFound:
                        discord_message_deleted = True

                    except disnake.Forbidden:
                        logger.info("QOTD DELETE ERROR: no permission to delete message.")

                    except Exception as e:
                        logger.info(f"QOTD MESSAGE DELETE ERROR: {e}")

            deleted = await delete_qotd(guild_id, qotd_id)

            if not deleted:
                await button_inter.edit_original_response(
                    content=get_text(ui_language, "delete_db_failed"),
                    view=None,
                )
                return

            await add_log(
                guild_id=guild_id,
                action="delete",
                user_id=inter.author.id,
                qotd_id=qotd_id,
                details=get_text(
                    ui_language,
                    "log_detail_deleted",
                    number=qotd_number,
                    message_id=message_id,
                    question=old_question,
                    deleted=(discord_message_deleted and discord_thread_deleted)
                ) + f" Discussion thread deleted: {discord_thread_deleted}."
            )

            await record_success(
                inter,
                name="delete",
                details=(
                    "QOTD deleted successfully."
                    if (discord_message_deleted and discord_thread_deleted)
                    else "QOTD database row deleted; Discord message and/or discussion thread could not be deleted."
                ),
                target_id=message_id,
            )

            await button_inter.edit_original_response(
                content=get_text(
                    ui_language,
                    "deleted" if (discord_message_deleted and discord_thread_deleted) else "deleted_message_failed",
                    number=qotd_number,
                ),
                view=None,
            )

        view = ConfirmView(
            inter,
            ui_language,
            on_confirm=apply_delete,
            cancelled_key="delete_cancelled",
            action_id="delete",
        )

        await inter.edit_original_response(
            content=get_text(
                ui_language,
                "delete_confirm",
                number=qotd_number,
                question=shorten(old_question),
            ),
            view=view,
            allowed_mentions=disnake.AllowedMentions.none(),
        )
