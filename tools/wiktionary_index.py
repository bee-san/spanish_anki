"""Index English Wiktionary's Spanish entries (kaikki.org extract) for reference checks.

Output: `.cache/derived/wiktionary-index.json.gz` with

* ``lemmas``: word -> list of {pos, genders, glosses, tags, ipa}
* ``forms``: inflected form -> list of [lemma, pos, tags] gathered from form-of senses
  and from lemma inflection tables.

The index is a build-time reference (CC BY-SA 4.0 / GFDL, Wiktionary contributors).
Only small, attributed subsets are written into the repository.
"""
from __future__ import annotations

import gzip
import json
import re
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / '.cache' / 'sources' / 'kaikki-spanish.jsonl'
OUT = ROOT / '.cache' / 'derived' / 'wiktionary-index.json.gz'

SKIP_FORM_TAGS = {'table-tags', 'inflection-template', 'class', 'romanization'}
NOUN_GENDER_ARGS = re.compile(r'^(m|f|mf|mfbysense|mfequiv|n|m-p|f-p|mf-p|m-s|f-s|gneut|mfbysense-p)$')


def genders(entry: dict) -> list[str]:
    found = []
    for template in entry.get('head_templates', []):
        if template.get('name') not in ('es-noun', 'es-proper noun', 'es-proper-noun'):
            continue
        args = template.get('args', {})
        value = args.get('1', '')
        for part in re.split(r'[,+]', value):
            part = part.strip()
            if NOUN_GENDER_ARGS.match(part) and part not in found:
                found.append(part)
    if not found and entry.get('pos') == 'noun':
        for sense in entry.get('senses', []):
            for tag in sense.get('tags', []):
                if tag in ('masculine', 'feminine') and tag not in found:
                    found.append(tag)
    return found


def main() -> None:
    lemmas: dict[str, list] = defaultdict(list)
    forms: dict[str, list] = defaultdict(list)
    with SOURCE.open(encoding='utf-8') as handle:
        for line in handle:
            entry = json.loads(line)
            if entry.get('lang_code') != 'es':
                continue
            word, pos = entry.get('word', ''), entry.get('pos', '')
            senses = entry.get('senses', [])
            lemma_senses = []
            for sense in senses:
                tags = sense.get('tags', [])
                form_of = sense.get('form_of') or []
                if form_of and 'form-of' in tags:
                    for target in form_of:
                        forms[word].append([target.get('word', ''), pos, [t for t in tags if t != 'form-of']])
                elif 'apocopic' in tags:
                    # muy, mi, tu, su, gran, buen ... are real headwords for learners.
                    lemma_senses.append(sense)
                elif 'alt-of' in tags or 'misspelling' in tags:
                    for target in sense.get('alt_of') or []:
                        if 'misspelling' not in tags:
                            forms[word].append([target.get('word', ''), pos, ['alt-of'] + [t for t in tags if t != 'alt-of']])
                else:
                    lemma_senses.append(sense)
            if lemma_senses:
                ipa = [s['ipa'] for s in entry.get('sounds', []) if 'ipa' in s][:4]
                lemmas[word].append({
                    'pos': pos,
                    'genders': genders(entry),
                    'glosses': ['; '.join(s.get('glosses', [])) for s in lemma_senses[:6]],
                    'tags': sorted({t for s in lemma_senses for t in s.get('tags', [])})[:30],
                    'ipa': ipa,
                })
                for form in entry.get('forms', []):
                    tags = form.get('tags', [])
                    text = form.get('form', '')
                    if not text or SKIP_FORM_TAGS & set(tags) or ' ' in text.strip() and pos == 'verb' and len(text.split()) > 2:
                        continue
                    forms[text].append([word, pos, tags])
    OUT.parent.mkdir(parents=True, exist_ok=True)
    # Deduplicate form records.
    compact = {}
    for form, records in forms.items():
        seen, unique = set(), []
        for lemma, pos, tags in records:
            key = (lemma, pos, tuple(tags))
            if key not in seen:
                seen.add(key)
                unique.append([lemma, pos, tags])
        compact[form] = unique
    with gzip.open(OUT, 'wt', encoding='utf-8') as out:
        json.dump({'lemmas': lemmas, 'forms': compact}, out, ensure_ascii=False)
    print(f'lemmas: {len(lemmas):,}  forms: {len(compact):,}  -> {OUT}')


if __name__ == '__main__':
    main()
