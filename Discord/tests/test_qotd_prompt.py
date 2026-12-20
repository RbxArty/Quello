# Copyright (c) 2026 Quello. All rights reserved.
import pytest

from locales import get_text
from qotd_validation import QuestionRejected, clean_question, is_duplicate, validate_question


@pytest.mark.parametrize("language", ["ru", "en"])
def test_prompt_is_the_new_one_with_one_question_and_recent_context(language):
    prompt = get_text(language, "qotd_ai_prompt", recent="- \u0421\u0442\u0430\u0440\u044b\u0439 \u0432\u043e\u043f\u0440\u043e\u0441?")
    assert "- \u0421\u0442\u0430\u0440\u044b\u0439 \u0432\u043e\u043f\u0440\u043e\u0441?" in prompt
    assert prompt.count("\u0421\u0442\u0430\u0440\u044b\u0439 \u0432\u043e\u043f\u0440\u043e\u0441") == 1
    # The old prompt's signature phrases must be gone.
    for old in ("WHAT IS THIS NONSENSE", "\u0427\u0422\u041e \u0417\u0410 \u0411\u0420\u0415\u0414", "\u043a\u0440\u0435\u0430\u0442\u0438\u0432\u043d\u044b\u0439 \u0433\u0435\u043d\u0435\u0440\u0430\u0442\u043e\u0440 \u043d\u0435\u043e\u0431\u044b\u0447\u043d\u044b\u0445 \u0432\u043e\u043f\u0440\u043e\u0441\u043e\u0432", "creative generator of unusual questions"):
        assert old not in prompt
    assert "\u0420\u041e\u0412\u041d\u041e \u041e\u0414\u0418\u041d \u043e\u0440\u0438\u0433\u0438\u043d\u0430\u043b\u044c\u043d\u044b\u0439" in prompt or "generate EXACTLY ONE original" in prompt


def test_russian_prompt_matches_the_provided_document_sections():
    prompt = get_text("ru", "qotd_ai_prompt", recent="-")
    for marker in ("TARGET COMPLEXITY: MEDIUM", "WHAT MAKES A GOOD QUESTION", "AVOID", "VARIETY", "CATEGORY NOTE", "INTERNAL QUALITY CHECK", "OUTPUT FORMAT"):
        assert marker in prompt
    assert "One main idea" in prompt
    assert prompt.rstrip().endswith("Write the question in Russian.")


def test_english_prompt_matches_the_same_structure():
    prompt = get_text("en", "qotd_ai_prompt", recent="-")
    for marker in ("TARGET COMPLEXITY: MEDIUM", "WHAT MAKES A GOOD QUESTION", "AVOID", "VARIETY", "CATEGORY NOTE", "INTERNAL QUALITY CHECK", "OUTPUT FORMAT"):
        assert marker in prompt
    assert "One main idea" in prompt
    assert prompt.rstrip().endswith("Write the question in English.")

def test_clean_question_strips_quotes_labels_and_numbering():
    assert clean_question('  «\u041a\u0442\u043e \u043a\u0440\u0443\u0447\u0435: \u043a\u043e\u0442 \u0438\u043b\u0438 \u043f\u0438\u043d\u0433\u0432\u0438\u043d?»  ') == "\u041a\u0442\u043e \u043a\u0440\u0443\u0447\u0435: \u043a\u043e\u0442 \u0438\u043b\u0438 \u043f\u0438\u043d\u0433\u0432\u0438\u043d?"
    assert clean_question("1. Is a hot dog a sandwich?") == "Is a hot dog a sandwich?"
    assert clean_question("\u0412\u043e\u043f\u0440\u043e\u0441 \u0434\u043d\u044f: \u0427\u0442\u043e \u0445\u0443\u0436\u0435 — \u0441\u043f\u043e\u0439\u043b\u0435\u0440 \u0438\u043b\u0438 \u043e\u043f\u043e\u0437\u0434\u0430\u043d\u0438\u0435?") == "\u0427\u0442\u043e \u0445\u0443\u0436\u0435 — \u0441\u043f\u043e\u0439\u043b\u0435\u0440 \u0438\u043b\u0438 \u043e\u043f\u043e\u0437\u0434\u0430\u043d\u0438\u0435?"
    assert clean_question("**Which sound ends the workday?**") == "Which sound ends the workday?"


def test_statements_without_a_question_mark_are_allowed():
    assert validate_question("\u0410\u043d\u0430\u043d\u0430\u0441 \u043d\u0430 \u043f\u0438\u0446\u0446\u0435 — \u044d\u0442\u043e \u043f\u0440\u0435\u0441\u0442\u0443\u043f\u043b\u0435\u043d\u0438\u0435 \u043f\u0440\u043e\u0442\u0438\u0432 \u043c\u0430\u043a\u0430\u0440\u043e\u043d.", "ru", []) 


def test_wrong_language_is_rejected():
    with pytest.raises(QuestionRejected):
        validate_question("Should the world be ruled by cats?", "ru", [])
    with pytest.raises(QuestionRejected):
        validate_question("\u041c\u0438\u0440\u043e\u043c \u0434\u043e\u043b\u0436\u043d\u044b \u043f\u0440\u0430\u0432\u0438\u0442\u044c \u043a\u043e\u0442\u044b?", "en", [])


def test_multiple_paragraphs_and_bad_lengths_are_rejected():
    with pytest.raises(QuestionRejected):
        validate_question("\u0412\u043e\u0442 \u0432\u043e\u043f\u0440\u043e\u0441 \u0434\u043b\u044f \u0432\u0430\u0441:\n\n\u0427\u0442\u043e \u0445\u0443\u0436\u0435 — \u043f\u0440\u043e\u0431\u043a\u0430 \u0438\u043b\u0438 \u043e\u0447\u0435\u0440\u0435\u0434\u044c?", "ru", [])
    with pytest.raises(QuestionRejected):
        validate_question("\u0427\u0442\u043e?", "ru", [])
    with pytest.raises(QuestionRejected):
        validate_question("\u0427\u0442\u043e \u0445\u0443\u0436\u0435? " * 300, "ru", [])


def test_duplicates_and_near_duplicates_are_rejected():
    recent = ["\u041a\u0430\u043a\u043e\u0439 \u0437\u0432\u0443\u043a \u0434\u043e\u043b\u0436\u0435\u043d \u043e\u0444\u0438\u0446\u0438\u0430\u043b\u044c\u043d\u043e \u043e\u0437\u043d\u0430\u0447\u0430\u0442\u044c \u043e\u043a\u043e\u043d\u0447\u0430\u043d\u0438\u0435 \u0440\u0430\u0431\u043e\u0447\u0435\u0433\u043e \u0434\u043d\u044f?"]
    with pytest.raises(QuestionRejected):
        validate_question("\u041a\u0430\u043a\u043e\u0439 \u0437\u0432\u0443\u043a \u0434\u043e\u043b\u0436\u0435\u043d \u043e\u0444\u0438\u0446\u0438\u0430\u043b\u044c\u043d\u043e \u043e\u0437\u043d\u0430\u0447\u0430\u0442\u044c \u043e\u043a\u043e\u043d\u0447\u0430\u043d\u0438\u0435 \u0440\u0430\u0431\u043e\u0447\u0435\u0433\u043e \u0434\u043d\u044f?", "ru", recent)
    with pytest.raises(QuestionRejected):
        validate_question("\u041a\u0430\u043a\u043e\u0439 \u0437\u0432\u0443\u043a \u0434\u043e\u043b\u0436\u0435\u043d \u043e\u0444\u0438\u0446\u0438\u0430\u043b\u044c\u043d\u043e \u043e\u0437\u043d\u0430\u0447\u0430\u0442\u044c \u043a\u043e\u043d\u0435\u0446 \u0440\u0430\u0431\u043e\u0447\u0435\u0433\u043e \u0434\u043d\u044f?", "ru", recent)
    assert validate_question("\u041a\u0430\u043a\u043e\u0439 \u043e\u0432\u043e\u0449 \u0431\u044b\u043b \u0431\u044b \u0445\u0443\u0434\u0448\u0438\u043c \u0441\u043e\u0441\u0435\u0434\u043e\u043c \u043f\u043e \u043e\u0431\u0449\u0435\u0436\u0438\u0442\u0438\u044e?", "ru", recent)
    assert not is_duplicate("\u0427\u0442\u043e-\u0442\u043e \u0441\u043e\u0432\u0435\u0440\u0448\u0435\u043d\u043d\u043e \u0434\u0440\u0443\u0433\u043e\u0435 \u0438 \u043d\u043e\u0432\u043e\u0435?", recent)


@pytest.mark.parametrize(
    ("language", "expected_instruction"),
    [
        ("de", "Write the question in German."),
        ("fr", "Write the question in French."),
        ("it", "Write the question in Italian."),
    ],
)
def test_generate_question_uses_the_selected_language_instruction(
    language, expected_instruction, monkeypatch
):
    """The shared English prompt must be adapted to each supported locale."""
    from qotd_prompt import build_qotd_prompt

    prompt = build_qotd_prompt(language, [])

    assert prompt.rstrip().endswith(expected_instruction)
    assert prompt.count("Write the question in English.") == 0


def test_prompt_context_is_limited_to_recent_questions():
    from qotd_prompt import build_qotd_prompt

    questions = [f"question-{index}-" + ("x" * 400) for index in range(45)]
    prompt = build_qotd_prompt("en", questions)

    assert "question-0-" + ("x" * 287) in prompt
    assert "question-39-" + ("x" * 287) in prompt
    assert "question-40-" not in prompt


def test_prompt_includes_selected_category_without_changing_output_language():
    from qotd_prompt import build_qotd_prompt

    prompt = build_qotd_prompt("ru", [], category_name="Video Games")
    assert "QUESTION CATEGORY: Video Games" in prompt
    assert "clearly fits this category" in prompt
    assert prompt.rstrip().endswith("Write the question in Russian.")


def test_prompt_uses_topic_guidance_for_system_categories():
    from qotd_prompt import build_qotd_prompt

    prompt = build_qotd_prompt("en", [], category_name="Gaming")
    assert "QUESTION CATEGORY: Gaming" in prompt
    assert "TOPIC: Gaming" in prompt
    assert "game mechanic" in prompt
    assert prompt.rstrip().endswith("Write the question in English.")
    # Case-insensitive match on the system category name.
    assert "TOPIC: Love" in build_qotd_prompt("en", [], category_name="LOVE")
