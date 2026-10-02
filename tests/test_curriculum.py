"""Curriculum data: exact counts, identity, completeness, progression and language rules."""
from __future__ import annotations

import collections
import re

import pytest

from sfz.analysis import Analyzer
from sfz.curriculum import ROOT, load_plan, load_vocabulary
from sfz.lexicon import Lexicon
from sfz.text import lower, nfc, words

REQUIRED = ['id', 'position', 'headword', 'pos', 'meaning', 'example', 'target', 'translation', 'source',
            'translation_source', 'usage', 'tags']


@pytest.fixture(scope='module')
def entries():
    return load_vocabulary()


@pytest.fixture(scope='module')
def plan():
    return load_plan()


@pytest.fixture(scope='module')
def analyzer(plan):
    lex = Lexicon.cached([p['headword'] for p in plan])
    names = set((ROOT / 'data' / 'reference' / 'names.txt').read_text(encoding='utf-8').split())
    return Analyzer(lex, names)


def test_exactly_1500_entries_in_plan_order(entries, plan):
    assert len(plan) == 1500
    assert len(entries) == 1500
    assert [e['position'] for e in entries] == list(range(1, 1501))
    assert [e['headword'] for e in entries] == [p['headword'] for p in plan]


def test_stable_unique_identifiers(entries):
    ids = [e['id'] for e in entries]
    assert len(set(ids)) == 1500
    assert all(re.fullmatch(r'sfz-\d{4}', i) for i in ids)


def test_no_empty_required_fields(entries):
    for entry in entries:
        for key in REQUIRED:
            value = entry.get(key)
            assert value not in (None, '', []), (entry['id'], key)
            if isinstance(value, str):
                assert value.strip() == value or key == 'example', (entry['id'], key)


def test_no_duplicate_targets_examples_or_headwords(entries):
    heads = collections.Counter(nfc(e['headword']) for e in entries)
    assert [h for h, c in heads.items() if c > 1] == []
    examples = collections.Counter(lower(e['example']).strip(' .!?¡¿') for e in entries)
    assert [x for x, c in examples.items() if c > 1] == []


def test_nouns_have_gender_and_article(entries):
    for entry in entries:
        if entry['pos'] == 'noun':
            assert entry.get('gender') in {'m', 'f', 'el-f', 'm/f', 'common'}, entry['id']
            assert entry.get('display'), entry['id']


def test_known_genders(entries):
    by_head = {e['headword']: e for e in entries}
    expected = {'agua': 'el-f', 'día': 'm', 'mano': 'f', 'problema': 'm', 'casa': 'f', 'noche': 'f',
                'mapa': 'm', 'foto': 'f', 'moto': 'f', 'sistema': 'm', 'idioma': 'm', 'ciudad': 'f',
                'hambre': 'el-f', 'alma': 'el-f', 'arma': 'el-f', 'área': 'el-f', 'radio': 'm', 'tema': 'm'}
    for head, gender in expected.items():
        if head in by_head:
            assert by_head[head]['gender'] == gender, head


def test_target_highlight_is_in_example(entries):
    for entry in entries:
        assert nfc(entry['target']) in nfc(entry['example']), entry['id']


def test_spanish_punctuation_and_no_vosotros(entries):
    vosotros = {'vosotros', 'vosotras', 'os', 'vuestro', 'vuestra', 'vuestros', 'vuestras', 'sois', 'estáis',
                'tenéis', 'queréis', 'podéis', 'habéis', 'vais', 'sabéis', 'hacéis'}
    for entry in entries:
        example = entry['example']
        assert ('?' in example) == ('¿' in example), entry['id']
        assert ('!' in example) == ('¡' in example), entry['id']
        assert not vosotros & {lower(w) for w in words(example)}, entry['id']


def test_examples_use_only_introduced_words(entries, plan, analyzer):
    """Every example introduces at most the target, apart from declared exceptions; ≥ 90% after #100."""
    headwords = [p['headword'] for p in plan]
    clean_after_100 = 0
    for entry in entries:
        known = set(headwords[: entry['position'] - 1])
        analysis = analyzer.analyse(entry['example'], entry['headword'], entry['target'], known, entry.get('resolve'))
        assert analysis.target_found, entry['id']
        assert not analysis.ambiguous, (entry['id'], analysis.ambiguous)
        declared = {lower(k) for k in (entry.get('extra') or {})}
        assert {lower(w) for w in analysis.new_words} <= declared, (entry['id'], analysis.new_words)
        if entry['position'] > 100 and not analysis.new_words:
            clean_after_100 += 1
    assert clean_after_100 / 1400 >= 0.90


def test_examples_are_short_in_the_introduction(entries):
    for entry in entries[:100]:
        assert len(words(entry['example'])) <= 6, entry['id']


def test_sources_are_declared(entries):
    pattern = re.compile(r'(authored|(adapted from )?tatoeba:\d+)')
    for entry in entries:
        assert pattern.fullmatch(str(entry['source'])), entry['id']
        assert pattern.fullmatch(str(entry['translation_source'])), entry['id']


# Headword pairs that Wiktionary relates by gender, number, participle, diminutive or comparison
# but that are distinct lexemes for a learner (reviewed in the duplicate audit; see docs/SELECTION.md).
ALLOWED_RELATED = {
    ('él', 'ella'), ('ella', 'él'), ('ellos', 'él'), ('ellos', 'ella'), ('usted', 'ustedes'), ('ustedes', 'usted'),
    ('este', 'aquel'), ('ese', 'este'), ('ese', 'aquel'), ('aquel', 'este'), ('eso', 'esto'), ('lo', 'el'),
    ('mamá', 'papá'), ('papá', 'mamá'), ('madre', 'padre'), ('padre', 'madre'), ('música', 'músico'),
    ('cara', 'caro'), ('lista', 'listo'), ('política', 'político'), ('práctica', 'práctico'),
    ('comida', 'comer'), ('abierto', 'abrir'), ('muerto', 'morir'), ('cuidado', 'cuidar'), ('pescado', 'pescar'),
    ('medida', 'medir'), ('resultado', 'resultar'), ('ahorita', 'ahora'), ('mejor', 'bueno'), ('mejor', 'bien'),
    ('peor', 'malo'), ('peor', 'mal'), ('mayor', 'grande'), ('mayor', 'viejo'), ('nos', 'no'),
    ('derecha', 'derecho'),  # la derecha (right side) vs el derecho (a right; straight ahead)
    ('sed', 'ser'),  # homograph: la sed (thirst) vs sed (Spain-only vosotros command of ser)
}
VARIANT_TAGS = {'feminine', 'masculine', 'plural', 'participle', 'diminutive', 'comparative', 'superlative'}


def test_no_gender_number_or_participle_duplicates(plan):
    heads = [p['headword'] for p in plan]
    head_set = set(heads)
    lex = Lexicon.cached(heads)
    found = set()
    for head in heads:
        if ' ' in head:
            continue
        for lemma, _, tags in lex.forms.get(head, []):
            reflexive = head == lemma + 'se'  # checked by test_reflexive_entries_have_a_distinct_meaning
            if (lemma in head_set and lemma != head and not reflexive and VARIANT_TAGS & set(tags)
                    and 'alt-of' not in tags):
                found.add((head, lemma))
    assert found <= ALLOWED_RELATED, sorted(found - ALLOWED_RELATED)


def test_reflexive_entries_have_a_distinct_meaning(entries):
    by_head = {e['headword']: e for e in entries}
    allowed = {'llamarse', 'quedarse', 'irse'}  # be called / stay / leave: distinct from llamar, quedar, ir
    for entry in entries:
        head = entry['headword']
        if entry['pos'] == 'verb' and head.endswith('se') and head[:-2] in by_head:
            assert head in allowed, head
