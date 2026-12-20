# Copyright (c) 2026 Quello. All rights reserved.
import disnake
from disnake.ext import commands

from permissions import is_bot_owner_or_server_owner
from discord_links import parse_discord_message_link

from database import get_qotd_by_message_id
from locales import get_text, get_interaction_language


from audit import record_success, record_denied

def setup_commands(bot):

    @bot.slash_command(
        name="info",
        description="Show information about a QOTD using its Discord message link"
    )
    async def qotd_info(
        inter: disnake.ApplicationCommandInteraction,
        message_link: str = commands.Param(
            description="Link to the Discord QOTD message"
        ),
    ):
        # ==========================================
        # DEFER IMMEDIATELY
        # Prevents "Unknown interaction" if database
        # or other processing takes more than 3 seconds.
        # ==========================================

        await inter.response.defer(ephemeral=False)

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

        # ==========================================
        # PERMISSIONS
        # ==========================================

        if not is_bot_owner_or_server_owner(inter):
            await record_denied(inter, name="info", details="Permission denied.")
            await inter.edit_original_response(
                content=get_text(ui_language, "owner_only")
            )
            return

        # ==========================================
        # VALIDATE MESSAGE LINK
        # ==========================================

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

        # ==========================================
        # FIND QOTD BY DISCORD MESSAGE ID
        # ==========================================

        qotd = await get_qotd_by_message_id(
            guild_id,
            message_id
        )

        if not qotd:
            await inter.edit_original_response(
                content=get_text(ui_language, "qotd_not_found_message")
            )
            return

        # ==========================================
        # QOTD DATA
        # aiosqlite.Row does not support .get()
        # ==========================================

        qotd_id = qotd["id"]

        qotd_number = qotd["qotd_number"]
        if qotd_number is None:
            qotd_number = qotd_id

        question = qotd["question"]
        if question is None:
            question = get_text(ui_language, "unknown")

        language = qotd["language"]
        if language is None:
            language = "en"

        author_id = qotd["author_id"]

        created_at = qotd["created_at"]
        if created_at is None:
            created_at = get_text(ui_language, "unknown")

        channel_id = qotd["channel_id"]
        saved_message_id = qotd["message_id"]

        if not channel_id or int(channel_id) != link_channel_id:
            await inter.edit_original_response(
                content=get_text(ui_language, "invalid_message_link")
            )
            return

        # ==========================================
        # LANGUAGE
        # ==========================================

        language_key = {"en": "english", "ru": "russian", "de": "german", "fr": "french", "it": "italian"}.get(language, "english")
        language_name = get_text(ui_language, f"language_{language_key}")

        # ==========================================
        # AUTHOR
        # ==========================================

        if author_id:
            author = inter.guild.get_member(author_id)

            if author:
                author_text = author.mention
            else:
                author_text = f"<@{author_id}>"
        else:
            author_text = get_text(ui_language, "unknown")

        # ==========================================
        # CHANNEL
        # ==========================================

        if channel_id:
            channel = inter.guild.get_channel(channel_id)

            if channel:
                channel_text = channel.mention
            else:
                channel_text = f"<#{channel_id}>"
        else:
            channel_text = get_text(ui_language, "unknown")

        # ==========================================
        # MESSAGE LINK
        # ==========================================

        if channel_id and saved_message_id:
            message_link = (
                f"https://discord.com/channels/"
                f"{guild_id}/"
                f"{channel_id}/"
                f"{saved_message_id}"
            )
        else:
            message_link = None

        # ==========================================
        # EMBED
        # ==========================================

        embed = disnake.Embed(
            title=get_text(ui_language, "info_title", number=qotd_number),
            description=f"> {question}"
        )

        embed.add_field(
            name=get_text(ui_language, "field_language"),
            value=language_name,
            inline=True
        )

        embed.add_field(
            name=get_text(ui_language, "field_author"),
            value=author_text,
            inline=True
        )

        embed.add_field(
            name=get_text(ui_language, "field_qotd_id"),
            value=str(qotd_id),
            inline=True
        )

        embed.add_field(
            name=get_text(ui_language, "category_label"),
            value=qotd["category_name"] or get_text(ui_language, "category_none"),
            inline=True,
        )

        embed.add_field(
            name=get_text(ui_language, "field_created"),
            value=str(created_at),
            inline=False
        )

        embed.add_field(
            name=get_text(ui_language, "field_channel"),
            value=channel_text,
            inline=True
        )

        embed.add_field(
            name=get_text(ui_language, "field_message_id"),
            value=str(saved_message_id),
            inline=True
        )

        if message_link:
            embed.add_field(
                name=get_text(ui_language, "field_message"),
                value=f"[{get_text(ui_language, 'jump_to_message')}]({message_link})",
                inline=False
            )

        # ==========================================
        # SEND DEFERRED RESPONSE
        # ==========================================

        await record_success(inter, name="info", details="QOTD information viewed.", target_id=message_id)

        await inter.edit_original_response(
            content=None,
            embed=embed
        )
