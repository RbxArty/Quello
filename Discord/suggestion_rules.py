# Copyright (c) 2026 Quello. All rights reserved.
"""Plain-text sanity checks for member QOTD suggestions.

Kept free of Discord imports so the rules can be unit-tested on their own.
"""
import re

MIN_LENGTH = 10
MIN_WORDS = 2
MIN_DISTINCT_CHARACTERS = 4
MIN_LETTERS = 3
MAX_REASON_LENGTH = 500
MIN_REASON_LENGTH = 3

_URL_PATTERN = re.compile(r"https?://\S+|www\.\S+", re.IGNORECASE)


def normalize_text(text):
    """Collapse whitespace so padding cannot be used to pass the length check."""
    return " ".join((text or "").split())


def check_suggestion(question):
    """Return (cleaned_question, problem).

    The returned question keeps the author's own line breaks (only the ends
    are trimmed); the checks run on a whitespace-collapsed copy.
    ``problem`` is None for an acceptable question, otherwise one of:
    ``"empty"``, ``"too_short"`` or ``"junk"``.
    """
    cleaned = (question or "").strip()
    if not cleaned:
        return cleaned, "empty"

    without_links = normalize_text(_URL_PATTERN.sub(" ", cleaned))
    letters = [char.casefold() for char in without_links if char.isalnum()]

    if len(without_links) < MIN_LENGTH or len(without_links.split()) < MIN_WORDS:
        return cleaned, "too_short"
    # "aaaaaaaa aaaaaa", "???? ????", "123 456 789" or a bare link are not questions.
    if len(set(letters)) < MIN_DISTINCT_CHARACTERS:
        return cleaned, "junk"
    if sum(char.isalpha() for char in without_links) < MIN_LETTERS:
        return cleaned, "junk"
    return cleaned, None


def clean_reason(reason):
    """Normalise a moderator's rejection reason; return None when unusable."""
    cleaned = normalize_text(reason)[:MAX_REASON_LENGTH]
    return cleaned if len(cleaned) >= MIN_REASON_LENGTH else None
