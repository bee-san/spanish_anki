# Progress

This file tracks the implementation of the plan in `README.md`. If work restarts, read this first.

## Phases

| Phase | Status |
| --- | --- |
| 0. Environment, branch, pinned dependencies | done |
| 1. Source adapters, candidate ranking, shared-deck audit | done (`scripts/fetch_sources.py`, `tools/wiktionary_index.py`, `tools/candidates.py`, `docs/RESEARCH.md`) |
| 2. Pilot: note type, templates, first entries, pilot media, pilot validation | done (entries 1–100 authored first; pilot = first 30) |
| 3. Full curriculum: 1,500 ordered entries | done — drafted in parallel by 14 AI author agents, then reviewed by 15 independent AI reviewer agents (276 logged corrections) |
| 4. Full media: word + sentence audio, manifest | done (`scripts/fetch_media.py`, `data/media-manifest.json`) |
| 5. Full validation, 50-note spot check, fixes | done — checker, cross-check, 52 tests, native Anki, browser, ASR of all 3,000 clips, live-import flow in a disposable Anki; duplicate/progression audit and 50-note spot check (21 corrections) |
| 6. Documentation, guide, previews, word list, review checklist, study pack | done |
| 7. Release v1.0.0 (PR merge, tag, assets) | done |

## How to rebuild

```sh
uv sync --all-groups
export FFMPEG=/path/to/ffmpeg FFPROBE=/path/to/ffprobe CHROMIUM_PATH=/path/to/chrome
.venv/bin/python scripts/fetch_sources.py         # raw sources into .cache/ (≈1 GB, cached)
.venv/bin/python tools/wiktionary_index.py        # reference index
.venv/bin/python tools/check.py                   # curriculum checks
.venv/bin/python scripts/fetch_media.py           # audio (cached; resumable)
.venv/bin/python scripts/build_deck.py            # .apkg packages + build/notes.json
.venv/bin/python scripts/make_docs.py             # word list, previews, guide, checklist
.venv/bin/python scripts/validate_anki.py         # native Anki backend checks
.venv/bin/python scripts/validate_visuals.py      # browser checks + screenshots
.venv/bin/python scripts/validate_audio_asr.py    # speech-recognition check of all audio (cached by clip hash)
ADDON_ZIP=ankiconnect.zip tools/disposable_anki.sh /tmp/anki-test /path/to/python-with-aqt   # optional
.venv/bin/python scripts/live_import.py build/Spanish_From_Zero_1.5K.apkg --backup-dir /tmp/anki-backups  # against it
.venv/bin/python -m pytest -q                     # test suite
.venv/bin/python scripts/make_report.py           # docs/VALIDATION.md
.venv/bin/python scripts/make_study_pack.py       # release assets + SHA256SUMS
```

## Environment notes

- Python 3.12 via `uv`. Dependencies are pinned in `pyproject.toml` and locked in `uv.lock`.
- `anki==24.11` is pinned for native validation: it is the newest Anki wheel built for glibc 2.34 (this host).
- ffmpeg/ffprobe are not on `PATH` here; scripts read `FFMPEG`/`FFPROBE`.
- Chromium for Playwright: `CHROMIUM_PATH` (Chrome for Testing 153 used here).
- No Anki desktop or AnkiConnect runs on this host and no personal collection exists here, so the README's live personal import cannot be performed from this machine. `scripts/live_import.py` does it on the user's machine; it was exercised against a disposable headless Anki 24.11 + AnkiConnect profile.

## Decisions

- Branch `implement-v1`, merged by pull request; `v1.0.0` tagged on `main`. Large artefacts are release assets, not committed.
- Canonical data: `data/vocabulary/*.yaml` (one list split by position); selection record `data/curriculum/plan.tsv`.
- Entry IDs `sfz-0001`… are permanent and independent of position/spelling; GUIDs derive from them.
- Grouping: one entry per lexeme; personal/neuter pronouns separate; gender pairs share an entry; 63 reflexive verbs and expressions counted as entries (listed in `docs/SELECTION.md`). A duplicate/progression audit retired 6 entries (señora, claro que sí, lavarse, izquierdo, herido, actriz) in favour of nos vemos, derecha, farmacia, pluma, tenedor, sobrino (new ids sfz-1501…1506; see `data/curriculum/retired-ids.yaml`), and the checker now flags multiword expressions used before they are taught.
- Human audio only from speakers with a documented native Mexican/Latin American variety: Lingua Libre (Precision27, Sinaloa, Rubýñ, MiguelAlanCS) for words; Tatoeba marcelostockle (Chile) for sentences. Spain recordings (arh) excluded.
- Synthetic gaps: `es-MX-DaliaNeural`, rate −5%, labelled synthetic.
- American English spelling throughout the English text.
- No IPA; a rule-based stress/spelling hint instead (README allows IPA only where it helps).
- `extra` new words: none were needed (100% one-new-item after #100).

## Next

v1.0.0 is released. Open items (cannot be done from the build host):

1. Run `scripts/live_import.py` on the machine with the personal Anki collection (backup folder outside the repo).
2. Native-speaker proofreading and listening (`Language_Review.html`; start with the ASR-flagged clips in `docs/VALIDATION.md`).
3. AnkiDroid / AnkiMobile device testing.

Corrections: edit `data/vocabulary/*.yaml` (keep `id`s), rerun the pipeline above; GUIDs are stable, so re-importing updates notes in place without losing reviews.
