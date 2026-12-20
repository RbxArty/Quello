# Copyright (c) 2026 Quello. All rights reserved.
import time

from .ru import TEXTS as RU
from .en import TEXTS as EN
from .de import TEXTS as DE
from .fr import TEXTS as FR
from .it import TEXTS as IT


LOCALES = {
    "ru": RU,
    "en": EN,
    "de": DE,
    "fr": FR,
    "it": IT,
}

# Small TTL cache so pagination buttons and repeated commands do not
# hit the database for the guild language on every interaction.
LANGUAGE_CACHE_TTL = 60.0
_language_cache = {}


def _invalidate_language_cache(guild_id=None):
    if guild_id is None:
        _language_cache.clear()
    else:
        _language_cache.pop(guild_id, None)


def get_text(language, key, **kwargs):
    if language not in LOCALES:
        language = "en"

    text = LOCALES[language].get(key)

    if text is None:
        text = EN.get(key, key)

    return text.format(**kwargs)


async def get_guild_language(guild_id):
    """Return the configured bot interface language for a guild."""
    cached = _language_cache.get(guild_id)
    now = time.monotonic()

    if cached is not None and now - cached[0] < LANGUAGE_CACHE_TTL:
        return cached[1]

    from database import get_settings

    settings = await get_settings(guild_id)
    if settings is None:
        language = "en"
    else:
        language = settings["bot_language"]
        if language not in LOCALES:
            language = "en"

    _language_cache[guild_id] = (now, language)
    return language


async def get_interaction_language(inter):
    if inter.guild is None:
        return "en"
    return await get_guild_language(inter.guild.id)
