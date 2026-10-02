# Progress

This file tracks the implementation of the plan in `README.md`. If work restarts, read this first.

## Phases

| Phase | Status |
| --- | --- |
| 0. Environment, branch, pinned dependencies | done |
| 1. Source adapters, candidate ranking, shared-deck audit | in progress |
| 2. Pilot: note type, templates, first 30 entries, pilot media, pilot validation | pending |
| 3. Full curriculum: 1,500 ordered entries with examples and support | pending |
| 4. Full media: word + sentence audio, manifest | pending |
| 5. Full validation, 50-note spot check, fixes | pending |
| 6. Documentation, guide, previews, word list, review checklist, study pack | pending |
| 7. Release v1.0.0 (PR merge, tag, assets) | pending |

## Environment notes

- Python 3.12 via `uv` (`uv sync --all-groups`). Dependencies are pinned in `pyproject.toml` and locked in `uv.lock`.
- `anki==24.11` is pinned for native validation: it is the newest Anki wheel built for glibc 2.34 (this host). Newer wheels need glibc ≥ 2.35.
- ffmpeg/ffprobe are not on `PATH` here; scripts read `FFMPEG`/`FFPROBE` environment variables (falling back to `ffmpeg`/`ffprobe`).
- Chromium for Playwright: set `CHROMIUM_PATH` to a Chrome for Testing binary.
- No Anki desktop or AnkiConnect runs on this host, and no personal collection exists here, so the README's live personal import cannot be performed from this machine. A script and instructions are provided instead; the status is recorded as pending.

## Decisions

Decisions that the README leaves open are recorded here as they are made.

- Work happens on branch `implement-v1`; it is merged by pull request and `v1.0.0` is tagged on `main`.
- Large artefacts (`.apkg`, study pack, original media) are GitHub release assets, not committed.
