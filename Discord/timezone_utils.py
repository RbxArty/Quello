# Copyright (c) 2026 Quello. All rights reserved.
"""IANA timezone loading using the operating system or the tzdata package."""
from __future__ import annotations

import unicodedata
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError


def _clean_key(name: str) -> str:
    # Discord/mobile keyboards can introduce non-breaking or zero-width chars.
    value = unicodedata.normalize("NFKC", str(name or ""))
    value = "".join(ch for ch in value if unicodedata.category(ch) != "Cf")
    return value.strip()


def load_timezone(name: str) -> ZoneInfo:
    """Return a ZoneInfo for a valid IANA key.

    Python checks the host's timezone database first and automatically falls
    back to the PyPI ``tzdata`` package when the host database is unavailable.
    Keep ``tzdata`` in both desktop and Android requirements for portability.
    """
    key = _clean_key(name)
    if not key or key.startswith("/") or "\\" in key or any(
        part in {"", ".", ".."} for part in key.split("/")
    ):
        raise ZoneInfoNotFoundError(key or "empty timezone")

    try:
        return ZoneInfo(key)
    except (ZoneInfoNotFoundError, ValueError):
        raise ZoneInfoNotFoundError(key) from None
