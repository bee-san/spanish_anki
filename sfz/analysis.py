"""Analyse an example sentence against the learner's cumulative vocabulary."""
from __future__ import annotations

from dataclasses import dataclass, field

from .lexicon import (CONTRACTIONS, DETERMINERS, EXPRESSIONS, REFLEXIVE_CLITICS, SUBJECTS, Lexicon,
                      describe)
from .text import is_number, lower, nfc, sentence_initial_positions, tokens

# When several introduced headwords share a form, these readings are by far the most common.
DOMINANT_READING = {
    'sé': 'saber', 'era': 'ser', 'eras': 'ser', 'éramos': 'ser', 'eran': 'ser', 'es': 'ser', 'son': 'ser',
    'he': 'haber', 'has': 'haber', 'ha': 'haber', 'hemos': 'haber', 'han': 'haber', 'había': 'haber',
    'voy': 'ir', 'vas': 'ir', 'va': 'ir', 'vamos': 'ir', 'van': 'ir', 'como': 'como', 'nada': 'nada',
    'casa': 'casa', 'para': 'para', 'entre': 'entre', 'sobre': 'sobre', 'trabajo': 'trabajo',
    'cuenta': 'cuenta', 'vino': 'vino', 'siento': 'sentir', 'llamo': 'llamarse', 'llamas': 'llamarse',
    'quedo': 'quedarse', 've': 'ver', 'ves': 'ver', 'sea': 'ser', 'seas': 'ser', 'sean': 'ser',
    'una': 'un', 'medio': 'medio', 'bajo': 'bajo', 'claro': 'claro', 'hecho': 'hacer',
}

VERB_HINT_TAGS = {'indicative', 'subjunctive', 'imperative', 'infinitive', 'gerund', 'present',
                  'preterite', 'imperfect', 'future', 'conditional', 'first-person', 'second-person',
                  'third-person'}


@dataclass
class Token:
    text: str
    start: int
    end: int
    lemmas: list[str] = field(default_factory=list)      # resolved curriculum headwords
    status: str = ''                                      # target | known | new | exempt | ambiguous
    note: str = ''
    form_description: str = ''
    unknown_lemmas: list[str] = field(default_factory=list)  # Wiktionary lemmas for a new word


@dataclass
class Analysis:
    tokens: list[Token]
    target_found: bool
    new_words: list[str]          # surface forms of genuinely new vocabulary (excluding the target)
    ambiguous: list[str]
    vosotros: list[str]

    @property
    def one_new_item(self) -> bool:
        return self.target_found and not self.new_words


class Analyzer:
    def __init__(self, lexicon: Lexicon, names: set[str]):
        self.lex = lexicon
        self.names = names
        self.position = {h: i for i, h in enumerate(lexicon.headwords, 1)}

    def _expression_matches(self, toks: list[tuple[str, int, int]], allowed: set[str]):
        """Yield (headword, first, last) for expression headwords in ``allowed``."""
        lowered = [lower(t) for t, _, _ in toks]
        out = []
        for headword, patterns in EXPRESSIONS.items():
            if headword not in allowed:
                continue
            for pattern in patterns:
                n = len(pattern)
                for i in range(len(lowered) - n + 1):
                    ok = True
                    for j, part in enumerate(pattern):
                        word = lowered[i + j]
                        if part.startswith('@'):
                            verb = part[1:]
                            if verb not in self.lex.form_map.get(word, {}) and word != verb:
                                ok = False
                                break
                        elif word != part:
                            ok = False
                            break
                    if ok:
                        first, last = i, i + n - 1
                        # darse cuenta needs a reflexive pronoun right before the verb or attached.
                        if headword == 'darse cuenta':
                            prev = lowered[i - 1] if i > 0 else ''
                            if prev in REFLEXIVE_CLITICS:
                                first = i - 1
                            elif not lowered[i].endswith(('me', 'te', 'se', 'nos')):
                                continue
                        out.append((headword, first, last))
        return out

    def analyse(self, sentence: str, target: str, target_span: str, known: set[str],
                resolve: dict[str, str] | None = None) -> Analysis:
        """``known`` = headwords introduced before the target; ``target_span`` = highlighted text."""
        sentence = nfc(sentence)
        resolve = {lower(k): v for k, v in (resolve or {}).items()}
        toks = tokens(sentence)
        initial = sentence_initial_positions(sentence)
        span_start = sentence.find(target_span) if target_span else -1
        span_end = span_start + len(target_span) if span_start >= 0 else -1
        result: list[Token] = [Token(t, s, e) for t, s, e in toks]
        target_found = False
        assigned = [False] * len(toks)

        allowed = set(known) | {target}
        for headword, first, last in self._expression_matches(toks, allowed):
            if any(assigned[first:last + 1]):
                continue
            inside = span_start >= 0 and toks[first][1] < span_end and toks[last][2] > span_start
            is_target = headword == target and inside
            if headword == target and not inside:
                continue
            for k in range(first, last + 1):
                assigned[k] = True
                result[k].lemmas = [headword]
                result[k].status = 'target' if is_target else 'known'
            target_found |= is_target

        # Multiword headwords the learner has not met yet: their words may each be known, but the
        # expression's meaning is new (tienes que = you have to), so they count as new items.
        later_expression: dict[int, str] = {}
        later = {h for h in EXPRESSIONS if h in self.position and h not in allowed}
        for headword, first, last in self._expression_matches(toks, later):
            if not any(assigned[first:last + 1]):
                for k in range(first, last + 1):
                    later_expression.setdefault(k, headword)

        lowered = [lower(t) for t, _, _ in toks]
        known_plus = set(known) | {target}
        for i, tok in enumerate(result):
            if assigned[i]:
                continue
            word = lowered[i]
            inside = span_start >= 0 and tok.start >= span_start and tok.end <= span_end
            if is_number(tok.text):
                tok.status = 'exempt'
                tok.note = 'number'
                continue
            cands = self.lex.candidates(tok.text)
            if word in resolve:
                pinned = resolve[word]
                cands = {pinned: cands.get(pinned, [[]])}
            if inside:
                base_target = target
                if target in cands or target == word:
                    tok.lemmas = [target]
                    tok.status = 'target'
                    if word != target:
                        tok.form_description = describe(cands.get(target, [[]]), target, word,
                                                        lower(toks[i - 1][0]) if i else '')
                    target_found = True
                    continue
                if word in REFLEXIVE_CLITICS and target in self.lex.base_of_reflexive:
                    tok.lemmas = [target]
                    tok.status = 'target'
                    tok.note = 'reflexive pronoun of the target verb'
                    continue
                if word in CONTRACTIONS and target in CONTRACTIONS[word]:
                    tok.lemmas = CONTRACTIONS[word]
                    other = [l for l in CONTRACTIONS[word] if l != target]
                    tok.status = 'target' if all(l in known for l in other) else 'new'
                    target_found = True
                    continue
                # Attached clitics on the target verb (dime, siéntate, hacerlo...).
                split = self.lex.split_clitics(tok.text)
                hit = next(((stem, cl) for stem, cl in split if target in self.lex.form_map.get(stem, {})), None)
                if hit:
                    stem, clitics = hit
                    tok.lemmas = [target] + clitics
                    reflexive_target = target in self.lex.base_of_reflexive
                    missing = [c for c in clitics if not (reflexive_target and c in REFLEXIVE_CLITICS)
                               and not self._known_clitic(c, known)]
                    tok.status = 'target' if not missing else 'new'
                    tok.note = 'attached pronoun(s): ' + ', '.join(clitics)
                    tok.form_description = describe(self.lex.form_map[stem][target], target, stem)
                    target_found = True
                    if missing:
                        tok.unknown_lemmas = missing
                    continue
            # ---- not part of the target
            if word in CONTRACTIONS:
                parts = CONTRACTIONS[word]
                tok.lemmas = parts
                tok.status = 'known' if all(p in known_plus for p in parts) else 'new'
                continue
            capital = tok.text[:1].isupper()
            if capital and (tok.start not in initial or tok.text in self.names) and not cands:
                tok.status = 'exempt'
                tok.note = 'name'
                continue
            if tok.text in self.names and tok.start not in initial:
                tok.status = 'exempt'
                tok.note = 'name'
                continue
            if not cands:
                split = self.lex.split_clitics(tok.text)
                if split:
                    stem, clitics = split[0]
                    verbs = self.lex.form_map.get(stem, {})
                    verb_known = [v for v in verbs if v in known_plus]
                    lemmas = (verb_known[:1] or list(verbs)[:1]) + clitics
                    tok.lemmas = lemmas
                    refl = bool(verb_known and verb_known[0] in self.lex.base_of_reflexive)
                    clitic_ok = all((refl and c in REFLEXIVE_CLITICS) or self._known_clitic(c, known_plus) for c in clitics)
                    tok.status = 'known' if verb_known and clitic_ok else 'new'
                    tok.note = 'attached pronoun(s): ' + ', '.join(clitics)
                    if tok.status == 'new':
                        tok.unknown_lemmas = [l for l in lemmas if l not in known_plus]
                    if verb_known:
                        tok.form_description = describe(verbs[verb_known[0]], verb_known[0], stem)
                    continue
                tok.status = 'new'
                tok.unknown_lemmas = self.lex.wiktionary_lemmas(tok.text) or [word]
                continue
            cands = self._reflexive_filter(i, lowered, cands)
            known_c = [c for c in cands if c in known_plus]
            unknown_c = [c for c in cands if c not in known_plus]
            if known_c and not unknown_c:
                chosen = self._prefer(known_c, i, lowered, cands)
                tok.lemmas = [chosen]
                tok.status = 'known'
            elif unknown_c and not known_c:
                tok.lemmas = [self._prefer(unknown_c, i, lowered, cands)]
                tok.status = 'new'
                tok.unknown_lemmas = tok.lemmas
            else:
                chosen = self._context_choice(i, lowered, cands)
                if chosen:
                    tok.lemmas = [chosen]
                    tok.status = 'known' if chosen in known_plus else 'new'
                    if tok.status == 'new':
                        tok.unknown_lemmas = [chosen]
                else:
                    tok.lemmas = known_c + unknown_c
                    tok.status = 'ambiguous'
                    tok.note = 'could be ' + ' or '.join(tok.lemmas) + '; pin with resolve'
            if tok.lemmas and tok.lemmas[0] in cands and word != tok.lemmas[0]:
                tok.form_description = describe(cands[tok.lemmas[0]], tok.lemmas[0], word,
                                                lowered[i - 1] if i else '')
        self._commands(result, sentence)
        for k, headword in later_expression.items():
            tok = result[k]
            if tok.status in ('known', 'target', 'ambiguous'):
                tok.status = 'new'
                tok.note = f'part of the expression “{headword}”, which is introduced later'
                tok.unknown_lemmas = [headword]
        new_words = []
        for tok in result:
            if tok.status == 'new':
                new_words.append(tok.text)
        ambiguous = [t.text for t in result if t.status == 'ambiguous']
        vosotros = [t.text for t in result if t.lemmas and any(
            'vosotros' in tags for tags in self.lex.form_map.get(lower(t.text), {}).get(t.lemmas[0], [])
        ) and all('vosotros' in tags for tags in self.lex.form_map.get(lower(t.text), {}).get(t.lemmas[0], []))]
        vosotros += [t.text for t in result if lower(t.text) in ('vosotros', 'vosotras', 'os', 'vuestro', 'vuestra', 'vuestros', 'vuestras')]
        return Analysis(result, target_found, new_words, ambiguous, vosotros)

    def _reflexive_filter(self, i: int, lowered: list[str], cands: dict) -> dict:
        """Keep the reflexive headword only when a reflexive pronoun accompanies the verb."""
        reflexives = [c for c in cands if c in self.lex.base_of_reflexive]
        if not reflexives:
            return cands
        prev = lowered[i - 1] if i > 0 else ''
        prev2 = lowered[i - 2] if i > 1 else ''
        word = lowered[i]
        attached = any(word.endswith(c) and len(word) > len(c) + 2 for c in ('me', 'te', 'se', 'nos'))
        with_pronoun = (prev in REFLEXIVE_CLITICS or attached
                        or (prev in ('lo', 'la', 'los', 'las') and prev2 in REFLEXIVE_CLITICS))
        if with_pronoun:
            return cands
        return {c: t for c, t in cands.items() if c not in reflexives} or cands

    @staticmethod
    def _clause_initial(sentence: str, tokens: list, i: int) -> bool:
        if i == 0:
            return True
        gap = sentence[tokens[i - 1].end:tokens[i].start]
        return any(ch in gap for ch in '¡¿,;:.!?…"“—')

    def _commands(self, result: list, sentence: str) -> None:
        """Relabel subjunctive forms that are clearly commands (No te preocupes, Espere aquí)."""
        clitics = {'me', 'te', 'se', 'lo', 'la', 'los', 'las', 'le', 'les', 'nos'}
        for i, tok in enumerate(result):
            desc = tok.form_description
            if 'present subjunctive' not in desc:
                continue
            persons = desc.split(' · ')[0]
            j = i - 1
            while j >= 0 and lower(result[j].text) in clitics:
                j -= 1
            negative = j >= 0 and lower(result[j].text) == 'no' and self._clause_initial(sentence, result, j)
            initial = self._clause_initial(sentence, result, j + 1) and (j + 1 == i or all(
                lower(result[k].text) in clitics for k in range(j + 1, i)))
            if negative:
                if 'tú' in persons:
                    tok.form_description = 'tú · negative command'
                elif 'nosotros' in persons:
                    tok.form_description = "nosotros · command (let's not)"
                elif 'ellos/ustedes' in persons:
                    tok.form_description = 'ustedes · negative command'
                elif 'él/ella/usted' in persons:
                    tok.form_description = 'usted · negative command'
            elif initial and j + 1 == i:
                if 'nosotros' in persons:
                    tok.form_description = "nosotros · command (let's)"
                elif 'ellos/ustedes' in persons:
                    tok.form_description = 'ustedes · command'
                elif 'él/ella/usted' in persons:
                    tok.form_description = 'usted · command'

    def _known_clitic(self, clitic: str, known: set[str]) -> bool:
        owners = {'me': ['me'], 'te': ['te'], 'se': ['se'], 'nos': ['nos'], 'lo': ['lo'], 'la': ['lo'],
                  'los': ['lo'], 'las': ['lo'], 'le': ['le'], 'les': ['le'], 'os': []}
        return any(o in known for o in owners.get(clitic, []))

    def _prefer(self, options: list[str], i: int, lowered: list[str], cands) -> str:
        if len(options) == 1:
            return options[0]
        dominant = DOMINANT_READING.get(lowered[i])
        if dominant in options:
            return dominant
        choice = self._context_choice(i, lowered, {o: cands[o] for o in options})
        return choice or sorted(options, key=lambda h: self.position.get(h, 10**6))[0]

    def _context_choice(self, i: int, lowered: list[str], cands: dict) -> str | None:
        """Resolve noun/verb and article/pronoun ambiguity from the neighbouring words."""
        prev = lowered[i - 1] if i > 0 else ''
        nxt = lowered[i + 1] if i + 1 < len(lowered) else ''
        options = list(cands)
        word = lowered[i]
        if word in ('la', 'las', 'los') and set(options) >= {'el', 'lo'}:
            nxt_c = self.lex.candidates(nxt) if nxt else {}
            verbish = any(any(VERB_HINT_TAGS & set(tags) for tags in tl) for tl in nxt_c.values())
            nounish = any(not any(VERB_HINT_TAGS & set(tags) for tags in tl) for tl in nxt_c.values())
            if verbish and not nounish:
                return 'lo'
            if nounish and not verbish:
                return 'el'
            if not nxt:
                return 'lo'
            return None
        if set(options) >= {'un', 'uno'}:
            return 'un' if nxt else 'uno'
        verbs = [o for o in options if any(VERB_HINT_TAGS & set(t) for t in cands[o])]
        others = [o for o in options if o not in verbs]
        if verbs and others:
            if prev in DETERMINERS:
                return others[0] if len(others) == 1 else None
            if prev in SUBJECTS:
                return verbs[0] if len(verbs) == 1 else None
            prev_cands = self.lex.candidates(prev) if prev else {}
            prev_is_verb = prev_cands and all(any(VERB_HINT_TAGS & set(t) for t in tl) for tl in prev_cands.values())
            if prev_is_verb and len(others) == 1:
                return others[0]
        return None
