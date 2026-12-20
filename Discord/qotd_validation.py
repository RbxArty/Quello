# Copyright (c) 2026 Quello. All rights reserved.
"""Cleaning and validation of AI-generated QOTD text (standard library only).

The QOTD prompt asks the model for exactly one question, but it also allows
witty debatable statements, so a question mark is *not* required. What is
required: a single short paragraph in the server's language that does not repeat
a recent question.
"""
import re
from difflib import SequenceMatcher

MIN_LENGTH = 10
MAX_LENGTH = 1500
NEAR_DUPLICATE_RATIO = 0.88
# TZ 16.3/16.10: medium complexity — one question, few conditions, not banal.
MAX_WORDS = 45
MAX_COMMAS = 5
_BANAL = re.compile(
    r"^\s*(what\s*(?:'s| is| are)\s+your\s+(favorite|favourite)|what('s| is) worse"
    r"|coffee\s+or\s+tea|cats\s+or\s+dogs|would\s+you\s+rather)\b",
    re.IGNORECASE,
)
_CYRILLIC = re.compile(r"[\u0400-\u04FF]")
_WRAPPERS = "\"'`“”„«»‘’ \t\r\n"
_LIST_PREFIX = re.compile(r"^\s*(?:[-*\u2022]+|\d{1,2}[.)])\s+")
_LABEL_PREFIX = re.compile(r"^\s*(?:question(?: of the day)?|qotd|\u0432\u043e\u043f\u0440\u043e\u0441(?: \u0434\u043d\u044f)?)\s*[:\-\u2014]\s*", re.IGNORECASE)
_LANGUAGE_MARKERS = {
    "de": {"der", "die", "das", "und", "ist", "ein", "eine", "nicht", "was", "wie", "mit", "für", "zu", "von", "auf", "welche", "welcher", "warum", "wenn", "oder", "aber", "du", "dein", "sollte", "würdest", "könnte", "wäre", "hast", "bist", "sind", "haben", "kann", "können"},
    "fr": {"le", "la", "les", "des", "et", "est", "un", "une", "pas", "que", "qui", "dans", "pour", "avec", "pourquoi", "comment", "quelle", "quel", "quels", "quelles", "vous", "tu", "votre", "ton", "sont", "être", "avoir", "peut", "peuvent", "devrait", "serait"},
    "it": {"il", "lo", "la", "gli", "le", "di", "e", "che", "non", "una", "un", "per", "con", "perché", "come", "quale", "quali", "cosa", "sei", "sono", "tu", "voi", "questo", "questa", "dovresti", "sarebbe", "può", "possono", "hai", "avete"},
}
_LANGUAGE_DIACRITICS = {
    "de": re.compile(r"[äöüß]", re.IGNORECASE),
    "fr": re.compile(r"[àâçéèêëîïôùûüÿœ]", re.IGNORECASE),
    "it": re.compile(r"[àèéìòù]", re.IGNORECASE),
}


class QuestionRejected(RuntimeError):
    """The model answered, but the text cannot be published as a QOTD."""


def clean_question(raw):
    text = str(raw or "").replace("\r\n", "\n").strip()
    text = text.replace("**", "").replace("__", "")
    text = _LIST_PREFIX.sub("", text)
    text = _LABEL_PREFIX.sub("", text)
    return text.strip(_WRAPPERS)


def normalize(text):
    return re.sub(r"\W+", " ", str(text).casefold()).strip()


def is_duplicate(question, recent_questions):
    new = normalize(question)
    if not new:
        return False
    for old in recent_questions:
        old_n = normalize(old)
        if not old_n:
            continue
        shorter = min(len(new), len(old_n))
        if new == old_n or (shorter >= 25 and (new in old_n or old_n in new)):
            return True
        if shorter >= 25 and SequenceMatcher(None, new, old_n).ratio() >= NEAR_DUPLICATE_RATIO:
            return True
    return False


def validate_question(raw, language, recent_questions=()):
    """Return the cleaned question or raise QuestionRejected."""
    question = clean_question(raw)
    if len(question) < MIN_LENGTH or len(question) > MAX_LENGTH:
        raise QuestionRejected(f"The model returned a question of unusable length ({len(question)})")
    if "\n\n" in question:
        raise QuestionRejected("The model returned more than one paragraph instead of a single question")
    if question.count("?") > 1:
        raise QuestionRejected("The model returned several questions instead of one")
    if len(question.split()) > MAX_WORDS:
        raise QuestionRejected(f"The question is overloaded with words ({len(question.split())})")
    if question.count(",") > MAX_COMMAS:
        raise QuestionRejected("The question is overloaded with clauses")
    if _BANAL.match(question):
        raise QuestionRejected("The question is a banal template")
    has_cyrillic = bool(_CYRILLIC.search(question))
    if language == "ru" and not has_cyrillic:
        raise QuestionRejected("The model returned a question in the wrong language")
    if language != "ru" and has_cyrillic:
        raise QuestionRejected("The model returned a question in the wrong language")
    if language in _LANGUAGE_MARKERS:
        words = set(re.findall(r"[\wÀ-ž]+", question.casefold()))
        has_marker = bool(words & _LANGUAGE_MARKERS[language])
        has_diacritic = bool(_LANGUAGE_DIACRITICS[language].search(question))
        if not (has_marker or has_diacritic):
            raise QuestionRejected("The model returned a question in the wrong language")
    if is_duplicate(question, recent_questions):
        raise QuestionRejected("The model returned a duplicate of a recent question")
    return question
