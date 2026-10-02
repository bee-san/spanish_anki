"""Check canonical vocabulary entries.

Usage:
  python tools/check.py                      # all files in data/vocabulary/
  python tools/check.py data/vocabulary/0101-0200.yaml [--verbose]

For every entry it checks the schema, that the example contains the highlighted
target as a real form of the headword, that every other word was introduced earlier
(or is a name/number, or is declared in `extra` with a gloss), Tatoeba citations, and
Spanish-specific rules (no vosotros forms, ¿…? and ¡…! punctuation). Exit status 1 if
any entry has an error.
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from sfz.analysis import Analyzer  # noqa: E402
from sfz.curriculum import ROOT, load_plan, load_vocabulary  # noqa: E402
from sfz.lexicon import Lexicon  # noqa: E402
from sfz.text import nfc, words  # noqa: E402

REQUIRED = ['id', 'position', 'headword', 'pos', 'meaning', 'example', 'target', 'translation',
            'source', 'translation_source', 'usage', 'tags']
OPTIONAL = ['gender', 'display', 'forms', 'more', 'region', 'false_friend', 'extra', 'resolve',
            'form_notes', 'pronunciation']
POS = {'noun', 'verb', 'adjective', 'adverb', 'pronoun', 'determiner', 'article', 'preposition',
       'conjunction', 'interjection', 'numeral', 'expression'}
GENDERS = {'m', 'f', 'el-f', 'm/f', 'common'}
MAX_WORDS = [(100, 6), (500, 10), (1500, 14)]


def max_words(position: int) -> int:
    return next(limit for upto, limit in MAX_WORDS if position <= upto)


class Checker:
    def __init__(self):
        self.plan = load_plan()
        self.headwords = [e['headword'] for e in self.plan]
        self.lex = Lexicon.cached(self.headwords)
        names = set((ROOT / 'data' / 'reference' / 'names.txt').read_text(encoding='utf-8').split())
        self.analyzer = Analyzer(self.lex, names)
        self._tatoeba = None

    @property
    def tatoeba(self):
        if self._tatoeba is None:
            from sfz import tatoeba
            self._tatoeba = tatoeba.load()
        return self._tatoeba

    def check(self, entry: dict) -> tuple[list[str], list[str], dict]:
        errors, warnings = [], []
        for key in REQUIRED:
            if entry.get(key) in (None, '', []):
                errors.append(f'missing {key}')
        unknown = set(entry) - set(REQUIRED) - set(OPTIONAL) - {'_file'}
        if unknown:
            errors.append(f'unknown fields: {sorted(unknown)}')
        if errors:
            return errors, warnings, {}
        position = entry['position']
        if not re.fullmatch(r'sfz-\d{4}', str(entry['id'])):
            errors.append('id must look like sfz-0001')
        if not 1 <= position <= len(self.plan):
            errors.append('position out of range')
            return errors, warnings, {}
        planned = self.plan[position - 1]
        if planned['headword'] != entry['headword']:
            errors.append(f"position {position} is {planned['headword']!r} in data/curriculum/plan.tsv")
        if entry['pos'] not in POS:
            errors.append(f"pos must be one of {sorted(POS)}")
        if entry['pos'] == 'noun':
            if entry.get('gender') not in GENDERS:
                errors.append(f'noun needs gender in {sorted(GENDERS)}')
            if not entry.get('display'):
                errors.append('noun needs display (with article), e.g. "la casa"')
        example, target = nfc(str(entry['example'])), nfc(str(entry['target']))
        if target not in example:
            errors.append('target is not an exact substring of example')
        n_words = len(words(example))
        if n_words > max_words(position):
            warnings.append(f'example has {n_words} words (aim ≤ {max_words(position)} at this stage)')
        if '?' in example and '¿' not in example or '¿' in example and '?' not in example:
            errors.append('question needs both ¿ and ?')
        if '!' in example and '¡' not in example or '¡' in example and '!' not in example:
            errors.append('exclamation needs both ¡ and !')
        if not re.search(r'[.!?…"]$', example.strip()):
            warnings.append('example should end with punctuation')
        if not re.search(r'[.!?…"]$', str(entry['translation']).strip()):
            warnings.append('translation should end with punctuation')
        self._check_source(entry, errors)
        for form, lemma in (entry.get('resolve') or {}).items():
            if lemma not in self.headwords:
                errors.append(f'resolve pins {form!r} to {lemma!r}, which is not a headword')
            elif self.headwords.index(lemma) >= position - 1 and lemma != entry['headword']:
                errors.append(f'resolve pins {form!r} to {lemma!r}, which is introduced later (#{self.headwords.index(lemma) + 1})')
        known = set(self.headwords[: position - 1])
        analysis = self.analyzer.analyse(example, entry['headword'], target, known, entry.get('resolve'))
        if not analysis.target_found:
            errors.append(f"highlighted {target!r} is not recognised as a form of {entry['headword']!r}"
                          " (add resolve: {form: headword} if this is a lexicon gap)")
        extra = {nfc(k).lower(): v for k, v in (entry.get('extra') or {}).items()}
        undeclared = [w for w in analysis.new_words if nfc(w).lower() not in extra]
        if undeclared:
            errors.append('new words not introduced yet: ' + ', '.join(undeclared)
                          + ' (rewrite, or declare them in extra: {word: gloss})')
        for word in analysis.ambiguous:
            errors.append(f'ambiguous word {word!r}: pin its reading with resolve: {{{word.lower()}: headword}}')
        if analysis.vosotros:
            errors.append('Spain-only vosotros forms: ' + ', '.join(analysis.vosotros))
        for word, gloss in extra.items():
            if not gloss:
                errors.append(f'extra word {word!r} needs a gloss')
        return errors, warnings, {'analysis': analysis, 'extra_used': [w for w in analysis.new_words]}

    def _check_source(self, entry: dict, errors: list[str]) -> None:
        source = str(entry['source'])
        if source != 'authored':
            m = re.fullmatch(r'(?:adapted from )?tatoeba:(\d+)', source)
            if not m:
                errors.append('source must be authored, tatoeba:ID or adapted from tatoeba:ID')
                return
            sentence = self.tatoeba.get(int(m.group(1)))
            if sentence is None:
                errors.append(f'{source} not found in the Tatoeba export')
            elif not source.startswith('adapted') and nfc(sentence.text) != nfc(str(entry['example'])):
                errors.append(f'example differs from {source}: {sentence.text!r} (use "adapted from")')
        translation_source = str(entry['translation_source'])
        if translation_source != 'authored':
            m = re.fullmatch(r'(?:adapted from )?tatoeba:(\d+)', translation_source)
            if not m:
                errors.append('translation_source must be authored, tatoeba:ID or adapted from tatoeba:ID')
                return
            if source.startswith(('tatoeba', 'adapted')):
                sid = int(re.search(r'\d+', source).group())
                sentence = self.tatoeba.get(sid)
                ids = {e for e, _, _ in sentence.translations} if sentence else set()
                if int(m.group(1)) not in ids:
                    errors.append(f'{translation_source} is not an English translation of {source}')
                elif not translation_source.startswith('adapted'):
                    text = next(t for e, t, _ in sentence.translations if e == int(m.group(1)))
                    if nfc(text) != nfc(str(entry['translation'])):
                        errors.append(f'translation differs from {translation_source}: {text!r} (use "adapted from")')


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument('files', nargs='*')
    parser.add_argument('--verbose', '-v', action='store_true')
    args = parser.parse_args()
    checker = Checker()
    if args.files:
        entries = []
        for name in args.files:
            entries += yaml.safe_load(Path(name).read_text(encoding='utf-8')) or []
    else:
        entries = load_vocabulary()
    failed = 0
    one_new = total_post = 0
    ids, positions = set(), set()
    for entry in sorted(entries, key=lambda e: e.get('position', 0)):
        errors, warnings, info = checker.check(entry)
        if entry.get('id') in ids:
            errors.append('duplicate id')
        if entry.get('position') in positions:
            errors.append('duplicate position')
        ids.add(entry.get('id'))
        positions.add(entry.get('position'))
        if info and entry['position'] > 100:
            total_post += 1
            one_new += not info['analysis'].new_words
        label = f"{entry.get('position', '?'):>4} {entry.get('headword', '?')}"
        if errors:
            failed += 1
            print(f'ERROR {label}: ' + '; '.join(errors))
        for warning in warnings:
            print(f'warn  {label}: {warning}')
        if args.verbose and info:
            a = info['analysis']
            print(f"      {entry['example']}")
            print('      ' + '  '.join(f"{t.text}<{'/'.join(t.lemmas) or '-'}:{t.status}"
                                     + (f' {t.form_description}' if t.form_description else '') + '>' for t in a.tokens))
    print(f'\nchecked {len(entries)} entries: {failed} with errors')
    if total_post:
        print(f'one-new-item rate after position 100: {one_new}/{total_post} = {one_new / total_post:.1%}')
    sys.exit(1 if failed else 0)


if __name__ == '__main__':
    main()
