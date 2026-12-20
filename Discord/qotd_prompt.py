# Copyright (c) 2026 Quello. All rights reserved.
"""Build the shared AI prompt for a QOTD in the selected server language."""

from locales import get_text

OUTPUT_LANGUAGES = {
    "en": "English",
    "ru": "Russian",
    "de": "German",
    "fr": "French",
    "it": "Italian",
}


# TZ 16.9: category-aware generation — each system category gets its own topic
# fields and a style example. Custom server categories fall back to the generic
# topic instruction with the category's own name.
CATEGORY_GUIDANCE = {
    "gaming": (
        "TOPIC: Gaming — games, game worlds, characters, mechanics, genres, gaming experiences and preferences.\n"
        "Style example: \"What's one game mechanic you wish more games would use?\""
    ),
    "love": (
        "TOPIC: Love — relationships, affection, trust, emotional closeness, understanding and human interaction.\n"
        "Style example: \"What's a small gesture that can make someone feel genuinely appreciated?\""
    ),
    "life": (
        "TOPIC: Life — everyday life, experiences, decisions, habits, personal perspectives and growth.\n"
        "Style example: \"What everyday experience do people tend to underestimate?\""
    ),
    "fantasy": (
        "TOPIC: Fantasy — fictional worlds, magic, creatures, abilities, civilizations and adventures.\n"
        "Style example: \"Which fantasy ability would actually be useful in everyday life?\""
    ),
    "dreams": (
        "TOPIC: Dreams — dreams, goals, aspirations, the future, imagination and wishes.\n"
        "Style example: \"What's something you hope to experience at least once in your life?\""
    ),
}


def build_qotd_prompt(language, recent_questions, category_name=None):
    """Return the common prompt with recent context and the correct output language."""
    language = language if language in OUTPUT_LANGUAGES else "en"
    recent = "\n".join(f"- {question[:300]}" for question in recent_questions[:40]) or "-"
    prompt = get_text(language, "qotd_ai_prompt", recent=recent)
    if language not in ("en", "ru"):
        english_instruction = "Write the question in English."
        if english_instruction in prompt:
            prompt = prompt.rsplit(english_instruction, 1)[0] + (
                f"Write the question in {OUTPUT_LANGUAGES[language]}."
            )
        else:
            prompt += f"\n\nWrite the question in {OUTPUT_LANGUAGES[language]}."
    if category_name:
        key = str(category_name).strip().casefold()
        topic = CATEGORY_GUIDANCE.get(key)
        if topic:
            category_instruction = (
                "QUESTION CATEGORY: " + str(category_name) + "\n" + topic
                + "\nDo not mention the category label unless it naturally belongs in the question."
            )
        else:
            category_instruction = (
                "QUESTION CATEGORY: " + str(category_name)
                + "\nCreate a question that clearly fits this category. "
                "Do not mention the category label unless it naturally belongs in the question."
            )
        output_instruction = prompt.rstrip().splitlines()[-1]
        if output_instruction in prompt:
            prompt = prompt.rsplit(output_instruction, 1)[0] + category_instruction + "\n\n" + output_instruction
        else:
            prompt += "\n\n" + category_instruction
    return prompt
