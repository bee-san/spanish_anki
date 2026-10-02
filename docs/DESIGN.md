# Design

## The card

One note = one recognition card. The task is always the same: *What does this mean here?*

**Front** — a large Spanish target (the headword), a short example with the target's actual form highlighted, and the prompt. No audio and no English on the front.

**Answer** (below Anki's `#answer` scroll anchor), in this order:

1. **Meaning** — the sense used in the example, in large type for quick feedback.
2. **Grammar** — for nouns the article and a text gender label (*la mano · feminine noun*); otherwise the part of speech.
3. **Word** and **Sentence** recordings with separate replay buttons, each labelled *Human · country · source (speaker)* or *Synthetic · Mexican Spanish voice*. Anki autoplays them in that order through normal `[sound:]` fields.
4. **The example and its English translation.**
5. **Form link** — when the example uses an inflected form: *Quiero → querer · yo · present*.
6. **Usage** — one concise note; **False friend** when relevant.
7. **Also new here** — other word forms the learner sees for the first time in this example, each connected to its headword.
8. **More about this word** (collapsed `<details>`): useful forms, longer notes, regional notes, a stress/spelling hint, grading reminder and sources.

The templates contain **no JavaScript**: collapsing uses `<details>`, audio uses Anki's own players, and everything works on desktop, AnkiDroid and AnkiMobile.

## Screenshots

Rendered from the real templates (`scripts/validate_visuals.py`), phone width 390 px:

| Front | Answer | Dark mode | Details open |
| --- | --- | --- | --- |
| ![Front](images/front-phone.png) | ![Answer](images/answer-phone.png) | ![Dark mode](images/answer-phone-dark.png) | ![Details](images/answer-details-phone.png) |

Desktop: ![Desktop](images/desktop-front-and-answer.png)

Narrowest phone (320 px) with the longest headword and all details expanded: [narrow-320-long-word.png](images/narrow-320-long-word.png). Card HTML produced by Anki's own template engine: [native-anki-render.png](images/native-anki-render.png).

## Visual design

- Warm cream paper, dark brown ink, terracotta for the top rule and highlight underline, teal for audio and links.
- **Literata** (variable optical size) for Spanish; **Atkinson Hyperlegible Next** for English and labels. Both are bundled as Latin-subset WOFF2 files with Anki's underscore prefix, so cards are fully offline.
- The highlight is never colour-only: the target is bold, tinted and underlined. Gender is always written out.
- Phone first: a single 620 px column, fluid target size (`clamp`), wrapping for long words, larger tap targets on audio buttons, and a narrower layout below 380 px.
- Dark mode (`.nightMode` / `.night_mode`) uses a separate, separately checked palette.

WCAG contrast ratios measured by `scripts/validate_visuals.py` (AA requires 4.5:1 for text, 3:1 for the play icon):

| Pair | Light | Dark |
| --- | ---: | ---: |
| ink on paper | 14.11 | 14.52 |
| muted on paper | 6.44 | 8.78 |
| ink on surface | 15.05 | 13.26 |
| muted on surface | 6.87 | 8.02 |
| terracotta on paper | 5.66 | 7.67 |
| teal on paper | 6.12 | 9.74 |
| teal on surface | 6.53 | 8.9 |
| ink on hl-bg | 11.63 | 9.88 |
| ink on panel | 13.06 | 12.76 |
| muted on panel | 5.96 | 7.71 |
| terracotta on surface | 6.04 | 7.0 |
| surface on teal | 6.53 | 8.9 |

The validation fails if any pair drops below its minimum.

## Note type, identities and scheduling

| Item | Value |
| --- | --- |
| Deck | `Spanish From Zero · 1.5K` (id 2051493107) |
| Note type | `Spanish From Zero · Recognition` (id 2051493108), one card template, sorted by position |
| Preset | `Spanish From Zero · 3 a day` (id 2051493109) |
| Note GUID | `genanki.guid_for("spanish-from-zero", <entry id>)` |
| Fields | ID, Position, Target, Meaning, Display, Grammar, Example, Translation, TargetForm, AlsoNew, Usage, FalseFriend, Forms, More, Region, Pronunciation, WordAudio, SentenceAudio, WordAudioLabel, SentenceAudioLabel, Credits |

These identities are new and differ from the Thai deck. The pilot and full packages share them, so importing the full deck over the pilot keeps the pilot's review history and adds the remaining 1,470 cards (verified in Anki's backend). Entry IDs (`sfz-0001`…) are permanent: a spelling correction or reordering never changes a note's identity.

Preset: 3 new cards/day, 9,999 reviews/day, gather by ascending position, sort in gathered order, reviews before new cards, learning steps 1 m and 10 m, desired retention 0.9 (only used if FSRS is on — the global FSRS switch is left to the user). New cards are numbered by teaching position, so they always arrive in curriculum order.

## Curriculum and progression

- 1,500 lemmas selected and ordered as described in [SELECTION.md](SELECTION.md): introduction (1–100), everyday comprehension (101–500), broader recognition (501–1500).
- Each example uses only earlier headwords plus the target. The analyser (`sfz/analysis.py`) maps every token to curriculum headwords using Wiktionary inflections, closed-class groupings, contractions (*al*, *del*, *conmigo*), attached pronouns (*dímelo*), reflexive verbs and multiword expressions. Ambiguous forms are resolved by context or pinned explicitly in the data (`resolve`), and pins are audited so that they never hide a new word.
- Grammatical forms are tracked separately from lemmas: the first time a form appears it is explained on the answer.

## Audio

- Every entry has a word clip (the bare headword; for nouns the answer also shows the article) and a sentence clip (the exact example text).
- Preference: documented Mexican human recordings, then other documented Latin American human recordings, then the Mexican neural voice *Dalia*. Spain recordings are not used.
- Processing: trim leading/trailing silence (−48 dB), linear gain toward −19 LUFS with true peak ≤ −1.5 dBFS (no compression or limiting), 120 ms lead-in and 180 ms tail, mono 44.1 kHz MP3 at 80 kb/s. Originals and all processing parameters are kept (`.cache/media/originals`, manifest, and the `media-originals` release asset).
- File names are content hashes (`sfz_w_…` / `sfz_s_…`), so they never collide with other decks and change whenever the source or text changes.

## Decisions the README left open

| Question | Decision |
| --- | --- |
| Data format | YAML files in `data/vocabulary/` (one list, split by position), validated by `tools/check.py`. |
| Entry grouping | One entry per lexeme; personal and neuter pronouns separate; gender pairs share an entry; reflexive verbs and expressions only with a distinct meaning (63, all listed in SELECTION.md); duplicate audit and retired ids in `data/curriculum/retired-ids.yaml`. |
| Example sources | Tatoeba first when the sentence fits the sense and progression; otherwise written for the deck. |
| Human word audio | Lingua Libre speakers with documented Mexican or Latin American variety (not listed in the README's research, but free and attributable). |
| Human sentence audio | Only Tatoeba's Chilean contributor qualifies (licence + documented variety). |
| English spelling | American English, matching most Tatoeba translations. |
| Front audio | None; the README's default (play after the attempt) is used. |
| IPA | Not shown; instead a rule-based stress/spelling hint (*a·HO·ra — h is silent*). The README allows IPA only where it helps; for a spelling-regular language the hint plus audio was judged clearer. |
| Native validation | Anki 24.11 backend (the newest wheel for this host's glibc). |
| Live personal import | Not possible from the build host (no Anki/AnkiConnect, no personal collection); `scripts/live_import.py` performs the backup + AnkiConnect import + verification on the user's machine. |
