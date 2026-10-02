"""Fetch, synthesise and process word + sentence audio for every vocabulary entry.

Writes processed MP3s to media/, the provenance manifest to data/media-manifest.json and
unresolved items to data/missing-media.json. Safe to re-run: every download and synthesis
is cached, and unchanged processed files are reused.

Usage: python scripts/fetch_media.py [--limit N] [--no-human]
"""
from __future__ import annotations

import argparse
import asyncio
import json
import re
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from sfz import media, tatoeba  # noqa: E402
from sfz.curriculum import load_vocabulary  # noqa: E402
from sfz.text import nfc  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ROOT / 'data' / 'media-manifest.json'
MISSING = ROOT / 'data' / 'missing-media.json'
COMMONS_API = 'https://commons.wikimedia.org/w/api.php'
TITLES = ROOT / '.cache' / 'lingualibre' / 'spa-titles.json'
ALLOWED_COMMONS_LICENCES = {'CC0', 'CC BY 4.0', 'CC BY-SA 4.0', 'CC BY 3.0', 'CC BY-SA 3.0', 'Public domain'}
WORD_LIMITS = (0.25, 5.0)
SENTENCE_LIMITS = (0.5, 16.0)
TTS_LABEL = 'Synthetic · Mexican Spanish voice (Microsoft Dalia)'


SPOKEN_EQUIVALENT = str.maketrans({'¡': ' ', '!': ' ', '¿': ' ', '?': ' ', '.': ' ', ',': ' ', ';': ' ', ':': ' ',
                                   '"': ' ', '“': ' ', '”': ' ', '«': ' ', '»': ' ', '…': ' ', '—': ' ', '–': ' '})
OLD_ACCENTS = {'éste': 'este', 'ésta': 'esta', 'éstos': 'estos', 'éstas': 'estas', 'ése': 'ese', 'ésa': 'esa',
               'ésos': 'esos', 'ésas': 'esas', 'aquél': 'aquel', 'aquélla': 'aquella', 'sólo': 'solo'}


def spoken_form(text: str) -> str:
    """Text as pronounced: case, punctuation and pre-2010 accents on éste/sólo do not change the audio."""
    tokens = nfc(text).lower().translate(SPOKEN_EQUIVALENT).split()
    return ' '.join(OLD_ACCENTS.get(t, t) for t in tokens)


def lingualibre_index(approved: dict) -> dict[str, list[tuple[int, str, str]]]:
    """word (lowercase) -> [(preference, speaker, title)] for approved speakers."""
    titles = json.loads(TITLES.read_text(encoding='utf-8'))
    index: dict[str, list] = {}
    for title in titles:
        m = re.match(r'File:LL-Q1321 \(spa\)-(.+?)-(.+)\.(wav|ogg|flac|webm)$', title)
        if not m or m.group(1) not in approved:
            continue
        word = nfc(m.group(2)).strip()
        index.setdefault(word.lower(), []).append((approved[m.group(1)]['preference'], m.group(1), title, word))
    for options in index.values():
        options.sort()
    return index


def commons_metadata(client: media.Polite, titles: list[str]) -> dict[str, dict]:
    cache_path = ROOT / '.cache' / 'lingualibre' / 'commons-metadata.json'
    cache = json.loads(cache_path.read_text()) if cache_path.exists() else {}
    wanted = [t for t in titles if t not in cache]
    for i in range(0, len(wanted), 50):
        batch = wanted[i:i + 50]
        response = client.get(COMMONS_API, params={
            'action': 'query', 'titles': '|'.join(batch), 'prop': 'imageinfo', 'format': 'json',
            'iiprop': 'url|size|sha1|mime|extmetadata', 'iiextmetadatafilter': 'LicenseShortName|Artist|DateTimeOriginal|LicenseUrl'})
        response.raise_for_status()
        for page in response.json()['query']['pages'].values():
            info = (page.get('imageinfo') or [{}])[0]
            meta = info.get('extmetadata', {})
            cache[page['title']] = {
                'url': info.get('url'), 'descriptionurl': info.get('descriptionurl'), 'sha1': info.get('sha1'),
                'mime': info.get('mime'), 'licence': meta.get('LicenseShortName', {}).get('value', ''),
                'licence_url': meta.get('LicenseUrl', {}).get('value', ''),
                'artist': re.sub(r'<[^>]+>', '', meta.get('Artist', {}).get('value', '')).strip(),
                'date': meta.get('DateTimeOriginal', {}).get('value', '')}
        cache_path.write_text(json.dumps(cache, ensure_ascii=False, indent=1))
    return cache


def plan_audio(entries, use_human: bool):
    spk = media.speakers()
    approved_ll = spk['lingualibre']
    ll = lingualibre_index(approved_ll) if use_human else {}
    corpus = tatoeba.load()
    jobs = []
    for entry in entries:
        headword = nfc(entry['headword'])
        word_job = {'entry': entry, 'role': 'word', 'text': headword, 'kind': 'synthetic'}
        for preference, speaker, title, recorded in ll.get(headword.lower(), []):
            if recorded == headword or recorded.lower() == headword.lower():
                word_job.update(kind='human', provider='Lingua Libre (Wikimedia Commons)', speaker=speaker,
                                title=title, region=approved_ll[speaker]['region'])
                break
        jobs.append(word_job)
        example = nfc(entry['example'])
        sentence_job = {'entry': entry, 'role': 'sentence', 'text': example, 'kind': 'synthetic'}
        m = re.fullmatch(r'(?:adapted from )?tatoeba:(\d+)', str(entry['source']))
        if use_human and m:
            sentence = corpus.get(int(m.group(1)))
            if sentence and (nfc(sentence.text) == example or spoken_form(sentence.text) == spoken_form(example)):
                if nfc(sentence.text) != example:
                    sentence_job['note'] = (f'Recording of Tatoeba #{sentence.id} “{sentence.text}”; the example only '
                                            'modernises spelling or punctuation, which does not change the audio.')
                approved = [a for a in sentence.approved_audio if a['user'] in spk['tatoeba']]
                if approved:
                    a = approved[0]
                    sentence_job.update(kind='human', provider='Tatoeba', speaker=a['user'], audio_id=a['audio_id'],
                                        licence=a['license'], sentence_id=sentence.id,
                                        region=spk['tatoeba'][a['user']]['region'])
        jobs.append(sentence_job)
    return jobs


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument('--limit', type=int, default=0, help='only the first N entries (pilot)')
    parser.add_argument('--no-human', action='store_true')
    args = parser.parse_args()
    entries = load_vocabulary()
    if args.limit:
        entries = entries[: args.limit]
    jobs = plan_audio(entries, not args.no_human)
    missing = []

    # 1. Human word recordings: metadata, licence check, download.
    commons = media.Polite(delay=3.0)
    ll_jobs = [j for j in jobs if j.get('title')]
    meta = commons_metadata(commons, sorted({j['title'] for j in ll_jobs})) if ll_jobs else {}
    files = media.Polite(delay=1.0)
    for job in ll_jobs:
        info = meta.get(job['title'], {})
        if info.get('licence') not in ALLOWED_COMMONS_LICENCES or not info.get('url'):
            missing.append({'entry': job['entry']['id'], 'role': 'word', 'reason': f"licence {info.get('licence')!r} not allowed; synthetic used"})
            job.update(kind='synthetic')
            continue
        artist = re.search(r'Speaker:\s*([^\n]+)', info['artist'] or '')
        job.update(source_url=info['descriptionurl'], licence=info['licence'], licence_url=info['licence_url'],
                   artist=(artist.group(1).strip() if artist else info['artist']) or job['speaker'],
                   recorded_on=info['date'])
        suffix = Path(info['url']).suffix
        destination = media.ORIGINALS / 'lingualibre' / (media.hashlib.sha1(job['title'].encode()).hexdigest() + suffix)
        try:
            job['original'] = media.download(files, info['url'], destination)
        except Exception as error:  # noqa: BLE001
            missing.append({'entry': job['entry']['id'], 'role': 'word', 'reason': f'download failed: {error}; synthetic used'})
            job.update(kind='synthetic')

    # 2. Human sentence recordings from Tatoeba.
    for job in [j for j in jobs if j.get('audio_id')]:
        destination = media.ORIGINALS / 'tatoeba' / f"{job['audio_id']}.mp3"
        try:
            job['original'] = media.download(files, tatoeba.audio_url(job['audio_id']), destination)
            job['source_url'] = tatoeba.sentence_url(job['sentence_id'])
        except Exception as error:  # noqa: BLE001
            missing.append({'entry': job['entry']['id'], 'role': 'sentence', 'reason': f'download failed: {error}; synthetic used'})
            job.update(kind='synthetic')

    # 3. Synthetic speech for everything else.
    synthetic = [j for j in jobs if j['kind'] == 'synthetic']
    failures = asyncio.run(media.synthesize_many(sorted({(j['text'], media.TTS_VOICE) for j in synthetic})))
    for job in synthetic:
        if job['text'] in failures:
            missing.append({'entry': job['entry']['id'], 'role': job['role'], 'reason': failures[job['text']]})
            continue
        job.update(original=media.tts_path(job['text']), provider='Microsoft Edge neural TTS (edge-tts)',
                   speaker=media.TTS_VOICE, region='Mexico (es-MX voice)', licence='Synthetic output; see SOURCES.md')

    # 4. Process and validate.
    previous = {(r['entry_id'], r['role']): r for r in json.loads(MANIFEST.read_text())} if MANIFEST.exists() else {}

    def finish(job):
        entry = job['entry']
        if 'original' not in job:
            return None
        original = Path(job['original'])
        key = f"{job['kind']}|{job.get('title') or job.get('audio_id') or media.TTS_VOICE}|{job['text']}"
        name = media.media_name(job['role'], key)
        destination = media.MEDIA / name
        old = previous.get((entry['id'], job['role']))
        original_sha = media.sha256_file(original)
        if not (old and old['filename'] == name and old.get('original_sha256') == original_sha
                and destination.exists() and media.sha256_file(destination) == old['sha256']):
            details = media.process(original, destination)
        else:
            details = old['processing']
        ok, error = media.decodes_completely(destination)
        low, high = WORD_LIMITS if job['role'] == 'word' else SENTENCE_LIMITS
        problems = []
        if not ok:
            problems.append('decode error: ' + error)
        if not low <= details['duration'] <= high:
            problems.append(f"duration {details['duration']}s outside {low}-{high}s")
        if job['kind'] == 'human' and details['duration'] < 0.5 * details['original_duration'] - 0.3:
            problems.append('trimming removed too much audio')
        label = TTS_LABEL if job['kind'] == 'synthetic' else (
            f"Human · {job['region']} · {'Lingua Libre' if job['role'] == 'word' else 'Tatoeba'} ({job['speaker']})")
        record = {
            'entry_id': entry['id'], 'position': entry['position'], 'headword': entry['headword'],
            'role': job['role'], 'kind': job['kind'], 'label': label, 'spoken_text': job['text'],
            'provider': job['provider'], 'source_url': job.get('source_url', ''),
            'source_id': job.get('title') or (f"tatoeba-audio:{job['audio_id']}" if job.get('audio_id') else f"tts:{media.TTS_VOICE}"),
            'speaker': job.get('artist') or job['speaker'], 'region': job['region'], 'licence': job.get('licence', ''),
            'filename': name, 'sha256': media.sha256_file(destination), 'bytes': destination.stat().st_size,
            'duration_seconds': details['duration'], 'original_sha256': original_sha,
            'original_bytes': original.stat().st_size, 'processing': details,
            'retrieved_at': old['retrieved_at'] if old and old.get('original_sha256') == original_sha else media.now(),
            'review_status': 'automated checks passed; native listening review pending' if not problems else 'failed: ' + '; '.join(problems),
            'notes': job.get('note') or ('Bare headword; the answer also shows the article.'
                                         if job['role'] == 'word' and entry['pos'] == 'noun' else ''),
        }
        return record, problems

    manifest, failed = [], []
    with ThreadPoolExecutor(max_workers=6) as pool:
        for result in pool.map(finish, jobs):
            if result is None:
                continue
            record, problems = result
            manifest.append(record)
            if problems:
                failed.append({'entry': record['entry_id'], 'role': record['role'], 'reason': '; '.join(problems)})
    manifest.sort(key=lambda r: (r['position'], r['role'] != 'word'))
    if not args.limit:
        MANIFEST.write_text(json.dumps(manifest, ensure_ascii=False, indent=1) + '\n')
        MISSING.write_text(json.dumps(missing + failed, ensure_ascii=False, indent=1) + '\n')
    else:
        # Pilot runs merge into the existing manifest without dropping other entries.
        merged = {(r['entry_id'], r['role']): r for r in previous.values()}
        merged.update({(r['entry_id'], r['role']): r for r in manifest})
        MANIFEST.write_text(json.dumps(sorted(merged.values(), key=lambda r: (r['position'], r['role'] != 'word')),
                                       ensure_ascii=False, indent=1) + '\n')
        MISSING.write_text(json.dumps(missing + failed, ensure_ascii=False, indent=1) + '\n')
    summary = {
        'entries': len(entries), 'audio_references': len(manifest),
        'word_human': sum(r['role'] == 'word' and r['kind'] == 'human' for r in manifest),
        'word_synthetic': sum(r['role'] == 'word' and r['kind'] == 'synthetic' for r in manifest),
        'sentence_human': sum(r['role'] == 'sentence' and r['kind'] == 'human' for r in manifest),
        'sentence_synthetic': sum(r['role'] == 'sentence' and r['kind'] == 'synthetic' for r in manifest),
        'problems': len(failed), 'missing_or_fallback': len(missing),
    }
    print(json.dumps(summary, indent=2))


if __name__ == '__main__':
    main()
