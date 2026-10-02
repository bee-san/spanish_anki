"""Import the finished deck into the running Anki profile through AnkiConnect.

Run on the computer that has your personal Anki collection, with Anki open and the
AnkiConnect add-on (2055492159) installed:

    python scripts/live_import.py build/Spanish_From_Zero_1.5K.apkg --backup-dir ~/AnkiBackups

Steps (stops at the first failure):
 1. Check AnkiConnect and record every deck with its note/card counts.
 2. Back up: export every top-level deck *with scheduling and media* to a timestamped
    folder outside the repository, then verify each archive (zip integrity, collection
    present, non-empty, media index readable) and record sizes and SHA-256.
 3. Import the package (AnkiConnect importPackage).
 4. Verify: the deck is found by name; exactly 1,500 notes and cards; every card is in
    teaching order; all 3,000 audio files and both fonts are in the media folder; the
    dedicated preset is attached with the expected options (created and attached if the
    client did not import it); unrelated decks keep their counts.
 5. Write a JSON report next to the backup.

Nothing is deleted. Restoring a backup is a normal Anki import of the exported files.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
import time
import urllib.request
import zipfile
from datetime import datetime
from pathlib import Path

DECK = 'Spanish From Zero · 1.5K'
PRESET = 'Spanish From Zero · 3 a day'
EXPECTED = 1500
PRESET_OPTIONS = {'new_per_day': 3, 'reviews_per_day': 9999, 'new_mix': 1, 'gather': 1, 'sort': 1}


class AnkiConnect:
    def __init__(self, url: str):
        self.url = url

    def __call__(self, action: str, **params):
        body = json.dumps({'action': action, 'version': 6, 'params': params}).encode()
        request = urllib.request.Request(self.url, body, {'Content-Type': 'application/json'})
        with urllib.request.urlopen(request, timeout=600) as response:
            reply = json.loads(response.read())
        if reply.get('error'):
            raise RuntimeError(f'{action}: {reply["error"]}')
        return reply['result']


def deck_counts(anki: AnkiConnect) -> dict[str, dict]:
    counts = {}
    for name in sorted(anki('deckNames')):
        query = f'"deck:{name}" -"deck:{name}::*"'
        counts[name] = {'notes': len(anki('findNotes', query=query)), 'cards': len(anki('findCards', query=query))}
    return counts


def scheduling_snapshot(anki: AnkiConnect) -> tuple[dict, dict]:
    """Scheduling state of every card outside this deck, and the latest review id per deck."""
    cards = anki('findCards', query=f'-"deck:{DECK}"')
    state = {}
    for i in range(0, len(cards), 500):
        for card in anki('cardsInfo', cards=cards[i:i + 500]):
            state[card['cardId']] = [card.get(k) for k in ('deckName', 'reps', 'lapses', 'interval', 'due', 'queue', 'type')]
    latest = {name: anki('getLatestReviewID', deck=name) for name in anki('deckNames')
              if name != DECK and not name.startswith(DECK + '::')}
    return state, latest


def verify_archive(path: Path) -> dict:
    with zipfile.ZipFile(path) as archive:
        bad = archive.testzip()
        if bad:
            raise RuntimeError(f'corrupt member {bad} in {path}')
        names = archive.namelist()
        if not ({'collection.anki2', 'collection.anki21', 'collection.anki21b'} & set(names)):
            raise RuntimeError(f'no collection in {path}')
        media = archive.read('media') if 'media' in names else b'{}'
    if path.stat().st_size == 0:
        raise RuntimeError(f'empty backup {path}')
    return {'file': str(path), 'bytes': path.stat().st_size, 'members': len(names),
            'sha256': hashlib.sha256(path.read_bytes()).hexdigest(), 'media_index_bytes': len(media)}


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument('package', type=Path)
    parser.add_argument('--backup-dir', type=Path, required=True)
    parser.add_argument('--url', default='http://127.0.0.1:8765')
    args = parser.parse_args()
    package = args.package.resolve()
    repo = Path(__file__).resolve().parents[1]
    backup_root = args.backup_dir.expanduser().resolve()
    if repo in backup_root.parents or backup_root == repo:
        raise SystemExit('Choose a backup folder outside the repository.')
    anki = AnkiConnect(args.url)
    report = {'ankiconnect_version': anki('version'), 'package': str(package),
              'package_sha256': hashlib.sha256(package.read_bytes()).hexdigest()}
    before = deck_counts(anki)
    report['decks_before'] = before
    schedule_before, reviews_before = scheduling_snapshot(anki)
    if any(name == DECK or name.startswith(DECK + '::') for name in before):
        report['note'] = 'Deck already present: this is an update import; scheduling is kept.'

    # 2. Backup.
    stamp = datetime.now().strftime('%Y%m%d-%H%M%S')
    folder = backup_root / f'anki-backup-{stamp}'
    folder.mkdir(parents=True, exist_ok=False)
    backups = []
    for name in sorted({n.split('::')[0] for n in before}):
        target = folder / (''.join(c if c.isalnum() or c in ' ._-' else '_' for c in name) + '.apkg')
        if not anki('exportPackage', deck=name, path=str(target), includeSched=True):
            raise RuntimeError(f'export of {name!r} failed')
        backups.append({'deck': name, **verify_archive(target)})
    report['backup'] = {'folder': str(folder), 'archives': backups}

    # 3. Import.
    if not anki('importPackage', path=str(package)):
        raise RuntimeError('importPackage failed')
    time.sleep(2)

    # 4. Verify.
    names = anki('deckNames')
    if DECK not in names:
        raise RuntimeError(f'deck {DECK!r} not found after import')
    query = f'"deck:{DECK}"'
    notes, cards = anki('findNotes', query=query), anki('findCards', query=query)
    if len(notes) != EXPECTED or len(cards) != EXPECTED:
        raise RuntimeError(f'expected {EXPECTED} notes/cards, found {len(notes)}/{len(cards)}')
    info = anki('cardsInfo', cards=cards)
    new = sorted((c for c in info if c['type'] == 0), key=lambda c: c['due'])
    positions = [int(c['fields']['Position']['value']) for c in new]
    if positions != sorted(positions):
        raise RuntimeError('new cards are not in teaching order')
    media = set(anki('getMediaFilesNames', pattern='sfz_*.mp3')) | set(anki('getMediaFilesNames', pattern='_sfz-*'))
    sounds = {f['value'][7:-1] for c in info for f in (c['fields']['WordAudio'], c['fields']['SentenceAudio'])}
    missing = sorted(sounds - media)
    if missing or not {'_sfz-literata.woff2', '_sfz-atkinson.woff2'} <= media:
        raise RuntimeError(f'missing media: {missing[:5]}')
    config = anki('getDeckConfig', deck=DECK)
    if config.get('name') != PRESET:
        config_id = anki('cloneDeckConfigId', name=PRESET, cloneFrom=config['id'])
        anki('setDeckConfigId', decks=[DECK], configId=config_id)
        config = anki('getDeckConfig', deck=DECK)
        report['preset_created'] = True
    config['new']['perDay'] = PRESET_OPTIONS['new_per_day']
    config['rev']['perDay'] = PRESET_OPTIONS['reviews_per_day']
    config['newMix'], config['newGatherPriority'], config['newSortOrder'] = 1, 1, 1
    anki('saveDeckConfig', config=config)
    config = anki('getDeckConfig', deck=DECK)
    preset = {'name': config['name'], 'new_per_day': config['new']['perDay'], 'reviews_per_day': config['rev']['perDay'],
              'new_mix': config.get('newMix'), 'gather': config.get('newGatherPriority'), 'sort': config.get('newSortOrder')}
    if preset['name'] != PRESET or preset['new_per_day'] != 3 or preset['reviews_per_day'] != 9999:
        raise RuntimeError(f'preset not as expected: {preset}')
    after = deck_counts(anki)
    changed = {n: (before[n], after.get(n)) for n in before if n != DECK and not n.startswith(DECK + '::')
               and before[n] != after.get(n)}
    if changed:
        raise RuntimeError(f'unrelated decks changed: {changed}')
    schedule_after, reviews_after = scheduling_snapshot(anki)
    if schedule_after != schedule_before:
        moved = [c for c in schedule_before if schedule_after.get(c) != schedule_before[c]]
        raise RuntimeError(f'scheduling changed for {len(moved)} unrelated cards, e.g. {moved[:3]}')
    if any(reviews_after.get(name) != latest for name, latest in reviews_before.items()):
        raise RuntimeError('review history of an unrelated deck changed')
    report['unrelated_scheduling_preserved'] = {'cards_checked': len(schedule_before), 'review_history_unchanged': True}
    report.update(imported={'deck': DECK, 'notes': len(notes), 'cards': len(cards), 'new_cards': len(new),
                            'audio_files_present': len(sounds), 'fonts_present': True, 'teaching_order': True},
                  preset=preset, unrelated_decks_preserved=len(before) - (1 if DECK in before else 0))
    out = folder / 'import-report.json'
    out.write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n')
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    sys.exit(main())
