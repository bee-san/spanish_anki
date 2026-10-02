"""Validate the packages with Anki's real backend in disposable collections.

Never opens a personal profile: every collection is created inside
build/validation-profile/ and deleted afterwards.

Checks: package integrity; exact note/card counts; every card renders through the
backend with no unreplaced fields; audio only on the answer side, word before sentence,
and every audio file present; the dedicated preset (3 new/day, reviews first, ascending
position, order gathered); the first new-card sequence; a real review of a pilot card
followed by the full import (history and scheduling preserved, remaining cards added);
a repeated import (no duplicates, scheduling unchanged); and a content correction with
unchanged identity (note updated in place, history kept).

Usage: python scripts/validate_anki.py [--pilot-only]
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
import tempfile
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from anki import buildinfo  # noqa: E402
from anki import import_export_pb2 as ie  # noqa: E402
from anki.collection import Collection  # noqa: E402
from anki.scheduler.v3 import CardAnswer  # noqa: E402

from sfz import deck  # noqa: E402

BUILD = deck.BUILD
FULL = BUILD / 'Spanish_From_Zero_1.5K.apkg'
PILOT = BUILD / 'Spanish_From_Zero_Pilot.apkg'
PROFILE = BUILD / 'validation-profile'


def embedded_fonts(css: str) -> str:
    import base64
    for name in deck.FONT_FILES:
        data = base64.b64encode((deck.FONTS / name).read_bytes()).decode()
        css = css.replace(f'url("{name}")', f'url("data:font/woff2;base64,{data}")')
    return css


def import_package(col: Collection, path: Path, with_scheduling: bool = False):
    return col.import_anki_package(ie.ImportAnkiPackageRequest(
        package_path=str(path), options=ie.ImportAnkiPackageOptions(
            with_scheduling=with_scheduling, with_deck_configs=True,
            update_notes=ie.IMPORT_ANKI_PACKAGE_UPDATE_CONDITION_ALWAYS,
            update_notetypes=ie.IMPORT_ANKI_PACKAGE_UPDATE_CONDITION_ALWAYS)))


def inspect_package(path: Path) -> dict:
    with zipfile.ZipFile(path) as archive:
        assert archive.testzip() is None, f'corrupt member in {path}'
        names = archive.namelist()
        assert 'collection.anki2' in names and 'media' in names
        media = json.loads(archive.read('media'))
        assert len(media) == len(set(media.values())), 'duplicate media names'
        for key, name in media.items():
            data = archive.read(key)
            assert data, f'empty media {name}'
            if name.endswith('.mp3'):
                assert data.startswith(b'ID3') or data[0] == 0xFF, f'not an MP3: {name}'
            if name.endswith('.woff2'):
                assert data.startswith(b'wOF2'), f'not WOFF2: {name}'
    return {'bytes': path.stat().st_size, 'sha256': hashlib.sha256(path.read_bytes()).hexdigest(),
            'media_files': len(media), 'zip_integrity': 'ok'}


def check_collection(col: Collection, notes: list[dict]) -> dict:
    expected_ids = [n['id'] for n in notes]
    assert col.note_count() == len(notes), (col.note_count(), len(notes))
    assert col.card_count() == len(notes), (col.card_count(), len(notes))
    did = col.decks.id_for_name(deck.DECK_NAME)
    assert did, 'deck not found by name'
    rows = col.db.all('SELECT c.id, c.due, c.type, n.flds FROM cards c JOIN notes n ON n.id = c.nid ORDER BY c.due')
    assert [r[3].split('\x1f')[0] for r in rows] == expected_ids, 'card order differs from teaching order'
    assert [r[1] for r in rows] == [n['position'] for n in notes], 'new-card positions differ'
    media_dir = Path(col.media.dir())
    rendered = 0
    for cid, _, _, _ in rows:
        card = col.get_card(cid)
        note = card.note()
        question, answer = card.question(), card.answer()
        assert question and answer
        for side in (question, answer):
            assert '{{' not in side and '}}' not in side, f"unreplaced field in {note['ID']}"
        assert not card.question_av_tags(), f"audio on the front of {note['ID']}"
        tags = card.answer_av_tags()
        assert len(tags) == 2, f"expected word + sentence audio on {note['ID']}"
        assert [t.filename for t in tags] == [note['WordAudio'][7:-1], note['SentenceAudio'][7:-1]]
        for tag in tags:
            assert (media_dir / tag.filename).is_file(), tag.filename
        assert note['Target'] in question and 'sfz-hl' in question and 'What does this mean here?' in question
        assert note['Meaning'] in answer and 'id="answer"' in answer
        for required in ('ID', 'Position', 'Target', 'Meaning', 'Grammar', 'Example', 'Translation', 'Usage',
                         'WordAudio', 'SentenceAudio', 'WordAudioLabel', 'SentenceAudioLabel', 'Credits'):
            assert note[required].strip(), f"empty {required} in {note['ID']}"
        rendered += 1
    for font in deck.FONT_FILES:
        assert (media_dir / font).is_file(), font
    deck_obj = col.decks.get(did)
    config = col.decks.get_config(deck_obj['conf'])
    assert config['name'] == deck.PRESET_NAME, config['name']
    assert config['new']['perDay'] == 3 and config['rev']['perDay'] == 9999
    assert (config['newMix'], config['newGatherPriority'], config['newSortOrder']) == (1, 1, 1)
    assert list(config['new']['delays']) == [1.0, 10.0]
    col.decks.select(did)
    queue = col.sched.get_queued_cards(fetch_limit=5)
    assert queue.new_count == 3, queue.new_count
    first = [col.get_card(q.card.id).note()['ID'] for q in queue.cards][:3]
    assert first == expected_ids[:3], first
    return {'notes': col.note_count(), 'cards': col.card_count(), 'rendered_cards': rendered,
            'audio_on_answer_only': True, 'all_media_present': True, 'preset': config['name'],
            'new_per_day': 3, 'reviews_per_day': 9999, 'new_review_order': 'reviews first (newMix=1)',
            'gather': 'ascending position', 'sort': 'order gathered', 'learning_steps': [1, 10],
            'first_new_cards': first}


def scheduling(col: Collection, cid: int) -> tuple:
    card = col.get_card(cid)
    return (card.id, card.type, card.queue, card.due, card.ivl, card.reps, card.lapses, card.factor)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument('--pilot-only', action='store_true')
    args = parser.parse_args()
    notes = json.loads((BUILD / 'notes.json').read_text(encoding='utf-8'))
    PROFILE.mkdir(parents=True, exist_ok=True)
    report = {'anki_version': buildinfo.version, 'personal_collection_opened': False}
    with tempfile.TemporaryDirectory(dir=PROFILE) as tmp:
        col = Collection(str(Path(tmp) / 'collection.anki2'))
        try:
            import_package(col, PILOT)
            report['pilot'] = {**inspect_package(PILOT), **check_collection(col, notes[:deck.PILOT_SIZE])}
            # Review one pilot card with the real scheduler.
            col.decks.select(col.decks.id_for_name(deck.DECK_NAME))
            queued = col.sched.get_queued_cards(fetch_limit=1).cards[0]
            card = col.get_card(queued.card.id)
            card.start_timer()
            col.sched.answer_card(col.sched.build_answer(card=card, states=queued.states, rating=CardAnswer.GOOD))
            before = scheduling(col, card.id)
            revlog = col.db.all('SELECT * FROM revlog WHERE cid = ?', card.id)
            assert revlog and col.get_card(card.id).reps == 1
            report['pilot_review'] = {'card': card.note()['ID'], 'rating': 'Good', 'revlog_rows': len(revlog)}
            if not args.pilot_only:
                result = import_package(col, FULL)
                assert scheduling(col, card.id) == before, 'pilot scheduling changed by the full import'
                assert col.db.all('SELECT * FROM revlog WHERE cid = ?', card.id) == revlog
                assert col.card_count() == len(notes)
                added = len(result.log.new)
                assert added == len(notes) - deck.PILOT_SIZE, added
                remaining = col.db.all('SELECT n.flds FROM cards c JOIN notes n ON n.id = c.nid WHERE c.queue = 0 ORDER BY c.due')
                assert [r[0].split('\x1f')[0] for r in remaining] == [n['id'] for n in notes if n['id'] != card.note()['ID']]
                report['upgrade'] = {'cards_after': col.card_count(), 'new_cards_added': added,
                                     'review_history_preserved': True, 'scheduling_preserved': True,
                                     'teaching_order_preserved': True}
                # Re-import the same full package.
                again = import_package(col, FULL)
                assert col.card_count() == len(notes) and col.note_count() == len(notes)
                assert scheduling(col, card.id) == before
                assert len(again.log.new) == 0
                report['repeat_import'] = {'duplicates_created': 0, 'new_notes': len(again.log.new),
                                           'scheduling_preserved': True}
                # A content correction with unchanged identity.
                builder = deck.Builder()
                builder.entries = builder.entries[: len(notes)]
                prepared = builder.prepare()
                target = next(p for p in prepared if p['entry']['id'] == card.note()['ID'])
                target['fields']['Meaning'] = target['fields']['Meaning'] + ' (corrected)'
                corrected = Path(tmp) / 'corrected.apkg'
                deck.write_package(prepared, corrected)
                fixed = import_package(col, corrected)
                note = col.get_card(card.id).note()
                assert note['Meaning'].endswith('(corrected)'), 'correction not applied'
                assert scheduling(col, card.id) == before and col.card_count() == len(notes)
                assert col.db.all('SELECT * FROM revlog WHERE cid = ?', card.id) == revlog
                report['content_correction'] = {'note_updated_in_place': True, 'updated': len(fixed.log.updated),
                                                'history_preserved': True, 'duplicates_created': 0}
        finally:
            col.close()
        if not args.pilot_only:
            with tempfile.TemporaryDirectory(dir=PROFILE) as tmp2:
                fresh = Collection(str(Path(tmp2) / 'collection.anki2'))
                try:
                    import_package(fresh, FULL)
                    report['full'] = {**inspect_package(FULL), **check_collection(fresh, notes)}
                    css = fresh.models.by_name(deck.MODEL_NAME)['css']
                    sample = []
                    for cid in fresh.find_cards(f'"deck:{deck.DECK_NAME}"')[:12]:
                        card = fresh.get_card(cid)
                        def player(match, card=card):
                            tags = card.question_av_tags() if match[1] == 'q' else card.answer_av_tags()
                            return f'<audio controls preload="none" src="media/{tags[int(match[2])].filename}"></audio>'
                        answer = re.sub(r'\[anki:play:([qa]):(\d+)\]', player, card.answer())
                        sample.append(f'<section class="native-card"><div class="card">{answer}</div></section>')
                    (BUILD / 'preview').mkdir(parents=True, exist_ok=True)
                    (BUILD / 'preview' / 'Native_Anki_Render.html').write_text(
                        '<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" '
                        'content="width=device-width,initial-scale=1"><title>Native Anki render</title><style>'
                        + embedded_fonts(css) + '</style>' + ''.join(sample) + '</html>',
                        encoding='utf-8')
                    report['native_render_sample'] = len(sample)
                finally:
                    fresh.close()
    name = 'anki-validation-pilot.json' if args.pilot_only else 'anki-validation.json'
    (BUILD / name).write_text(json.dumps(report, indent=2) + '\n')
    print(json.dumps(report, indent=2))


if __name__ == '__main__':
    main()
