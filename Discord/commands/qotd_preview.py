# Copyright (c) 2026 Quello. All rights reserved.
"""Preview step for /qotd.

Before anything is published, the command answers with an ephemeral preview:
the question, the target channel, who would be pinged, the language and the
category. The author can press Publish, Cancel, or pick a parameter from the
dropdown (question / language / channel / ping) and change it in place.

Nothing touches the database until Publish: the QOTD row and its number are
reserved only when the author confirms, so Cancel and timeout leave no
orphans. Every component callback answers within Discord's 3-second window
(defer first, then edit) per the project's interaction rules.
"""
import logging

import disnake

from audit import record_error, record_event, record_success
from database import (
    DailyQotdLimitError,
    add_log,
    create_qotd,
    delete_qotd,
    get_next_qotd_number,
    update_qotd_message,
    update_qotd_thread_id,
)
from locales import get_text
from qotd_message import build_qotd_message

logger = logging.getLogger(__name__)

LANGUAGES = ("en", "ru", "de", "fr", "it")
PARAMS = ("question", "channel", "ping", "language")
PING_MODES = ("default", "none", "everyone", "here", "role")

_PREVIEW_TIMEOUT = 240  # seconds; idle previews expire instead of dangling


def _ping_text(language, mode, role):
    """Human-readable description of who the published QOTD would ping."""
    if mode == "none":
        return get_text(language, "qotd_ping_none")
    if mode == "everyone":
        return "@everyone"
    if mode == "here":
        return "@here"
    if mode == "role":
        return role.mention if role is not None else get_text(language, "qotd_ping_none")
    return get_text(language, "qotd_ping_none")


def resolve_ping(mode, settings, role):
    """Turn the chosen ping mode into (role, mention_everyone, mention_here)."""
    everyone = bool(settings["mention_everyone"])
    here = bool(settings["mention_here"])
    use_role = role
    if mode == "none":
        everyone = here = False
        use_role = None
    elif mode == "everyone":
        everyone, here, use_role = True, False, None
    elif mode == "here":
        here, everyone, use_role = True, False, None
    elif mode == "role":
        everyone = here = False
        use_role = role
    return use_role, everyone, here


def build_preview_embed(view):
    language = view.ui_language
    pending = view.pending
    embed = disnake.Embed(
        title=get_text(language, "qotd_preview_title"),
        color=disnake.Color.from_rgb(139, 124, 246),
    )
    question = str(pending["question"] or "")
    embed.add_field(
        name=get_text(language, "qotd_preview_question"),
        value=question[:1000] or "—",
        inline=False,
    )
    channel = pending["channel"]
    embed.add_field(
        name=get_text(language, "qotd_preview_channel"),
        value=channel.mention if channel is not None else "—",
        inline=True,
    )
    mode, role = pending["ping"], view.role
    if mode == "default":
        parts = []
        if role is not None:
            parts.append(role.mention)
        if bool(view.settings["mention_everyone"]):
            parts.append("@everyone")
        if bool(view.settings["mention_here"]):
            parts.append("@here")
        ping_value = " ".join(parts) if parts else get_text(language, "qotd_ping_none")
    else:
        ping_value = _ping_text(language, mode, role)
    embed.add_field(name=get_text(language, "qotd_preview_ping"), value=ping_value, inline=True)
    embed.add_field(
        name=get_text(language, "qotd_preview_language"),
        value=get_text(language, f"setup_language_{pending['language']}"),
        inline=True,
    )
    if pending.get("category_name"):
        embed.add_field(
            name=get_text(language, "qotd_preview_category"),
            value=pending["category_name"],
            inline=True,
        )
    if pending.get("suggested_by") is not None:
        embed.add_field(
            name=get_text(language, "qotd_preview_suggested"),
            value=f"<@{int(pending['suggested_by'].id)}>",
            inline=True,
        )
    embed.set_footer(text=get_text(language, "qotd_preview_hint"))
    return embed


class _ParamSelect(disnake.ui.StringSelect):
    """Row 0: which parameter the author wants to change."""

    def __init__(self, view):
        options = [
            disnake.SelectOption(
                label=get_text(view.ui_language, f"qotd_param_{param}"),
                value=param,
                default=(view.editing == param),
            )
            for param in PARAMS
        ]
        super().__init__(
            placeholder=get_text(view.ui_language, "qotd_change_select"),
            options=options,
            row=0,
        )
        self.preview_view = view

    async def callback(self, inter: disnake.MessageInteraction):
        view = self.preview_view
        chosen = inter.values[0]
        if chosen == "question":
            modal = QotdQuestionModal(view)
            await inter.response.send_modal(modal)
            return
        view.editing = chosen
        view._rebuild()
        await inter.response.edit_message(embed=build_preview_embed(view), view=view)


class _LanguageSelect(disnake.ui.StringSelect):
    def __init__(self, view):
        options = [
            disnake.SelectOption(
                label=get_text(view.ui_language, f"setup_language_{code}"),
                value=code,
                default=(view.pending["language"] == code),
            )
            for code in LANGUAGES
        ]
        super().__init__(
            placeholder=get_text(view.ui_language, "qotd_param_language"),
            options=options,
            row=1,
        )
        self.preview_view = view

    async def callback(self, inter: disnake.MessageInteraction):
        view = self.preview_view
        view.pending["language"] = inter.values[0]
        view.editing = None
        view._rebuild()
        await inter.response.edit_message(embed=build_preview_embed(view), view=view)


class _PingSelect(disnake.ui.StringSelect):
    def __init__(self, view):
        options = []
        for mode in PING_MODES:
            if mode == "role" and view.role is None:
                continue  # no mention role configured on this server
            options.append(disnake.SelectOption(
                label=get_text(view.ui_language, f"qotd_ping_label_{mode}"),
                value=mode,
                default=(view.pending["ping"] == mode),
            ))
        super().__init__(
            placeholder=get_text(view.ui_language, "qotd_param_ping"),
            options=options,
            row=1,
        )
        self.preview_view = view

    async def callback(self, inter: disnake.MessageInteraction):
        view = self.preview_view
        view.pending["ping"] = inter.values[0]
        view.editing = None
        view._rebuild()
        await inter.response.edit_message(embed=build_preview_embed(view), view=view)


class _ChannelSelect(disnake.ui.ChannelSelect):
    def __init__(self, view):
        super().__init__(
            placeholder=get_text(view.ui_language, "qotd_param_channel"),
            channel_types=[disnake.ChannelType.text],
            min_values=1,
            max_values=1,
            row=1,
        )
        self.preview_view = view

    async def callback(self, inter: disnake.MessageInteraction):
        view = self.preview_view
        picked = inter.values[0]
        channel_id = int(getattr(picked, "id", picked))
        channel = inter.guild.get_channel(channel_id)
        if not isinstance(channel, disnake.TextChannel):
            await inter.response.edit_message(
                content=get_text(view.ui_language, "invalid_qotd_channel"),
                embed=build_preview_embed(view), view=view,
            )
            return
        view.pending["channel"] = channel
        view.editing = None
        view._rebuild()
        await inter.response.edit_message(content=None, embed=build_preview_embed(view), view=view)


class QotdQuestionModal(disnake.ui.Modal):
    """Edit the question text; defer first (3-second interaction window)."""

    def __init__(self, view):
        super().__init__(
            title=get_text(view.ui_language, "qotd_param_question"),
            custom_id="qotd_preview_question_modal",
        )
        self.preview_view = view
        self.add_item(disnake.ui.TextInput(
            label=get_text(view.ui_language, "qotd_param_question"),
            custom_id="qotd_preview_question",
            style=disnake.TextInputStyle.paragraph,
            required=True,
            max_length=1500,
            default=str(view.pending["question"] or ""),
        ))

    async def callback(self, inter: disnake.ModalInteraction):
        view = self.preview_view
        await inter.response.defer(ephemeral=True)
        text = inter.text_values["qotd_preview_question"].strip()
        if not text:
            await inter.edit_original_response(content=get_text(view.ui_language, "qotd_question_empty"))
            return
        view.pending["question"] = text
        view.editing = None
        view._rebuild()
        await inter.edit_original_response(content=None, embed=build_preview_embed(view), view=view)


class QotdPreviewView(disnake.ui.View):
    """Ephemeral preview with publish / cancel and the parameter editor."""

    def __init__(self, inter, *, pending, settings, role, bypass, ui_language):
        super().__init__(timeout=_PREVIEW_TIMEOUT)
        self.command_inter = inter
        self.pending = pending
        self.settings = settings
        self.role = role
        self.bypass = bypass
        self.ui_language = ui_language
        self.editing = None
        self.message = None
        self._rebuild()

    # -- components ---------------------------------------------------------

    def _rebuild(self):
        self.clear_items()
        self.add_item(_ParamSelect(self))
        if self.editing == "channel":
            self.add_item(_ChannelSelect(self))
        elif self.editing == "language":
            self.add_item(_LanguageSelect(self))
        elif self.editing == "ping":
            self.add_item(_PingSelect(self))
        publish = disnake.ui.Button(
            label=get_text(self.ui_language, "qotd_confirm_publish"),
            style=disnake.ButtonStyle.success,
            custom_id="qotd_preview_publish",
            row=2,
        )
        publish.callback = self._on_publish
        cancel = disnake.ui.Button(
            label=get_text(self.ui_language, "qotd_preview_cancel"),
            style=disnake.ButtonStyle.danger,
            custom_id="qotd_preview_cancel",
            row=2,
        )
        cancel.callback = self._on_cancel
        self.add_item(publish)
        self.add_item(cancel)

    # -- lifecycle ----------------------------------------------------------

    async def _on_cancel(self, inter: disnake.MessageInteraction):
        self.stop()
        await inter.response.edit_message(
            content=get_text(self.ui_language, "qotd_preview_cancelled"),
            embed=None, view=None,
        )

    async def _on_publish(self, inter: disnake.MessageInteraction):
        self.stop()
        await inter.response.defer(ephemeral=True)
        await _publish_pending(self, inter)

    async def on_timeout(self):
        if self.message is None:
            return
        try:
            await self.message.edit(
                content=get_text(self.ui_language, "qotd_preview_expired"),
                embed=None, view=None,
            )
        except disnake.HTTPException:
            pass


async def open_preview(inter, *, pending, settings, role, bypass, ui_language):
    """Show the preview as the command's (already deferred) response."""
    view = QotdPreviewView(inter, pending=pending, settings=settings, role=role,
                           bypass=bypass, ui_language=ui_language)
    view.message = await inter.edit_original_response(
        embed=build_preview_embed(view), view=view,
    )
    return view


async def _publish_pending(view, inter):
    """Reserve the number, create the row, send the message, link the thread."""
    pending = view.pending
    guild = inter.guild
    settings = view.settings
    ui_language = view.ui_language
    language = pending["language"]
    question = pending["question"]
    target_channel = pending["channel"]
    suggested_by = pending.get("suggested_by")
    role, mention_everyone, mention_here = resolve_ping(pending["ping"], settings, view.role)

    # ========================================
    # RESERVE QOTD NUMBER
    # ========================================
    try:
        qotd_number = await get_next_qotd_number(guild_id=guild.id, language=language)
    except Exception as error:
        logger.exception("Database error while reserving QOTD number", exc_info=error)
        await inter.edit_original_response(content=get_text(ui_language, "database_save_failed"))
        return

    try:
        qotd_result = await create_qotd(
            guild_id=guild.id, author_id=inter.author.id, question=question,
            language=language, qotd_number=qotd_number,
            suggested_by_id=suggested_by.id if suggested_by else None,
            category_id=pending.get("category_id"),
            allow_daily_limit_bypass=view.bypass,
        )
        if not qotd_result or "id" not in qotd_result:
            raise RuntimeError("create_qotd() returned no inserted row")
        qotd_id = qotd_result["id"]
        qotd_number = qotd_result["number"]
    except DailyQotdLimitError:
        await inter.edit_original_response(content=get_text(ui_language, "qotd_daily_limit"))
        return
    except Exception as error:
        await record_error(inter, name="qotd", error=error, details="Database insert failed before publishing the QOTD message.")
        logger.exception("Failed to reserve QOTD database row")
        await inter.edit_original_response(content=get_text(ui_language, "database_save_failed"))
        return

    # ========================================
    # RENDER
    # ========================================
    try:
        message, allowed_mentions = build_qotd_message(
            language=language, number=qotd_number, question=question,
            role=role, suggested_by_id=suggested_by.id if suggested_by else None,
            suggested_by=suggested_by,
            mention_everyone=mention_everyone,
            mention_here=mention_here,
        )
    except ValueError:
        await delete_qotd(guild.id, qotd_id)
        await inter.edit_original_response(content=get_text(ui_language, "qotd_too_long"))
        return

    # ========================================
    # SEND
    # ========================================
    try:
        sent_message = await target_channel.send(message, allowed_mentions=allowed_mentions)
    except disnake.Forbidden:
        await delete_qotd(guild.id, qotd_id)
        await record_error(inter, name="qotd", details="Discord denied sending the QOTD message.")
        await inter.edit_original_response(content=get_text(ui_language, "send_forbidden"))
        return
    except disnake.HTTPException as error:
        await delete_qotd(guild.id, qotd_id)
        await record_error(inter, name="qotd", error=error, details=f"Discord send failed: {type(error).__name__}")
        logger.exception("Discord send error", exc_info=error)
        await inter.edit_original_response(content=get_text(ui_language, "publish_failed"))
        return

    # ========================================
    # SAVE DISCORD MESSAGE ID (rollback on failure)
    # ========================================
    try:
        await update_qotd_message(
            qotd_id=qotd_id,
            channel_id=sent_message.channel.id,
            message_id=sent_message.id,
        )
        logger.info(
            "QOTD MESSAGE SAVED | qotd_id=%s | channel_id=%s | message_id=%s",
            qotd_id, sent_message.channel.id, sent_message.id,
        )
    except Exception as error:
        logger.exception("Failed to save Discord message ID", exc_info=error)
        try:
            await delete_qotd(guild.id, qotd_id)
        except Exception:
            logger.exception("Failed to roll back QOTD database row")
        try:
            await sent_message.delete()
        except Exception:
            logger.exception("Failed to roll back sent QOTD message")
        await inter.edit_original_response(content=get_text(ui_language, "database_save_failed"))
        return

    try:
        await add_log(
            guild_id=guild.id,
            action="create",
            user_id=inter.author.id,
            qotd_id=qotd_id,
            details=get_text(
                ui_language,
                "log_detail_created",
                number=qotd_number,
                message_id=sent_message.id,
                question=question,
            ),
        )
    except Exception:
        logger.exception("Failed to write QOTD create log")

    # ========================================
    # THREAD
    # ========================================
    try:
        thread_name = get_text(language, "thread_name", number=qotd_number)
        thread = await sent_message.create_thread(name=thread_name)
        await update_qotd_thread_id(qotd_id, thread.id)
        await record_success(
            inter, name="qotd_thread", target_id=thread.id,
            details=f"Discussion thread created for QOTD #{qotd_number}.",
        )
    except disnake.Forbidden:
        await record_error(inter, name="qotd_thread", details="Missing permission to create a discussion thread.")
        logger.warning("Bot does not have permission to create QOTD threads")
        await record_event(guild_id=guild.id, interaction_type="thread", name="create_failed", status="error", user_id=inter.author.id, channel_id=target_channel.id, target_id=sent_message.id, details="Missing permissions to create a public thread.")
    except disnake.HTTPException as error:
        await record_error(inter, name="qotd_thread", error=error, details=f"Thread creation failed: {type(error).__name__}")
        logger.exception("Thread creation error", exc_info=error)
        await record_event(guild_id=guild.id, interaction_type="thread", name="create_failed", status="error", user_id=inter.author.id, channel_id=target_channel.id, target_id=sent_message.id, details=f"Discord API error: {type(error).__name__}")
    except Exception as error:
        logger.exception("Unexpected error while creating or linking QOTD thread", exc_info=error)

    await record_success(inter, name="qotd", details="QOTD created successfully from preview.", target_id=sent_message.id)
    await inter.edit_original_response(
        content=get_text(ui_language, "published", number=qotd_number, channel=target_channel.mention),
    )
