# Copyright (c) 2026 Quello. All rights reserved.
from achievement_catalog import ACHIEVEMENTS, BY_KEY, CATEGORIES, LANGUAGES, RARITIES


def test_catalog_keys_are_unique_and_every_entry_is_localized():
    assert len(BY_KEY) == len(ACHIEVEMENTS)
    assert len(ACHIEVEMENTS) == 18
    for item in ACHIEVEMENTS:
        assert item["category"] in CATEGORIES
        assert set(item["names"]) == set(LANGUAGES)
        assert set(item["descriptions"]) == set(LANGUAGES)
        assert item["rarity"] is None or item["rarity"] in RARITIES


def test_approved_participation_and_streak_thresholds_are_present():
    expected = {
        "first_answer": 1, "getting_started": 5, "active_member": 25,
        "community_voice": 100, "qotd_veteran": 500,
        "three_in_a_row": 3, "weekly_habit": 7, "dedicated": 14,
        "unstoppable": 30, "long_term_member": 100,
        "hundred_answers": 100, "365_answers": 365,
        "fifty_different_qotds": 50, "ten_achievements": 10,
    }
    assert {key: BY_KEY[key]["target"] for key in expected} == expected


def test_special_achievements_have_their_configured_conditions():
    expected = {
        "quick_thinker": ("quick_thinker", 1, "rare"),
        "early_bird": ("early_bird", 1, "uncommon"),
        "night_owl": ("night_owl", 1, "uncommon"),
        "explorer": ("explorer", 5, "rare"),
    }
    for key, (metric, target, rarity) in expected.items():
        assert BY_KEY[key]["category"] == "special"
        assert BY_KEY[key]["metric"] == metric
        assert BY_KEY[key]["target"] == target
        assert BY_KEY[key]["rarity"] == rarity
        for language in ("en", "ru", "de", "fr", "it"):
            assert BY_KEY[key]["descriptions"][language]
