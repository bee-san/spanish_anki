"""Map Spanish word forms to curriculum headwords.

The lexicon combines three sources:

* the curriculum headwords themselves (multiword expressions included);
* Wiktionary inflection data (plurals, gender variants, conjugations, clitic
  combinations), read from the committed reference subset
  ``data/reference/wiktionary-subset.json.gz`` (CC BY-SA 4.0, Wiktionary contributors);
* explicit groupings for closed-class words (articles, pronouns, determiners).

It answers: which curriculum lemmas could this token be, and what grammatical form
is it? Context heuristics choose between candidates; genuinely ambiguous tokens are
reported so that an author can pin the reading with a ``resolve`` override.
"""
from __future__ import annotations

import gzip
import json
from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path

from .text import lower, strip_accents

ROOT = Path(__file__).resolve().parents[1]
SUBSET = ROOT / 'data' / 'reference' / 'wiktionary-subset.json.gz'
FULL_INDEX = ROOT / '.cache' / 'derived' / 'wiktionary-index.json.gz'

# Closed-class groupings: headword -> every written form that belongs to it.
GROUPS: dict[str, list[str]] = {
    'el': ['el', 'la', 'los', 'las'],
    'lo': ['lo', 'la', 'los', 'las'],
    'un': ['un', 'una', 'unos', 'unas'],
    'uno': ['uno', 'una'],
    'le': ['le', 'les'],
    'se': ['se'], 'me': ['me'], 'te': ['te'], 'nos': ['nos'],
    'mí': ['mí'], 'ti': ['ti'], 'conmigo': ['conmigo'], 'contigo': ['contigo'],
    'yo': ['yo'], 'tú': ['tú'], 'usted': ['usted'], 'ustedes': ['ustedes'],
    'él': ['él'], 'ella': ['ella'], 'ellos': ['ellos', 'ellas'], 'nosotros': ['nosotros', 'nosotras'],
    'este': ['este', 'esta', 'estos', 'estas', 'éste', 'ésta', 'éstos', 'éstas'],
    'ese': ['ese', 'esa', 'esos', 'esas', 'ése', 'ésa', 'ésos', 'ésas'],
    'aquel': ['aquel', 'aquella', 'aquellos', 'aquellas', 'aquello', 'aquél', 'aquélla', 'aquéllos', 'aquéllas'],
    'esto': ['esto'], 'eso': ['eso'],
    'mi': ['mi', 'mis'], 'tu': ['tu', 'tus'], 'su': ['su', 'sus'],
    'nuestro': ['nuestro', 'nuestra', 'nuestros', 'nuestras'],
    'mío': ['mío', 'mía', 'míos', 'mías'], 'tuyo': ['tuyo', 'tuya', 'tuyos', 'tuyas'],
    'suyo': ['suyo', 'suya', 'suyos', 'suyas'],
    'alguno': ['alguno', 'alguna', 'algunos', 'algunas', 'algún'],
    'ninguno': ['ninguno', 'ninguna', 'ningún', 'ningunos', 'ningunas'],
    'cualquiera': ['cualquiera', 'cualquier', 'cualesquiera'],
    'bueno': ['bueno', 'buena', 'buenos', 'buenas', 'buen'],
    'grande': ['grande', 'grandes', 'gran'],
    'primero': ['primero', 'primera', 'primeros', 'primeras', 'primer'],
    'cual': ['cual', 'cuales'], 'cuál': ['cuál', 'cuáles'],
    'quien': ['quien', 'quienes'], 'quién': ['quién', 'quiénes'],
    'cuánto': ['cuánto', 'cuánta', 'cuántos', 'cuántas'],
    'todo': ['todo', 'toda', 'todos', 'todas'], 'otro': ['otro', 'otra', 'otros', 'otras'],
    'mucho': ['mucho', 'mucha', 'muchos', 'muchas'], 'poco': ['poco', 'poca', 'pocos', 'pocas'],
    'tanto': ['tanto', 'tanta', 'tantos', 'tantas'], 'mismo': ['mismo', 'misma', 'mismos', 'mismas'],
    'varios': ['varios', 'varias'], 'ambos': ['ambos', 'ambas'],
    'y': ['y', 'e'], 'o': ['o', 'u'], 'a': ['a'], 'de': ['de'],
    'qué': ['qué'], 'que': ['que'], 'cómo': ['cómo'], 'como': ['como'], 'dónde': ['dónde'], 'donde': ['donde'],
    'cuándo': ['cuándo'], 'cuando': ['cuando'], 'sí': ['sí'], 'si': ['si'], 'no': ['no'],
    'muy': ['muy'], 'más': ['más'], 'menos': ['menos'], 'bien': ['bien'], 'mal': ['mal'],
    'hay': ['hay'], 'gracias': ['gracias'], 'hola': ['hola'], 'adiós': ['adiós'], 'nada': ['nada'],
    'tal': ['tal', 'tales'], 'cada': ['cada'], 'demás': ['demás'], 'solo': ['solo', 'sola', 'solos', 'solas', 'sólo'],
    'cien': ['cien'], 'mil': ['mil', 'miles'], 'cero': ['cero'], 'hace': ['hace'],
    'medio': ['medio', 'media', 'medios', 'medias'], 'junto': ['junto', 'junta', 'juntos', 'juntas'],
}
CONTRACTIONS = {'al': ['a', 'el'], 'del': ['de', 'el'], 'conmigo': ['con', 'mí'], 'contigo': ['con', 'ti']}
CLITICS = ['me', 'te', 'se', 'nos', 'lo', 'la', 'los', 'las', 'le', 'les', 'os']
REFLEXIVE_CLITICS = {'me', 'te', 'se', 'nos'}
VERB_PERSON_TAGS = {'first-person', 'second-person', 'third-person', 'infinitive', 'gerund', 'imperative',
                    'indicative', 'subjunctive'}
DETERMINERS = {'el', 'la', 'los', 'las', 'un', 'una', 'unos', 'unas', 'mi', 'mis', 'tu', 'tus', 'su', 'sus',
               'este', 'esta', 'estos', 'estas', 'ese', 'esa', 'esos', 'esas', 'aquel', 'aquella',
               'nuestro', 'nuestra', 'nuestros', 'nuestras', 'otro', 'otra', 'cada', 'mucho', 'mucha',
               'muchos', 'muchas', 'poco', 'poca', 'algún', 'alguna', 'ningún', 'ninguna', 'del', 'al',
               'buen', 'buena', 'gran', 'primer', 'primera', 'todo', 'toda', 'todos', 'todas'}
SUBJECTS = {'yo', 'tú', 'él', 'ella', 'usted', 'nosotros', 'nosotras', 'ustedes', 'ellos', 'ellas',
            'no', 'me', 'te', 'se', 'nos', 'lo', 'la', 'le', 'les', 'los', 'las', 'ya', 'también', 'nunca', 'siempre'}

# Multiword headwords: list of token patterns. "@verb" matches any form of verb.
EXPRESSIONS: dict[str, list[list[str]]] = {
    'por favor': [['por', 'favor']],
    'nos vemos': [['nos', 'vemos']],
    'por qué': [['por', 'qué']],
    'lo siento': [['lo', 'siento']],
    'de nada': [['de', 'nada']],
    'tal vez': [['tal', 'vez']],
    'a veces': [['a', 'veces']],
    'otra vez': [['otra', 'vez']],
    'de acuerdo': [['de', 'acuerdo']],
    'claro que sí': [['claro', 'que', 'sí']],
    'tener que': [['@tener', 'que']],
    'hay que': [['hay', 'que']],
    'a pesar de': [['a', 'pesar', 'de'], ['a', 'pesar', 'del']],
    'ni siquiera': [['ni', 'siquiera']],
    'vale la pena': [['@valer', 'la', 'pena']],
    'costar trabajo': [['@costar', 'trabajo']],
    'fin de semana': [['fin', 'de', 'semana'], ['fines', 'de', 'semana']],
    'así que': [['así', 'que']],
    'o sea': [['o', 'sea']],
    'a lo mejor': [['a', 'lo', 'mejor']],
    'sin embargo': [['sin', 'embargo']],
    'por eso': [['por', 'eso']],
    'darse cuenta': [['@dar', 'cuenta']],
    'qué tal': [['qué', 'tal']],
    'de repente': [['de', 'repente']],
    'de hecho': [['de', 'hecho']],
    'en serio': [['en', 'serio']],
    'sobre todo': [['sobre', 'todo']],
    'acerca de': [['acerca', 'de'], ['acerca', 'del']],
    'por lo menos': [['por', 'lo', 'menos']],
    'más o menos': [['más', 'o', 'menos']],
    'todo el mundo': [['todo', 'el', 'mundo']],
    'por supuesto': [['por', 'supuesto']],
}

PERSON = {
    ('first-person', 'singular'): 'yo',
    ('second-person', 'singular'): 'tú',
    ('third-person', 'singular'): 'él/ella/usted',
    ('first-person', 'plural'): 'nosotros',
    ('second-person', 'plural'): 'vosotros (Spain)',
    ('third-person', 'plural'): 'ellos/ustedes',
}
TENSES = [
    (('subjunctive', 'present'), 'present subjunctive'),
    (('subjunctive', 'imperfect'), 'past subjunctive'),
    (('subjunctive', 'future'), 'future subjunctive'),
    (('indicative', 'present'), 'present'),
    (('present',), 'present'),
    (('preterite',), 'past (preterite)'),
    (('imperfect',), 'past (imperfect)'),
    (('future',), 'future'),
    (('conditional',), 'conditional'),
    (('imperative',), 'command'),
    (('gerund',), '-ing form'),
    (('participle', 'past'), 'past participle'),
    (('infinitive',), 'infinitive'),
]
TENSE_PRIORITY = ['present', 'past (preterite)', 'past (imperfect)', 'future', 'conditional',
                  'past participle', '-ing form', 'infinitive', 'present subjunctive', 'command',
                  'past subjunctive', 'future subjunctive']


@dataclass
class Reading:
    lemma: str
    pos: str = ''
    tags: list[str] = field(default_factory=list)


def _load_index() -> tuple[dict, dict]:
    path = SUBSET if SUBSET.exists() else FULL_INDEX
    with gzip.open(path, 'rt', encoding='utf-8') as handle:
        data = json.load(handle)
    return data['lemmas'], data['forms']


class Lexicon:
    @classmethod
    def cached(cls, headwords: list[str]) -> 'Lexicon':
        """Build once per headword list; reuse a pickled form map afterwards."""
        import hashlib
        import pickle
        source = SUBSET if SUBSET.exists() else FULL_INDEX
        key = hashlib.sha256(('\n'.join(headwords) + str(source.stat().st_mtime)).encode()).hexdigest()[:16]
        path = ROOT / '.cache' / 'derived' / f'lexicon-{key}.pkl'
        if path.exists():
            with path.open('rb') as handle:
                obj = pickle.load(handle)
            obj._index = None
            return obj
        obj = cls(headwords)
        index, obj._index = obj._index, None
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open('wb') as handle:
            pickle.dump(obj, handle, protocol=pickle.HIGHEST_PROTOCOL)
        obj._index = index
        return obj

    @property
    def lemmas(self) -> dict:
        if self._index is None:
            self._index = full_index()
        return self._index[0]

    @property
    def forms(self) -> dict:
        if self._index is None:
            self._index = full_index()
        return self._index[1]

    def __init__(self, headwords: list[str], index: tuple[dict, dict] | None = None):
        self.headwords = list(headwords)
        self.headword_set = set(headwords)
        self._index = index or full_index()
        # Reflexive headwords (llamarse, irse...) share the conjugation of their base verb.
        self.base_of_reflexive = {h: h[:-2] for h in headwords
                                  if ' ' not in h and h.endswith('se') and h[:-2].endswith(('ar', 'er', 'ir', 'ír'))}
        self.reflexive_of_base = {base: h for h, base in self.base_of_reflexive.items()}
        self.form_map: dict[str, dict[str, list[list[str]]]] = {}
        self._build_form_map()

    def _add(self, form: str, lemma: str, tags: list[str]):
        self.form_map.setdefault(form, {}).setdefault(lemma, []).append(tags)

    def _build_form_map(self):
        for headword in self.headwords:
            if ' ' in headword:
                continue
            if headword in GROUPS:
                for form in GROUPS[headword]:
                    tags = [t for lemma, pos, t in self.forms.get(form, [])
                            if lemma == headword and 'alt-of' not in t]
                    self._add(form, headword, tags[0] if tags else [])
                continue
            self._add(headword, headword, [])
        reverse: dict[str, list[tuple[str, list[str]]]] = {}
        wanted = {self.base_of_reflexive.get(h, h) for h in self.headwords if ' ' not in h and h not in GROUPS}
        for form, records in self.forms.items():
            for lemma, pos, tags in records:
                if lemma in wanted and 'alt-of' not in tags:
                    reverse.setdefault(lemma, []).append((form, tags))
        for headword in self.headwords:
            if ' ' in headword or headword in GROUPS:
                continue
            source = self.base_of_reflexive.get(headword, headword)
            for form, tags in reverse.get(source, []):
                if ' ' in form:
                    continue
                if any(t in tags for t in ('second-person',)) and 'plural' in tags and 'with-voseo' not in tags:
                    tags = tags + ['vosotros']
                self._add(lower(form), headword, tags)

    # ----------------------------------------------------------------- lookup
    def candidates(self, token: str) -> dict[str, list[list[str]]]:
        form = lower(token)
        found = dict(self.form_map.get(form, {}))
        if form in found and len(found) > 1:
            # A word that is itself a headword (mamá, madre, comida, señora) is not read as a
            # gender/number variant or participle of another headword (papá, padre, comer, señor).
            def inflectional_only(tag_lists):
                return all(not any(t in tags for t in VERB_PERSON_TAGS) for tags in tag_lists)
            found = {lemma: tags for lemma, tags in found.items()
                     if lemma == form or not inflectional_only(tags)}
        return found

    def split_clitics(self, token: str) -> list[tuple[str, list[str]]]:
        """Return possible (verb-stem, [clitics]) splits for an attached-pronoun form."""
        form = lower(token)
        results = []
        for first in CLITICS:
            if not form.endswith(first) or len(form) <= len(first) + 2:
                continue
            stem = form[: -len(first)]
            options = [(stem, [first])]
            for second in CLITICS:
                if stem.endswith(second) and len(stem) > len(second) + 2:
                    options.append((stem[: -len(second)], [second, first]))
            for stem_option, clitics in options:
                for candidate in {stem_option, strip_accents(stem_option)}:
                    if candidate in self.form_map:
                        verbs = {l: t for l, t in self.form_map[candidate].items()}
                        if verbs:
                            results.append((candidate, clitics))
        return results

    def wiktionary_lemmas(self, token: str) -> list[str]:
        form = lower(token)
        found = []
        if form in self.lemmas:
            found.append(form)
        for lemma, pos, tags in self.forms.get(form, []):
            if lemma and lemma not in found and 'alt-of' not in tags:
                found.append(lemma)
        return found

    def gloss(self, lemma: str) -> str:
        for info in self.lemmas.get(lemma, []):
            if info.get('glosses'):
                return info['glosses'][0]
        return ''

    def genders(self, lemma: str) -> list[str]:
        out = []
        for info in self.lemmas.get(lemma, []):
            if info.get('pos') == 'noun':
                for g in info.get('genders', []):
                    if g not in out:
                        out.append(g)
        return out


def describe(tags_options: list[list[str]], headword: str, form: str, subject: str = '') -> str:
    """Short English description of a grammatical form, e.g. 'yo · present'.

    ``subject`` (a preceding subject pronoun) picks the person when a form is
    ambiguous (estaba = yo or él/ella). Otherwise all persons for the best tense are
    listed.
    """
    subject_person = {'yo': 'yo', 'tú': 'tú', 'él': 'él/ella/usted', 'ella': 'él/ella/usted',
                      'usted': 'él/ella/usted', 'nosotros': 'nosotros', 'nosotras': 'nosotros',
                      'ustedes': 'ellos/ustedes', 'ellos': 'ellos/ustedes', 'ellas': 'ellos/ustedes'}.get(subject, '')
    readings = []
    both_genders = any('feminine' in t for t in tags_options) and any('masculine' in t for t in tags_options)
    for tags in tags_options:
        tense = next((name for keys, name in TENSES if all(k in tags for k in keys)), '')
        person = next((name for (p, n), name in PERSON.items() if p in tags and n in tags), '')
        if 'formal' in tags and person == 'tú':
            person = 'usted'
        if tense == 'command' and person == 'él/ella/usted':
            person = 'usted'
        if tense == 'command' and person == 'ellos/ustedes':
            person = 'ustedes'
        if tense in ('infinitive', '-ing form', 'past participle'):
            person = ''
        if not tense and not person:
            noun_like = not any(k in tags for k in ('masculine',)) or 'plural' in tags
            number = 'plural' if 'plural' in tags else ''
            gender = 'feminine' if 'feminine' in tags and not both_genders and 'masculine' not in tags else ''
            parts = [p for p in (gender, number) if p]
            if parts:
                readings.append((60, '', ' · '.join(parts)))
            continue
        rank = TENSE_PRIORITY.index(tense) if tense in TENSE_PRIORITY else 50
        if 'vosotros' in tags or 'with-voseo' in tags or person.startswith('vosotros'):
            rank += 100
        if 'combined-form' in tags:
            rank += 5
        readings.append((rank, person, tense))
    if not readings:
        return ''
    best_rank = min(r[0] for r in readings)
    best = [r for r in readings if r[0] == best_rank]
    if best[0][1] == '' and best_rank == 60:
        return best[0][2]
    tense = best[0][2]
    persons = []
    for _, person, t in best:
        if t == tense and person and person not in persons:
            persons.append(person)
    if subject_person and subject_person in persons:
        persons = [subject_person]
    if not persons:
        return tense
    return ' or '.join(persons) + ' · ' + tense


@lru_cache(maxsize=1)
def full_index() -> tuple[dict, dict]:
    return _load_index()
