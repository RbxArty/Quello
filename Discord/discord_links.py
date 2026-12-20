# Copyright (c) 2026 Quello. All rights reserved.
"""Helpers for validating Discord message links."""

import re
from urllib.parse import urlsplit


def parse_discord_message_link(value):
    """Return (guild_id, channel_id, message_id), or None for invalid links.

    Only canonical Discord message links are accepted. DM links are not valid
    for guild-scoped QOTD management commands.
    """
    if not isinstance(value, str):
        return None

    try:
        parsed = urlsplit(value.strip())
    except ValueError:
        return None

    try:
        hostname = parsed.hostname
        port = parsed.port
    except ValueError:
        return None

    if parsed.scheme != "https" or hostname not in {
        "discord.com", "www.discord.com", "discordapp.com", "www.discordapp.com"
    }:
        return None

    if parsed.username is not None or parsed.password is not None or port is not None:
        return None

    match = re.fullmatch(r"/channels/(\d+)/(\d+)/(\d+)/?", parsed.path)
    if not match:
        return None

    try:
        return tuple(int(part) for part in match.groups())
    except ValueError:
        return None
