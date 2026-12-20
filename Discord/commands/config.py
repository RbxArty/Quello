# Copyright (c) 2026 Quello. All rights reserved.
import logging

import disnake

from audit import record_denied, record_success
from database import add_log, get_settings, update_settings_fields
from locales import _invalidate_language_cache, get_interaction_language, get_text
from commands.site_links import site_page_url
from permissions import can_manage_server_settings

logger = logging.getLogger(__name__)

EDITOR_TIMEOUT = 300  # seconds

# setting name -> database column
SETTING_FIELDS = {
    "allowed_role": "allowed_role_id",
    "mention_role": "role_id",
    "qotd_channel": "qotd_channel_id",
    "announcement_channel": "announcement_channel_id",
    "weekly_summary_channel": "weekly_summary_channel_id",
    "bot_language": "bot_language",
    "mention_everyone": "mention_everyone",
    "mention_here": "mention_here",
    "inactivity_leave": "inactivity_leave_months",
}
INACTIVITY_OPTIONS = (0, 1, 3, 6, 12)
INACTIVITY_OPTION_KEYS = {
    0: "inactivity_opt_never",
    1: "inactivity_opt_1",
    3: "inactivity_opt_3",
    6: "inactivity_opt_6",
    12: "inactivity_opt_12",
}
ROLE_SETTINGS = ("allowed_role", "mention_role")
CHANNEL_SETTINGS = ("qotd_channel", "announcement_channel", "weekly_summary_channel")
TOGGLE_SETTINGS = ("mention_everyone", "mention_here")
CLEARABLE_SETTINGS = ("mention_role", "qotd_channel", "announcement_channel", "weekly_summary_channel")


def _setting_label(language, setting):
    """Human-readable name of a setting, used by the menu, embed and log."""
    if setting == "allowed_role":
        return get_text(language, "allowed_role")
    if setting == "mention_role":
        return get_text(language, "mention_role")
    if setting == "qotd_channel":
        return get_text(language, "qotd_channel")
    if setting == "announcement_channel":
        return get_text(language, "announcement_channel")
    if setting == "weekly_summary_channel":
        return get_text(language, "weekly_summary_channel")
    if setting == "bot_language":
        return get_text(language, "config_bot_language")
    if setting == "mention_everyone":
        return "@everyone"
    if setting == "inactivity_leave":
        return get_text(language, "inactivity_leave_label")
    return "@here"


class ConfigEditorView(disnake.ui.View):
    """Interactive /config: stage changes to single settings, then save them together."""

    def __init__(self, inter, language, settings):
        super().__init__(timeout=EDITOR_TIMEOUT)
        self.inter = inter
        self.guild = inter.guild
        self.language = language
        self.finished = False
        self.editing = None
        self.pending = {}
        self.current = {
            field: settings[field] for field in SETTING_FIELDS.values()
        }
        self._rebuild()

    # ------------------------------------------------------------------
    # State helpers
    # ------------------------------------------------------------------

    def _value(self, setting):
        field = SETTING_FIELDS[setting]
        return self.pending[field] if field in self.pending else self.current[field]

    def _stage(self, setting, value):
        field = SETTING_FIELDS[setting]
        if value == self.current[field]:
            self.pending.pop(field, None)
        else:
            self.pending[field] = value

    def _is_changed(self, setting):
        return SETTING_FIELDS[setting] in self.pending

    def _role_text(self, role_id):
        if role_id is None:
            return get_text(self.language, "not_configured")
        role = self.guild.get_role(int(role_id))
        return role.mention if role else get_text(self.language, "not_found")

    def _channel_text(self, channel_id):
        if channel_id is None:
            return get_text(self.language, "not_configured")
        channel = self.guild.get_channel(int(channel_id))
        return channel.mention if channel else get_text(self.language, "not_found")

    def _display(self, setting):
        value = self._value(setting)
        if setting in ROLE_SETTINGS:
            return self._role_text(value)
        if setting in CHANNEL_SETTINGS:
            return self._channel_text(value)
        if setting == "bot_language":
            return get_text(self.language, "setup_language_ru" if value == "ru" else "setup_language_en")
        if setting == "inactivity_leave":
            months = 12
            try:
                months = int(value)
            except (TypeError, ValueError):
                pass
            return get_text(self.language, INACTIVITY_OPTION_KEYS.get(months, "inactivity_opt_12"))
        return get_text(self.language, "setting_on" if value else "setting_off")

    # ------------------------------------------------------------------
    # Embed
    # ------------------------------------------------------------------

    def build_embed(self):
        embed = disnake.Embed(
            title=get_text(self.language, "config_title"),
            description=(
                get_text(self.language, "config_description", guild=self.guild.name)
                + "\n\n"
                + get_text(self.language, "config_editor_hint")
            ),
        )
        layout = (
            ("mention_role", False),
            ("allowed_role", False),
            ("mention_everyone", True),
            ("mention_here", True),
            ("qotd_channel", True),
            ("announcement_channel", True),
            ("weekly_summary_channel", True),
            ("bot_language", False),
            ("inactivity_leave", False),
        )
        for setting, inline in layout:
            name = _setting_label(self.language, setting)
            if self._is_changed(setting):
                name = f"✏️ {name}"
            embed.add_field(name=name, value=self._display(setting), inline=inline)
        if self.pending:
            embed.set_footer(text=get_text(self.language, "config_unsaved", count=len(self.pending)))
        return embed

    # ------------------------------------------------------------------
    # Components
    # ------------------------------------------------------------------

    def _rebuild(self):
        self.clear_items()

        options = [
            disnake.SelectOption(
                label=_setting_label(self.language, setting),
                value=setting,
                default=(setting == self.editing),
            )
            for setting in SETTING_FIELDS
        ]
        chooser = disnake.ui.StringSelect(
            placeholder=get_text(self.language, "config_select_placeholder"),
            options=options,
            min_values=1,
            max_values=1,
            row=0,
        )
        chooser.callback = self._on_choose_setting
        self.add_item(chooser)

        if self.editing in ROLE_SETTINGS:
            picker = disnake.ui.RoleSelect(
                placeholder=get_text(self.language, "config_pick_role"),
                min_values=1,
                max_values=1,
                row=1,
            )
            picker.callback = self._on_pick_role
            self.add_item(picker)
        elif self.editing in CHANNEL_SETTINGS:
            picker = disnake.ui.ChannelSelect(
                placeholder=get_text(self.language, "config_pick_channel"),
                channel_types=[disnake.ChannelType.text],
                min_values=1,
                max_values=1,
                row=1,
            )
            picker.callback = self._on_pick_channel
            self.add_item(picker)
        elif self.editing == "bot_language":
            picker = disnake.ui.StringSelect(
                placeholder=get_text(self.language, "config_pick_language"),
                options=[
                    disnake.SelectOption(label=get_text(self.language, f"setup_language_{code}"), value=code,
                                         default=self._value("bot_language") == code)
                    for code in ("en", "ru", "de", "fr", "it")
                ],
                min_values=1,
                max_values=1,
                row=1,
            )
            picker.callback = self._on_pick_language
            self.add_item(picker)
        elif self.editing == "inactivity_leave":
            current_months = 12
            try:
                current_months = int(self._value("inactivity_leave"))
            except (TypeError, ValueError):
                pass
            picker = disnake.ui.StringSelect(
                placeholder=get_text(self.language, "config_pick_inactivity"),
                options=[
                    disnake.SelectOption(
                        label=get_text(self.language, INACTIVITY_OPTION_KEYS.get(months, "inactivity_opt_12")),
                        value=str(months),
                        default=current_months == months,
                    )
                    for months in INACTIVITY_OPTIONS
                ],
                min_values=1,
                max_values=1,
                row=1,
            )
            picker.callback = self._on_pick_inactivity
            self.add_item(picker)
        elif self.editing in TOGGLE_SETTINGS:
            enabled = bool(self._value(self.editing))
            enable = disnake.ui.Button(
                label=get_text(self.language, "config_enable_button"),
                style=disnake.ButtonStyle.success if not enabled else disnake.ButtonStyle.secondary,
                disabled=enabled,
                row=1,
            )
            disable = disnake.ui.Button(
                label=get_text(self.language, "config_disable_button"),
                style=disnake.ButtonStyle.danger if enabled else disnake.ButtonStyle.secondary,
                disabled=not enabled,
                row=1,
            )
            enable.callback = self._on_enable
            disable.callback = self._on_disable
            self.add_item(enable)
            self.add_item(disable)

        if self.editing in CLEARABLE_SETTINGS:
            clear = disnake.ui.Button(
                label=get_text(self.language, "config_clear_button"),
                style=disnake.ButtonStyle.secondary,
                disabled=self._value(self.editing) is None,
                row=2,
            )
            clear.callback = self._on_clear
            self.add_item(clear)

        save = disnake.ui.Button(
            label=get_text(self.language, "config_save_button"),
            style=disnake.ButtonStyle.success,
            disabled=not self.pending,
            row=3,
        )
        discard = disnake.ui.Button(
            label=get_text(self.language, "config_discard_button"),
            style=disnake.ButtonStyle.danger,
            row=3,
        )
        save.callback = self._on_save
        discard.callback = self._on_discard
        self.add_item(save)
        self.add_item(discard)

    async def _refresh(self, button_inter):
        self._rebuild()
        await button_inter.response.edit_message(
            embed=self.build_embed(),
            view=self,
            allowed_mentions=disnake.AllowedMentions.none(),
        )

    async def interaction_check(self, button_inter):
        if button_inter.author.id != self.inter.author.id:
            await button_inter.response.send_message(
                get_text(self.language, "confirm_buttons_owner"),
                ephemeral=True,
            )
            return False
        return True

    # ------------------------------------------------------------------
    # Callbacks
    # ------------------------------------------------------------------

    async def _on_choose_setting(self, button_inter):
        self.editing = button_inter.values[0]
        await self._refresh(button_inter)

    async def _on_pick_role(self, button_inter):
        picked = button_inter.values[0]
        role_id = int(getattr(picked, "id", picked))
        role = self.guild.get_role(role_id)
        # The @everyone role has the same ID as the server and cannot be used.
        if role is None or role.id == self.guild.id:
            key = "invalid_allowed_role" if self.editing == "allowed_role" else "invalid_mention_role"
            await button_inter.response.send_message(get_text(self.language, key), ephemeral=True)
            return
        self._stage(self.editing, role.id)
        await self._refresh(button_inter)

    async def _on_pick_channel(self, button_inter):
        picked = button_inter.values[0]
        self._stage(self.editing, int(getattr(picked, "id", picked)))
        await self._refresh(button_inter)

    async def _on_pick_language(self, button_inter):
        self._stage("bot_language", button_inter.values[0])
        await self._refresh(button_inter)

    async def _on_pick_inactivity(self, button_inter):
        try:
            months = int(button_inter.values[0])
        except (TypeError, ValueError):
            months = 12
        self._stage("inactivity_leave", months)
        await self._refresh(button_inter)

    async def _on_enable(self, button_inter):
        self._stage(self.editing, 1)
        await self._refresh(button_inter)

    async def _on_disable(self, button_inter):
        self._stage(self.editing, 0)
        await self._refresh(button_inter)

    async def _on_clear(self, button_inter):
        self._stage(self.editing, None)
        await self._refresh(button_inter)

    async def _on_discard(self, button_inter):
        if self.finished:
            await button_inter.response.defer()
            return
        self.finished = True
        self.stop()
        await button_inter.response.edit_message(
            content=get_text(self.language, "config_discarded"),
            embed=None,
            view=None,
        )

    async def _on_save(self, button_inter):
        if self.finished:
            await button_inter.response.defer()
            return
        if not self.pending:
            await button_inter.response.send_message(
                get_text(self.language, "config_nothing_to_save"), ephemeral=True
            )
            return
        self.finished = True
        self.stop()
        await button_inter.response.defer()

        guild_id = self.guild.id
        fields = dict(self.pending)
        changed_settings = [s for s in SETTING_FIELDS if SETTING_FIELDS[s] in fields]
        try:
            updated = await update_settings_fields(guild_id, fields)
        except Exception:
            logger.exception("Could not save partial configuration changes")
            updated = False
        if not updated:
            await button_inter.edit_original_response(
                content=get_text(self.language, "config_save_failed"),
                embed=None,
                view=None,
            )
            return

        self.current.update(fields)
        self.pending.clear()
        self.language = self.current["bot_language"] or self.language
        _invalidate_language_cache(guild_id)

        summary = "; ".join(
            f"{_setting_label(self.language, setting)}: {self._display(setting)}"
            for setting in changed_settings
        )
        try:
            await add_log(
                guild_id=guild_id,
                action="config",
                user_id=button_inter.author.id,
                details=get_text(self.language, "log_detail_config_edit", changes=summary),
            )
        except Exception:
            logger.exception("Failed to write configuration log entry")
        await record_success(
            self.inter,
            name="config",
            details=f"QOTD configuration edited: {', '.join(fields)}",
        )
        await button_inter.edit_original_response(
            content=get_text(self.language, "config_saved"),
            embed=self.build_embed(),
            view=None,
            allowed_mentions=disnake.AllowedMentions.none(),
        )

    async def on_timeout(self):
        if self.finished:
            return
        self.finished = True
        try:
            await self.inter.edit_original_response(
                content=get_text(self.language, "config_editor_expired"),
                view=None,
            )
        except Exception:
            logger.info("Configuration editor expired and could not be updated.")


def setup_commands(bot):

    @bot.slash_command(
        name="config",
        description="View and edit the QOTD configuration"
    )
    async def qotd_config(inter: disnake.ApplicationCommandInteraction):
        await inter.response.defer()
        ui_language = await get_interaction_language(inter)

        if inter.guild is None:
            await inter.edit_original_response(content=get_text(ui_language, "server_only"))
            return

        if not can_manage_server_settings(inter):
            await record_denied(inter, name="config", details="Permission denied.")
            await inter.edit_original_response(content=get_text(ui_language, "admin_or_owner_only"))
            return

        settings = await get_settings(inter.guild.id)
        if settings is None:
            await inter.edit_original_response(content=get_text(ui_language, "config_not_configured"))
            return

        view = ConfigEditorView(inter, ui_language, settings)
        await record_success(inter, name="config", details="Current QOTD configuration viewed.")
        view.add_item(disnake.ui.Button(
            label=get_text(ui_language, "link_config"),
            url=site_page_url("config", inter.guild_id),
        ))
        await inter.edit_original_response(
            embed=view.build_embed(),
            view=view,
            allowed_mentions=disnake.AllowedMentions.none(),
        )
