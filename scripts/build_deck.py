"""Build the full and pilot .apkg packages and the rendered note data.

Usage: python scripts/build_deck.py
Outputs: build/Spanish_From_Zero_1.5K.apkg, build/Spanish_From_Zero_Pilot.apkg,
         build/notes.json, build/build-summary.json
"""
from __future__ import annotations

import collections
import hashlib
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from sfz import deck  # noqa: E402

FULL = deck.BUILD / 'Spanish_From_Zero_1.5K.apkg'
PILOT = deck.BUILD / 'Spanish_From_Zero_Pilot.apkg'


def main() -> None:
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument('--first', type=int, default=0, help='development: build only the first N entries')
    args = parser.parse_args()
    builder = deck.Builder()
    if args.first:
        builder.entries = builder.entries[: args.first]
    prepared = builder.prepare()
    missing_audio = [(p['entry']['id'], role) for p in prepared for role in ('word', 'sentence') if not p['audio'][role]]
    if missing_audio:
        raise SystemExit(f'{len(missing_audio)} audio references missing, e.g. {missing_audio[:5]} — run scripts/fetch_media.py')
    deck.BUILD.mkdir(exist_ok=True)
    full_media = deck.write_package(prepared, FULL)
    pilot_media = deck.write_package(prepared[: deck.PILOT_SIZE], PILOT)
    notes = [{'id': p['entry']['id'], 'position': p['entry']['position'], 'headword': p['entry']['headword'],
              'pos': p['entry']['pos'], 'fields': p['fields'], 'tags': p['tags'], 'one_new_item': p['one_new_item'],
              'new_words': p['new_words'], 'source': p['entry']['source'],
              'translation_source': p['entry']['translation_source'],
              'example': p['entry']['example'], 'translation': p['entry']['translation'],
              'meaning': p['entry']['meaning'],
              'audio': {r: (p['audio'][r] or {}).get('filename') for r in ('word', 'sentence')},
              'audio_kind': {r: (p['audio'][r] or {}).get('kind') for r in ('word', 'sentence')}}
             for p in prepared]
    (deck.BUILD / 'notes.json').write_text(json.dumps(notes, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')
    post = [n for n in notes if n['position'] > 100]
    kinds = collections.Counter((role, n['audio_kind'][role]) for n in notes for role in ('word', 'sentence'))
    summary = {
        'notes': len(notes), 'cards': len(notes), 'pilot_notes': min(deck.PILOT_SIZE, len(notes)),
        'deck': deck.DECK_NAME, 'note_type': deck.MODEL_NAME, 'preset': deck.PRESET_NAME,
        'ids': {'deck': deck.DECK_ID, 'model': deck.MODEL_ID, 'preset': deck.CONFIG_ID},
        'one_new_item_after_100': {'count': sum(n['one_new_item'] for n in post), 'total': len(post),
                                   'rate': round(sum(n['one_new_item'] for n in post) / len(post), 4) if post else None},
        'audio': {'word_human': kinds[('word', 'human')], 'word_synthetic': kinds[('word', 'synthetic')],
                  'sentence_human': kinds[('sentence', 'human')], 'sentence_synthetic': kinds[('sentence', 'synthetic')],
                  'distinct_audio_files': len({n['audio'][r] for n in notes for r in ('word', 'sentence')})},
        'examples': {'tatoeba_exact': sum(n['source'].startswith('tatoeba:') for n in notes),
                     'tatoeba_adapted': sum(n['source'].startswith('adapted') for n in notes),
                     'authored': sum(n['source'] == 'authored' for n in notes)},
        'packages': {path.name: {'bytes': path.stat().st_size, 'sha256': hashlib.sha256(path.read_bytes()).hexdigest(),
                                 'media_files': len(media)}
                     for path, media in ((FULL, full_media), (PILOT, pilot_media))},
    }
    (deck.BUILD / 'build-summary.json').write_text(json.dumps(summary, ensure_ascii=False, indent=2) + '\n')
    print(json.dumps(summary, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
