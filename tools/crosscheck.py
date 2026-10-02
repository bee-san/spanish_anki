"""Cross-check vocabulary against references and consistency rules.

Reports (does not modify):
* noun gender and article display vs English Wiktionary (kaikki.org extract);
* duplicate example sentences;
* Spain-only vocabulary in examples;
* overly long meanings or usage notes;
* part of speech not attested for the headword in Wiktionary.

Usage: python tools/crosscheck.py [--json build/crosscheck.json]
"""
from __future__ import annotations

import argparse
import collections
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from sfz.curriculum import load_plan, load_vocabulary  # noqa: E402
from sfz.lexicon import Lexicon  # noqa: E402
from sfz.text import lower, words  # noqa: E402

SPAIN_ONLY = {'coger', 'cojo', 'coges', 'coge', 'cogí', 'cogió', 'vale', 'ordenador', 'móvil', 'zumo', 'gafas',
              'patata', 'patatas', 'chaval', 'guay', 'mola', 'vosotros', 'vosotras', 'os', 'vuestro', 'vuestra',
              'conducir', 'conduzco', 'coche', 'coches', 'aparcar', 'gilipollas', 'tío', 'ostras', 'melocotón'}
WIKI_POS = {'noun': {'noun'}, 'verb': {'verb'}, 'adjective': {'adj'}, 'adverb': {'adv'}, 'pronoun': {'pron'},
            'determiner': {'det', 'adj', 'article', 'pron'}, 'article': {'article', 'det'}, 'preposition': {'prep'},
            'conjunction': {'conj'}, 'interjection': {'intj'}, 'numeral': {'num', 'noun', 'adj'}}
GENDER_WIKI = {'m': {'m'}, 'f': {'f'}, 'el-f': {'f'}, 'm/f': {'m', 'mf', 'mfbysense', 'mfequiv'},
               'common': {'mf', 'mfbysense', 'mfequiv', 'm', 'f'}}


def display_ok(entry) -> bool:
    d = entry.get('display', '')
    g = entry.get('gender')
    if g == 'm':
        return bool(re.match(r'(\(?el\)? |los |el$)', d)) or d == entry['headword']
    if g == 'f':
        return bool(re.match(r'(la |las )', d))
    if g == 'el-f':
        return d.startswith('el ')
    if g == 'm/f':
        return 'el ' in d and 'la ' in d
    if g == 'common':
        return bool(re.search(r'el ?/ ?la', d))
    return False


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument('--json')
    args = parser.parse_args()
    plan = load_plan()
    lex = Lexicon.cached([p['headword'] for p in plan])
    entries = load_vocabulary()
    issues = collections.defaultdict(list)
    examples = collections.defaultdict(list)
    for entry in entries:
        label = f"{entry['position']} {entry['headword']}"
        examples[lower(entry['example']).strip(' .!?¡¿')].append(label)
        infos = lex.lemmas.get(entry['headword'], [])
        if entry['pos'] == 'noun':
            wiki = {g for i in infos if i['pos'] == 'noun' for g in i['genders']}
            wiki = {g.replace('-p', '').replace('-s', '') for g in wiki}
            if wiki and not (GENDER_WIKI[entry['gender']] & wiki):
                issues['gender differs from Wiktionary'].append(f"{label}: ours {entry['gender']}, Wiktionary {sorted(wiki)}")
            if not wiki:
                issues['noun gender not in Wiktionary (check manually)'].append(f"{label}: {entry['gender']}")
            if not display_ok(entry):
                issues['display/article inconsistent with gender'].append(f"{label}: {entry['gender']} {entry.get('display')!r}")
        elif entry['pos'] in WIKI_POS and ' ' not in entry['headword']:
            wiki_pos = {i['pos'] for i in infos}
            base = entry['headword'][:-2] if entry['headword'].endswith('se') else entry['headword']
            if not wiki_pos and base != entry['headword']:
                wiki_pos = {i['pos'] for i in lex.lemmas.get(base, [])}
            if wiki_pos and not (WIKI_POS[entry['pos']] & wiki_pos):
                issues['part of speech not attested in Wiktionary'].append(f"{label}: ours {entry['pos']}, Wiktionary {sorted(wiki_pos)}")
        spain = SPAIN_ONLY & {lower(w) for w in words(entry['example'])}
        if spain:
            issues['Spain-only words in example'].append(f"{label}: {sorted(spain)} — {entry['example']}")
        if len(entry['meaning']) > 70:
            issues['long meaning (> 70 characters)'].append(f"{label}: {entry['meaning']}")
        if len(entry['usage'].split()) > 35:
            issues['long usage note (> 35 words)'].append(f"{label}: {len(entry['usage'].split())} words")
        if entry['translation'].strip() == entry['example'].strip():
            issues['translation identical to example'].append(label)
    for text, labels in examples.items():
        if len(labels) > 1:
            issues['duplicate example sentence'].append(f"{labels}: {text}")
    report = {k: v for k, v in issues.items()}
    for kind, items in report.items():
        print(f'\n## {kind} ({len(items)})')
        for item in items:
            print('  ' + item)
    if args.json:
        Path(args.json).parent.mkdir(parents=True, exist_ok=True)
        Path(args.json).write_text(json.dumps(report, ensure_ascii=False, indent=1) + '\n')


if __name__ == '__main__':
    main()
