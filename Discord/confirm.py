# Copyright (c) 2026 Quello. All rights reserved.
import logging

import disnake

from locales import get_text

logger = logging.getLogger(__name__)

CONFIRM_TIMEOUT = 120  # seconds


def shorten(text, limit=600):
    """Trim long user text so the preview stays under Discord's 2000 char limit."""
    text = text or ""
    return text if len(text) <= limit else text[: limit - 1] + "…"


class ConfirmView(disnake.ui.View):
    """
    Confirm / Cancel buttons for a slash command.

    on_confirm(button_inter) is awaited after the user presses Confirm. The
    button interaction is already deferred, so the callback should finish by
    calling button_inter.edit_original_response(..., view=None).

    Pressing Cancel replaces the message with `cancelled_key`, which tells the
    user to run the command again. Only the person who ran the command can
    press the buttons.
    """

    def __init__(self, inter, language, on_confirm, cancelled_key, action_id="action"):
        super().__init__(timeout=CONFIRM_TIMEOUT)
        self.inter = inter
        self.language = language
        self.on_confirm = on_confirm
        self.cancelled_key = cancelled_key
        self.finished = False

        confirm_button = disnake.ui.Button(
            label=get_text(language, "confirm_button"),
            style=disnake.ButtonStyle.success,
            custom_id=f"confirm_{action_id}",
        )
        cancel_button = disnake.ui.Button(
            label=get_text(language, "cancel_button"),
            style=disnake.ButtonStyle.danger,
            custom_id=f"cancel_{action_id}",
        )
        confirm_button.callback = self._confirm
        cancel_button.callback = self._cancel
        self.add_item(confirm_button)
        self.add_item(cancel_button)

    async def interaction_check(self, button_inter):
        if button_inter.author.id != self.inter.author.id:
            await button_inter.response.send_message(
                get_text(self.language, "confirm_buttons_owner"),
                ephemeral=True,
            )
            return False
        return True

    async def _confirm(self, button_inter):
        # Guard against a double click while the action is still running.
        if self.finished:
            await button_inter.response.defer()
            return
        self.finished = True
        self.stop()

        await button_inter.response.defer()

        try:
            await self.on_confirm(button_inter)
        except Exception:
            logger.exception("Confirmed action failed")
            await button_inter.edit_original_response(
                content=get_text(self.language, "confirm_action_failed"),
                view=None,
            )

    async def _cancel(self, button_inter):
        if self.finished:
            await button_inter.response.defer()
            return
        self.finished = True
        self.stop()

        await button_inter.response.edit_message(
            content=get_text(self.language, self.cancelled_key),
            view=None,
            allowed_mentions=disnake.AllowedMentions.none(),
        )

    async def on_timeout(self):
        if self.finished:
            return
        self.finished = True

        try:
            await self.inter.edit_original_response(
                content=get_text(self.language, "confirm_timeout"),
                view=None,
            )
        except Exception:
            logger.info("Confirmation prompt expired and could not be updated.")
