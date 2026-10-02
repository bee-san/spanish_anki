# Research and source audit

Checked on **1–2 October 2026**. These findings shaped the design; they are not a full audit of other decks' contents.

## Comparable decks

| Resource | What was inspected | Finding | Use here |
| --- | --- | --- | --- |
| [Kaishi 1.5k](https://github.com/donkuri/kaishi) | Repository and card layout | One focused recognition task, prominent target, highlighted sentence, separate word/sentence audio, modular fields. Its Spanish translation still teaches Japanese. | Card concept and structure adopted; Spanish curriculum selected independently. |
| [Refold ES1K](https://refold.la/decks/buy/fundamental-vocabulary-to-learn-spanish) | Publisher description (README research, 1 Oct 2026) | 1,000 words, Mexican recordings, >90% of sentences introduce one new word; US$29.99. | Quality benchmark for the one-new-word rule; no content used. |
| [Spanish Top 5000 Vocabulary](https://ankiweb.net/shared/info/241428882) | AnkiWeb page rendered in headless Chromium, including AnkiWeb's three sample notes | 75.9 MB, 4,881 audio and 5,000 images, updated 2017. Frequency-ordered, forward + reverse cards. Accent is “General European Spanish or General American Spanish”. Images chosen automatically by search; recent reviews report inappropriate images and incorrect definitions. Fields: Spanish (with POS code), Picture, English, Audio, Ranking. No example sentences. | Not suitable as a content source: mixed accents, no sentences, image-quality complaints and no stated content licence. Used only as a comparison. |
| [Spanish Sentences](https://ankiweb.net/shared/info/1169967797) | AnkiWeb page and its sample notes | 3,001 notes, 500 audio files, ordered easy → hard. Sample “Sí, lo fue.” is translated “Yes, she was.”, showing loose translations. Sources and audio provenance are not stated. | Comparison for sentence difficulty only; this deck keeps one target word per card. |

Full downloads of the AnkiWeb decks were not made: neither is a candidate source (no stated licence, mixed or unknown audio), so inspecting the public description and samples was sufficient to rule them out.

## Frequency evidence

- **FrequencyWords** (Hermit Dave), OpenSubtitles 2018 Spanish `es_50k.txt` — word-form counts from subtitles; content CC BY-SA 4.0. Main ranking input for everyday and media vocabulary.
- **wordfreq 3.1.1** (Robyn Speer) — multi-source Spanish frequencies (code Apache-2.0, data CC BY-SA 4.0). Cross-check against broader written usage.
- **English Wiktionary via kaikki.org** (wiktextract extract, retrieved 2 Oct 2026, CC BY-SA 4.0/GFDL) — inflection tables and form-of entries used to group forms under lemmas, to describe grammatical forms, and to cross-check noun gender and part of speech.
- **RAE CORPES XXI** — the reference for corpus questions on usage and regional variation; consulted indirectly through the authors' and reviewers' judgement rather than queried programmatically.

Method: each form's count was split across its candidate lemmas in proportion to the evidence each lemma collects from its other forms (an EM-style estimate), so that e.g. *como* ("as") does not inflate *comer*, and *cosa* does not create a spurious *coser*. The combined score is the geometric mean of subtitle and wordfreq frequencies per million. The ranking is evidence for selection; the teaching order is curated. The deck is *curated and frequency-informed*, not "the 1,500 most common word forms". See [SELECTION.md](SELECTION.md).

## Example sentences: Tatoeba

The Tatoeba exports (26 Sep 2026) contain **442,260 Spanish sentences**, 261,410 with an English translation. Sentences are CC BY 2.0 FR. A progressive search (`tools/suggest.py`) lists, for each position, sentences that use only earlier headwords plus the target, excluding tags such as *voseo*, *Spain Spanish*, *@needs native check*, *@change* and *vulgar*, and Spain-only vocabulary.

Result: **1,164 of 1,500 examples come from Tatoeba** — 1,148 verbatim and 16 with documented minor adaptations (modernised accents, punctuation, a Mexican word choice). The other 336 were written for the deck where no Tatoeba sentence used the intended sense within the progression. English translations: 1,025 verbatim from Tatoeba, 127 adapted, 348 written. Each sentence and translation is attributed on the card (sentence number and contributor) and in the word list.

## Human audio availability

### Tatoeba sentence recordings

| Contributor | Spanish recordings | Licence | Stated variety | Decision |
| --- | ---: | --- | --- | --- |
| arh | 108,240 | CC BY-NC-ND 3.0 | Spain (“España”) | Not used: Spain pronunciation and no-derivatives licence. |
| ignacio | 5,749 | none (Tatoeba only) | Spain | Not used. |
| marcelostockle | 3,062 | CC BY-NC 4.0 | Chile (native) | **Used** where his recording matches the example exactly. |
| alijo, Seael, User83002 | 2,359 | none | — | Not used: no licence. |
| hayastan | 11 | CC BY 4.0 | not stated | Not used: variety unknown. |

No Mexican Tatoeba speaker with a reusable licence exists, so the compatible Latin American (Chilean) recordings are used, labelled with their region.

### Lingua Libre word recordings (Wikimedia Commons)

19,131 Spanish files. Speakers were accepted only when their native variety is documented on their user pages (see `data/reference/speakers.yaml`):

| Speaker | Region | Evidence | Headwords covered |
| --- | --- | --- | ---: |
| Precision27 | Mexico | Commons / es.wikipedia user pages (“mujer mexicana”, “soy de México”) | 203 |
| Sinaloa | Mexico (Sinaloa) | Commons user page; Babel es + es-MX | 51 |
| Rubýñ | Costa Rica | Babel es-N, Costa Rica | 3 |
| MiguelAlanCS | Peru | Babel ES, Peru | 1 |

The largest Spanish speakers (Marreromarco, AdrianAbdulBaha, GlyphEnjoyer) do not document their variety and were not used. Recordings are CC BY 4.0 or CC0 (licence checked per file through the Commons API).

### Other sources

- **Forvo** and **SpanishPod101** core lists: blocked to automated requests in the README's research pass; not used.
- **Lingopolo** Spanish: labelled synthetic; not used.
- **Wikimedia Commons “Es-mx-” files**: 269 files, almost all Mexico City place names; not useful.

### Synthetic speech

`edge-tts` 7.2.8 lists both Mexican neural voices (`es-MX-DaliaNeural`, `es-MX-JorgeNeural`). All gaps use **Dalia** at a slightly slower rate (−5%). Each synthetic clip is labelled *Synthetic · Mexican Spanish voice* on the card. Jorge was never needed. Isolated function words (*y*, *a*, *o*) were checked with speech recognition: Dalia says the word, not the letter name.
