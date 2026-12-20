# Copyright (c) 2026 Quello. All rights reserved.
"""Localization consistency checks.

All user-facing text must live in the five locale dictionaries and be
referenced from code through ``get_text(language, "key")``.
"""
import ast
import re
import string
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from locales.en import TEXTS as EN  # noqa: E402
from locales.ru import TEXTS as RU  # noqa: E402
from locales.de import TEXTS as DE  # noqa: E402
from locales.fr import TEXTS as FR  # noqa: E402
from locales.it import TEXTS as IT  # noqa: E402

LOCALE_MAP = {"en": EN, "ru": RU, "de": DE, "fr": FR, "it": IT}

# Keys that are looked up through an f-string prefix (e.g. f"action_{action}").
DYNAMIC_PREFIXES = ("action_", "counter_reset_", "language_", "setup_language_", "qotd_ping_label_", "qotd_param_")


def _source_files():
    files = [
        p for p in ROOT.rglob("*.py")
        if "locales" not in p.relative_to(ROOT).parts
        and "tests" not in p.relative_to(ROOT).parts
        and "dist" not in p.relative_to(ROOT).parts
        and "__pycache__" not in p.parts
    ]
    return sorted(files)


def _fields(text):
    return {name for _, name, _, _ in string.Formatter().parse(text) if name}


def _string_constants():
    found = set()
    for path in _source_files():
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
            if isinstance(node, ast.Constant) and isinstance(node.value, str):
                found.add(node.value)
    return found


def _static_get_text_calls():
    """Yield (file, line, key, kwargs) for get_text calls with a literal key."""
    for path in _source_files():
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
            if not isinstance(node, ast.Call):
                continue
            func = node.func
            name = func.id if isinstance(func, ast.Name) else getattr(func, "attr", "")
            if name != "get_text" or len(node.args) < 2:
                continue
            key = node.args[1]
            if isinstance(key, ast.Constant) and isinstance(key.value, str):
                kwargs = {kw.arg for kw in node.keywords if kw.arg}
                yield path.name, node.lineno, key.value, kwargs


def test_locales_have_same_keys():
    for name, locale in LOCALE_MAP.items():
        assert sorted(set(EN) - set(locale)) == [], f"keys missing in {name}.py"
        assert sorted(set(locale) - set(EN)) == [], f"unexpected keys in {name}.py"


def test_locale_files_have_no_duplicate_keys():
    for name in ("en", "ru", "de", "fr", "it"):
        source = (ROOT / "locales" / f"{name}.py").read_text(encoding="utf-8")
        keys = re.findall(r'^\s*"([^"]+)"\s*:', source, re.M)
        duplicates = sorted({key for key in keys if keys.count(key) > 1})
        assert duplicates == [], f"duplicate keys in {name}.py"


def test_placeholders_match_between_languages():
    mismatched = [
        key for key in EN
        if any(_fields(EN[key]) != _fields(locale[key]) for locale in LOCALE_MAP.values())
    ]
    assert mismatched == []


def test_every_literal_key_exists_and_gets_its_placeholders():
    problems = []
    for filename, line, key, kwargs in _static_get_text_calls():
        if any(key not in locale for locale in LOCALE_MAP.values()):
            problems.append(f"{filename}:{line} unknown key {key!r}")
            continue
        needed = _fields(EN[key])
        if not needed <= kwargs:
            problems.append(
                f"{filename}:{line} {key!r} needs {sorted(needed)}, got {sorted(kwargs)}"
            )
    assert problems == []


def test_no_unused_keys():
    constants = _string_constants()
    unused = sorted(
        key for key in EN
        if key not in constants and not key.startswith(DYNAMIC_PREFIXES)
    )
    assert unused == []


def test_no_cyrillic_text_outside_locales():
    offenders = []
    for path in _source_files():
        for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
            if re.search(r"[\u0400-\u04FF]", line):
                offenders.append(f"{path.name}:{number}")
    assert offenders == []


def test_russian_audit_entry_uses_correct_number_format():
    assert RU["audit_entry"] == "Запись аудита № {id}"


def test_majority_of_german_french_and_italian_text_is_translated():
    """Prevent newly added interface strings from silently falling back to English."""
    intentionally_shared = {
        "qotd_ai_prompt",  # The prompt explicitly requires English output.
        "qotd_title",      # Product acronym and numbering format.
        "thread_name",     # Product acronym.
        "info_title",      # Product acronym.
        "log_qotd",        # Product acronym.
        "help_qotd",       # Product acronym.
        "diag_check_ok",   # Standard status label.
        "log_details",     # Icon plus a formatting placeholder.
        "log_time",        # Icon plus a formatting placeholder.
    }
    for name in ("de", "fr", "it"):
        locale = LOCALE_MAP[name]
        translated = sum(
            1 for key, english in EN.items()
            if key in intentionally_shared or locale[key] != english
        )
        assert translated / len(EN) >= 0.90, (
            f"{name}.py has too many English fallback strings: "
            f"{translated}/{len(EN)}"
        )
