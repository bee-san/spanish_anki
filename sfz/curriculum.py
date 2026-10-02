"""Load the curated plan and the canonical vocabulary data."""
from __future__ import annotations

import csv
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
PLAN = ROOT / 'data' / 'curriculum' / 'plan.tsv'
VOCABULARY = ROOT / 'data' / 'vocabulary'


def load_plan() -> list[dict]:
    with PLAN.open(encoding='utf-8', newline='') as handle:
        rows = list(csv.DictReader(handle, delimiter='\t'))
    for position, row in enumerate(rows, 1):
        row['position'] = position
    return rows


def vocabulary_files() -> list[Path]:
    return sorted(VOCABULARY.glob('*.yaml'))


def load_vocabulary() -> list[dict]:
    entries: list[dict] = []
    for path in vocabulary_files():
        data = yaml.safe_load(path.read_text(encoding='utf-8')) or []
        for entry in data:
            entry['_file'] = path.name
        entries.extend(data)
    entries.sort(key=lambda e: e['position'])
    return entries
