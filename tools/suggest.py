"""Suggest progressive Tatoeba examples for curriculum entries.

For the entry at teaching position p, a suggested sentence contains a form of the
target and otherwise only words whose earliest possible reading was introduced
before p (proper names and numbers are free). Suggestions with an approved human
recording are listed first. The analysis is optimistic about ambiguous words, so the
chosen sentence is always re-checked by tools/check.py.

Usage: python tools/suggest.py 31 120 [--max 6] [--extra]
"""
from __future__ import annotations

import argparse
import hashlib
import pickle
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from sfz import tatoeba  # noqa: E402
from sfz.curriculum import load_plan  # noqa: E402
from sfz.lexicon import CONTRACTIONS, EXPRESSIONS, Lexicon  # noqa: E402
from sfz.text import is_number, lower, sentence_initial_positions, tokens  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
SPAIN_WORDS = {'coger', 'cojo', 'coges', 'coge', 'cogemos', 'cogen', 'cogí', 'cogió', 'vale', 'ordenador', 'ordenadores',
               'móvil', 'zumo', 'gafas', 'patata', 'patatas', 'chaval', 'chavales', 'guay', 'mola', 'aparcar',
               'vosotros', 'vosotras', 'os', 'vuestro', 'vuestra', 'vuestros', 'vuestras', 'tío', 'tía', 'coche', 'coches',
               'conducir', 'gilipollas', 'joder', 'hostia', 'piso', 'billete', 'billetes', 'melocotón', 'judías'}
MAX_WORDS = [(100, 6), (500, 9), (1500, 12)]


def max_words(position: int) -> int:
    return next(limit for upto, limit in MAX_WORDS if position <= upto)


def analyse_corpus(plan, lex: Lexicon, names: set[str]):
    positions = {e['headword']: e['position'] for e in plan}
    key = hashlib.sha256('\n'.join(e['headword'] for e in plan).encode()).hexdigest()[:16]
    path = ROOT / '.cache' / 'derived' / f'tatoeba-analysis-{key}.pkl'
    if path.exists():
        with path.open('rb') as handle:
            return pickle.load(handle)
    corpus = tatoeba.load()
    expression_heads = {h for h in EXPRESSIONS if h in positions}
    out = []
    for sentence in corpus.values():
        if not sentence.translations or sentence.tags & tatoeba.EXCLUDED_TAGS:
            continue
        toks = tokens(sentence.text)
        if not toks or len(toks) > 12:
            continue
        lowered = [lower(t) for t, _, _ in toks]
        if SPAIN_WORDS & set(lowered):
            continue
        initial = sentence_initial_positions(sentence.text)
        info = []  # per token: (form, {headword: position}) ; empty dict = free; None = unknown
        vosotros = False
        for (text, start, _), word in zip(toks, lowered):
            if is_number(text):
                info.append((word, {}))
                continue
            cands = lex.candidates(text)
            if word in CONTRACTIONS:
                parts = CONTRACTIONS[word]
                info.append((word, {'+'.join(parts): max(positions[p] for p in parts)}))
                continue
            if not cands:
                split = lex.split_clitics(text)
                if split:
                    stem, clitics = split[0]
                    verbs = lex.form_map.get(stem, {})
                    owners = {'la': 'lo', 'los': 'lo', 'las': 'lo', 'les': 'le'}
                    needed = [positions.get(owners.get(c, c), 10**6) for c in clitics]
                    info.append((word, {v: max([positions[v]] + needed) for v in verbs if v in positions}))
                    continue
                if text[:1].isupper() and (start not in initial or text in names):
                    info.append((word, {}))
                    continue
                info.append((word, None))
                continue
            if any('vosotros' in tags for tl in cands.values() for tags in tl) and all(
                    'vosotros' in tags for tl in cands.values() for tags in tl):
                vosotros = True
            info.append((word, {h: positions[h] for h in cands if h in positions}))
        if vosotros:
            continue
        # Expression readings make their tokens available from the expression's position.
        for headword in expression_heads:
            for pattern in EXPRESSIONS[headword]:
                n = len(pattern)
                for i in range(len(lowered) - n + 1):
                    ok = all((part[1:] in (info[i + j][1] or {}) if part.startswith('@') else lowered[i + j] == part)
                             for j, part in enumerate(pattern))
                    if ok:
                        for j in range(n):
                            current = info[i + j][1] or {}
                            current = dict(current)
                            current[headword] = positions[headword]
                            info[i + j] = (info[i + j][0], current)
        out.append((sentence.id, info))
    with path.open('wb') as handle:
        pickle.dump(out, handle, protocol=pickle.HIGHEST_PROTOCOL)
    return out


def suggestions(entry, analysed, corpus, limit=6, allow_extra=False):
    p, head = entry['position'], entry['headword']
    found = []
    for sid, info in analysed:
        if len(info) > max_words(p):
            continue
        hit = False
        extra = []
        ok = True
        for word, cands in info:
            if cands is None:
                extra.append(word)
                continue
            if not cands:
                continue
            if head in cands:
                hit = True
                continue
            need = min(cands.values())
            if need >= p:
                extra.append(word)
        if not hit:
            continue
        if len(extra) > (1 if allow_extra else 0):
            continue
        sentence = corpus[sid]
        score = (0 if sentence.approved_audio else 1, len(extra), 0 if 'Mexican Spanish' in sentence.tags else 1,
                 len(info), sid)
        found.append((score, sentence, extra))
    found.sort(key=lambda x: x[0])
    return found[:limit]


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument('start', type=int)
    parser.add_argument('end', type=int)
    parser.add_argument('--max', type=int, default=6)
    parser.add_argument('--extra', action='store_true', help='also allow one extra new word')
    args = parser.parse_args()
    plan = load_plan()
    lex = Lexicon.cached([e['headword'] for e in plan])
    names = set((ROOT / 'data' / 'reference' / 'names.txt').read_text(encoding='utf-8').split())
    analysed = analyse_corpus(plan, lex, names)
    corpus = tatoeba.load()
    for entry in plan[args.start - 1: args.end]:
        print(f"\n## {entry['position']} {entry['headword']} ({entry['pos']}) — {entry['sense']}")
        rows = suggestions(entry, analysed, corpus, args.max, allow_extra=False)
        if args.extra and len(rows) < 3:
            rows += [r for r in suggestions(entry, analysed, corpus, args.max, allow_extra=True) if r not in rows][:3]
        if not rows:
            print('   (no Tatoeba match: author an example)')
        for _, sentence, extra in rows:
            audio = ' [AUDIO]' if sentence.approved_audio else ''
            english = ' | '.join(t for _, t, _ in sentence.translations[:2])
            extra_note = f"  (+new: {', '.join(extra)})" if extra else ''
            print(f'   tatoeba:{sentence.id}{audio} {sentence.text}  =>  {english}{extra_note}')


if __name__ == '__main__':
    main()
