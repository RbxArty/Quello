# Copyright (c) 2026 Quello. All rights reserved.
"""Destructive owner-only wipes: /wipe_server_data (guild owner / bot owner)
and /wipe_all_data (Quello creator only). Both keep every server's /setup
configuration (channel, roles, language), its publish schedule and the
audit_logs trail — audit history is never erased under any circumstances."""
import logging

import disnake
from disnake.ext import commands

from audit import record_denied, record_event
from config import BOT_OWNER_ID
from confirm import ConfirmView
from database import wipe_all_guilds_data, wipe_guild_data
from locales import get_guild_language, get_text

logger = logging.getLogger(__name__)


def _wipe_denied(language):
    return get_text(language, "wipe_denied")


async def _is_guild_owner_or_bot_owner(inter):
    """Server creator (Discord guild owner) or the Quello bot owner."""
    if inter.guild is not None and inter.author.id == inter.guild.owner_id:
        return True
    return inter.author.id == BOT_OWNER_ID


def _format_summary(summary):
    parts = []
    for table, count in summary.items():
        if count and count > 0:
            parts.append(f"{table}: {count}")
    return ", ".join(parts) if parts else "-"


def setup_wipe_commands(bot):
    @bot.slash_command(
        name="wipe_server_data",
        description=get_text("en", "wipe_server_desc"),
        contexts=disnake.InteractionContextTypes(guild=True),
        default_member_permissions=disnake.Permissions(administrator=True),
    )
    async def wipe_server_data(inter: disnake.ApplicationCommandInteraction):
        await inter.response.defer(ephemeral=True)
        if not await _is_guild_owner_or_bot_owner(inter):
            await record_denied(inter, name="wipe_server_data", details="Non-owner attempted wipe_server_data.")
            await inter.edit_original_response(content=_wipe_denied(await get_guild_language(inter.guild.id)))
            return

        language = await get_guild_language(inter.guild.id)

        async def do_wipe(button_inter):
            summary = await wipe_guild_data(inter.guild.id)
            await record_event(
                guild_id=inter.guild.id,
                interaction_type="command",
                name="wipe_server_data",
                status="success",
                user_id=inter.author.id,
                details="Server data wiped (kept /setup config; audit trail preserved).",
            )
            total = sum(v for k, v in summary.items() if k != "guilds")
            if total <= 0:
                await button_inter.edit_original_response(
                    content=get_text(language, "wipe_empty"), view=None
                )
                return
            await button_inter.edit_original_response(
                content=get_text(
                    language, "wipe_done",
                    guild=inter.guild.name, summary=_format_summary(summary),
                ),
                view=None,
            )

        view = ConfirmView(
            inter,
            language,
            do_wipe,
            cancelled_key="wipe_cancelled",
            action_id="wipe_server_data",
        )
        await inter.edit_original_response(
            content=get_text(language, "wipe_confirm", guild=inter.guild.name),
            view=view,
        )

    @bot.slash_command(
        name="wipe_all_data",
        description=get_text("en", "wipe_all_desc"),
        contexts=disnake.InteractionContextTypes(bot_dm=True),
    )
    async def wipe_all_data(inter: disnake.ApplicationCommandInteraction):
        await inter.response.defer(ephemeral=True)
        if inter.author.id != BOT_OWNER_ID:
            await record_denied(inter, name="wipe_all_data", details="Non-owner attempted wipe_all_data.")
            await inter.edit_original_response(content=get_text("en", "wipe_denied_all"))
            return

        async def do_wipe(button_inter):
            totals = await wipe_all_guilds_data()
            await record_event(
                guild_id=None,
                interaction_type="command",
                name="wipe_all_data",
                status="success",
                user_id=inter.author.id,
                details=f"ALL servers' data wiped (kept /setup config; audit preserved): {totals}",
            )
            # Persistent DM receipt: the ephemeral reply disappears, the DM stays.
            try:
                owner = bot.get_user(BOT_OWNER_ID) or await bot.fetch_user(BOT_OWNER_ID)
                if owner is not None:
                    await owner.send(
                        get_text("en", "wipe_all_owner_dm", guilds=totals.get("guilds", 0), summary=_format_summary(totals))
                        + " " + get_text("en", "undo_hint", batch=totals.get("batch_id", 0))
                    )
            except (disnake.Forbidden, disnake.HTTPException):
                logger.exception("Could not DM the wipe_all_data receipt.")
            await button_inter.edit_original_response(
                content=get_text("en", "wipe_done_all", guilds=totals.get("guilds", 0), summary=_format_summary(totals)),
                view=None,
            )

        from database import count_configured_guilds
        guild_count = await count_configured_guilds()
        view = ConfirmView(
            inter,
            "en",
            do_wipe,
            cancelled_key="wipe_cancelled",
            action_id="wipe_all_data",
        )
        await inter.edit_original_response(
            content=get_text("en", "wipe_confirm_all", guilds=guild_count),
            view=view,
        )

    @bot.slash_command(
        name="undo_wipe",
        description=get_text("en", "undo_wipe_desc"),
        contexts=disnake.InteractionContextTypes(bot_dm=True),
    )
    async def undo_wipe(
        inter: disnake.ApplicationCommandInteraction,
        batch: str = commands.Param(description="Batch ID from the wipe_all_data DM", max_length=10),
    ):
        await inter.response.defer(ephemeral=True)
        if inter.author.id != BOT_OWNER_ID:
            await record_denied(inter, name="undo_wipe", details="Non-owner attempted undo_wipe.")
            await inter.edit_original_response(content=get_text("en", "wipe_denied_all"))
            return
        if not batch.isdigit():
            await inter.edit_original_response(content=get_text("en", "undo_wipe_invalid"))
            return
        from database import list_wipe_batches, undo_wipe_batch
        batches = await list_wipe_batches()
        if not any(str(item["batch_id"]) == batch for item in batches):
            await inter.edit_original_response(
                content=get_text("en", "undo_wipe_not_found", batch=batch)
                + "\n" + get_text("en", "undo_wipe_available",
                                  batches=", ".join(str(item["batch_id"]) for item in batches) or "-"))
            return
        summary = await undo_wipe_batch(int(batch))
        await record_event(
            guild_id=None, interaction_type="command", name="undo_wipe",
            status="success", user_id=inter.author.id,
            details=f"Wipe batch {batch} restored: {summary}",
        )
        await inter.edit_original_response(
            content=get_text("en", "undo_wipe_done", batch=batch, summary=_format_summary(summary)))
