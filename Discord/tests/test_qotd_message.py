# Copyright (c) 2026 Quello. All rights reserved.
import pytest

from qotd_message import build_qotd_message, sanitize_question


class FakeRole:
    mention = "<@&123>"


def test_qotd_message_keeps_shared_format_and_suggested_author():
    content, allowed = build_qotd_message(
        language="en", number=7, question="A `quoted` question\nnext line",
        role=FakeRole(), suggested_by_id=456,
    )
    assert "# QOTD 7:" in content
    assert "> ## `A ˋquotedˋ question next line`" in content
    assert "Suggested by <@456>" in content
    assert "<@&123>" in content
    assert allowed.users is False


def test_no_mention_role_leaves_only_everyone_and_here():
    content, allowed = build_qotd_message(
        language="en", number=3, question="Plain question",
        role=None, mention_everyone=True, mention_here=True,
    )
    assert content.startswith("@everyone\n\n@here\n\n# QOTD 3:")
    assert "<@&" not in content
    assert allowed.everyone is True
    assert allowed.roles is False


def test_no_mention_role_and_no_pings_mentions_nobody():
    content, allowed = build_qotd_message(language="en", number=4, question="Plain question", role=None)
    assert content.startswith("# QOTD 4:")
    assert allowed.everyone is False
    assert allowed.roles is False


def test_question_mentions_are_neutralized():
    value = sanitize_question("@everyone and @here")
    assert "@\u200beveryone" in value
    assert "@\u200bhere" in value


def test_rendered_message_length_is_checked():
    with pytest.raises(ValueError):
        build_qotd_message(
            language="en", number=1, question="x" * 2000,
        )
