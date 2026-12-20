# Copyright (c) 2026 Quello. All rights reserved.
import pytest

from qotd_validation import QuestionRejected, validate_question


@pytest.mark.parametrize(
    ("language", "question"),
    [
        ("en", "What unusual object should have its own museum?"),
        ("ru", "Какой необычный предмет заслуживает собственного музея?"),
        ("de", "Welche ungewöhnliche Sache verdient ein eigenes Museum?"),
        ("fr", "Quel objet insolite mérite son propre musée ?"),
        ("it", "Quale oggetto insolito merita un museo tutto suo?"),
    ],
)
def test_question_validation_supports_all_five_languages(language, question):
    assert validate_question(question, language) == question


@pytest.mark.parametrize("language", ["de", "fr", "it"])
def test_question_validation_rejects_english_for_non_english_languages(language):
    with pytest.raises(QuestionRejected):
        validate_question("What unusual object should have its own museum?", language)
