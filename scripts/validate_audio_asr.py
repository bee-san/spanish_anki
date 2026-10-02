"""Check that every recording says its text, using automatic speech recognition.

faster-whisper ("small", multilingual, run locally on CPU) transcribes each processed clip in
Spanish. The transcript is compared with the expected text after removing case, accents and
punctuation. This is automated evidence, not a substitute for native listening: single words
are hard for ASR, so word clips use a looser threshold and a homophone-aware comparison.

Usage: python scripts/validate_audio_asr.py [--only ID ...]
Output: build/asr-report.json
"""
from __future__ import annotations

import argparse
import difflib
import json
import os
import re
import subprocess
import sys
import unicodedata
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
MEDIA = ROOT / 'media'
CACHE = ROOT / '.cache' / 'asr'
VERSION = 'small-int8-b5-v2'  # bump when the decoding procedure changes
FFMPEG = os.environ.get('FFMPEG', 'ffmpeg')
NUMBERS = {'0': 'cero', '1': 'uno', '2': 'dos', '3': 'tres', '4': 'cuatro', '5': 'cinco', '6': 'seis', '7': 'siete',
           '8': 'ocho', '9': 'nueve', '10': 'diez', '20': 'veinte', '100': 'cien', '1000': 'mil'}


def normalise(text: str) -> str:
    text = unicodedata.normalize('NFD', text.lower())
    text = ''.join(ch for ch in text if unicodedata.category(ch) != 'Mn')
    text = re.sub(r"[^a-zñ0-9 ]+", ' ', text.replace('ñ', 'ñ'))
    words = [NUMBERS.get(w, w) for w in text.split()]
    return ' '.join(words)


def sounds_alike(text: str) -> str:
    """Collapse spellings that are pronounced the same in Latin American Spanish."""
    t = normalise(text).replace('h', '')
    for a, b in (('ll', 'y'), ('v', 'b'), ('z', 's'), ('ce', 'se'), ('ci', 'si'), ('qu', 'k'), ('c', 'k'),
                 ('ks', 'x'), ('gue', 'ge'), ('gui', 'gi')):
        t = t.replace(a, b)
    return t


def similarity(expected: str, heard: str) -> float:
    a, b = sounds_alike(expected).split(), sounds_alike(heard).split()
    if not a and not b:
        return 1.0
    return difflib.SequenceMatcher(a=a, b=b).ratio() if len(a) > 1 else difflib.SequenceMatcher(
        a=' '.join(a), b=' '.join(b)).ratio()


def load(path: Path) -> np.ndarray:
    raw = subprocess.run([FFMPEG, '-v', 'error', '-i', str(path), '-ac', '1', '-ar', '16000', '-f', 'f32le', '-'],
                         capture_output=True, check=True, timeout=120).stdout
    return np.frombuffer(raw, np.float32)


def main() -> None:
    from faster_whisper import WhisperModel
    parser = argparse.ArgumentParser()
    parser.add_argument('--only', nargs='*')
    parser.add_argument('--seed-from', type=Path, help='store results of an earlier full report in the cache')
    args = parser.parse_args()
    manifest = json.loads((ROOT / 'data' / 'media-manifest.json').read_text(encoding='utf-8'))
    CACHE.mkdir(parents=True, exist_ok=True)
    if args.seed_from:
        # Results are keyed by the processed clip's SHA-256, so they stay valid for unchanged audio.
        old = json.loads(Path(args.seed_from).read_text(encoding='utf-8'))
        sha_of = {(r['entry_id'], r['role'], r['spoken_text']): r['sha256'] for r in json.loads(
            Path(args.seed_from).with_name('asr-manifest-snapshot.json').read_text(encoding='utf-8'))}
        stored = 0
        for row in old['results']:
            sha = sha_of.get((row['entry_id'], row['role'], row['expected']))
            if sha:
                (CACHE / f'{VERSION}-{sha}.json').write_text(json.dumps(row, ensure_ascii=False))
                stored += 1
        print(f'seeded {stored} cached results')
    if args.only:
        manifest = [r for r in manifest if r['entry_id'] in set(args.only)]
    model = WhisperModel('small', device='cpu', compute_type='int8', cpu_threads=4, num_workers=4)

    def decode(audio, prompt=None):
        segments, _ = model.transcribe(audio, language='es', beam_size=5, vad_filter=False,
                                       condition_on_previous_text=False, temperature=0.0, initial_prompt=prompt)
        return ' '.join(s.text.strip() for s in segments).strip()

    def run(record):
        cached = CACHE / f"{VERSION}-{record['sha256']}.json"
        if cached.exists():
            row = json.loads(cached.read_text(encoding='utf-8'))
            if row['expected'] == record['spoken_text']:
                return {**row, 'entry_id': record['entry_id'], 'position': record['position'], 'kind': record['kind']}
        result = transcribe(record)
        cached.write_text(json.dumps(result, ensure_ascii=False))
        return result

    def transcribe(record):
        audio = load(MEDIA / record['filename'])
        heard = decode(audio)
        score = similarity(record['spoken_text'], heard)
        if record['role'] == 'word' and score < 0.8:
            # Isolated words are hard for ASR: also try the clip twice with a neutral word-list prompt
            # (the prompt never contains the expected word) and keep the better of the two readings.
            pad = np.zeros(8000, np.float32)
            twice = decode(np.concatenate([pad, audio, pad, audio, pad]), 'Lista de palabras sueltas en español:')
            first = re.split(r'[,.;!?¡¿]\s*', twice.strip(' ¡¿'))[0] if twice else ''
            alt = max(similarity(record['spoken_text'], first), similarity(record['spoken_text'] + ' ' + record['spoken_text'], twice))
            if alt > score:
                heard, score = f'{heard} | twice: {twice}', alt
        threshold = 0.5 if record['role'] == 'word' else 0.75
        return {'entry_id': record['entry_id'], 'position': record['position'], 'role': record['role'],
                'kind': record['kind'], 'expected': record['spoken_text'], 'heard': heard,
                'similarity': round(score, 3), 'pass': score >= threshold}

    with ThreadPoolExecutor(max_workers=4) as pool:
        results = list(pool.map(run, manifest))
    summary = {}
    for role in ('word', 'sentence'):
        for kind in ('human', 'synthetic'):
            rows = [r for r in results if r['role'] == role and r['kind'] == kind]
            if rows:
                summary[f'{role}_{kind}'] = {'clips': len(rows), 'pass': sum(r['pass'] for r in rows),
                                             'mean_similarity': round(sum(r['similarity'] for r in rows) / len(rows), 3)}
    report = {'model': 'faster-whisper small (int8, CPU)', 'thresholds': {'word': 0.5, 'sentence': 0.75},
              'summary': summary, 'flagged': [r for r in results if not r['pass']], 'results': results}
    out = ROOT / 'build' / ('asr-report.json' if not args.only else 'asr-report-subset.json')
    out.write_text(json.dumps(report, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')
    print(json.dumps({'summary': summary, 'flagged': len(report['flagged'])}, indent=2))


if __name__ == '__main__':
    sys.exit(main())
