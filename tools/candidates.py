"""Rank Spanish lemma candidates from subtitle and multi-source frequency evidence.

Inputs
* FrequencyWords 2018 `es_50k.txt` (OpenSubtitles word-form counts).
* wordfreq 3.1.1 Spanish frequencies (several text sources).
* The Wiktionary reference index (`tools/wiktionary_index.py`) to group word forms
  under lemmas (plurals, gender variants, conjugations, clitic combinations).

Output: `data/frequency/lemma-candidates.tsv` — evidence for selection, not the
teaching order. Ambiguous forms (como = "as" / "I eat") are split by a documented
weighting, so subtitle counts are approximate per-lemma figures.
"""
from __future__ import annotations

import csv
import gzip
import json
import math
import re
from collections import defaultdict
from pathlib import Path

from wordfreq import top_n_list, word_frequency

ROOT = Path(__file__).resolve().parents[1]
FW = ROOT / '.cache' / 'sources' / 'es_50k.txt'
INDEX = ROOT / '.cache' / 'derived' / 'wiktionary-index.json.gz'
OUT = ROOT / 'data' / 'frequency' / 'lemma-candidates.tsv'

# Forms whose dominant reading is known; avoids e.g. "era" ranking as the noun "era".
DOMINANT = {
    'era': 'ser', 'eras': 'ser', 'eran': 'ser', 'he': 'haber', 'haya': 'haber', 'sé': 'saber',
    'fui': None, 'fue': None, 'vino': None, 'como': 'como', 'nada': 'nada', 'para': 'para',
    'entre': 'entre', 'sobre': 'sobre', 'casa': 'casa', 'bajo': None, 'cuenta': None,
    'parte': 'parte', 'hecho': None, 'dicho': None, 'claro': 'claro', 'mañana': 'mañana',
    'vale': 'valer', 'pues': 'pues', 'mira': 'mirar', 'oye': 'oír', 'sea': 'ser', 've': None,
    'di': None, 'van': 'ir', 'vamos': 'ir', 'ten': 'tener', 'haz': 'hacer', 'ven': None,
    'creo': 'creer', 'siento': 'sentir', 'cierto': 'cierto', 'puesto': None, 'trabajo': None,
    'gusta': 'gustar', 'quieres': 'querer', 'hola': 'hola', 'bien': 'bien', 'solo': 'solo',
    'sólo': 'solo', 'vida': 'vida', 'tal': 'tal', 'vez': 'vez', 'luego': 'luego', 'medio': None,
    'cara': 'cara', 'paso': None, 'dios': 'dios', 'lado': 'lado', 'fin': 'fin', 'último': 'último',
    'mal': 'mal', 'gracias': 'gracias', 'sí': 'sí', 'si': 'si', 'no': 'no', 'dime': 'decir',
    'la': 'el', 'las': 'el', 'los': 'el', 'lo': 'lo', 'una': 'un', 'unos': 'un', 'unas': 'un',
    'es': 'ser', 'esta': 'este', 'estas': 'este', 'estos': 'este', 'esa': 'ese', 'esas': 'ese',
    'esos': 'ese', 'eso': 'ese', 'esto': 'este', 'aquella': 'aquel', 'aquello': 'aquel',
    'ella': 'ella', 'ellas': 'ellos', 'nosotras': 'nosotros', 'mía': 'mío', 'tuya': 'tuyo',
    'se': 'se', 'te': 'te', 'de': 'de', 'a': 'a', 'y': 'y', 'o': 'o', 'e': 'e', 'u': 'u',
}
DROP_LEMMAS = {'tú and vos', 'él and usted', 'e', 'niñe', 'ello'}
COARSE = {'noun': 'noun', 'verb': 'verb', 'adj': 'adj', 'adv': 'adv', 'pron': 'pron', 'det': 'det',
          'article': 'det', 'prep': 'prep', 'conj': 'conj', 'intj': 'intj', 'num': 'num',
          'contraction': 'contraction', 'phrase': 'phrase', 'name': 'name', 'particle': 'particle'}
WORD = re.compile(r"^[a-záéíóúüñ]+$")


def load_index():
    with gzip.open(INDEX, 'rt', encoding='utf-8') as handle:
        data = json.load(handle)
    return data['lemmas'], data['forms']


def lemma_candidates(form: str, lemmas, forms) -> dict[str, float]:
    """Return lemma -> weight for one word form."""
    found: dict[str, set] = defaultdict(set)
    for info in lemmas.get(form, []):
        if info['pos'] not in ('name', 'character', 'symbol'):
            found[form].add(info['pos'])
    for lemma, pos, tags in forms.get(form, []):
        if 'alt-of' in tags or 'alternative' in tags or lemma in DROP_LEMMAS or not lemma or lemma != lemma.lower():
            continue
        # Resolve one more level when a form points to another form (e.g. di -> decir).
        if lemma not in lemmas and lemma in forms:
            for deeper, deeper_pos, _ in forms[lemma]:
                if deeper in lemmas:
                    found[deeper].add(deeper_pos)
            continue
        found[lemma].add(pos)
    if not found:
        return {}
    dominant = DOMINANT.get(form, '')
    if dominant and dominant in found:
        rest = [x for x in found if x != dominant]
        weights = {dominant: 0.9 if rest else 1.0}
        for other in rest:
            weights[other] = 0.1 / len(rest)
        return weights
    if form in found and len(found) > 1:
        weights = {form: 0.7}
        rest = [x for x in found if x != form]
        for other in rest:
            weights[other] = 0.3 / len(rest)
        return weights
    return {lemma: 1 / len(found) for lemma in found}


def redistribute(evidence: list[tuple[str, float]], lemmas, forms, iterations: int = 4):
    """Split each form's count over its candidate lemmas in proportion to lemma evidence.

    Starts from the static weights, then re-weights ambiguous forms by the evidence each
    candidate lemma collects from all of its forms (an EM-style estimate). Forms listed
    in DOMINANT keep their fixed weights. Returns lemma -> total and lemma -> forms.
    """
    static = {form: lemma_candidates(form, lemmas, forms) for form, _ in evidence}
    weights = {form: dict(w) for form, w in static.items()}
    for _ in range(iterations):
        totals = defaultdict(float)
        for form, count in evidence:
            for lemma, weight in weights[form].items():
                totals[lemma] += count * weight
        for form, _ in evidence:
            if len(static[form]) < 2 or form in DOMINANT:
                continue
            raw = {lemma: totals[lemma] * (2.0 if lemma == form else 1.0) + 1e-9 for lemma in static[form]}
            norm = sum(raw.values())
            weights[form] = {lemma: value / norm for lemma, value in raw.items()}
    totals = defaultdict(float)
    by_lemma = defaultdict(list)
    for form, count in evidence:
        for lemma, weight in weights[form].items():
            totals[lemma] += count * weight
            if weight >= 0.05:
                by_lemma[lemma].append((form, count))
    return totals, by_lemma


def main() -> None:
    lemmas, forms = load_index()
    rows = []
    total = 0
    for line in FW.read_text(encoding='utf-8').splitlines():
        form, count = line.rsplit(' ', 1)
        rows.append((form.lower(), int(count)))
        total += int(count)
    first_rank = {}
    evidence = [(form, count) for form, count in rows if WORD.match(form)]
    for rank, (form, _) in enumerate(rows, 1):
        if WORD.match(form):
            for lemma in lemma_candidates(form, lemmas, forms):
                first_rank.setdefault(lemma, rank)
    subtitle, subtitle_forms = redistribute(evidence, lemmas, forms)
    broad_evidence = [(form, word_frequency(form, 'es')) for form in top_n_list('es', 60000) if WORD.match(form)]
    broad, _ = redistribute(broad_evidence, lemmas, forms)
    names = {w for w, infos in lemmas.items() if infos and all(i['pos'] == 'name' for i in infos)}
    table = []
    for lemma in set(subtitle) | set(broad):
        sub_pm = subtitle[lemma] / total * 1e6
        broad_pm = broad[lemma] * 1e6
        score = math.sqrt(max(sub_pm, 0.05) * max(broad_pm, 0.05))
        infos = lemmas.get(lemma, [])
        pos = sorted({COARSE.get(i['pos'], i['pos']) for i in infos})
        genders = sorted({g for i in infos for g in i['genders']})
        gloss = next((i['glosses'][0] for i in infos if i['glosses'] and i['pos'] != 'name'), '')
        top_forms = sorted(subtitle_forms[lemma], key=lambda x: -x[1])[:6]
        table.append({
            'lemma': lemma, 'score': round(score, 3), 'subtitles_per_million': round(sub_pm, 3),
            'wordfreq_per_million': round(broad_pm, 3), 'first_form_rank': first_rank.get(lemma, ''),
            'pos': '/'.join(pos), 'genders': '/'.join(genders), 'proper_name_only': lemma in names,
            'top_forms': ' '.join(f'{f}:{c}' for f, c in top_forms), 'gloss': gloss[:120],
        })
    table.sort(key=lambda r: -r['score'])
    OUT.parent.mkdir(parents=True, exist_ok=True)
    with OUT.open('w', newline='', encoding='utf-8') as handle:
        writer = csv.DictWriter(handle, fieldnames=['rank', *table[0].keys()], delimiter='\t', lineterminator='\n')
        writer.writeheader()
        for rank, row in enumerate(table[:6000], 1):
            writer.writerow({'rank': rank, **row})
    print(f'{len(table):,} lemmas ranked; top 6,000 written to {OUT.relative_to(ROOT)}')


if __name__ == '__main__':
    main()
