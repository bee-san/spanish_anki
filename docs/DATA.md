# Vocabulary data and authoring guide

`data/vocabulary/*.yaml` is the single editable source of truth for the 1,500 entries. Files are split by teaching position only for convenience; the build reads them as one ordered list. `data/curriculum/plan.tsv` is the selection record: it fixes which headword sits at each position, and the build refuses data that disagrees with it.

Every derived artefact (packages, previews, word list, review checklist, reports) is generated from these files.

## Fields

| Field | Required | Meaning |
| --- | --- | --- |
| `id` | yes | Stable identifier `sfz-NNNN`. Never reused or renumbered; it is independent of position and spelling. Note GUIDs derive from it, so corrections keep review history. |
| `position` | yes | Teaching position, 1–1500. Must match `plan.tsv`. |
| `headword` | yes | Dictionary form shown large on the front: infinitive, masculine singular, or the full expression. Reflexive entries end in `-se` (`llamarse`). |
| `pos` | yes | `noun`, `verb`, `adjective`, `adverb`, `pronoun`, `determiner`, `article`, `preposition`, `conjunction`, `interjection`, `numeral` or `expression`. |
| `meaning` | yes | The primary English meaning for this card: short, the sense used in the example. Separate alternatives with `;`. |
| `example` | yes | One natural Spanish sentence using the target in that sense. Use ¿…? and ¡…!. |
| `target` | yes | The exact text in `example` to highlight: the headword or its inflected form (`Quiero`, `Me llamo`, `por favor`). |
| `translation` | yes | Natural English translation of the example that preserves the chosen sense. |
| `source` | yes | `authored`, `tatoeba:ID` (example identical to that Tatoeba sentence) or `adapted from tatoeba:ID`. |
| `translation_source` | yes | `authored`, `tatoeba:ID` of the English sentence (identical text) or `adapted from tatoeba:ID`. |
| `usage` | yes | One concise, immediately useful note (≤ ~30 words): a contrast, a trap, how it's used. |
| `tags` | yes | Topic tags for browsing, e.g. `[food-drink]`, `[time]`, `[core-verb]`, `[reflexive]`, `[expression]`. |
| `gender` | nouns | `m`, `f`, `el-f` (feminine noun taking *el* in the singular: *el agua*), `m/f` (separate forms for sexes: *niño/niña*), `common` (same form for both: *el/la estudiante*). |
| `display` | nouns | The noun with its article as shown on the answer: `la casa`, `el agua`, `el niño · la niña`, `el / la estudiante`. |
| `forms` | optional | Useful forms with glosses (present tense for common verbs, gender/number forms). |
| `more` | optional | Longer reference information; shown collapsed. |
| `region` | optional | Regional differences (Mexico, Latin America, Spain). |
| `false_friend` | optional | e.g. `embarazada = pregnant, not embarrassed`. |
| `extra` | optional | `{word: gloss}` for any word in the example that is not yet introduced. Each use is an exception to the one-new-item goal. |
| `resolve` | optional | `{form: headword}` to pin the reading of an ambiguous form (*la* article vs pronoun, *como* "like" vs "I eat"). |
| `form_notes` | optional | `{form: "nicer gloss"}` to override an automatic grammar description. |

## Progression rules

- The learner knows exactly the headwords at earlier positions. Every other word in the example must be one of them (any inflected form), a proper name, or a number. `tools/check.py` enforces this.
- Positions 1–100 keep examples very short (aim ≤ 6 words). Later stages aim for ≤ 10 (101–500) and ≤ 14 words.
- After position 100, at least 90% of examples must introduce only the target. Aim for 95% or more; declare any unavoidable extra word in `extra` with a short gloss.
- A known infinitive does not make every conjugation familiar. The build tracks the first appearance of each form and explains it on the answer automatically.

## Language rules

- Primary variety: Mexican and broadly Latin American Spanish. Use *ustedes* (never *vosotros* forms), *carro*, *celular*, *computadora*, *jugo*, *manejar*, *boleto*, *departamento*. Mention Spain alternatives in `region` only when useful.
- Natural Spanish first: never force an unnatural sentence to pass the checker. Prefer common, reusable constructions.
- Nouns: give the correct gender and article; flag exceptions (*el día*, *la mano*, *el problema*, *el agua*).
- Verbs: if the example uses an inflected form, the answer connects it to the headword automatically; add `forms` for frequent irregular verbs.
- Meanings follow the example's sense. Put other important senses in `usage` or `more`, not in `meaning`.
- Translations must preserve the chosen sense; adapt Tatoeba translations when they are loose, and record `adapted from`.

## Sources

- Tatoeba sentences (CC BY 2.0 FR) are preferred when one fits the sense and the progression. `tools/suggest.py START END` lists candidates; `[AUDIO]` marks sentences with an approved human recording. Use the sentence text exactly as published if you cite `tatoeba:ID`.
- Authored sentences are checked for naturalness and difficulty like any other.
- Dictionary evidence: noun genders and inflections are cross-checked against Wiktionary (via kaikki.org); corpus questions can be checked in RAE CORPES XXI.

## Tools

```sh
.venv/bin/python tools/suggest.py 101 150 --extra   # Tatoeba candidates for positions 101–150
.venv/bin/python tools/tatoeba_show.py 2822         # a sentence, its English translations and audio
.venv/bin/python tools/check.py data/vocabulary/0101-0200.yaml -v
```
