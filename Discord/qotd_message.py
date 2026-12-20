# Copyright (c) 2026 Quello. All rights reserved.
"""Shared, length-safe QOTD message rendering."""

import disnake

from locales import get_text

DISCORD_MESSAGE_LIMIT = 2000


def sanitize_question(question: str) -> str:
    """Keep user input on one quoted line and prevent accidental mentions."""
    value = str(question).replace("\r", " ").replace("\n", " ").replace("`", "ˋ")
    value = value.replace("@everyone", "@\u200beveryone").replace("@here", "@\u200bhere")
    return " ".join(value.split())


def build_qotd_message(*, language, number, question, role=None,
                       suggested_by_id=None, suggested_by=None, mention_everyone=False,
                       mention_here=False):
    title = get_text(language, "qotd_title", number=number)
    suggested = (
        get_text(language, "suggested_by", user=f"<@{int(suggested_by_id)}>")
        if suggested_by_id else ""
    )
    prefix = ""
    if mention_everyone:
        prefix += "@everyone\n\n"
    if mention_here:
        prefix += "@here\n\n"
    if role is not None:
        prefix += f"{role.mention}\n\n"
    content = f"{prefix}{title}\n\n> ## `{sanitize_question(question)}`{suggested}"
    if len(content) > DISCORD_MESSAGE_LIMIT:
        raise ValueError("Rendered QOTD message exceeds Discord's 2000-character limit")
    allowed_mentions = disnake.AllowedMentions(
        everyone=bool(mention_everyone or mention_here),
        roles=[role] if role is not None else False,
        users=[suggested_by] if suggested_by is not None else False,
        replied_user=False,
    )
    return content, allowed_mentions
