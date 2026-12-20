# Copyright (c) 2026 Quello. All rights reserved.
"""Free built-in achievement catalogue, progress, info and leaderboard commands."""
import logging
import os

import disnake
from disnake.ext import commands

from achievement_catalog import ACHIEVEMENTS, BY_KEY, CATEGORY_NAMES, RARITY_NAMES, CATEGORIES
from commands.site_links import site_link_view
from achievement_service import (
    get_category_settings,
    get_notifications_enabled,
    set_category_enabled,
    set_notifications_enabled,
    sync_user_achievements,
)
from audit import record_denied, record_event, record_success
from locales import get_interaction_language, get_text
from permissions import is_bot_owner_or_server_owner

logger = logging.getLogger(__name__)


def _name(achievement, language):
    return achievement["names"].get(language, achievement["names"]["en"])


def _rarity(achievement, language):
    if not achievement.get("rarity"):
        return get_text(language, "achievement_pending_label")
    return RARITY_NAMES.get(language, RARITY_NAMES["en"])[achievement["rarity"]]


# Rarity order, worst to best, drives the catalogue position everywhere.
RARITY_RANK = {"common": 0, "uncommon": 1, "rare": 2, "epic": 3, "legendary": 4}


def _sorted_achievements(language):
    """The catalogue sorted by rarity (worst first), then by localized name."""
    return sorted(
        ACHIEVEMENTS,
        key=lambda item: (RARITY_RANK.get(item.get("rarity", "common"), 0), _name(item, language).lower()),
    )


# Embed colours matching the generated banners in assets/achievements/.
RARITY_EMBED_COLORS = {
    "common": 0x9AA4B8,
    "uncommon": 0x57D98E,
    "rare": 0x5885FF,
    "epic": 0xA855F7,
    "legendary": 0xF5B942,
}
PENDING_EMBED_COLOR = 0x8B5CF6

BANNER_ASSETS_DIR = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "assets", "achievements"
)


def _banner_file(achievement):
    """The generated banner PNG for this achievement, if it is bundled."""
    path = os.path.join(BANNER_ASSETS_DIR, achievement["key"] + ".png")
    return disnake.File(path, filename="achievement.png") if os.path.isfile(path) else None


async def _notify_unlocks(member, guild_id, language, new_keys):
    if not new_keys or not await get_notifications_enabled(guild_id, member.id):
        return
    # One card per achievement: the generated banner attached to the DM embed.
    for key in new_keys:
        achievement = BY_KEY.get(key)
        if achievement is None:
            continue
        color = RARITY_EMBED_COLORS.get(achievement.get("rarity"), PENDING_EMBED_COLOR)
        embed = disnake.Embed(
            description=achievement["descriptions"].get(language, achievement["descriptions"]["en"]),
            color=disnake.Color(color),
        )
        file = _banner_file(achievement)
        if file is not None:
            embed.set_image(url="attachment://achievement.png")
        try:
            await member.send(
                content=get_text(
                    language, "achievement_unlocked_dm",
                    name=_name(achievement, language), rarity=_rarity(achievement, language),
                ),
                embed=embed,
                file=file,
            )
        except Exception:
            logger.debug("Achievement DM could not be delivered to user %s", member.id, exc_info=True)


class AchievementBrowserView(disnake.ui.View):
    """/achievements: an alphabetical dropdown over the catalogue with a detail card."""

    def __init__(self, inter, language):
        super().__init__(timeout=240)
        self.inter = inter
        self.language = language
        self.selected = None
        self._refresh_select()

    def _refresh_select(self):
        for child in list(self.children):
            if isinstance(child, disnake.ui.StringSelect):
                self.remove_item(child)
        options = [
            disnake.SelectOption(
                label=_name(item, self.language)[:100],
                value=item["key"],
                default=(item["key"] == self.selected),
            )
            for item in _sorted_achievements(self.language)
        ]
        select = disnake.ui.StringSelect(
            placeholder=get_text(self.language, "achievement_select_placeholder"),
            options=options,
            min_values=1,
            max_values=1,
            row=0,
        )
        select.callback = self._on_pick
        self.add_item(select)

    async def _list_embed(self):
        settings = await get_category_settings(self.inter.guild.id)
        embed = disnake.Embed(
            title=get_text(self.language, "achievement_catalog_title"),
            description=get_text(self.language, "achievement_catalog_description"),
            color=disnake.Color.blurple(),
        )
        names = "\n".join(_name(item, self.language) for item in _sorted_achievements(self.language))
        embed.add_field(name=get_text(self.language, "achievement_names_label"), value=names[:1024], inline=False)
        disabled = [CATEGORY_NAMES.get(self.language, CATEGORY_NAMES["en"])[c]
                    for c in CATEGORIES if not settings.get(c, True)]
        if disabled:
            embed.set_footer(text=get_text(self.language, "achievement_disabled_label") + ": " + ", ".join(disabled))
        return embed

    async def _detail_response(self, key, edit_target):
        definition = BY_KEY.get(key)
        if definition is None:
            return
        item = None
        category_enabled = True
        try:
            state = await sync_user_achievements(self.inter.guild.id, self.inter.author.id)
            await _notify_unlocks(self.inter.author, self.inter.guild.id, "en", state["newly_unlocked"])
            item = next(row for row in state["progress"] if row["key"] == key)
            category_enabled = state["category_settings"].get(definition["category"], True)
        except Exception:
            logger.exception("Achievement detail failed")

        color = RARITY_EMBED_COLORS.get(definition.get("rarity"), PENDING_EMBED_COLOR)
        embed = disnake.Embed(
            title=get_text(self.language, "achievement_info_title", name=_name(definition, self.language)),
            description=get_text(self.language, "achievement_info_description", description=definition["descriptions"].get(self.language, definition["descriptions"]["en"])),
            color=disnake.Color(color),
        )
        embed.add_field(name=get_text(self.language, "achievement_rarity_label"), value=_rarity(definition, self.language), inline=True)
        embed.add_field(name=get_text(self.language, "achievement_category_label"), value=CATEGORY_NAMES.get(self.language, CATEGORY_NAMES["en"])[definition["category"]], inline=True)
        if item is not None and item["target"] is not None:
            embed.add_field(
                name=get_text(self.language, "achievement_requirement_label"),
                value=get_text(self.language, "achievement_info_progress", current=item["current"], target=item["target"]),
                inline=True,
            )
        if item is not None and item["unlocked"]:
            status_value = "✅ " + get_text(self.language, "achievement_unlocked")
        elif not category_enabled:
            status_value = get_text(self.language, "achievement_disabled_label")
        else:
            status_value = get_text(self.language, "achievement_locked")
        embed.add_field(name=get_text(self.language, "achievement_unlocked_label"), value=status_value, inline=False)
        file = _banner_file(definition)
        if file is not None:
            embed.set_image(url="attachment://achievement.png")
        self.selected = key
        self._refresh_select()
        kwargs = {"embed": embed, "view": self, "allowed_mentions": disnake.AllowedMentions.none()}
        if file is not None:
            kwargs["files"] = [file]
            kwargs["attachments"] = []
        await edit_target(**kwargs)

    async def _on_pick(self, select_inter):
        await select_inter.response.defer()
        await self._detail_response(select_inter.values[0], select_inter.message.edit)

    async def _on_back(self, button_inter):
        await button_inter.response.defer()
        self.selected = None
        self._refresh_select()
        await button_inter.message.edit(
            embed=await self._list_embed(),
            view=self,
            attachments=[],
        )


def setup_commands(bot):
    @bot.slash_command(name="achievements", description="Browse Quello's built-in achievements", contexts=disnake.InteractionContextTypes(guild=True))
    async def achievements(inter: disnake.ApplicationCommandInteraction):
        await inter.response.defer()
        language = await get_interaction_language(inter)
        if inter.guild is None:
            await inter.edit_original_response(content=get_text(language, "server_only"))
            return
        try:
            view = AchievementBrowserView(inter, language)
            back = disnake.ui.Button(
                label=get_text(language, "achievement_back_to_list"),
                style=disnake.ButtonStyle.secondary,
                row=1,
            )
            back.callback = view._on_back
            view.add_item(back)
            await record_success(inter, name="achievements", details="Achievement catalogue viewed.")
            await inter.edit_original_response(embed=await view._list_embed(), view=view)
        except Exception:
            logger.exception("Achievement catalogue failed")
            await inter.edit_original_response(content=get_text(language, "achievement_failed"))

    @bot.slash_command(name="achievement_settings", description="Manage achievement categories and unlock notifications", contexts=disnake.InteractionContextTypes(guild=True))
    async def achievement_settings(
        inter: disnake.ApplicationCommandInteraction,
        category: str = commands.Param(
            description="Achievement category to enable or disable",
            choices=[disnake.OptionChoice(item.title(), item) for item in CATEGORIES],
            default=None,
        ),
        enabled: bool = commands.Param(description="Enable or disable the selected category", default=None),
        notifications: bool = commands.Param(description="Enable or disable your achievement unlock DMs", default=None),
    ):
        await inter.response.defer(ephemeral=True)
        language = await get_interaction_language(inter)
        if inter.guild is None:
            await inter.edit_original_response(content=get_text(language, "server_only"))
            return
        try:
            if category is not None:
                is_admin = bool(getattr(getattr(inter.author, "guild_permissions", None), "administrator", False))
                if not (is_bot_owner_or_server_owner(inter) or is_admin):
                    await record_denied(inter, name="achievement_settings", details="Category settings permission denied.")
                    await inter.edit_original_response(content=get_text(language, "schedule_permission"))
                    return
                if enabled is None:
                    await inter.edit_original_response(content=get_text(language, "achievement_settings_invalid"))
                    return
                await set_category_enabled(inter.guild.id, category, enabled)
                await record_event(guild_id=inter.guild.id, interaction_type="achievement_settings", name="category_updated", status="success", user_id=inter.author.id, details=f"category={category}; enabled={enabled}")
            if notifications is not None:
                await set_notifications_enabled(inter.guild.id, inter.author.id, notifications)
                await record_event(guild_id=inter.guild.id, interaction_type="achievement_settings", name="notifications_updated", status="success", user_id=inter.author.id, details=f"enabled={notifications}")
            if category is None and enabled is None and notifications is None:
                category_state = await get_category_settings(inter.guild.id)
                lines = [get_text(language, "achievement_category_status", category=CATEGORY_NAMES.get(language, CATEGORY_NAMES["en"])[key], status=get_text(language, "achievement_enabled" if value else "achievement_disabled")) for key, value in category_state.items()]
                notification_state = await get_notifications_enabled(inter.guild.id, inter.author.id)
                lines.append(get_text(language, "achievement_notifications_status", status=get_text(language, "achievement_notifications_on" if notification_state else "achievement_notifications_off")))
                await inter.edit_original_response(content=get_text(language, "achievement_settings_title") + "\n" + "\n".join(lines), view=site_link_view(language, inter.guild_id, "achievements"))
                return
            if category is None and enabled is not None:
                await inter.edit_original_response(content=get_text(language, "achievement_settings_invalid"))
                return
            await inter.edit_original_response(content=get_text(language, "achievement_settings_updated"), view=site_link_view(language, inter.guild_id, "achievements"))
        except Exception:
            logger.exception("Achievement settings update failed")
            await inter.edit_original_response(content=get_text(language, "achievement_failed"))
