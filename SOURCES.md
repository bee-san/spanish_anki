# Sources, licences and attribution

This is a personal study deck kept in a private repository. Every source below allows personal use and redistribution in this context; licence texts or notices are in [licenses/](licenses/). Per-item attribution is on each card (under *More about this word*), in [data/wordlist.csv](data/wordlist.csv) and in [data/media-manifest.json](data/media-manifest.json).

| Source | Used for | Licence | Attribution |
| --- | --- | --- | --- |
| [Tatoeba](https://tatoeba.org) sentences and English translations | 1,170 example sentences (verbatim or adapted) and 1,159 translations | CC BY 2.0 FR | Sentence number and contributor on every card; links to `tatoeba.org/en/sentences/show/<id>`. Adapted sentences are marked “adapted from”. |
| Tatoeba audio by **marcelostockle** (Chile) | Human sentence recordings | CC BY-NC 4.0 (non-commercial; this deck is personal and non-commercial) | Speaker, licence and sentence link on each card and in the media manifest. Processing: silence trimmed, linear gain, padding. |
| [Lingua Libre](https://lingualibre.org) recordings on Wikimedia Commons by **Precision27** (Mexico), **Sinaloa** (Mexico), **Rubýñ** (Costa Rica), **MiguelAlanCS** (Peru) | Human word recordings | CC BY 4.0 or CC0 (checked per file) | Speaker, licence and Commons file link on each card and in the manifest. Processing as above. CC BY-SA files would share alike; none were needed. |
| Microsoft Edge neural text-to-speech via [edge-tts](https://github.com/rany2/edge-tts) 7.2.8 (LGPL-3.0 tool) — voice `es-MX-DaliaNeural` | Synthetic word and sentence audio where no suitable human recording exists | Generated for personal, non-commercial study; not redistributed outside this private repository | Labelled *Synthetic · Mexican Spanish voice (Microsoft Dalia)* on every card and in the manifest. |
| [FrequencyWords](https://github.com/hermitdave/FrequencyWords) (Hermit Dave), OpenSubtitles 2018 `es_50k` | Candidate frequency ranking | Content CC BY-SA 4.0; code MIT | `data/frequency/lemma-candidates.tsv` is a derived ranking and shares the CC BY-SA 4.0 licence. |
| [wordfreq](https://github.com/rspeer/wordfreq) 3.1.1 (Robyn Speer) | Second frequency source | Code Apache-2.0; data CC BY-SA 4.0 | As above. |
| English Wiktionary, extracted by [wiktextract / kaikki.org](https://kaikki.org/dictionary/Spanish/) | Lemma grouping, inflection descriptions, gender and part-of-speech cross-checks | CC BY-SA 4.0 and GFDL | Build-time reference only; definitions and notes on the cards were written for this deck. |
| [Literata](https://github.com/googlefonts/literata) (TypeTogether) | Spanish text font, bundled (Latin subset) | SIL Open Font License 1.1 | [licenses/literata-OFL.txt](licenses/literata-OFL.txt) |
| [Atkinson Hyperlegible Next](https://www.brailleinstitute.org/freefont/) (Braille Institute) | English/UI font, bundled (Latin subset) | SIL Open Font License 1.1 | [licenses/atkinsonhyperlegiblenext-OFL.txt](licenses/atkinsonhyperlegiblenext-OFL.txt) |
| [genanki](https://github.com/kerrickstaley/genanki) 0.13.1 | Package builder | MIT | — |
| [Anki](https://apps.ankiweb.net) 24.11 Python backend | Native validation | AGPL-3.0 | — |
| [faster-whisper](https://github.com/SYSTRAN/faster-whisper) 1.2.1 with the Whisper *small* model | Speech-recognition check of the audio | MIT | — |

Not used, with reasons, in [docs/RESEARCH.md](docs/RESEARCH.md): Tatoeba recordings by Spain-based or unlicensed contributors, Lingua Libre speakers without a documented variety, Forvo, SpanishPod101, Lingopolo, and the AnkiWeb shared decks.

Written content (meanings, usage notes, 330 example sentences and 341 translations) was drafted for this deck with AI assistance and checked by automated tools and a second, independent AI review; native-speaker proofreading is pending (see [docs/VALIDATION.md](docs/VALIDATION.md)).
