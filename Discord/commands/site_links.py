# Copyright (c) 2026 Quello. All rights reserved.
"""Deep-link buttons that open the matching Quello website page under embeds."""
import disnake

from locales import get_text

SITE_BASE = "https://rbxarty.github.io/Quello"

_BUTTON_KEYS = {
    "achievements": "link_achievements",
    "config": "link_config",
    "global_leaderboard": "link_global_leaderboard",
    "leaderboard": "link_leaderboard",
    "stats": "link_stats",
    "suggestions": "link_suggestions",
}


def site_page_url(kind, guild_id=None) -> str:
    """The website address for a command's matching page."""
    if kind == "achievements":
        return f"{SITE_BASE}/achievements.html"
    if kind == "global_leaderboard":
        return f"{SITE_BASE}/global-leaderboard.html"
    if kind in ("config", "leaderboard", "stats", "suggestions"):
        url = f"{SITE_BASE}/dashboard.html#g={int(guild_id)}"
        if kind in ("leaderboard", "stats"):
            url += "&t=leaderboard"
        if kind == "stats":
            url += "&v=statistics"
        if kind == "suggestions":
            url += "&t=suggestions"
        return url
    raise ValueError(f"Unknown site link kind: {kind}")


def site_link_view(language, guild_id, *kinds) -> disnake.ui.View:
    """A row of website link buttons localized for the interaction's language."""
    view = disnake.ui.View(timeout=None)
    for kind in kinds:
        view.add_item(disnake.ui.Button(
            label=get_text(language, _BUTTON_KEYS[kind]),
            url=site_page_url(kind, guild_id),
        ))
    return view
