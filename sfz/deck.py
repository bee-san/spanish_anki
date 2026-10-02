"""Build the Spanish From Zero Anki packages from the canonical vocabulary."""
from __future__ import annotations

import html
import json
import re
from pathlib import Path

import genanki

from .analysis import Analyzer
from .curriculum import ROOT, load_plan, load_vocabulary
from .lexicon import Lexicon
from .pronunciation import pronunciation_tip
from .text import lower, nfc

BUILD = ROOT / 'build'
MEDIA = ROOT / 'media'
FONTS = ROOT / 'fonts'
TEMPLATES = ROOT / 'templates'
MANIFEST = ROOT / 'data' / 'media-manifest.json'

DECK_ID = 2051493107
MODEL_ID = 2051493108
CONFIG_ID = 2051493109
DECK_NAME = 'Spanish From Zero · 1.5K'
MODEL_NAME = 'Spanish From Zero · Recognition'
PRESET_NAME = 'Spanish From Zero · 3 a day'
GUID_NAMESPACE = 'spanish-from-zero'
PILOT_SIZE = 30
FONT_FILES = ['_sfz-literata.woff2', '_sfz-atkinson.woff2']
FIELDS = ['ID', 'Position', 'Target', 'Meaning', 'Display', 'Grammar', 'Example', 'Translation', 'TargetForm',
          'AlsoNew', 'Usage', 'FalseFriend', 'Forms', 'More', 'Region', 'Pronunciation', 'WordAudio',
          'SentenceAudio', 'WordAudioLabel', 'SentenceAudioLabel', 'Credits']
GENDER_LABELS = {
    'm': 'masculine noun', 'f': 'feminine noun', 'el-f': 'feminine noun · el in the singular',
    'm/f': 'noun · masculine and feminine forms', 'common': 'noun · same form for both genders',
}
STAGES = [(100, 'stage::1-introduction'), (500, 'stage::2-everyday'), (1500, 'stage::3-broader')]


def e(text) -> str:
    return html.escape(str(text or ''), quote=True)


def stage_tag(position: int) -> str:
    return next(tag for upto, tag in STAGES if position <= upto)


def highlight(example: str, target: str) -> str:
    example, target = nfc(example), nfc(target)
    i = example.find(target)
    if i < 0:
        raise ValueError(f'target {target!r} not in {example!r}')
    return e(example[:i]) + '<span class="sfz-hl">' + e(target) + '</span>' + e(example[i + len(target):])


def grammar_label(entry: dict) -> str:
    pos = entry['pos']
    if pos == 'noun':
        return GENDER_LABELS[entry['gender']]
    if pos == 'verb':
        return 'reflexive verb' if entry['headword'].endswith('se') and ' ' not in entry['headword'] else 'verb'
    return pos


class Builder:
    def __init__(self):
        self.plan = load_plan()
        self.entries = load_vocabulary()
        self.headwords = [p['headword'] for p in self.plan]
        self.lex = Lexicon.cached(self.headwords)
        names = set((ROOT / 'data' / 'reference' / 'names.txt').read_text(encoding='utf-8').split())
        self.analyzer = Analyzer(self.lex, names)
        records = json.loads(MANIFEST.read_text(encoding='utf-8')) if MANIFEST.exists() else []
        self.audio = {(r['entry_id'], r['role']): r for r in records}
        from . import tatoeba
        self.tatoeba = tatoeba.load()

    # ------------------------------------------------------------ preparation
    def prepare(self) -> list[dict]:
        positions = [entry['position'] for entry in self.entries]
        if positions != list(range(1, len(positions) + 1)):
            raise ValueError('vocabulary positions must be contiguous from 1')
        seen_forms: set[str] = set()
        prepared = []
        for entry in self.entries:
            position = entry['position']
            if entry['headword'] != self.headwords[position - 1]:
                raise ValueError(f'position {position}: headword differs from plan')
            known = set(self.headwords[: position - 1])
            analysis = self.analyzer.analyse(entry['example'], entry['headword'], entry['target'], known,
                                             entry.get('resolve'))
            notes = {lower(k): v for k, v in (entry.get('form_notes') or {}).items()}
            extra = {lower(k): v for k, v in (entry.get('extra') or {}).items()}
            target_desc, also_new, forms_here = self._forms(entry, analysis, seen_forms, notes, extra)
            seen_forms |= forms_here
            seen_forms.add(lower(entry['headword']))
            prepared.append(self._fields(entry, analysis, target_desc, also_new))
        return prepared

    def _forms(self, entry, analysis, seen, notes, extra):
        headword = lower(entry['headword'])
        target_tokens = [t for t in analysis.tokens if t.status == 'target']
        target_text = lower(entry['target'])
        target_desc = ''
        if ' ' not in entry['headword'] and target_text != headword:
            described = next((t for t in target_tokens if t.form_description or lower(t.text) in notes), None)
            note = notes.get(target_text) or (notes.get(lower(described.text)) if described else None)
            if note:
                target_desc = f'<b>{e(entry["target"])}</b> → {e(entry["headword"])} · {e(note)}'
            elif described is not None and described.form_description:
                target_desc = f'<b>{e(entry["target"])}</b> → {e(entry["headword"])} · {e(described.form_description)}'
            elif target_tokens:
                target_desc = f'<b>{e(entry["target"])}</b> → {e(entry["headword"])}'
        also = []
        forms_here = set()
        for token in analysis.tokens:
            form = lower(token.text)
            forms_here.add(form)
            if token.status in ('target', 'exempt'):
                continue
            if token.status == 'new':
                gloss = extra.get(form, '')
                also.append(f'<b>{e(token.text)}</b> = {e(gloss)}' if gloss else f'<b>{e(token.text)}</b>')
                continue
            if form in seen or not token.lemmas or form == lower(token.lemmas[0]):
                continue
            lemma = token.lemmas[0] if len(token.lemmas) == 1 else ' + '.join(token.lemmas)
            if ' ' in lemma and '+' not in lemma:
                continue  # part of a known multiword expression
            description = notes.get(form) or token.form_description
            also.append(f'<b>{e(token.text)}</b> → {e(lemma)}' + (f' · {e(description)}' if description else ''))
        also_html = ('<span class="sfz-note-label">Also new here</span> ' + ' · '.join(also)) if also else ''
        return target_desc, also_html, forms_here

    def _credits(self, entry) -> str:
        parts = []
        source = str(entry['source'])
        m = re.search(r'tatoeba:(\d+)', source)
        if m:
            sentence = self.tatoeba.get(int(m.group(1)))
            owner = f' by {e(sentence.owner)}' if sentence and sentence.owner else ''
            verb = 'adapted from' if source.startswith('adapted') else 'from'
            parts.append(f'Example {verb} <a href="https://tatoeba.org/en/sentences/show/{m.group(1)}">Tatoeba #{m.group(1)}</a>{owner} (CC BY 2.0 FR).')
        else:
            parts.append('Example written for this deck.')
        m = re.search(r'tatoeba:(\d+)', str(entry['translation_source']))
        if m:
            owner = ''
            sid = re.search(r'tatoeba:(\d+)', source)
            if sid and self.tatoeba.get(int(sid.group(1))):
                owner = next((f' by {e(o)}' for i, _, o in self.tatoeba[int(sid.group(1))].translations
                              if i == int(m.group(1)) and o), '')
            verb = 'adapted from' if str(entry['translation_source']).startswith('adapted') else 'from'
            parts.append(f'Translation {verb} <a href="https://tatoeba.org/en/sentences/show/{m.group(1)}">Tatoeba #{m.group(1)}</a>{owner}.')
        for role, name in (('word', 'Word audio'), ('sentence', 'Sentence audio')):
            record = self.audio.get((entry['id'], role))
            if not record:
                continue
            if record['kind'] == 'human':
                link = f'<a href="{e(record["source_url"])}">{e(record["provider"])}</a>'
                parts.append(f'{name}: {e(record["speaker"])} ({e(record["region"])}), {link}, {e(record["licence"])}.')
            else:
                parts.append(f'{name}: synthetic, Microsoft Edge neural voice {e(record["speaker"])}.')
        return ' '.join(parts)

    def _fields(self, entry, analysis, target_desc, also_new) -> dict:
        word = self.audio.get((entry['id'], 'word'))
        sentence = self.audio.get((entry['id'], 'sentence'))
        noun = entry['pos'] == 'noun'
        fields = {
            'ID': entry['id'],
            'Position': str(entry['position']),
            'Target': e(entry['headword']),
            'Meaning': e(entry['meaning']),
            'Display': e(entry.get('display', '')) if noun else '',
            'Grammar': e(grammar_label(entry)),
            'Example': highlight(entry['example'], entry['target']),
            'Translation': e(entry['translation']),
            'TargetForm': target_desc,
            'AlsoNew': also_new,
            'Usage': e(entry['usage']),
            'FalseFriend': e(entry.get('false_friend', '')),
            'Forms': e(entry.get('forms', '')),
            'More': e(entry.get('more', '')),
            'Region': e(entry.get('region', '')),
            'Pronunciation': e(pronunciation_tip(entry['headword'])),
            'WordAudio': f'[sound:{word["filename"]}]' if word else '',
            'SentenceAudio': f'[sound:{sentence["filename"]}]' if sentence else '',
            'WordAudioLabel': e(word['label']) if word else '',
            'SentenceAudioLabel': e(sentence['label']) if sentence else '',
            'Credits': self._credits(entry),
        }
        tags = [stage_tag(entry['position']), 'pos::' + entry['pos']] + ['topic::' + t for t in entry['tags']]
        if entry['headword'].endswith('se') and entry['pos'] == 'verb':
            tags.append('reflexive')
        return {'entry': entry, 'fields': fields, 'tags': sorted(set(tags)),
                'one_new_item': not analysis.new_words, 'new_words': analysis.new_words,
                'audio': {'word': word, 'sentence': sentence}}


# ---------------------------------------------------------------- packaging
def model() -> genanki.Model:
    return genanki.Model(
        MODEL_ID, MODEL_NAME, fields=[{'name': f} for f in FIELDS],
        templates=[{'name': 'Recognition', 'qfmt': (TEMPLATES / 'front.html').read_text(encoding='utf-8'),
                    'afmt': (TEMPLATES / 'back.html').read_text(encoding='utf-8')}],
        css=(TEMPLATES / 'style.css').read_text(encoding='utf-8'), sort_field_index=1)


class StudyDeck(genanki.Deck):
    """genanki deck that also writes the dedicated three-a-day preset."""

    def to_json(self):
        return {**super().to_json(), 'conf': CONFIG_ID}

    def write_to_db(self, cursor, timestamp, id_gen):
        super().write_to_db(cursor, timestamp, id_gen)
        configs = json.loads(cursor.execute('SELECT dconf FROM col').fetchone()[0])
        config = json.loads(json.dumps(configs['1']))
        config.update(id=CONFIG_ID, name=PRESET_NAME, newMix=1, newGatherPriority=1, newSortOrder=1,
                      desiredRetention=0.9, mod=int(timestamp), usn=-1)
        config['new'].update(perDay=3, order=1, delays=[1.0, 10.0])
        config['rev']['perDay'] = 9999
        configs[str(CONFIG_ID)] = config
        cursor.execute('UPDATE col SET dconf = ?', (json.dumps(configs),))


def write_package(prepared: list[dict], output: Path) -> list[str]:
    deck = StudyDeck(DECK_ID, DECK_NAME)
    deck.description = ('A curated, frequency-informed Spanish recognition deck for complete beginners: '
                        'Mexican pronunciation, broadly Latin American vocabulary, English explanations. '
                        'Start with 3 new cards a day, reviews first. See the Start Here guide.')
    note_model = model()
    media_files = set()
    for item in prepared:
        fields = item['fields']
        note = genanki.Note(model=note_model, fields=[fields[f] for f in FIELDS],
                            guid=genanki.guid_for(GUID_NAMESPACE, fields['ID']), tags=item['tags'],
                            due=int(fields['Position']))
        deck.add_note(note)
        for role in ('word', 'sentence'):
            record = item['audio'][role]
            if record:
                media_files.add(str(MEDIA / record['filename']))
    media_files.update(str(FONTS / name) for name in FONT_FILES)
    package = genanki.Package(deck)
    package.media_files = sorted(media_files)
    output.parent.mkdir(parents=True, exist_ok=True)
    package.write_to_file(str(output))
    return sorted(media_files)
