"""Audio sourcing and processing for the deck.

Sources, in order of preference (README §6):

1. Human recordings whose speaker's native variety is documented in
   ``data/reference/speakers.yaml`` — Lingua Libre word recordings on Wikimedia
   Commons and Tatoeba sentence recordings.
2. Microsoft Edge neural speech (``es-MX-DaliaNeural``), always labelled synthetic.

Every download and synthesis is cached under ``.cache/media/originals`` so interrupted
builds resume. Processing trims leading/trailing silence, applies a conservative linear
gain towards -19 LUFS with the true peak kept below -1.5 dBFS (no compression, no
clipping), adds short padding, and encodes mono MP3.
"""
from __future__ import annotations

import asyncio
import hashlib
import json
import os
import re
import subprocess
import time
from datetime import datetime, timezone
from pathlib import Path

import requests
import yaml

ROOT = Path(__file__).resolve().parents[1]
ORIGINALS = ROOT / '.cache' / 'media' / 'originals'
MEDIA = ROOT / 'media'
SPEAKERS = ROOT / 'data' / 'reference' / 'speakers.yaml'
FFMPEG = os.environ.get('FFMPEG', 'ffmpeg')
FFPROBE = os.environ.get('FFPROBE', 'ffprobe')
USER_AGENT = 'spanish-from-zero-deck-builder/1.0 (personal study deck; https://github.com/bee-san)'
TTS_VOICE = 'es-MX-DaliaNeural'
TTS_FALLBACK_VOICE = 'es-MX-JorgeNeural'
TARGET_LUFS = -19.0
MAX_TRUE_PEAK = -1.5


def now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec='seconds')


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def speakers() -> dict:
    return yaml.safe_load(SPEAKERS.read_text(encoding='utf-8'))


# ------------------------------------------------------------------ inspection
def probe(path: Path) -> dict:
    result = subprocess.run([FFPROBE, '-v', 'error', '-show_entries',
                             'format=duration,format_name:stream=codec_name,sample_rate,channels',
                             '-of', 'json', str(path)], capture_output=True, text=True, timeout=60)
    if result.returncode != 0:
        raise ValueError(f'ffprobe failed for {path}: {result.stderr.strip()}')
    data = json.loads(result.stdout)
    stream = (data.get('streams') or [{}])[0]
    return {'duration': float(data['format']['duration']), 'format': data['format'].get('format_name'),
            'codec': stream.get('codec_name'), 'sample_rate': int(stream.get('sample_rate', 0) or 0),
            'channels': int(stream.get('channels', 0) or 0)}


def decodes_completely(path: Path) -> tuple[bool, str]:
    result = subprocess.run([FFMPEG, '-v', 'error', '-xerror', '-i', str(path), '-f', 'null', '-'],
                            capture_output=True, text=True, timeout=120)
    return result.returncode == 0 and not result.stderr.strip(), result.stderr.strip()


def looks_like_audio(data: bytes) -> bool:
    head = data[:16]
    return (head.startswith(b'ID3') or (len(head) > 1 and head[0] == 0xFF and head[1] & 0xE0 == 0xE0)
            or head.startswith(b'RIFF') or head.startswith(b'OggS') or head.startswith(b'fLaC')
            or head[4:8] == b'ftyp' or head.startswith(b'\x1aE\xdf\xa3'))


def loudness(path: Path) -> dict:
    result = subprocess.run([FFMPEG, '-hide_banner', '-nostats', '-i', str(path), '-af',
                             'loudnorm=I=-19:TP=-1.5:LRA=11:print_format=json', '-f', 'null', '-'],
                            capture_output=True, text=True, timeout=120)
    match = re.search(r'\{[^{}]*"input_i"[^{}]*\}', result.stderr, re.S)
    if not match:
        raise ValueError(f'loudness measurement failed for {path}')
    data = json.loads(match.group(0))
    return {k: float(v) for k, v in data.items() if k.startswith('input_')}


# ------------------------------------------------------------------ processing
def process(source: Path, destination: Path) -> dict:
    """Trim silence, apply conservative gain, pad, and encode mono MP3."""
    trim = ('silenceremove=start_periods=1:start_threshold=-48dB:start_silence=0.06,'
            'areverse,silenceremove=start_periods=1:start_threshold=-48dB:start_silence=0.12,areverse')
    destination.parent.mkdir(parents=True, exist_ok=True)
    tmp = destination.with_suffix('.trim.wav')
    subprocess.run([FFMPEG, '-v', 'error', '-y', '-i', str(source), '-ac', '1', '-ar', '44100', '-af', trim,
                    str(tmp)], check=True, timeout=120)
    measured = loudness(tmp)
    gain = TARGET_LUFS - measured['input_i'] if measured['input_i'] > -70 else 0.0
    gain = min(gain, MAX_TRUE_PEAK - measured['input_tp'], 18.0)
    filters = f'volume={gain:.2f}dB,adelay=120:all=1,apad=pad_dur=0.18'
    destination.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run([FFMPEG, '-v', 'error', '-y', '-i', str(tmp), '-af', filters, '-ac', '1', '-ar', '44100',
                    '-codec:a', 'libmp3lame', '-b:a', '80k', '-map_metadata', '-1', '-id3v2_version', '3',
                    str(destination)], check=True, timeout=120)
    tmp.unlink(missing_ok=True)
    original = probe(source)
    processed = probe(destination)
    after = loudness(destination)
    return {'gain_db': round(gain, 2), 'input_lufs': round(measured['input_i'], 1),
            'input_true_peak': round(measured['input_tp'], 1), 'output_lufs': round(after['input_i'], 1),
            'output_true_peak': round(after['input_tp'], 1), 'original_duration': round(original['duration'], 3),
            'duration': round(processed['duration'], 3)}


# ------------------------------------------------------------------ downloads
class Polite:
    """A requests session with a minimum delay between calls and bounded retries."""

    def __init__(self, delay: float):
        self.session = requests.Session()
        self.session.headers['User-Agent'] = USER_AGENT
        self.delay = delay
        self.last = 0.0

    def get(self, url: str, **kwargs) -> requests.Response:
        for attempt in range(5):
            wait = self.delay - (time.monotonic() - self.last)
            if wait > 0:
                time.sleep(wait)
            self.last = time.monotonic()
            try:
                response = self.session.get(url, timeout=(15, 60), **kwargs)
            except requests.RequestException:
                time.sleep(3 * (attempt + 1))
                continue
            if response.status_code in (429, 503):
                time.sleep(float(response.headers.get('Retry-After', 10)) * (attempt + 1))
                continue
            return response
        raise RuntimeError(f'giving up on {url}')


def download(client: Polite, url: str, destination: Path) -> Path:
    if destination.exists() and destination.stat().st_size > 0:
        return destination
    response = client.get(url)
    response.raise_for_status()
    data = response.content
    if not data or 'text/html' in response.headers.get('Content-Type', '') or not looks_like_audio(data):
        raise ValueError(f'not an audio response: {url}')
    destination.parent.mkdir(parents=True, exist_ok=True)
    partial = destination.with_suffix(destination.suffix + '.part')
    partial.write_bytes(data)
    partial.rename(destination)
    return destination


# ------------------------------------------------------------------ synthesis
async def _synthesize(text: str, voice: str, destination: Path) -> None:
    import edge_tts
    communicate = edge_tts.Communicate(text, voice, rate='-5%')
    partial = destination.with_suffix('.part.mp3')
    await communicate.save(str(partial))
    data = partial.read_bytes()
    if len(data) < 1000 or not looks_like_audio(data):
        partial.unlink(missing_ok=True)
        raise ValueError(f'empty or invalid synthesis for {text!r}')
    partial.rename(destination)


def tts_path(text: str, voice: str = TTS_VOICE) -> Path:
    key = hashlib.sha256(f'{voice}|-5%|{text}'.encode()).hexdigest()[:24]
    return ORIGINALS / 'tts' / f'{key}.mp3'


async def synthesize_many(jobs: list[tuple[str, str]], concurrency: int = 4) -> dict[str, str]:
    """jobs: (text, voice). Returns text -> error for failures."""
    semaphore = asyncio.Semaphore(concurrency)
    failures: dict[str, str] = {}

    async def one(text: str, voice: str):
        destination = tts_path(text, voice)
        if destination.exists():
            return
        destination.parent.mkdir(parents=True, exist_ok=True)
        async with semaphore:
            for attempt in range(4):
                try:
                    await asyncio.wait_for(_synthesize(text, voice, destination), timeout=60)
                    failures.pop(text, None)
                    return
                except Exception as error:  # noqa: BLE001 - recorded in the missing-media report
                    failures[text] = f'{type(error).__name__}: {error}'
                    await asyncio.sleep(2 * (attempt + 1))

    await asyncio.gather(*(one(text, voice) for text, voice in jobs))
    return failures


def media_name(role: str, key: str) -> str:
    return f"sfz_{'w' if role == 'word' else 's'}_{hashlib.sha256(key.encode()).hexdigest()[:20]}.mp3"
