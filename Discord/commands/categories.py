# Copyright (c) 2026 Quello. All rights reserved.
"""Manage server-specific QOTD categories."""
import disnake
from disnake.ext import commands

from audit import record_denied, record_event
from database import (
    create_qotd_category,
    delete_qotd_category,
    list_qotd_categories,
    get_settings,
)
from locales import get_interaction_language, get_text
from permissions import can_manage_qotd


def setup_commands(bot):
    @bot.slash_command(
        name="qotd_category",
        description="List, create or delete this server's QOTD categories",
        contexts=disnake.InteractionContextTypes(guild=True),
    )
    async def qotd_category(
        inter: disnake.ApplicationCommandInteraction,
        action: str = commands.Param(
            description="What to do with QOTD categories",
            choices=[
                disnake.OptionChoice("List categories", "list"),
                disnake.OptionChoice("Create category", "create"),
                disnake.OptionChoice("Delete category", "delete"),
            ],
        ),
        name: str = commands.Param(description="Category name (for create/delete)", default=None),
    ):
        await inter.response.defer(ephemeral=True)
        language = await get_interaction_language(inter)
        if inter.guild is None:
            await inter.edit_original_response(content=get_text(language, "server_only"))
            return

        if action == "list":
            categories = await list_qotd_categories(inter.guild.id)
            rendered = "\n".join(f"• {item['name']}" for item in categories)
            await inter.edit_original_response(
                content=get_text(language, "category_list", categories=rendered or "—")
            )
            return

        settings = await get_settings(inter.guild.id)
        permission_settings = settings or {"allowed_role_ids": None, "allowed_role_id": None}
        if not can_manage_qotd(inter, permission_settings):
            await record_denied(inter, name="qotd_category", details=f"Permission denied for action={action}.")
            await inter.edit_original_response(content=get_text(language, "no_permission_qotd"))
            return
        if not name or not name.strip():
            await inter.edit_original_response(content=get_text(language, "category_name_required"))
            return

        try:
            if action == "create":
                created = await create_qotd_category(inter.guild.id, name, inter.author.id)
                await record_event(
                    guild_id=inter.guild.id, interaction_type="qotd_category",
                    name="created", status="success", user_id=inter.author.id,
                    details=f"Category created: {created['name']}",
                )
                await inter.edit_original_response(content=get_text(language, "category_created", name=created["name"]))
            else:
                deleted = await delete_qotd_category(inter.guild.id, name)
                if not deleted:
                    await inter.edit_original_response(content=get_text(language, "category_not_found", categories=", ".join(x["name"] for x in await list_qotd_categories(inter.guild.id)) or "—"))
                    return
                await record_event(
                    guild_id=inter.guild.id, interaction_type="qotd_category",
                    name="deleted", status="success", user_id=inter.author.id,
                    details=f"Category deleted: {name.strip()}",
                )
                await inter.edit_original_response(content=get_text(language, "category_deleted", name=name.strip()))
        except ValueError as exc:
            await inter.edit_original_response(content=get_text(language, "category_invalid", error=str(exc)))
