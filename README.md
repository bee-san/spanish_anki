# Spanish From Zero · 1.5K

[![Discord](https://img.shields.io/discord/754001738184392704?logo=discord&label=Discord)](https://characterdictionary.tokyo/discord)

## Project status

**Version 1.0.0 is built and released.** Download it from the [v1.0.0 release](https://github.com/bee-san/spanish_anki/releases/tag/v1.0.0):

| Asset | Contents |
| --- | --- |
| `Spanish_From_Zero_1.5K.apkg` | All 1,500 notes / 1,500 recognition cards, templates, bundled fonts and 3,000 offline audio references |
| `Spanish_From_Zero_Pilot.apkg` | The first 30 cards, sharing identities with the full deck (upgrade keeps your reviews) |
| `Spanish_From_Zero_Study_Pack.zip` | Both packages, Start Here guide, searchable card preview, pilot preview, language-review checklist, word list, docs, media manifest, licences, checksums |
| `Spanish_From_Zero_Media_Originals.zip` | Unprocessed source audio, for provenance |
| `SHA256SUMS` | Checksums of every asset |

What is in v1.0.0:

- **1,500 curated, frequency-informed entries** in teaching order ([word list](docs/WORDLIST.md), [selection record](docs/SELECTION.md)). After the 100-card introduction, **1,400 of 1,400 examples (100%) introduce only the target word**; the first 100 use very short sentences.
- **Examples:** 1,171 from Tatoeba (1,155 verbatim, 16 minimally adapted) and 329 written for the deck; every sentence and translation is attributed.
- **Audio:** word clips — 260 human (Mexican and other Latin American Lingua Libre speakers), 1,240 labelled synthetic; sentence clips — 542 human (a native Chilean Tatoeba speaker), 958 labelled synthetic (Mexican voice *Dalia*). The deck is not advertised as wholly native-recorded.
- **Card design:** calm warm-cream design with a checked dark mode, bundled fonts, no card JavaScript, phone-first layout ([design](docs/DESIGN.md)).
- **Preset:** *Spanish From Zero · 3 a day* — 3 new cards/day, reviews first, ascending position. At that pace the deck takes about 500 study days to introduce.

Start with the [Start Here guide](docs/START_HERE.md). Validation evidence is in [docs/VALIDATION.md](docs/VALIDATION.md); sources and licences in [SOURCES.md](SOURCES.md); research in [docs/RESEARCH.md](docs/RESEARCH.md); the data format in [docs/DATA.md](docs/DATA.md); build steps and decisions in [PROGRESS.md](PROGRESS.md).

**Still pending, stated plainly:**

- **Native-speaker proofreading and listening review.** Entries were drafted with AI assistance and checked by automated tools, an independent AI review pass (276 logged corrections) and a duplicate/progression audit with a 50-note spot check (21 further corrections); no native speaker has reviewed them yet. The study pack's `Language_Review.html` collects and exports corrections.
- **AnkiDroid / AnkiMobile device testing** has not been performed.
- **Import into the personal Anki collection** could not be done from the build machine (no Anki or personal collection there). `scripts/live_import.py` performs the backup, AnkiConnect import and verification; it was tested against a disposable headless Anki profile. Run it on your computer with Anki open and AnkiConnect installed:

  ```sh
  python scripts/live_import.py Spanish_From_Zero_1.5K.apkg --backup-dir ~/AnkiBackups
  ```

The specification below is the plan this release implements.

The deck is inspired by [Kaishi 1.5k](https://github.com/donkuri/kaishi), with an independently selected Spanish curriculum and visual design. It is not an official Kaishi adaptation or an affiliated release.

## 1. Learner, purpose, and agreed choices

| Item | Decision |
| --- | --- |
| Starting level | Complete beginner |
| Explanation language | English |
| Spanish variety | Mexican pronunciation and broadly useful Latin American vocabulary |
| Main purpose | Understand written and spoken Spanish |
| Size | Exactly 1,500 vocabulary entries, with one recognition card per entry |
| Audio | Free human recordings where suitable, with clearly labelled Mexican synthetic speech for gaps |
| Daily starting pace | Three new cards per day, reviews first |
| Design | Beautiful, calm, readable, useful on a phone, with dark mode |
| Distribution | Personal Anki package and a private GitHub repository |

The intended outcome is a useful vocabulary foundation for beginner reading, listening, and later sentence mining. The deck should make early study approachable and examples increasingly understandable. It does not promise fluency or a particular examination level.

At three new entries per study day, introducing the full deck takes approximately **500 study days**. This is an introduction schedule, not a mastery estimate or a guarantee that reviews always fit into five to ten minutes. The guide will explain how to increase the pace or pause new cards when reviews become too demanding.

## 2. Research and market comparison

Research was checked on **1 October 2026**. These findings guide the design; they do not establish that another deck's complete contents have been audited.

| Resource | Relevant findings | Application to this project |
| --- | --- | --- |
| [Kaishi 1.5k](https://github.com/donkuri/kaishi) | Japanese beginner vocabulary deck with a prominent target, highlighted sentence context, separate word and sentence audio, and modular fields. Its linked Spanish translation still teaches Japanese, using Spanish explanations. | Adopt its focused recognition task and flexible structure; select Spanish vocabulary independently. |
| [Refold ES1K](https://refold.la/decks/buy/fundamental-vocabulary-to-learn-spanish) | The publisher describes 1,000 selected words, Mexican native recordings, and over 90% of example sentences introducing only one new word. The Anki download was listed at US$29.99 when checked. | Use as a quality benchmark for recordings, useful vocabulary, and progressively understandable examples. The agreed implementation uses free sources rather than requiring this purchase. |
| [Spanish Top 5000 Vocabulary](https://ankiweb.net/shared/info/241428882) | A broader shared-deck candidate for comparison. Its current recordings, translations, and examples were not inspected directly in this research pass. | Audit a sample during construction before considering it as a content source; do not assume its audio is human or its ordering suits a complete beginner. |
| [Spanish Sentences](https://ankiweb.net/shared/info/1169967797) | A sentence-deck candidate for comparison. Its current contents remain unaudited. | Compare sentence difficulty and context during construction, while retaining one target-word recall task in this deck. |

### Frequency and language evidence

- [FrequencyWords](https://github.com/hermitdave/FrequencyWords) provides Spanish word-form counts derived from OpenSubtitles. Use this as the main candidate-ranking input for everyday and media vocabulary.
- [wordfreq](https://github.com/rspeer/wordfreq) combines multiple text sources. Use its Spanish frequencies to cross-check candidates against broader usage, with the data snapshot recorded.
- [RAE CORPES XXI](https://www.rae.es/banco-de-datos/corpes-xxi) provides corpus evidence for forms, lemmas, and regional usage. Consult it for ambiguous choices and Mexican or Latin American usage questions.

Frequency data supports selection; teaching order also depends on usefulness, sentence dependencies, and beginner difficulty. The finished deck must describe itself as curated and frequency informed, rather than claiming to be the exact 1,500 most common word forms.

### Audio evidence and practical access

- [Tatoeba downloads](https://tatoeba.org/en/downloads) include sentence text and audio metadata, including recording IDs, contributor information, and attribution. Suitable recordings still need individual checks for text, speaker, variety, and quality.
- [SpanishPod101's core vocabulary](https://www.spanishpod101.com/spanish-word-lists/?coreX=100) provides words and examples. Direct requests to its larger core lists were blocked during the research pass, so complete access is not assumed.
- [Forvo](https://forvo.com/) is a possible source of human word recordings. Direct requests were blocked during the research pass; the build must remain feasible without it.
- Lingopolo's Spanish collection contains recordings labelled as synthetic, including [this hablar entry](https://lingopolo.org/spanish/word/to-speak). Audit provenance for each recording rather than assuming the Spanish collection matches the Thai project's human audio sources.
- [edge-tts](https://github.com/rany2/edge-tts) can obtain downloadable speech through Microsoft's Edge speech service. [Microsoft's language documentation](https://learn.microsoft.com/en-us/azure/ai-services/speech-service/language-support?tabs=tts) identifies `es-MX-DaliaNeural` and `es-MX-JorgeNeural` as Mexican Spanish voices.

**Feasibility already checked:** the Edge service listed both Mexican voices, and `es-MX-DaliaNeural` produced audio for `agua` and `Quiero un poco de agua.` Both samples decoded successfully with ffmpeg. The samples were a technical check, not a pronunciation audit or completed deck media.

## 3. Vocabulary selection

The full package must contain **exactly 1,500 complete vocabulary notes and 1,500 cards**.

### Candidate selection

1. Build a candidate list from Spanish subtitle frequencies and cross-check broader frequency evidence.
2. Group ordinary plurals, gender variants, and conjugations under their canonical vocabulary entry. Do not fill the count with separately listed forms of the same word.
3. Prioritize everyday comprehension: common verbs, function words, people, actions, places, time, food, home, feelings, and recurring vocabulary in ordinary media.
4. Remove names, transcription noise, obscure specialized terms, and redundant entries. Include transparent cognates when they are genuinely useful; do not assume a complete beginner already knows them.
5. Select one primary sense and example for each entry. Put useful alternate senses and regional alternatives in answer-side notes rather than requiring recall of an entire dictionary entry.
6. Record selection exceptions and distinguish corpus rank from the final teaching position.

A lexicalized expression or reflexive verb can be its own entry when it has a distinct useful meaning. Every such inclusion must be visible in the word list, so the 1,500-entry count remains understandable.

### Curriculum progression

| Positions | Teaching emphasis |
| --- | --- |
| 1–100 | An approachable introduction: greetings, people, common verbs, essential function words, everyday objects, and very short examples |
| 101–500 | Everyday comprehension: home, food, movement, time, work, requests, descriptions, and basic connected sentences |
| 501–1,500 | Broader recognition: feelings, relationships, explanations, common events, and vocabulary useful in ordinary stories and media |

These are teaching stages, not examination-level claims. Mix topics and separate easily confused words where practical. Tags may group topics for browsing, but the study queue follows the cumulative teaching order.

### Example sentence rules

- Each entry has one natural Spanish example and an English translation that preserves its intended meaning.
- Highlight the target word or its actual inflected form. Record the relationship between the displayed form and the vocabulary headword.
- Use particularly short examples in the introductory 100 entries. A brief natural expression is acceptable while the learner is building the first sentence ingredients.
- After the introduction, require at least **90% of examples to introduce only the target vocabulary item**. Measure this against previously introduced vocabulary; do not equate introduction with actual learner mastery.
- Track supporting words and unfamiliar grammatical forms separately. A known infinitive does not automatically make every conjugation familiar.
- Explain additional unfamiliar words or forms in the answer, and record exceptions to the one-new-item goal for review.
- Prefer common, reusable constructions. Do not force unnatural Spanish merely to pass a difficulty check.
- Support translations and usage decisions with appropriate dictionary or corpus evidence. Keep sources and corrections traceable.

## 4. Spanish-specific learning support

Answer-side help should be short and immediately useful:

- Teach nouns with their articles and gender, including exceptions such as feminine `agua` taking singular `el` before its stressed initial sound.
- Show useful verb forms encountered in examples, connecting them to the headword. Explain subject omission and reflexive usage when first needed.
- Introduce distinctions such as `ser / estar`, `saber / conocer`, and common uses of `por / para` through clear examples and concise notes.
- Flag false friends and meaningful regional differences. Use Mexican or broadly Latin American forms as the primary vocabulary.
- Introduce `ustedes` as the ordinary plural-you form. Explain Spain alternatives when useful as reference.
- Keep pronunciation help optional: Spanish vowels, written accents and stress, silent h, ñ, j, r/rr, and Mexican c/z and ll/y pronunciation.
- Use actual Spanish spelling. Provide optional IPA only where it helps; avoid turning English approximations into a substitute for audio.

The core review task remains understanding the target in context. Gender, conjugation tables, and every alternate sense are not additional mandatory answers on the same card.

## 5. Card experience and visual design

### Front

1. A large, prominent Spanish target.
2. A short Spanish example with the target highlighted.
3. One simple prompt: **“What does this mean here?”**

English meanings and translations remain on the answer. Default recognition cards play audio after the learner attempts the answer.

### Answer

1. The primary English meaning, positioned for quick feedback.
2. Separate, labelled replay controls for word and sentence audio.
3. The Spanish example and its English translation.
4. Noun article/gender or a useful verb-form connection, when relevant.
5. One concise usage explanation, with longer reference information collapsed.

Autoplay word audio followed by sentence audio through normal Anki audio fields. The replay controls remain available independently. Display a small human/synthetic label for each recording, with regional information where known.

### Visual specification

- Warm cream background, dark ink text, and restrained terracotta and teal accents.
- Large target text, readable examples, generous spacing, and a clear answer hierarchy.
- Dark mode with separately checked foreground, background, and highlight colors.
- Accessible contrast and text labels; meaning or gender must not depend on color alone.
- Comfortable phone layouts, including narrow screens, long words, accents, and expanded details.
- Bundled fonts and media for offline study. Use Anki's answer scroll anchor and standard audio controls.
- Keep the essential experience usable without card JavaScript.

Images are optional and only included when they clarify the meaning accurately. There is no requirement to find an image for every abstract or grammatical word.

### Review instructions

Attempt to understand the target before revealing the answer. Use **Again** when the target meaning was missed, and **Good** when it was recalled. Synonymous English wording is acceptable. Listen and imitate once as pronunciation practice; exact translation of the whole sentence is not the pass/fail task.

## 6. Audio sourcing and processing

Every entry requires both **word audio and example audio**. This means 3,000 audio references, not necessarily 3,000 distinct files.

### Source policy

1. Prefer human recordings when the speaker's native status, regional variety, spoken text, and recording quality can be established.
2. Prefer Mexican recordings; compatible Latin American recordings are acceptable with their actual region recorded.
3. Select recorded examples only when they fit the vocabulary sense and curriculum difficulty. Otherwise author an appropriate example and synthesize its exact text.
4. Fill missing suitable recordings with `es-MX-DaliaNeural` at a natural rate and neutral settings.
5. If the preferred voice becomes unavailable, test `es-MX-JorgeNeural` and record the substitution. Do not silently switch to a different Spanish variety.

Synthetic speech must be labelled as synthetic. The finished documentation must report actual human and synthetic counts separately for words and examples; it must not advertise the deck as wholly native recorded.

### Media pipeline

- Cache successful downloads and synthesis results so interrupted builds can resume.
- Limit concurrency and use bounded retries for temporary failures. Produce a clear missing-media report for unresolved items.
- Use deterministic filenames based on source or spoken-text/voice hashes, with a Spanish-specific prefix to avoid collisions.
- Keep originals and processing provenance. Trim excessive silence and normalize loudness conservatively without clipping or cutting speech.
- Validate file type, duration, checksum, and full decoding. Reject empty, truncated, or error-page responses.
- Match recorded text to the appropriate card field. Record when a word clip pronounces the bare headword while the answer also shows its article.

Each media manifest entry records its card association, role, human/synthetic type, spoken text, provider, source URL or sentence/recording ID, speaker or voice, regional information, local filename, checksum, duration, retrieval date, and review status. Preserve source attribution and notices with the project.

## 7. Data, build, and Anki compatibility

### Canonical vocabulary data

Maintain one editable source of truth for the 1,500 entries. It must cover:

- Stable entry identifier and teaching position.
- Headword, primary meaning, part of speech, noun article/gender, and useful forms.
- Spanish example, highlighted target form, English translation, and usage help.
- Supporting vocabulary, grammatical introductions, frequency evidence, and source references.
- Word and sentence media references, regional information, topic tags, and review status.

Generate the ordered word list and previews from this same data. Preserve Unicode accents and punctuation. Keep lexical identity separate from spelling edits and teaching position.

### Package builder

- Adapt the Thai project's proven package, guide, preview, and validation workflow in this separate repository.
- Define a dedicated Spanish note type with separate fields for target, meaning, example, translation, usage, and both audio roles.
- Give the Spanish deck, model, and preset their own identities. Do not reuse the Thai model or deck identifiers.
- Derive note GUIDs from stable entry identifiers so corrections and extensions preserve review history.
- Generate one recognition card per note, with no automatic reverse-card expansion.
- Use shared note and model identities for the pilot and full package. Importing the full deck adds the remaining entries without replacing pilot scheduling.
- Make builds reproducible from versioned curriculum data, dependency locks, and cached media manifests. Package fonts and audio locally.

### Study preset

| Setting | Default |
| --- | --- |
| New cards per day | 3 |
| Reviews per day | 9,999, so a low cap does not hide due reviews |
| New-card gather order | Ascending position |
| New-card sort order | Order gathered |
| New/review order | Reviews before new cards |
| Learning steps | 1 minute, 10 minutes |
| FSRS | Preserve the user's global setting; use 90% desired retention if applicable |

Assign a dedicated **Spanish From Zero · 3 a day** preset. Verify the client's actual settings after import because preset import behavior varies. The guide should explain how to pause new cards and keep reviews manageable.

## 8. Deliverables

| Artifact | Contents |
| --- | --- |
| Full `.apkg` | All 1,500 entries, templates, fonts, and offline audio |
| 30-card pilot `.apkg` | First 30 entries with identities shared with the full deck |
| Start Here guide | First-session walkthrough, study settings, grading, pronunciation introduction, and pacing guidance |
| Offline card preview | Every card, searchable and viewable at phone and desktop sizes |
| Ordered word list | All entries in actual teaching order, including meanings and examples |
| Design and research documentation | Decisions, comparisons, source links, scope, and known limitations |
| Media manifest | Recording provenance, checksums, processing details, and actual human/synthetic coverage |
| Language review checklist | Searchable items, auditable corrections, and exportable review status |
| Validation report | Automated results, native Anki checks, rendered evidence, and pending human/device review |
| Study pack | Downloadable packages and guides with checksums |
| Live Anki import | Verified Spanish deck in the current profile, after a checked backup |

Publish source, the full design, and the ordered word list to the private GitHub repository. Publish large downloadable packages as private GitHub release assets when needed.

## 9. Implementation sequence

1. **Research and candidate audit:** inspect relevant shared-deck samples, finalize source adapters, rank vocabulary candidates, and record selection decisions.
2. **Pilot curriculum:** author the first 30 entries and beginner guide material; build the real note type, visual templates, and complete pilot media.
3. **Pilot validation:** check card readability, playback, grading clarity, example difficulty, and native Anki import in a disposable collection. Correct problems before expanding.
4. **Full curriculum:** complete and order 1,500 entries, track sentence dependencies, add concise Spanish-specific support, and generate all required recordings.
5. **Full validation:** perform the checks below, repair concrete failures, and regenerate packages, previews, word documentation, and reports.
6. **Publication:** publish the full source and documentation, checksummed packages, and a report of actual audio coverage and remaining review.
7. **Personal import:** back up the current Anki collection, validate the backup, import through AnkiConnect, and verify counts, media, and the dedicated preset.

Native review and actual phone-app testing must have explicit statuses. If they have not occurred, record them as pending rather than presenting automated checks as equivalent evidence.

## 10. Validation and acceptance criteria

### Curriculum and content

- Exactly 1,500 complete vocabulary notes and 1,500 recognition cards in the full package; exactly 30 in the pilot.
- Unique stable entry identifiers and no accidental duplicates from conjugation, pluralization, or repeated senses.
- Every target appears in its example as the recorded target form; highlighting is correct and translations match the chosen sense.
- At least 90% of post-introduction examples introduce only the target vocabulary item. Publish the measured rate and exceptions.
- Track grammatical forms separately from lemmas, and verify noun gender, articles, reflexive usage, regional labels, and high-risk false friends against references.
- Review every entry for completeness and consistency. Record human proofreading and pronunciation review separately from automated validation.

### Audio and archives

- Every word and example audio reference resolves to a packaged file.
- Every distinct audio file decodes successfully in full; duration and checksum checks pass.
- Human and synthetic labels agree with the manifest, with exact recording text or documented headword/article behavior.
- Package archives pass integrity checks, checksums are supplied, and offline references resolve.

### Anki behavior

- Import into a disposable collection using Anki's actual backend and render every card.
- Confirm audio appears on the answer for the default recognition template, and confirm separate replay controls work.
- Verify the dedicated three-a-day preset and the first new-card sequence.
- Review a pilot card in the disposable collection, then import the full package. Its review history remains intact and 1,470 additional cards are added.
- Repeat the full import without creating duplicates or resetting existing scheduling. Test a content correction using unchanged entry identity.
- Keep disposable validation profiles separate from the personal collection.

### Visual and beginner experience

- Check all previews at 320-pixel, 390-pixel, and desktop widths, including light and dark modes.
- Check overflow, text hierarchy, accents, long words, audio buttons, expanded help, and bundled font loading.
- Actually play representative word and sentence recordings in the browser and Anki.
- Include screenshots from the implemented templates and a first-session walkthrough.
- Record actual AnkiDroid or AnkiMobile testing only when performed on those clients.

### Live import and final report

- Create a fresh portable backup with scheduling and media before personal collection changes. Save it outside the repository and check its size, contents, and archive integrity.
- Use AnkiConnect for live collection operations. Resolve the installed deck by name rather than assuming package IDs are retained.
- Confirm the imported deck has the expected note/card counts, audio references, teaching order, and preset.
- Verify unrelated decks, presets, and review history are preserved.
- Report the backup path, local package checksums, import count, GitHub URL and pushed revision, audio coverage, and remaining human or device review.

## 11. Completion definition

The deck implementation is complete when the full 1,500-entry package and pilot are built, required checks pass, documentation and the complete word list are published, and the finished Spanish deck is imported and verified in Anki after a valid backup. Any pending linguistic or device review is stated plainly.

Release v1.0.0 completes every item above except the import into the personal collection, which requires the user's own Anki installation (`scripts/live_import.py`), and the native-speaker and device reviews listed under [Project status](#project-status).
