"""Language tooling: example analysis, form descriptions and pronunciation rules."""
from __future__ import annotations

import pytest

from sfz.analysis import Analyzer
from sfz.curriculum import load_plan
from sfz.lexicon import Lexicon
from sfz.pronunciation import pronunciation_tip, stress_display


@pytest.fixture(scope='module')
def tools():
    heads = [p['headword'] for p in load_plan()]
    return heads, Analyzer(Lexicon.cached(heads), {'Ana', 'Tom', 'México'})


def analyse(tools, sentence, target, span, upto=None, resolve=None):
    heads, analyzer = tools
    position = heads.index(target) + 1 if upto is None else upto
    return analyzer.analyse(sentence, target, span, set(heads[: position - 1]), resolve)


def test_inflected_target_and_description(tools):
    a = analyse(tools, 'Quiero agua, por favor.', 'querer', 'Quiero')
    target = next(t for t in a.tokens if t.status == 'target')
    assert target.lemmas == ['querer'] and target.form_description == 'yo · present'
    assert a.one_new_item


def test_reflexive_target_with_pronoun(tools):
    a = analyse(tools, 'Me llamo Jack.', 'llamarse', 'Me llamo')
    assert a.target_found and not a.new_words


def test_unknown_word_is_reported(tools):
    a = analyse(tools, 'Quiero agua y pan.', 'agua', 'agua', upto=16)
    assert 'pan' in [w.lower() for w in a.new_words]


def test_contractions_need_both_parts(tools):
    a = analyse(tools, 'Voy al centro.', 'centro', 'centro')
    assert not a.new_words
    al = next(t for t in a.tokens if t.text == 'al')
    assert al.lemmas == ['a', 'el']


def test_names_and_numbers_are_free(tools):
    a = analyse(tools, 'Ana tiene 20 años.', 'año', 'años')
    assert not a.new_words


def test_commands_are_described_as_commands(tools):
    assert next(t.form_description for t in analyse(tools, 'No te preocupes.', 'preocuparse', 'te preocupes').tokens
                if t.text == 'preocupes') == 'tú · negative command'
    assert next(t.form_description for t in analyse(tools, 'Espere aquí, por favor.', 'esperar', 'Espere').tokens
                if t.text == 'Espere') == 'usted · command'


def test_self_headword_is_not_read_as_a_variant(tools):
    a = analyse(tools, '¿Dónde está mamá?', 'mamá', 'mamá')
    assert a.target_found and not a.new_words


@pytest.mark.parametrize('word,expected', [
    ('agua', 'A·gua'), ('café', 'ca·FÉ'), ('trabajar', 'tra·ba·JAR'), ('árbol', 'ÁR·bol'),
    ('ciudad', 'ciu·DAD'), ('país', 'pa·ÍS'), ('día', 'DÍ·a'), ('ahora', 'a·HO·ra'), ('perro', 'PE·rro'),
    ('problema', 'pro·BLE·ma'), ('estación', 'es·ta·CIÓN'), ('huevo', 'HUE·vo'), ('leer', 'le·ER'),
    ('quiero', 'QUIE·ro'), ('guitarra', 'gui·TA·rra'), ('construir', 'cons·TRUIR'), ('aeropuerto', 'a·e·ro·PUER·to'),
    ('muchacho', 'mu·CHA·cho'), ('instrumento', 'ins·tru·MEN·to'), ('atlántico', 'a·TLÁN·ti·co'),
])
def test_syllables_and_stress(word, expected):
    assert stress_display(word) == expected


def test_pronunciation_tips():
    assert 'h is silent' in pronunciation_tip('hola')
    assert 'like s' in pronunciation_tip('ciudad')
    assert pronunciation_tip('ser') == ''
    assert 'j' in pronunciation_tip('mexicano')
