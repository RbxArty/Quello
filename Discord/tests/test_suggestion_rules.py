# Copyright (c) 2026 Quello. All rights reserved.
"""Checks for the member suggestion sanity filter (no Discord needed)."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from suggestion_rules import (  # noqa: E402
    MAX_REASON_LENGTH, MIN_LENGTH, check_suggestion, clean_reason,
)


def test_normal_questions_pass_in_both_languages():
    for text in (
        "What is your favorite book?",
        "Какой твой любимый фильм?",
        "If you could learn any skill instantly,\nwhich would it be?",
    ):
        cleaned, problem = check_suggestion(text)
        assert problem is None
        assert cleaned == text.strip()


def test_empty_and_blank_text_is_empty():
    for text in ("", "   ", "\n\t ", None):
        assert check_suggestion(text)[1] == "empty"


def test_short_text_is_rejected_even_when_padded_with_whitespace():
    for text in ("Hi", "Why not?", "a" + " " * 40 + "b", "Почему?"):
        assert check_suggestion(text)[1] == "too_short", text
    assert MIN_LENGTH == 10


def test_a_bare_link_is_not_a_question():
    assert check_suggestion("https://example.com/some/long/path")[1] == "too_short"
    assert check_suggestion("see https://example.com/a and www.example.org/b")[1] == "too_short"


def test_repeated_characters_and_numbers_are_junk():
    for text in ("аааааааааа аааааа", "?????????? ??????", "aaaa aaaa aaaa aaaa", "123456789 0123456"):
        assert check_suggestion(text)[1] == "junk", text


def test_link_inside_a_real_question_is_fine():
    assert check_suggestion("Have you read https://example.com/post yet?")[1] is None


def test_reason_is_trimmed_and_needs_content():
    assert clean_reason("  Too   similar \n to #4 ") == "Too similar to #4"
    assert clean_reason("   ") is None
    assert clean_reason("ab") is None
    assert clean_reason(None) is None
    assert len(clean_reason("x" * 900)) == MAX_REASON_LENGTH
