"""Small, dependency-free Spanish text utilities."""
from __future__ import annotations

import re
import unicodedata

WORD_RE = re.compile(r"[A-Za-zÁÉÍÓÚÜÑáéíóúüñ]+(?:['’][A-Za-zÁÉÍÓÚÜÑáéíóúüñ]+)?|\d+(?:[.,:]\d+)*")
ACCENT_STRIP = str.maketrans('áéíóú', 'aeiou')


def nfc(text: str) -> str:
    return unicodedata.normalize('NFC', text)


def tokens(text: str) -> list[tuple[str, int, int]]:
    """Return (token, start, end) for each word or number in ``text``."""
    text = nfc(text)
    return [(m.group(0), m.start(), m.end()) for m in WORD_RE.finditer(text)]


def words(text: str) -> list[str]:
    return [t for t, _, _ in tokens(text)]


def lower(word: str) -> str:
    return nfc(word).lower()


def strip_accents(word: str) -> str:
    return word.translate(ACCENT_STRIP)


def is_number(word: str) -> bool:
    return word[:1].isdigit()


def sentence_initial_positions(text: str) -> set[int]:
    """Start offsets of tokens that begin a sentence (after ¿ ¡ . ! ? or at the start)."""
    starts = set()
    previous_end = 0
    for token, start, end in tokens(text):
        gap = text[previous_end:start]
        if previous_end == 0 or re.search(r'[.!?…:]\s*$|[¿¡]\s*$', gap) or re.search(r'[.!?]\s+[¿¡]?$', gap):
            starts.add(start)
        previous_end = end
    return starts
