"""Subtitle language detection, shared by the TV show and rename workflows."""
import re


def detect_language(filename: str) -> str | None:
    """Return ``"fr"``, ``"en"`` or ``None``. French wins when both appear."""
    name = filename.lower()

    if re.search(r"\b(fr|fre|french)\b", name):
        return "fr"
    if re.search(r"\b(en|eng|english)\b", name):
        return "en"

    return None
