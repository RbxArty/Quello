# Copyright (c) 2026 Quello. All rights reserved.
import logging

import disnake
from disnake.ext import commands

from audit import record_event, record_success, record_denied
from config import BOT_OWNER_ID
from confirm import shorten
from database import (
    add_log, claim_suggestion_review, count_pending_suggestions, create_qotd,
    create_suggestion, delete_qotd, finish_suggestion_review,
    get_active_suggestion, get_next_qotd_number, get_settings,
    list_pending_suggestions, update_qotd_message, update_qotd_thread_id,
    withdraw_suggestion, DailyQotdLimitError,
)
from locales import get_interaction_language, get_text
from commands.site_links import site_page_url
from config import dashboard_guild_url
from permissions import can_manage_qotd, get_allowed_role_ids
from qotd_message import build_qotd_message
from suggestion_rules import (
    MAX_REASON_LENGTH, MIN_LENGTH, MIN_REASON_LENGTH, check_suggestion,
    clean_reason, normalize_text,
)

logger = logging.getLogger(__name__)

NO_MENTIONS = disnake.AllowedMentions.none()


def _quote(text, limit=600):
    """One-line quote of user text for messages (keeps Discord markup tidy)."""
    return "> " + shorten(normalize_text(text), limit)


async def notify_suggestion_reviewers(bot, guild, settings, suggestion_id, author, question):
    """Notify the bot creator and every cached member of the configured manager role.

    Notifications are always English and best-effort: closed DMs must not undo
    a successfully stored suggestion.
    """
    recipients = {}

    try:
        creator = guild.get_member(BOT_OWNER_ID) or await bot.fetch_user(BOT_OWNER_ID)
        recipients[int(creator.id)] = creator
    except (disnake.HTTPException, AttributeError):
        logger.info("Could not resolve the bot creator for suggestion notification")

    for role_id in get_allowed_role_ids(settings):
        role = guild.get_role(int(role_id))
        if role is None:
            logger.warning("Configured suggestion manager role %s is missing in guild %s", role_id, guild.id)
            continue
        for member in role.members:
            recipients[int(member.id)] = member

    message = (
        "📩 **A new QOTD suggestion has been submitted!**\n"
        f"**Server:** {guild.name}\n"
        f"**Suggestion:** #{suggestion_id}\n"
        f"**Submitted by:** {author} (`{author.id}`)\n"
        f"**Question:**\n> {shorten(normalize_text(question), 900)}\n\n"
        "Use `/suggestions` in the server to review the pending suggestion."
    )
    for recipient in recipients.values():
        try:
            await recipient.send(message, allowed_mentions=NO_MENTIONS)
        except disnake.HTTPException:
            logger.info("Could not DM suggestion notification recipient %s", recipient.id)


async def notify_author(bot, guild, user_id, language, key, **kwargs):
    """Send the suggestion author a DM. Returns True when it was delivered.

    A closed-DMs setting or a user who left Discord must never break the review,
    so every Discord error is logged and reported as "not delivered".
    """
    try:
        user = guild.get_member(int(user_id)) or await bot.fetch_user(int(user_id))
        await user.send(get_text(language, key, **kwargs), allowed_mentions=NO_MENTIONS)
        return True
    except disnake.HTTPException:
        logger.info("Could not DM suggestion author %s", user_id)
        return False


def build_review_embed(ui_language, suggestion, position, total):
    language = suggestion["language"] or ui_language
    embed = disnake.Embed(
        title=get_text(ui_language, "suggestion_review_title", id=suggestion["id"]),
        description=_quote(suggestion["question"], 1800),
    )
    embed.add_field(name=get_text(ui_language, "suggestion_author"), value=f"<@{suggestion['user_id']}>")
    embed.add_field(
        name=get_text(ui_language, "suggestion_language"),
        value=get_text(language, "setup_language_en" if language == "en" else "setup_language_ru"),
    )
    embed.set_footer(text=get_text(ui_language, "suggestion_review_footer", current=position, total=total))
    return embed


class WithdrawSuggestionView(disnake.ui.View):
    """'Delete my suggestion' button shown only to the author (ephemeral message)."""

    def __init__(self, inter, guild_id, user_id, suggestion_id, language):
        super().__init__(timeout=300)
        self.inter = inter
        self.guild_id = guild_id
        self.user_id = user_id
        self.suggestion_id = suggestion_id
        self.language = language
        self.finished = False
        self.children[0].label = get_text(language, "suggestion_withdraw_button")

    async def interaction_check(self, inter):
        return inter.author.id == self.user_id

    @disnake.ui.button(label="Delete", style=disnake.ButtonStyle.danger, custom_id="quello:suggestion:withdraw")
    async def withdraw(self, button, inter):
        if self.finished:
            await inter.response.defer()
            return
        self.finished = True
        self.stop()
        await inter.response.defer()
        try:
            withdrawn = await withdraw_suggestion(self.guild_id, self.user_id, self.suggestion_id)
        except Exception:
            logger.exception("Could not withdraw suggestion %s", self.suggestion_id)
            await inter.edit_original_response(
                content=get_text(self.language, "confirm_action_failed"), view=None
            )
            return
        if not withdrawn:
            await inter.edit_original_response(
                content=get_text(self.language, "suggestion_withdraw_unavailable"), view=None
            )
            return
        await record_event(
            self.guild_id, "suggestion", "withdrawn", user_id=self.user_id,
            target_id=self.suggestion_id, details="Participant deleted their own suggestion.",
        )
        await inter.edit_original_response(
            content=get_text(self.language, "suggestion_withdrawn", id=self.suggestion_id), view=None
        )

    async def on_timeout(self):
        if self.finished:
            return
        self.finished = True
        try:
            await self.inter.edit_original_response(view=None)
        except Exception:
            logger.info("Suggestion message expired and could not be updated.")


class RejectReasonModal(disnake.ui.Modal):
    """Asks the reviewer why a suggestion is rejected; the author receives it."""

    def __init__(self, review_view, suggestion):
        language = review_view.language
        super().__init__(
            title=get_text(language, "suggestion_reject_modal_title", id=suggestion["id"]),
            custom_id=f"quello:suggestion:reject_reason:{suggestion['id']}",
            components=[
                disnake.ui.TextInput(
                    label=get_text(language, "suggestion_reject_reason_label"),
                    custom_id="reason",
                    style=disnake.TextInputStyle.paragraph,
                    placeholder=get_text(language, "suggestion_reject_reason_placeholder"),
                    required=True,
                    min_length=MIN_REASON_LENGTH,
                    max_length=MAX_REASON_LENGTH,
                )
            ],
        )
        self.review_view = review_view
        self.suggestion = suggestion

    async def callback(self, inter: disnake.ModalInteraction):
        await self.review_view.finish_rejection(
            inter, self.suggestion, inter.text_values.get("reason")
        )


class SuggestionReviewView(disnake.ui.View):
    """Paginated review queue: previous / next, approve, reject (with a reason)."""

    def __init__(self, bot, inter, suggestion, language, index, total):
        super().__init__(timeout=900)
        self.bot = bot
        self.inter = inter
        self.guild_id = inter.guild.id
        self.suggestion = suggestion
        self.language = language
        self.index = index
        self.total = total
        self.finished = False
        self.children[2].label = get_text(language, "suggestion_approve_button")
        self.children[3].label = get_text(language, "suggestion_reject_button")
        self._sync_buttons()

    def _sync_buttons(self):
        self.children[0].disabled = self.index <= 0
        self.children[1].disabled = self.index >= self.total - 1

    def embed(self):
        return build_review_embed(self.language, self.suggestion, self.index + 1, self.total)

    async def interaction_check(self, inter):
        settings = await get_settings(self.guild_id)
        if settings is None or not can_manage_qotd(inter, settings):
            # No settings row means the server is not set up, not that the user lacks rights.
            if settings is None:
                denied_text = get_text(self.language, "setup_required", url=dashboard_guild_url(self.guild_id))
            else:
                denied_text = get_text(self.language, "suggestion_review_denied")
            await inter.response.send_message(denied_text, ephemeral=True)
            await record_denied(inter, name="suggestion_review", details="Suggestion review permission denied.")
            return False
        return True

    async def on_timeout(self):
        if self.finished:
            return
        self.finished = True
        try:
            await self.inter.edit_original_response(view=None)
        except Exception:
            logger.info("Suggestion review message expired and could not be updated.")

    async def _move(self, inter, step):
        if self.finished:
            await inter.response.defer()
            return
        total = await count_pending_suggestions(self.guild_id)
        rows = []
        index = 0
        if total:
            index = min(max(self.index + step, 0), total - 1)
            rows = await list_pending_suggestions(self.guild_id, 1, index)
        if not rows:
            self.finished = True
            self.stop()
            await inter.response.edit_message(
                content=get_text(self.language, "suggestions_empty"), embed=None, view=None
            )
            return
        self.suggestion = rows[0]
        self.index = index
        self.total = total
        self._sync_buttons()
        await inter.response.edit_message(embed=self.embed(), view=self, allowed_mentions=NO_MENTIONS)

    @disnake.ui.button(label="◀", style=disnake.ButtonStyle.secondary, custom_id="quello:suggestion:prev")
    async def previous(self, button, inter):
        await self._move(inter, -1)

    @disnake.ui.button(label="▶", style=disnake.ButtonStyle.secondary, custom_id="quello:suggestion:next")
    async def next(self, button, inter):
        await self._move(inter, 1)

    @disnake.ui.button(label="Approve", style=disnake.ButtonStyle.success, custom_id="quello:suggestion:approve")
    async def approve(self, button, inter):
        await self._approve(inter)

    @disnake.ui.button(label="Reject", style=disnake.ButtonStyle.danger, custom_id="quello:suggestion:reject")
    async def reject(self, button, inter):
        if self.finished:
            await inter.response.defer()
            return
        # The reviewer is asked for a reason first; nothing changes until the
        # modal is submitted.
        await inter.response.send_modal(RejectReasonModal(self, self.suggestion))

    async def finish_rejection(self, inter, suggestion, raw_reason):
        # Modal submits share the 3-second ack window: defer first so a busy
        # SQLite lock can't invalidate the reply (writes follow below).
        reason = clean_reason(raw_reason)
        if reason is None:
            await inter.response.send_message(
                get_text(self.language, "suggestion_reason_invalid", min_length=MIN_REASON_LENGTH),
                ephemeral=True,
            )
            return
        await inter.response.defer(ephemeral=True)
        if self.finished:
            await inter.edit_original_response(
                content=get_text(self.language, "suggestion_already_reviewed")
            )
            return
        claimed = await claim_suggestion_review(self.guild_id, suggestion["id"], inter.author.id)
        if not claimed:
            self.finished = True
            self.stop()
            await inter.message.edit(
                content=get_text(self.language, "suggestion_already_reviewed"), view=None
            )
            await inter.edit_original_response(content="✅")
            return
        try:
            await finish_suggestion_review(
                self.guild_id, suggestion["id"], inter.author.id, "rejected", reason=reason
            )
        except Exception:
            logger.exception("Failed to reject suggestion %s", suggestion["id"])
            try:
                await finish_suggestion_review(
                    self.guild_id, suggestion["id"], inter.author.id, "pending"
                )
            except Exception:
                logger.exception("Could not restore suggestion to pending")
            await inter.edit_original_response(
                content=get_text(self.language, "confirm_action_failed")
            )
            return

        self.finished = True
        self.stop()
        await inter.message.edit(
            content=get_text(self.language, "suggestion_rejected", id=suggestion["id"], reason=reason),
            view=None,
            allowed_mentions=NO_MENTIONS,
        )
        await inter.edit_original_response(content="✅")
        await record_event(
            self.guild_id, "suggestion", "rejected", user_id=inter.author.id,
            target_id=suggestion["id"], details=f"Participant suggestion rejected: {reason}",
        )
        delivered = await notify_author(
            self.bot, inter.guild, suggestion["user_id"], "en",
            "suggestion_dm_rejected", id=suggestion["id"], server=inter.guild.name,
            reason=reason, question=_quote(suggestion["question"], 400),
        )
        if not delivered:
            await inter.followup.send(get_text(self.language, "suggestion_dm_failed"), ephemeral=True)

    async def _approve(self, inter):
        if self.finished:
            await inter.response.defer()
            return
        self.finished = True
        self.stop()
        await inter.response.defer()
        suggestion = self.suggestion
        claimed = await claim_suggestion_review(
            self.guild_id, suggestion["id"], inter.author.id
        )
        if not claimed:
            await inter.edit_original_response(
                content=get_text(self.language, "suggestion_already_reviewed"), view=None
            )
            return

        qotd_id = None
        language = suggestion["language"] or "en"
        try:
            settings = await get_settings(self.guild_id)
            if settings is None:
                raise RuntimeError("QOTD is not configured")
            if settings["maintenance_enabled"] or settings["lock_enabled"]:
                raise RuntimeError("QOTD publishing is currently locked")
            channel_id = settings["qotd_channel_id"]
            if channel_id is None:
                channel_id = settings["english_channel_id"] or settings["russian_channel_id"]
            channel = inter.guild.get_channel(int(channel_id)) if channel_id else inter.channel
            if not isinstance(channel, disnake.TextChannel):
                raise RuntimeError("Configured QOTD channel is unavailable")
            role_id = settings["role_id"]
            role = inter.guild.get_role(int(role_id)) if role_id is not None else None
            number = await get_next_qotd_number(self.guild_id, language)
            created = await create_qotd(
                self.guild_id, inter.author.id, suggestion["question"],
                language, number, suggested_by_id=suggestion["user_id"],
            )
            qotd_id = created["id"]
            content, allowed_mentions = build_qotd_message(
                language=language, number=created["number"],
                question=suggestion["question"], role=role,
                suggested_by_id=suggestion["user_id"],
                mention_everyone=bool(settings["mention_everyone"]),
                mention_here=bool(settings["mention_here"]),
            )
            message = await channel.send(content, allowed_mentions=allowed_mentions)
            await update_qotd_message(qotd_id, channel.id, message.id)
            try:
                thread = await message.create_thread(
                    name=get_text(language, "thread_name", number=created["number"])
                )
                await update_qotd_thread_id(qotd_id, thread.id)
            except disnake.HTTPException:
                logger.exception("Could not create thread for approved suggestion")
            await finish_suggestion_review(
                self.guild_id, suggestion["id"], inter.author.id, "approved"
            )
            await add_log(
                self.guild_id, "suggestion_approved", inter.author.id, qotd_id,
                get_text(language, "suggestion_approved_log", id=suggestion["id"]),
            )
            await record_success(
                inter, name="suggestion_approved", target_id=message.id,
                details=f"Suggestion {suggestion['id']} published as QOTD #{created['number']}.",
            )
            await inter.edit_original_response(
                content=get_text(self.language, "suggestion_approved", id=suggestion["id"], number=created["number"], channel=channel.mention),
                view=None,
            )
        except DailyQotdLimitError:
            try:
                await finish_suggestion_review(
                    self.guild_id, suggestion["id"], inter.author.id, "pending"
                )
            except Exception:
                logger.exception("Could not restore limited suggestion to pending")
            await inter.edit_original_response(
                content=get_text(self.language, "qotd_daily_limit"), view=None
            )
        except Exception:
            logger.exception("Failed to publish approved suggestion %s", suggestion["id"])
            if qotd_id is not None:
                try:
                    await delete_qotd(self.guild_id, qotd_id)
                except Exception:
                    logger.exception("Could not roll back failed suggestion QOTD row")
            try:
                await finish_suggestion_review(
                    self.guild_id, suggestion["id"], inter.author.id, "pending"
                )
            except Exception:
                logger.exception("Could not restore suggestion to pending")
            await inter.edit_original_response(
                content=get_text(self.language, "suggestion_publish_failed"), view=None
            )
        else:
            # Outside the try block on purpose: a failed DM must never roll back
            # a QOTD that has already been published.
            delivered = await notify_author(
                self.bot, inter.guild, suggestion["user_id"], "en",
                "suggestion_dm_approved", id=suggestion["id"], server=inter.guild.name,
                number=created["number"], url=message.jump_url,
                question=_quote(suggestion["question"], 400),
            )
            if not delivered:
                await inter.followup.send(get_text(self.language, "suggestion_dm_failed"), ephemeral=True)


def setup_commands(bot):
    @bot.slash_command(name="suggest", description="Suggest a question for a future QOTD")
    async def suggest(
        inter: disnake.ApplicationCommandInteraction,
        question: str = commands.Param(description="Your QOTD suggestion", max_length=1500),
    ):
        await inter.response.defer(ephemeral=True)
        ui_language = await get_interaction_language(inter)
        language = ui_language
        if inter.guild is None:
            await inter.edit_original_response(content=get_text(ui_language, "server_only"))
            return
        question, problem = check_suggestion(question)
        if problem is not None:
            key = {
                "empty": "suggestion_empty",
                "too_short": "suggestion_too_short",
                "junk": "suggestion_junk",
            }[problem]
            await inter.edit_original_response(
                content=get_text(ui_language, key, min_length=MIN_LENGTH)
            )
            return
        try:
            suggestion_id = await create_suggestion(
                inter.guild.id, inter.author.id, question, language
            )
        except Exception:
            logger.exception("Could not save participant suggestion")
            await inter.edit_original_response(content=get_text(ui_language, "suggestion_submit_failed"))
            return
        if suggestion_id is None:
            # One unreviewed suggestion per member: show it and offer to delete it.
            active = await get_active_suggestion(inter.guild.id, inter.author.id)
            if active is None:
                await inter.edit_original_response(content=get_text(ui_language, "suggestion_submit_failed"))
                return
            view = WithdrawSuggestionView(
                inter, inter.guild.id, inter.author.id, active["id"], ui_language
            )
            await inter.edit_original_response(
                content=get_text(
                    ui_language, "suggestion_limit_reached",
                    id=active["id"], question=shorten(normalize_text(active["question"]), 400),
                ),
                view=view,
                allowed_mentions=NO_MENTIONS,
            )
            return
        await record_event(
            inter.guild.id, "suggestion", "submitted", user_id=inter.author.id,
            target_id=suggestion_id, details="Participant submitted a QOTD suggestion.",
        )
        settings = await get_settings(inter.guild.id)
        if settings is not None:
            await notify_suggestion_reviewers(
                bot, inter.guild, settings, suggestion_id, inter.author, question
            )
        view = WithdrawSuggestionView(
            inter, inter.guild.id, inter.author.id, suggestion_id, ui_language
        )
        await inter.edit_original_response(
            content=get_text(ui_language, "suggestion_submitted", id=suggestion_id),
            view=view,
        )

    @bot.slash_command(name="suggestions", description="Review pending QOTD suggestions")
    async def suggestions(inter: disnake.ApplicationCommandInteraction):
        await inter.response.defer()
        ui_language = await get_interaction_language(inter)
        if inter.guild is None:
            await inter.edit_original_response(content=get_text(ui_language, "server_only"))
            return
        settings = await get_settings(inter.guild.id)
        if settings is None:
            await inter.edit_original_response(content=get_text(ui_language, "setup_required", url=dashboard_guild_url(inter.guild.id)))
            return
        if not can_manage_qotd(inter, settings):
            await record_denied(inter, name="suggestions", details="Suggestion review permission denied.")
            await inter.edit_original_response(content=get_text(ui_language, "suggestion_review_denied"))
            return
        total = await count_pending_suggestions(inter.guild.id)
        rows = await list_pending_suggestions(inter.guild.id, 1, 0) if total else []
        if not rows:
            await inter.edit_original_response(content=get_text(ui_language, "suggestions_empty"))
            return
        view = SuggestionReviewView(bot, inter, rows[0], ui_language, 0, total)
        await record_success(inter, name="suggestions", details="Pending QOTD suggestion opened for review.")
        view.add_item(disnake.ui.Button(
            label=get_text(ui_language, "link_suggestions"),
            url=site_page_url("suggestions", inter.guild_id),
        ))
        await inter.edit_original_response(
            embed=view.embed(), view=view, allowed_mentions=NO_MENTIONS
        )
