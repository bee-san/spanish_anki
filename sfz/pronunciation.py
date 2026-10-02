"""Optional pronunciation help derived from Spanish spelling (no English approximations).

Spanish spelling is regular, so syllables and stress follow from rules:

* syllables split before a single consonant, keep inseparable onsets (pr, bl, tr, tl…)
  together, and keep diphthongs together while splitting hiatus (strong + strong or an
  accented í/ú);
* stress is on the syllable with a written accent; otherwise on the second-to-last
  syllable for words ending in a vowel, n or s, and on the last syllable otherwise.

The tip shows the stressed syllable in capitals (tra·ba·JAR) plus at most two notes on
letters that beginners commonly misread, using Latin American pronunciation.
"""
from __future__ import annotations

import re

VOWELS = set('aeiouáéíóúü')
STRONG = set('aeoáéóíú')  # accented í/ú behave as strong (hiatus)
ACCENTED = set('áéíóú')
ONSETS = {'pl', 'pr', 'bl', 'br', 'fl', 'fr', 'cl', 'cr', 'gl', 'gr', 'dr', 'tr', 'tl', 'kr', 'kl'}
DIGRAPHS = ('ch', 'll', 'rr', 'qu', 'gu')
SPECIAL = {'méxico': 'x sounds like Spanish j', 'mexicano': 'x sounds like Spanish j'}


def _units(word: str) -> list[str]:
    units, i = [], 0
    while i < len(word):
        pair = word[i:i + 2]
        if pair in ('ch', 'll', 'rr'):
            units.append(pair)
            i += 2
        elif pair in ('qu', 'gu') and i + 2 < len(word) and word[i + 2] in 'eéií':
            units.append(pair)  # u is silent: que, qui, gue, gui
            i += 2
        else:
            units.append(word[i])
            i += 1
    return units


def _is_vowel(unit: str, index: int, units: list[str]) -> bool:
    if unit == 'y':
        # y is a vowel only at the end of a word (hoy, muy) or on its own.
        return index == len(units) - 1 and index > 0 and _is_vowel(units[index - 1], index - 1, units) or len(units) == 1
    return unit in VOWELS


def syllables(word: str) -> list[str]:
    word = word.lower()
    units = _units(word)
    kinds = ['V' if _is_vowel(u, i, units) else 'C' for i, u in enumerate(units)]
    # Group vowels into nuclei, splitting hiatus.
    syl_breaks = set()
    i = 0
    while i < len(units):
        if kinds[i] == 'V':
            j = i
            while j + 1 < len(units) and kinds[j + 1] == 'V':
                a, b = units[j], units[j + 1]
                hiatus = (a in STRONG and b in STRONG) or a in 'íú' or b in 'íú'
                if hiatus:
                    syl_breaks.add(j + 1)
                j += 1
            i = j + 1
        else:
            i += 1
    # Consonant clusters between nuclei.
    nuclei = [i for i, k in enumerate(kinds) if k == 'V']
    for a, b in zip(nuclei, nuclei[1:]):
        if b == a + 1:
            continue
        cluster = units[a + 1:b]
        n = len(cluster)
        if n == 1:
            syl_breaks.add(a + 1)
        elif n == 2:
            pair = ''.join(cluster)
            syl_breaks.add(a + 1 if pair in ONSETS or cluster[1] == 'h' and cluster[0] == 'c' else a + 2)
        elif n == 3:
            last = ''.join(cluster[1:])
            syl_breaks.add(a + 2 if last in ONSETS else a + 3)
        else:
            syl_breaks.add(a + 3)
    out, current = [], ''
    for index, unit in enumerate(units):
        if index in syl_breaks and current:
            out.append(current)
            current = ''
        current += unit
    if current:
        out.append(current)
    # Leading consonants with no vowel (rare) merge into the first syllable.
    merged = []
    for s in out:
        if merged and not any(ch in VOWELS or ch == 'y' for ch in s):
            merged[-1] += s
        else:
            merged.append(s)
    return merged


def stressed_index(word: str, parts: list[str]) -> int:
    for i, part in enumerate(parts):
        if any(ch in ACCENTED for ch in part):
            return i
    if len(parts) == 1:
        return 0
    last = word.lower()[-1]
    return len(parts) - 2 if last in 'aeiouns' else len(parts) - 1


def stress_display(word: str) -> str:
    parts = syllables(word)
    if len(parts) <= 1:
        return word.lower()
    k = stressed_index(word, parts)
    return '·'.join(p.upper() if i == k else p for i, p in enumerate(parts))


def letter_tips(word: str) -> list[str]:
    w = word.lower()
    tips = []
    if w in SPECIAL:
        tips.append(SPECIAL[w])
    if re.search(r'(^|[^c])h', w):
        tips.append('h is silent')
    if 'ñ' in w:
        tips.append('ñ sounds like ny in “canyon”')
    if 'j' in w or re.search(r'g[eéií]', w):
        tips.append('j (and g before e, i) is a breathy sound from the throat')
    if 'll' in w or re.search(r'(^|[aeiouáéíóú])y[aeiouáéíóú]', w):
        tips.append('ll and y sound like y in “yes”')
    if 'rr' in w or w.startswith('r') or re.search(r'[nls]r', w):
        tips.append('rolled r')
    if re.search(r'c[eéií]', w) or 'z' in w:
        tips.append('c before e/i and z sound like s in Latin America')
    if 'ü' in w:
        tips.append('ü is pronounced: güe = gwe')
    elif re.search(r'gu[eéií]', w):
        tips.append('the u in gue/gui is silent')
    if 'qu' in w:
        tips.append('qu sounds like k')
    if 'v' in w:
        tips.append('v sounds like b')
    return tips


def pronunciation_tip(headword: str) -> str:
    words = re.findall(r"[a-záéíóúüñ]+", headword.lower())
    if not words:
        return ''
    stress = ' '.join(stress_display(w) for w in words)
    tips = []
    for w in words:
        for tip in letter_tips(w):
            if tip not in tips:
                tips.append(tip)
    if not tips and all(len(syllables(w)) <= 1 for w in words):
        return ''  # a plain one-syllable word: nothing worth adding to the audio
    text = stress
    if tips:
        text += ' — ' + '; '.join(tips[:2])
    return text
