"""Media manifest, audio files and built packages."""
from __future__ import annotations

import concurrent.futures
import hashlib
import json
import os
import re
import sqlite3
import subprocess
import tempfile
import zipfile
from pathlib import Path

import pytest

from sfz import deck
from sfz.curriculum import ROOT, load_vocabulary
from sfz.text import nfc

FFPROBE = os.environ.get('FFPROBE', 'ffprobe')
FFMPEG = os.environ.get('FFMPEG', 'ffmpeg')
MANIFEST = ROOT / 'data' / 'media-manifest.json'
FULL = deck.BUILD / 'Spanish_From_Zero_1.5K.apkg'
PILOT = deck.BUILD / 'Spanish_From_Zero_Pilot.apkg'
APPROVED_LICENCES = {'CC BY 4.0', 'CC BY-SA 4.0', 'CC0', 'CC BY-NC 4.0', 'CC BY 3.0', 'CC BY-SA 3.0'}


@pytest.fixture(scope='module')
def manifest():
    return json.loads(MANIFEST.read_text(encoding='utf-8'))


@pytest.fixture(scope='module')
def entries():
    return load_vocabulary()


def test_every_entry_has_word_and_sentence_audio(manifest, entries):
    pairs = {(r['entry_id'], r['role']) for r in manifest}
    for entry in entries:
        assert (entry['id'], 'word') in pairs, entry['id']
        assert (entry['id'], 'sentence') in pairs, entry['id']
    assert len(manifest) == 3000


def test_manifest_records_are_complete(manifest):
    keys = ['entry_id', 'role', 'kind', 'label', 'spoken_text', 'provider', 'source_id', 'speaker', 'region',
            'licence', 'filename', 'sha256', 'duration_seconds', 'original_sha256', 'retrieved_at', 'review_status']
    for record in manifest:
        for key in keys:
            assert record.get(key) not in (None, ''), (record['entry_id'], record['role'], key)
        assert record['kind'] in ('human', 'synthetic')
        assert record['review_status'].startswith('automated checks passed')
        assert re.fullmatch(r'sfz_[ws]_[0-9a-f]{20}\.mp3', record['filename'])


def test_spoken_text_matches_the_card(manifest, entries):
    by_id = {e['id']: e for e in entries}
    for record in manifest:
        entry = by_id[record['entry_id']]
        if record['role'] == 'word':
            assert nfc(record['spoken_text']) == nfc(entry['headword'])
        else:
            assert nfc(record['spoken_text']) == nfc(entry['example'])


def test_labels_agree_with_provenance(manifest):
    for record in manifest:
        if record['kind'] == 'synthetic':
            assert record['label'].startswith('Synthetic')
            assert record['speaker'] in ('es-MX-DaliaNeural', 'es-MX-JorgeNeural')
        else:
            assert record['label'].startswith('Human · ')
            assert record['region'] in record['label']
            assert record['licence'] in APPROVED_LICENCES
            assert record['source_url'].startswith('https://')


def test_audio_files_exist_with_matching_checksums(manifest):
    for record in manifest:
        path = deck.MEDIA / record['filename']
        assert path.is_file(), record['filename']
        assert hashlib.sha256(path.read_bytes()).hexdigest() == record['sha256'], record['filename']


def _probe(name: str):
    path = deck.MEDIA / name
    probe = subprocess.run([FFPROBE, '-v', 'error', '-show_entries', 'format=duration:stream=codec_name,channels',
                            '-of', 'json', str(path)], capture_output=True, text=True, timeout=60)
    decode = subprocess.run([FFMPEG, '-v', 'error', '-xerror', '-i', str(path), '-f', 'null', '-'],
                            capture_output=True, text=True, timeout=120)
    return name, probe.returncode, probe.stdout, decode.returncode, decode.stderr


def test_every_audio_file_probes_and_decodes_completely(manifest):
    names = sorted({r['filename'] for r in manifest})
    durations = {r['filename']: (r['role'], r['duration_seconds']) for r in manifest}
    with concurrent.futures.ThreadPoolExecutor(max_workers=8) as pool:
        for name, probe_code, out, decode_code, err in pool.map(_probe, names):
            assert probe_code == 0, name
            data = json.loads(out)
            assert data['streams'][0]['codec_name'] == 'mp3' and data['streams'][0]['channels'] == 1, name
            seconds = float(data['format']['duration'])
            role, recorded = durations[name]
            low, high = (0.25, 5.0) if role == 'word' else (0.5, 16.0)
            assert low <= seconds <= high, (name, seconds)
            assert abs(seconds - recorded) < 0.05, name
            assert decode_code == 0 and not err.strip(), (name, err)


def _package_tables(path: Path):
    with zipfile.ZipFile(path) as archive:
        assert archive.testzip() is None
        media = json.loads(archive.read('media'))
        with tempfile.TemporaryDirectory() as tmp:
            db = Path(tmp) / 'c.anki2'
            db.write_bytes(archive.read('collection.anki2'))
            con = sqlite3.connect(db)
            notes = con.execute('SELECT guid, flds, tags FROM notes').fetchall()
            cards = con.execute('SELECT due, type FROM cards ORDER BY due').fetchall()
            models = json.loads(con.execute('SELECT models FROM col').fetchone()[0])
            decks = json.loads(con.execute('SELECT decks FROM col').fetchone()[0])
            dconf = json.loads(con.execute('SELECT dconf FROM col').fetchone()[0])
            con.close()
    return media, notes, cards, models, decks, dconf


@pytest.mark.parametrize('path,count', [(FULL, 1500), (PILOT, 30)])
def test_packages_have_exact_counts_and_offline_media(path, count, manifest):
    media, notes, cards, models, decks, dconf = _package_tables(path)
    assert len(notes) == count and len(cards) == count
    assert [due for due, _ in cards] == list(range(1, count + 1))
    names = set(media.values())
    for font in deck.FONT_FILES:
        assert font in names
    for guid, flds, _ in notes:
        fields = flds.split('\x1f')
        for sound in re.findall(r'\[sound:([^\]]+)\]', flds):
            assert sound in names, sound
        assert fields[0].startswith('sfz-')
    assert str(deck.MODEL_ID) in models and str(deck.DECK_ID) in decks
    assert dconf[str(deck.CONFIG_ID)]['name'] == deck.PRESET_NAME
    assert dconf[str(deck.CONFIG_ID)]['new']['perDay'] == 3


def test_guids_derive_from_stable_ids():
    import genanki
    media, notes, *_ = _package_tables(PILOT)
    for guid, flds, _ in notes:
        assert guid == genanki.guid_for(deck.GUID_NAMESPACE, flds.split('\x1f')[0])


def test_templates_keep_audio_off_the_front_and_need_no_network():
    front = (deck.TEMPLATES / 'front.html').read_text()
    back = (deck.TEMPLATES / 'back.html').read_text()
    css = (deck.TEMPLATES / 'style.css').read_text()
    assert 'Audio}}' not in front and '<script' not in front + back
    assert back.index('{{WordAudio}}') < back.index('{{SentenceAudio}}')
    assert 'id="answer"' in back
    assert 'http://' not in css + front + back and 'https://' not in css + front + back
    assert '.nightMode' in css and '.night_mode' in css


def test_identities_differ_from_the_thai_deck():
    thai = {1930710621, 1930710622, 1930710623}
    assert not thai & {deck.DECK_ID, deck.MODEL_ID, deck.CONFIG_ID}
