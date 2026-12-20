# Copyright (c) 2026 Quello. All rights reserved.
import re

import disnake
from locales import get_interaction_language, get_text
from permissions import is_bot_owner_or_server_owner
from scheduled_qotd import get_schedule, save_schedule
from database import list_qotd_categories
from timezone_utils import load_timezone
from audit import record_event, record_denied

EDITOR_TIMEOUT = 300
INTERVAL_LABEL_KEYS = {1: "schedule_every_1", 6: "schedule_every_6", 12: "schedule_every_12", 24: "schedule_every_24"}


class ScheduleTimeModal(disnake.ui.Modal):
    def __init__(self, editor):
        self.editor = editor
        components = [
            disnake.ui.TextInput(
                label=get_text(editor.language, "schedule_editor_time_label"),
                custom_id="local_time", value=editor.value("local_time"),
                placeholder="10:00", max_length=5,
            ),
            disnake.ui.TextInput(
                label=get_text(editor.language, "schedule_editor_timezone_label"),
                custom_id="timezone", value=editor.value("timezone"),
                placeholder="Europe/Helsinki", max_length=64,
            ),
        ]
        super().__init__(title=get_text(editor.language, "schedule_editor_modal_title"), components=components, timeout=EDITOR_TIMEOUT)

    async def callback(self, inter: disnake.ModalInteraction):
        # Modal submits share the 3-second ack window: defer first so slow
        # timezone parsing or a busy SQLite lock can't invalidate the reply.
        await inter.response.defer(ephemeral=True)
        if inter.author.id != self.editor.inter.author.id:
            await inter.edit_original_response(content=get_text(self.editor.language, "confirm_buttons_owner"))
            return
        local_time = inter.text_values["local_time"].strip()
        timezone_name = inter.text_values["timezone"].strip()
        if not re.fullmatch(r"(?:[01]\d|2[0-3]):[0-5]\d", local_time):
            await inter.edit_original_response(content=get_text(self.editor.language, "schedule_invalid", error="Time must use HH:MM (24-hour format)."))
            return
        try:
            load_timezone(timezone_name)
        except Exception:
            await inter.edit_original_response(content=get_text(self.editor.language, "schedule_invalid", error="Use a valid IANA timezone, for example Europe/Helsinki."))
            return
        self.editor.pending["local_time"] = local_time
        self.editor.pending["timezone_name"] = timezone_name
        self.editor._rebuild()
        await inter.message.edit(embed=self.editor.build_embed(), view=self.editor)
        await inter.edit_original_response(content=get_text(self.editor.language, "schedule_time_applied"))


class ScheduleConfigEditor(disnake.ui.View):
    """Interactive Scheduled QOTD editor; changes are staged until Save."""

    def __init__(self, inter, language, schedule, categories=None):
        super().__init__(timeout=EDITOR_TIMEOUT)
        self.inter = inter
        self.guild = inter.guild
        self.language = language
        self.categories = list(categories or [])
        self.current = {
            "enabled": bool(schedule.get("enabled")),
            "category_id": schedule.get("category_id"),
            "local_time": schedule.get("local_time", "10:00"),
            "timezone_name": schedule.get("timezone", "UTC"),
            "interval_hours": int(schedule.get("interval_hours") or 24),
        }
        self.pending = {}
        self.finished = False
        self._rebuild()

    def value(self, key):
        return self.pending.get(key, self.current[key])

    def build_embed(self):
        status = get_text(self.language, "schedule_enabled" if self.value("enabled") else "schedule_disabled")
        embed = disnake.Embed(
            title=get_text(self.language, "schedule_editor_title"),
            description=get_text(self.language, "schedule_editor_description", guild=self.guild.name),
            color=disnake.Color.blurple(),
        )
        values = (
            ("schedule_editor_status", status),
            ("schedule_editor_time", f"`{self.value('local_time')}`"),
            ("schedule_editor_interval", get_text(self.language, "schedule_editor_interval_value", interval=self.value("interval_hours"))),
            ("schedule_editor_timezone", f"`{self.value('timezone_name')}`"),
            ("category_label", next((item["name"] for item in self.categories if item["id"] == self.value("category_id")), get_text(self.language, "category_none"))),
        )
        for label_key, value in values:
            changed_key = {"schedule_editor_status": "enabled", "schedule_editor_time": "local_time", "schedule_editor_interval": "interval_hours", "schedule_editor_timezone": "timezone_name", "category_label": "category_id"}[label_key]
            label = get_text(self.language, label_key)
            if changed_key in self.pending:
                label = f"✏️ {label}"
            embed.add_field(name=label, value=value, inline=True)
        if self.pending:
            embed.set_footer(text=get_text(self.language, "schedule_editor_unsaved", count=len(self.pending)))
        else:
            embed.set_footer(text=get_text(self.language, "schedule_editor_hint"))
        return embed

    def _rebuild(self):
        self.clear_items()
        enabled = bool(self.value("enabled"))
        toggle = disnake.ui.Button(
            label=get_text(self.language, "schedule_editor_disable" if enabled else "schedule_editor_enable"),
            style=disnake.ButtonStyle.danger if enabled else disnake.ButtonStyle.success,
            row=0,
        )
        toggle.callback = self._on_toggle
        self.add_item(toggle)

        interval = disnake.ui.StringSelect(
            placeholder=get_text(self.language, "schedule_editor_interval_placeholder"),
            options=[disnake.SelectOption(label=get_text(self.language, INTERVAL_LABEL_KEYS[hours]), value=str(hours), default=self.value("interval_hours") == hours) for hours in INTERVAL_LABEL_KEYS],
            min_values=1, max_values=1, row=1,
        )
        interval.callback = self._on_interval
        self.add_item(interval)

        category_options = [disnake.SelectOption(label=get_text(self.language, "category_none"), value="none", default=self.value("category_id") is None)]
        category_options.extend(
            disnake.SelectOption(label=item["name"][:100], value=str(item["id"]), default=self.value("category_id") == item["id"])
            for item in self.categories[:24]
        )
        category_select = disnake.ui.StringSelect(
            placeholder=get_text(self.language, "category_label"), options=category_options,
            min_values=1, max_values=1, row=2,
        )
        category_select.callback = self._on_category
        self.add_item(category_select)

        edit = disnake.ui.Button(label=get_text(self.language, "schedule_editor_edit_time"), style=disnake.ButtonStyle.primary, row=3)
        save = disnake.ui.Button(label=get_text(self.language, "config_save_button"), style=disnake.ButtonStyle.success, disabled=not self.pending, row=4)
        discard = disnake.ui.Button(label=get_text(self.language, "config_discard_button"), style=disnake.ButtonStyle.secondary, row=4)
        edit.callback = self._on_edit_time
        save.callback = self._on_save
        discard.callback = self._on_discard
        self.add_item(edit)
        self.add_item(save)
        self.add_item(discard)

    async def interaction_check(self, inter):
        if inter.author.id != self.inter.author.id:
            await inter.response.send_message(get_text(self.language, "confirm_buttons_owner"), ephemeral=True)
            return False
        return not self.finished

    async def _refresh(self, inter):
        self._rebuild()
        await inter.response.edit_message(embed=self.build_embed(), view=self)

    async def _on_toggle(self, inter):
        self.pending["enabled"] = not bool(self.value("enabled"))
        await self._refresh(inter)

    async def _on_interval(self, inter):
        self.pending["interval_hours"] = int(inter.values[0])
        await self._refresh(inter)

    async def _on_category(self, inter):
        self.pending["category_id"] = None if inter.values[0] == "none" else int(inter.values[0])
        await self._refresh(inter)

    async def _on_edit_time(self, inter):
        await inter.response.send_modal(ScheduleTimeModal(self))

    async def _on_discard(self, inter):
        self.finished = True
        self.stop()
        await inter.response.edit_message(content=get_text(self.language, "schedule_editor_discarded"), embed=None, view=None)

    async def _on_save(self, inter):
        if not self.pending:
            await inter.response.send_message(get_text(self.language, "config_nothing_to_save"), ephemeral=True)
            return
        await inter.response.defer()
        try:
            updated = await save_schedule(
                self.guild.id,
                enabled=self.value("enabled"),
                local_time=self.value("local_time"),
                timezone_name=self.value("timezone_name"),
                interval_hours=self.value("interval_hours"),
                category_id=(0 if "category_id" in self.pending and self.value("category_id") is None else self.value("category_id")),
                configured_by_user_id=inter.author.id,
            )
        except ValueError as exc:
            await inter.edit_original_response(content=get_text(self.language, "schedule_invalid", error=str(exc)), embed=self.build_embed(), view=self)
            return
        self.finished = True
        self.stop()
        await record_event(
            guild_id=self.guild.id, interaction_type="scheduled_qotd",
            name="settings_updated", status="success", user_id=inter.author.id,
            details=f"enabled={updated['enabled']}; time={updated['local_time']}; timezone={updated['timezone']}; interval_hours={updated['interval_hours']}; category_id={updated.get('category_id')}",
        )
        await inter.edit_original_response(
            content=get_text(self.language, "schedule_editor_saved"),
            embed=self.build_embed(), view=None,
        )

    async def on_timeout(self):
        if self.finished:
            return
        self.finished = True
        try:
            await self.inter.edit_original_response(content=get_text(self.language, "schedule_editor_expired"), view=None)
        except Exception:
            pass


def setup_commands(bot):
    @bot.slash_command(
        name="schedule_config",
        description="View and edit Scheduled QOTD settings",
        contexts=disnake.InteractionContextTypes(guild=True),
    )
    async def schedule_config(inter: disnake.ApplicationCommandInteraction):
        await inter.response.defer(ephemeral=True)
        language = await get_interaction_language(inter)
        if inter.guild is None:
            await inter.edit_original_response(content=get_text(language, "server_only"))
            return
        if not (is_bot_owner_or_server_owner(inter) or getattr(inter.author.guild_permissions, "administrator", False)):
            await record_denied(inter, name="schedule_config", details="Administrator permission required.")
            await inter.edit_original_response(content=get_text(language, "schedule_permission"))
            return
        current = await get_schedule(inter.guild.id)
        await record_event(
            guild_id=inter.guild.id, interaction_type="scheduled_qotd",
            name="settings_editor_opened", status="success", user_id=inter.author.id,
            details=f"enabled={current['enabled']}; time={current['local_time']}; timezone={current['timezone']}; interval_hours={current.get('interval_hours', 24)}",
        )
        categories = await list_qotd_categories(inter.guild.id)
        view = ScheduleConfigEditor(inter, language, current, categories)
        await inter.edit_original_response(embed=view.build_embed(), view=view)
