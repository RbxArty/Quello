# Copyright (c) 2026 Quello. All rights reserved.
import logging
import disnake
from disnake.ext import commands

from permissions import is_bot_owner_or_server_owner, get_allowed_role_ids, can_manage_qotd
from discord_links import parse_discord_message_link


from database import (
    get_settings,
    get_qotd_by_message_id,
    edit_qotd,
    update_qotd_message,
    add_log,
)

from locales import get_text, get_interaction_language


from audit import record_success, record_denied
from confirm import ConfirmView, shorten
from qotd_message import build_qotd_message

logger = logging.getLogger(__name__)

def setup_commands(bot):

    @bot.slash_command(
        name="edit",
        description="Edit an existing QOTD using its Discord message link"
    )
    async def qotd_edit(
        inter: disnake.ApplicationCommandInteraction,
        message_link: str = commands.Param(
            description="Link to the Discord QOTD message"
        ),
        question: str = commands.Param(description="New question", max_length=1500),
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
            await record_denied(inter, name="edit", details="Permission denied.")
            await inter.edit_original_response(
                content=get_text(ui_language, "edit_permission")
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
        old_question = qotd["question"]
        channel_id = qotd["channel_id"]

        if not channel_id:
            await inter.edit_original_response(
                content=get_text(ui_language, "no_saved_channel")
            )
            return

        if int(channel_id) != link_channel_id:
            await inter.edit_original_response(
                content=get_text(ui_language, "invalid_message_link")
            )
            return

        channel = inter.guild.get_channel(channel_id)

        if channel is None:
            try:
                channel = await bot.fetch_channel(channel_id)
            except Exception as e:
                logger.info(f"QOTD EDIT CHANNEL ERROR: {e}")
                channel = None

        if channel is None:
            await inter.edit_original_response(
                content=get_text(ui_language, "channel_not_found")
            )
            return

        try:
            message = await channel.fetch_message(message_id)
        except disnake.NotFound:
            await inter.edit_original_response(
                content=get_text(ui_language, "message_not_found")
            )
            return
        except disnake.Forbidden:
            await inter.edit_original_response(
                content=get_text(ui_language, "message_access_denied")
            )
            return
        except Exception as e:
            logger.info(f"QOTD EDIT MESSAGE FETCH ERROR: {e}")
            await inter.edit_original_response(
                content=get_text(ui_language, "message_fetch_failed")
            )
            return

        role_id = settings["role_id"]
        role = inter.guild.get_role(int(role_id)) if role_id is not None else None
        if role_id is not None and role is None:
            await inter.edit_original_response(
                content=get_text(ui_language, "qotd_role_not_found")
            )
            return

        language = qotd["language"] or "en"
        qotd_number = qotd["qotd_number"] or qotd_id

        suggested_by_id = qotd["suggested_by_id"] if "suggested_by_id" in qotd.keys() else None
        try:
            new_content, allowed_mentions = build_qotd_message(
                language=language, number=qotd_number, question=question,
                role=role, suggested_by_id=suggested_by_id,
                mention_everyone=bool(settings["mention_everyone"]),
                mention_here=bool(settings["mention_here"]),
            )
        except ValueError:
            await inter.edit_original_response(content=get_text(ui_language, "qotd_too_long"))
            return

        async def apply_edit(button_inter):
            async def reply(key, **kwargs):
                await button_inter.edit_original_response(
                    content=get_text(ui_language, key, **kwargs),
                    view=None,
                )

            # expected_question pins this write to the text we showed in the
            # confirmation. If someone else (or this admin in another tab)
            # already changed or deleted this QOTD while this dialog was
            # open, the row no longer matches and the update is skipped
            # instead of silently overwriting their edit.
            updated = await edit_qotd(guild_id, qotd_id, question, expected_question=old_question)
            if not updated:
                await reply("database_update_failed")
                return

            try:
                await message.edit(
                    content=new_content,
                    allowed_mentions=allowed_mentions
                )
            except disnake.Forbidden:
                await edit_qotd(guild_id, qotd_id, old_question)
                await reply("message_edit_denied")
                return
            except disnake.NotFound:
                await edit_qotd(guild_id, qotd_id, old_question)
                await reply("message_no_longer_exists")
                return
            except Exception as e:
                try:
                    await edit_qotd(guild_id, qotd_id, old_question)
                except Exception:
                    logger.exception("Could not roll back QOTD question after Discord edit failure")
                logger.info(f"QOTD EDIT MESSAGE ERROR: {e}")
                await reply("message_edit_failed")
                return

            await update_qotd_message(
                qotd_id,
                channel_id,
                message_id
            )

            await add_log(
                guild_id=guild_id,
                action="edit",
                user_id=inter.author.id,
                qotd_id=qotd_id,
                details=get_text(
                    ui_language,
                    "log_detail_edited",
                    old_question=old_question,
                    question=question,
                    message_id=message_id
                )
            )

            await record_success(inter, name="edit", details="QOTD edited successfully.", target_id=message_id)

            await reply("edited", number=qotd_number)

        view = ConfirmView(
            inter,
            ui_language,
            on_confirm=apply_edit,
            cancelled_key="edit_cancelled",
            action_id="edit",
        )

        await inter.edit_original_response(
            content=get_text(
                ui_language,
                "edit_confirm",
                number=qotd_number,
                old_question=shorten(old_question),
                question=shorten(question),
            ),
            view=view,
            allowed_mentions=disnake.AllowedMentions.none(),
        )
