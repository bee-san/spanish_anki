"""Tatoeba source adapter.

Reads the cached per-language exports (see scripts/fetch_sources.py) and exposes Spanish
sentences with English translations, owners, tags and audio metadata. Sentences are
CC BY 2.0 FR; each audio recording carries its own licence, recorded per file.
"""
from __future__ import annotations

import bz2
import csv
import pickle
from dataclasses import dataclass, field
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCES = ROOT / '.cache' / 'sources'
CACHE = ROOT / '.cache' / 'derived' / 'tatoeba.pkl'

# Recordings are only used when the contributor's licence allows redistribution and
# modification for personal use, and the speaker's native variety is established.
APPROVED_SPEAKERS = {
    'marcelostockle': {
        'region': 'Chile', 'variety': 'Chilean Spanish (Latin American)',
        'native': 'Native speaker (Tatoeba profile: "Soy nativo de Chile"; Spanish level 5/5)',
        'profile': 'https://tatoeba.org/en/user/profile/marcelostockle',
    },
}
APPROVED_LICENCES = {'CC BY 4.0', 'CC BY-NC 4.0', 'CC BY-SA 4.0', 'CC BY-NC-SA 4.0', 'CC0 1.0'}
EXCLUDED_TAGS = {'voseo', 'Spain Spanish', 'Old orthography', '@check translation', '@change', '@check',
                 '@needs native check', 'vulgar', 'quote', 'translated quote', 'Spanish from Argentina',
                 'Biblia-Gen', 'Bib-Éxodo', 'archaic', '@delete', '@duplicate', 'poetry', 'rhyme'}


@dataclass
class Sentence:
    id: int
    text: str
    owner: str
    translations: list[tuple[int, str, str]] = field(default_factory=list)
    audio: list[dict] = field(default_factory=list)
    tags: set[str] = field(default_factory=set)

    @property
    def approved_audio(self) -> list[dict]:
        return [a for a in self.audio if a['user'] in APPROVED_SPEAKERS and a['license'] in APPROVED_LICENCES]


def _rows(name: str):
    with bz2.open(SOURCES / name, 'rt', encoding='utf-8', newline='') as handle:
        for line in handle:
            yield line.rstrip('\n').split('\t')


def build() -> dict[int, Sentence]:
    spanish: dict[int, Sentence] = {}
    for row in _rows('spa_sentences_detailed.tsv.bz2'):
        sid, _, text, owner = int(row[0]), row[1], row[2], row[3]
        spanish[sid] = Sentence(sid, text, '' if owner == '\\N' else owner)
    links: dict[int, list[int]] = {}
    for row in _rows('spa-eng_links.tsv.bz2'):
        links.setdefault(int(row[0]), []).append(int(row[1]))
    wanted = {e for ids in links.values() for e in ids}
    english: dict[int, tuple[str, str]] = {}
    for row in _rows('eng_sentences_detailed.tsv.bz2'):
        eid = int(row[0])
        if eid in wanted:
            english[eid] = (row[2], '' if row[3] == '\\N' else row[3])
    for sid, ids in links.items():
        if sid in spanish:
            spanish[sid].translations = [(e, *english[e]) for e in ids if e in english]
    for row in _rows('spa_sentences_with_audio.tsv.bz2'):
        sid = int(row[0])
        if sid in spanish:
            spanish[sid].audio.append({'audio_id': int(row[1]), 'user': row[2],
                                       'license': '' if row[3] == '\\N' else row[3],
                                       'attribution_url': '' if len(row) < 5 or row[4] == '\\N' else row[4]})
    for row in _rows('spa_tags.tsv.bz2'):
        sid = int(row[0])
        if sid in spanish:
            spanish[sid].tags.add(row[1])
    CACHE.parent.mkdir(parents=True, exist_ok=True)
    with CACHE.open('wb') as handle:
        pickle.dump(spanish, handle, protocol=pickle.HIGHEST_PROTOCOL)
    return spanish


def load() -> dict[int, Sentence]:
    if CACHE.exists():
        with CACHE.open('rb') as handle:
            return pickle.load(handle)
    return build()


def sentence_url(sid: int) -> str:
    return f'https://tatoeba.org/en/sentences/show/{sid}'


def audio_url(audio_id: int) -> str:
    return f'https://tatoeba.org/audio/download/{audio_id}'
