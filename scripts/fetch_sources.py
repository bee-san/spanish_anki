"""Download the raw research sources into .cache/sources and record their checksums.

Every download has a timeout and is cached: re-running only fetches missing files.
`data/sources-lock.json` records URL, retrieval time, byte size and SHA-256 so the
candidate ranking and example search can be reproduced from the same snapshot.
"""
from __future__ import annotations

import hashlib
import json
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parents[1]
CACHE = ROOT / '.cache' / 'sources'
LOCK = ROOT / 'data' / 'sources-lock.json'
HEADERS = {'User-Agent': 'spanish-from-zero-deck-builder/1.0 (personal study deck; contact via GitHub bee-san)'}

TATOEBA = 'https://downloads.tatoeba.org/exports/per_language'
SOURCES = {
    # OpenSubtitles 2018 word-form counts (content CC BY-SA 4.0, code MIT).
    'es_50k.txt': 'https://raw.githubusercontent.com/hermitdave/FrequencyWords/master/content/2018/es/es_50k.txt',
    # Tatoeba sentences (CC BY 2.0 FR) with owners, English translations and links.
    'spa_sentences_detailed.tsv.bz2': f'{TATOEBA}/spa/spa_sentences_detailed.tsv.bz2',
    'eng_sentences_detailed.tsv.bz2': f'{TATOEBA}/eng/eng_sentences_detailed.tsv.bz2',
    'spa-eng_links.tsv.bz2': f'{TATOEBA}/spa/spa-eng_links.tsv.bz2',
    # Audio metadata: sentence id, audio id, contributor, licence, attribution URL.
    'spa_sentences_with_audio.tsv.bz2': f'{TATOEBA}/spa/spa_sentences_with_audio.tsv.bz2',
    'spa_tags.tsv.bz2': f'{TATOEBA}/spa/spa_tags.tsv.bz2',
    'spa_user_languages.tsv.bz2': f'{TATOEBA}/spa/spa_user_languages.tsv.bz2',
    # English Wiktionary's Spanish entries, extracted by wiktextract (CC BY-SA 4.0 / GFDL).
    # Used as a reference for parts of speech, noun gender and inflected forms.
    'kaikki-spanish.jsonl': 'https://kaikki.org/dictionary/Spanish/kaikki.org-dictionary-Spanish.jsonl',
}


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open('rb') as handle:
        for block in iter(lambda: handle.read(1 << 20), b''):
            digest.update(block)
    return digest.hexdigest()


def download(name: str, url: str) -> Path:
    destination = CACHE / name
    if destination.exists() and destination.stat().st_size > 0:
        return destination
    partial = destination.with_suffix(destination.suffix + '.part')
    for attempt in range(3):
        try:
            with requests.get(url, headers=HEADERS, timeout=(20, 120), stream=True) as response:
                response.raise_for_status()
                with partial.open('wb') as handle:
                    for chunk in response.iter_content(1 << 20):
                        handle.write(chunk)
            partial.rename(destination)
            return destination
        except requests.RequestException as error:
            print(f'{name}: attempt {attempt + 1} failed: {error}', file=sys.stderr)
            time.sleep(5 * (attempt + 1))
    raise SystemExit(f'Could not download {url}')


def main() -> None:
    CACHE.mkdir(parents=True, exist_ok=True)
    lock = json.loads(LOCK.read_text()) if LOCK.exists() else {}
    for name, url in SOURCES.items():
        path = download(name, url)
        entry = lock.get(name, {})
        digest = sha256(path)
        if entry.get('sha256') != digest:
            entry = {'url': url, 'retrieved_at': datetime.now(timezone.utc).isoformat(timespec='seconds'),
                     'bytes': path.stat().st_size, 'sha256': digest}
        lock[name] = entry
        print(f'{name}: {entry["bytes"]:,} bytes')
    LOCK.parent.mkdir(exist_ok=True)
    LOCK.write_text(json.dumps(lock, indent=2) + '\n')


if __name__ == '__main__':
    main()
