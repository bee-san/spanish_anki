"""Generate the word list, previews, Start Here guide, review checklist and selection record.

Everything is generated from data/vocabulary (via build/notes.json), so documentation always
matches the packages. Run after scripts/build_deck.py.

Outputs
  docs/WORDLIST.md, data/wordlist.csv           ordered word list (teaching order)
  docs/SELECTION.md                             selection record: exclusions, additions, special entries
  build/preview/Card_Preview.html               every card, searchable, phone/desktop widths, light/dark
  build/preview/Pilot_Preview.html              the 30 pilot cards
  build/preview/Start_Here.html                 the guide (from docs/START_HERE.md)
  build/preview/Language_Review.html            native-speaker review checklist with export
  build/preview/media/                          audio + fonts used by the pages
  data/review/checklist.json                    exportable review status per entry
"""
from __future__ import annotations

import csv
import html
import json
import re
import shutil
import sys
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from sfz import deck  # noqa: E402
from sfz.curriculum import ROOT, load_plan, load_vocabulary  # noqa: E402

BUILD = deck.BUILD
PREVIEW = BUILD / 'preview'
CSS = (deck.TEMPLATES / 'style.css').read_text(encoding='utf-8')
FRONT = (deck.TEMPLATES / 'front.html').read_text(encoding='utf-8')
BACK = (deck.TEMPLATES / 'back.html').read_text(encoding='utf-8')
PAGE_CSS = '''
body{margin:0;background:#e9e1d3;font-family:"SFZ Atkinson",system-ui,sans-serif;color:#2a2420}
body.dark{background:#11100e}
.toolbar{position:sticky;top:0;z-index:5;display:flex;flex-wrap:wrap;gap:10px 16px;align-items:center;padding:10px 14px;
 background:#2a2420;color:#fbf5ea;font-size:14px}
.toolbar input[type=search]{flex:1 1 220px;min-width:0;padding:8px 10px;border-radius:8px;border:0;font:inherit}
.toolbar label{display:flex;gap:6px;align-items:center;white-space:nowrap}
.toolbar select,.toolbar button{font:inherit;border-radius:8px;border:0;padding:6px 10px}
.cards{display:flex;flex-direction:column;align-items:center;gap:22px;padding:22px 10px 60px}
.pair{width:100%;max-width:var(--frame,640px);display:grid;gap:10px}
.pair.side-by-side{grid-template-columns:1fr 1fr;max-width:1240px}
.frame{border-radius:18px;overflow:hidden;box-shadow:0 2px 10px rgba(0,0,0,.12)}
.frame-label{font-size:12px;letter-spacing:.06em;text-transform:uppercase;color:#6b5f52;margin:0 0 4px 6px}
body.dark .frame-label{color:#c2b6a6}
.hide-back .back-frame{display:none}
[hidden]{display:none!important}
.count{opacity:.8}
.sfz-play{border:0;background:none;padding:0;cursor:pointer;line-height:0}
.sfz-play:focus-visible{outline:3px solid #1b6762;outline-offset:2px;border-radius:50%}
@media(max-width:900px){.pair.side-by-side{grid-template-columns:1fr}}
'''
FONT_FACE = ('@font-face{font-family:"SFZ Literata";src:url("media/_sfz-literata.woff2") format("woff2");font-weight:200 900}'
             '@font-face{font-family:"SFZ Atkinson";src:url("media/_sfz-atkinson.woff2") format("woff2");font-weight:200 800}')


def e(text) -> str:
    return html.escape(str(text or ''), quote=True)


def embedded_fonts(css: str) -> str:
    """Inline the bundled WOFF2 files so offline pages render with the deck fonts from file://."""
    import base64
    for name in deck.FONT_FILES:
        data = base64.b64encode((deck.FONTS / name).read_bytes()).decode()
        css = css.replace(f'url("{name}")', f'url("data:font/woff2;base64,{data}")')
    return css


def render_template(template: str, fields: dict, media_prefix: str = 'media/') -> str:
    """Render our Anki templates for the browser: sections, fields and [sound:] tags."""
    def section(match):
        name, body = match.group(1), match.group(2)
        return body if fields.get(name, '').strip() else ''
    out = re.sub(r'\{\{#(\w+)\}\}(.*?)\{\{/\1\}\}', section, template, flags=re.S)
    out = re.sub(r'\{\{(\w+)\}\}', lambda m: fields.get(m.group(1), ''), out)
    def sound(match):
        name = match.group(1)
        return (f'<button type="button" class="replay-button sfz-play" aria-label="Play recording">'
                '<svg viewBox="0 0 64 64" aria-hidden="true"><circle cx="32" cy="32" r="29"/>'
                '<path d="M56.502,32.301l-37.502,20.101l0.329,-40.804l37.173,20.703Z"/></svg></button>'
                f'<audio preload="none" src="{media_prefix}{e(name)}"></audio>')
    return re.sub(r'\[sound:([^\]]+)\]', sound, out)


def page(title: str, body: str, extra_css: str = '', script: str = '') -> str:
    return ('<!doctype html><html lang="en"><head><meta charset="utf-8">'
            '<meta name="viewport" content="width=device-width,initial-scale=1">'
            f'<title>{e(title)}</title><style>{embedded_fonts(CSS)}{PAGE_CSS}{extra_css}</style></head>'
            f'<body>{body}{script}</body></html>')


def preview(notes: list[dict], path: Path, title: str) -> None:
    cards = []
    for n in notes:
        fields = n['fields']
        search = ' '.join([n['headword'], n['meaning'], n['example'], n['translation'], n['id'], str(n['position'])]).lower()
        cards.append(
            f'<div class="pair" id="card-{e(n["id"])}" data-search="{e(search)}" data-stage="{e(n["tags"][0] if n["tags"] else "")}">'
            f'<div><p class="frame-label">Front · #{n["position"]}</p><div class="frame"><div class="card">{render_template(FRONT, fields)}</div></div></div>'
            f'<div class="back-frame"><p class="frame-label">Answer</p><div class="frame"><div class="card">{render_template(BACK, fields)}</div></div></div>'
            '</div>')
    toolbar = ('<div class="toolbar"><strong>' + e(title) + '</strong>'
               '<input type="search" id="search" placeholder="Search Spanish, English, #position or id" aria-label="Search cards">'
               '<label><input type="checkbox" id="answers" checked> Answers</label>'
               '<label><input type="checkbox" id="night"> Dark mode</label>'
               '<label>Width <select id="width"><option value="390">Phone 390</option><option value="320">Phone 320</option>'
               '<option value="640" selected>Tablet 640</option><option value="wide">Desktop (side by side)</option></select></label>'
               f'<span class="count" id="count" aria-live="polite">{len(notes)} cards</span></div>')
    script = '''<script>
const pairs=[...document.querySelectorAll('.pair')];
document.addEventListener('click',ev=>{const b=ev.target.closest('.sfz-play');if(!b)return;const a=b.nextElementSibling;
 document.querySelectorAll('audio').forEach(x=>{if(x!==a)x.pause()});a.currentTime=0;a.play()});
function refresh(){const q=document.querySelector('#search').value.trim().toLowerCase();let shown=0;
 pairs.forEach(p=>{const hit=!q||p.dataset.search.includes(q)||('#'+p.id.slice(9)).includes(q);p.hidden=!hit;shown+=hit});
 document.querySelector('#count').textContent=shown+' of '+pairs.length+' cards'}
document.querySelector('#search').addEventListener('input',refresh);
document.querySelector('#answers').addEventListener('change',e=>document.body.classList.toggle('hide-back',!e.target.checked));
document.querySelector('#night').addEventListener('change',e=>{document.body.classList.toggle('dark',e.target.checked);
 document.querySelectorAll('.card').forEach(c=>c.classList.toggle('nightMode',e.target.checked))});
document.querySelector('#width').addEventListener('change',e=>{const v=e.target.value;
 pairs.forEach(p=>{p.classList.toggle('side-by-side',v==='wide');p.style.setProperty('--frame',v==='wide'?'1240px':v+'px')})});
</script>'''
    path.write_text(page(title, toolbar + '<main class="cards">' + ''.join(cards) + '</main>', script=script), encoding='utf-8')


# ------------------------------------------------------------------ markdown
def inline(text: str) -> str:
    text = e(text)
    text = re.sub(r'\[([^\]]+)\]\(([^)]+)\)', lambda m: f'<a href="{m.group(2)}">{m.group(1)}</a>', text)
    text = re.sub(r'\*\*(.+?)\*\*', r'<strong>\1</strong>', text)
    text = re.sub(r'(?<!\*)\*(?!\s)(.+?)(?<!\s)\*(?!\*)', r'<em>\1</em>', text)
    return re.sub(r'`([^`]+)`', r'<code>\1</code>', text)


def image(alt: str, src: str) -> str:
    """Embed a docs/ image as a data URI so the offline guide works anywhere."""
    import base64
    path = ROOT / 'docs' / src
    data = base64.b64encode(path.read_bytes()).decode()
    return f'<img class="shot" alt="{e(alt)}" src="data:image/png;base64,{data}">'


def markdown(source: str) -> str:
    out, lines, i = [], source.splitlines(), 0
    while i < len(lines):
        line = lines[i]
        if not line.strip():
            i += 1
            continue
        if m := re.match(r'\s*!\[([^\]]*)\]\(([^)]+)\)\s*$', line):
            out.append(image(m.group(1), m.group(2)))
            i += 1
        elif m := re.match(r'(#{1,3}) (.*)', line):
            level = len(m.group(1))
            out.append(f'<h{level}>{inline(m.group(2))}</h{level}>')
            i += 1
        elif line.startswith('|'):
            rows = []
            while i < len(lines) and lines[i].startswith('|'):
                cells = [c.strip() for c in lines[i].strip().strip('|').split('|')]
                if not all(re.fullmatch(r':?-+:?', c) for c in cells):
                    rows.append(cells)
                i += 1
            head, body = rows[0], rows[1:]
            out.append('<div class="table-wrap"><table><thead><tr>' + ''.join(f'<th>{inline(c)}</th>' for c in head)
                       + '</tr></thead><tbody>' + ''.join('<tr>' + ''.join(f'<td>{inline(c)}</td>' for c in r) + '</tr>' for r in body)
                       + '</tbody></table></div>')
        elif re.match(r'(- |\d+\. )', line):
            ordered = bool(re.match(r'\d+\. ', line))
            items = []
            while i < len(lines) and (re.match(r'(- |\d+\. )', lines[i]) or (items and (
                    not lines[i].strip() and i + 1 < len(lines) and lines[i + 1].startswith('   ')
                    or lines[i].startswith('   ')))):
                if re.match(r'(- |\d+\. )', lines[i]):
                    items.append(inline(re.sub(r'^(- |\d+\. )', '', lines[i])))
                elif m := re.match(r'\s*!\[([^\]]*)\]\(([^)]+)\)\s*$', lines[i]):
                    items[-1] += image(m.group(1), m.group(2))
                elif lines[i].strip():
                    items[-1] += ' ' + inline(lines[i].strip())
                i += 1
            tag = 'ol' if ordered else 'ul'
            out.append(f'<{tag}>' + ''.join(f'<li>{x}</li>' for x in items) + f'</{tag}>')
        else:
            para = []
            while i < len(lines) and lines[i].strip() and not re.match(r'(#{1,3} |\||- |\d+\. )', lines[i]):
                para.append(lines[i])
                i += 1
            out.append(f'<p>{inline(" ".join(para))}</p>')
    return '\n'.join(out)


GUIDE_CSS = '''
.guide{max-width:820px;margin:0 auto;padding:28px 20px 60px;background:#fbf5ea;color:#2a2420;line-height:1.6;font-size:18px}
.guide h1{font-family:"SFZ Literata",serif;font-size:36px;line-height:1.15;border-top:4px solid #a3442a;padding-top:18px}
.guide h2{font-family:"SFZ Literata",serif;font-size:26px;margin-top:34px}.guide h3{font-size:20px}
.guide a{color:#1b6762}.guide code{background:#f4ecdf;padding:0 4px;border-radius:4px}
.table-wrap{overflow-x:auto}.guide table{border-collapse:collapse;width:100%;font-size:16px}
.guide td,.guide th{border-bottom:1px solid #e3d5c1;padding:8px;text-align:left;vertical-align:top}
.guide em{font-family:"SFZ Literata",serif;font-style:normal;color:#a3442a}
.guide img.shot{display:block;width:100%;max-width:340px;margin:14px auto;border-radius:16px;box-shadow:0 2px 10px rgba(0,0,0,.15)}
body.guide-body{background:#e9e1d3;margin:0}
@media(max-width:480px){.guide{padding:18px 14px 40px;font-size:17px}.guide h1{font-size:30px}}
'''


def guide() -> None:
    body = markdown((ROOT / 'docs' / 'START_HERE.md').read_text(encoding='utf-8'))
    body += ('<p><a href="Card_Preview.html">Browse every card</a> · <a href="Pilot_Preview.html">Pilot cards</a>'
             ' · <a href="Language_Review.html">Language review checklist</a></p>')
    html_page = page('Start Here · Spanish From Zero', f'<main class="guide">{body}</main>', GUIDE_CSS)
    (PREVIEW / 'Start_Here.html').write_text(html_page.replace('<body>', '<body class="guide-body">'), encoding='utf-8')


# ------------------------------------------------------------------ word list
def frequency_ranks() -> dict[str, int]:
    """Lemma rank from the candidate ranking; for headwords the ranking assigns to another lemma
    (hay → haber, nos, ti, eso…), fall back to the subtitle rank of the exact word form."""
    ranks: dict[str, int] = {}
    with (ROOT / 'data' / 'frequency' / 'lemma-candidates.tsv').open(encoding='utf-8') as handle:
        for row in csv.DictReader(handle, delimiter='\t'):
            ranks.setdefault(row['lemma'], int(row['rank']))
    forms = ROOT / '.cache' / 'sources' / 'es_50k.txt'
    if forms.exists():
        for i, line in enumerate(forms.read_text(encoding='utf-8').splitlines(), 1):
            ranks.setdefault('form:' + line.rsplit(' ', 1)[0], i)
    return ranks


def rank_of(ranks: dict, headword: str):
    base = headword[:-2] if headword.endswith('se') and ' ' not in headword else headword
    return ranks.get(headword) or ranks.get(base) or ranks.get('form:' + headword.lower()) or ''


def wordlist(notes, entries) -> None:
    by_id = {x['id']: x for x in entries}
    candidates = frequency_ranks()
    rows = []
    for n in notes:
        entry = by_id[n['id']]
        flags = []
        if entry['pos'] == 'expression':
            flags.append('expression')
        if entry['pos'] == 'verb' and entry['headword'].endswith('se'):
            flags.append('reflexive')
        base = entry['headword'][:-2] if 'reflexive' in flags else entry['headword']
        rows.append({
            'position': n['position'], 'id': n['id'], 'headword': entry['headword'], 'pos': entry['pos'],
            'gender': entry.get('gender', ''), 'display': entry.get('display', ''), 'meaning': entry['meaning'],
            'example': entry['example'], 'translation': entry['translation'], 'target_form': entry['target'],
            'frequency_rank': rank_of(candidates, entry['headword']),
            'flags': ' '.join(flags), 'example_source': entry['source'],
            'word_audio': n['audio_kind']['word'], 'sentence_audio': n['audio_kind']['sentence'],
            'one_new_item': 'yes' if n['one_new_item'] else 'no', 'tags': ' '.join(entry['tags']),
        })
    with (ROOT / 'data' / 'wordlist.csv').open('w', newline='', encoding='utf-8') as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]), lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)
    lines = ['# Word list · Spanish From Zero · 1.5K', '',
             'All entries in actual teaching order (the order new cards appear). *Rank* is the lemma\'s position in the '
             'combined subtitle + multi-source frequency ranking ([data/frequency](../data/frequency/lemma-candidates.tsv)), '
             'or the subtitle rank of the exact form when the ranking files that form under another lemma; '
             'teaching order also reflects usefulness and sentence dependencies, so it differs from corpus rank. '
             '*Audio*: H = human recording, S = labelled synthetic voice (word / sentence). '
             'A CSV version is in [data/wordlist.csv](../data/wordlist.csv).', '']
    stages = [(1, 100, 'Positions 1–100 · Introduction'), (101, 500, 'Positions 101–500 · Everyday comprehension'),
              (501, 1500, 'Positions 501–1500 · Broader recognition')]
    for start, end, title in stages:
        lines += [f'## {title}', '', '| # | Spanish | Meaning | Example | Translation | Rank | Audio |',
                  '| ---: | --- | --- | --- | --- | ---: | --- |']
        for r in rows:
            if start <= r['position'] <= end:
                head = r['display'] or r['headword']
                if r['flags']:
                    head += f" ({r['flags']})"
                audio = ('H' if r['word_audio'] == 'human' else 'S') + '/' + ('H' if r['sentence_audio'] == 'human' else 'S')
                cells = [str(r['position']), head, r['meaning'], r['example'], r['translation'], str(r['frequency_rank']), audio]
                lines.append('| ' + ' | '.join(c.replace('|', '\\|') for c in cells) + ' |')
        lines.append('')
    (ROOT / 'docs' / 'WORDLIST.md').write_text('\n'.join(lines), encoding='utf-8')


# ------------------------------------------------------------------ selection record
def selection(entries) -> None:
    plan_words = {x['headword'] for x in entries}
    exclusions = yaml.safe_load((ROOT / 'data' / 'curriculum' / 'exclusions.yaml').read_text(encoding='utf-8'))
    reasons = {}
    for reason, words in exclusions['excluded'].items():
        for word in words.split():
            reasons[word] = reason
    for variant, head in exclusions['grouped'].items():
        reasons.setdefault(variant, f'grouped under {head}')
    ranked = []
    with (ROOT / 'data' / 'frequency' / 'lemma-candidates.tsv').open(encoding='utf-8') as handle:
        for row in csv.DictReader(handle, delimiter='\t'):
            ranked.append(row)
    ranks = frequency_ranks()
    rank = {x['headword']: rank_of(ranks, x['headword']) or 10**6 for x in entries}
    top = [row for row in ranked[:2000] if row['lemma'] not in plan_words]
    lines = ['# Vocabulary selection record', '',
             'Generated from `data/curriculum/plan.tsv` (the selected, ordered headwords), '
             '`data/curriculum/exclusions.yaml` (reasons) and `data/frequency/lemma-candidates.tsv` (evidence).', '',
             '## How entries were chosen', '',
             '1. Word-form counts from FrequencyWords (OpenSubtitles 2018, es_50k) and wordfreq 3.1.1 were grouped by '
             'lemma using English Wiktionary inflection data (kaikki.org), splitting ambiguous forms by evidence.',
             '2. Candidates were ranked by the geometric mean of the two sources (per million words).',
             '3. Headwords were curated by hand: names, transcription noise, vulgarity and Spain-only words removed; '
             'forms grouped under their lemma; everyday vocabulary (food, home, body, weather, transport, days, months) '
             'added where subtitles under-represent it; Mexican/Latin American choices preferred.',
             '4. Teaching order: a curated introduction (1–100), then everyday comprehension (101–500), then broader '
             'recognition (501–1500), frequency-informed but adjusted for usefulness and sentence dependencies.', '',
             '## Counting rules', '',
             '- One entry per lexeme: plurals, gender forms and conjugations belong to their headword (*niño* covers *niña*, '
             '*querer* covers *quiero*).',
             '- Personal and neuter pronouns are separate entries by person/number (*él*, *ella*, *ellos*, *esto*, *eso*), '
             'because they are distinct, very frequent words; their gender pairs share an entry (*ellos/ellas*, *nosotros/nosotras*).',
             '- Reflexive verbs and lexicalised expressions are entries only when they carry a distinct meaning; all are '
             'listed below so the 1,500 count stays transparent.', '']
    special = [x for x in entries if x['pos'] == 'expression' or (x['pos'] == 'verb' and x['headword'].endswith('se'))]
    lines += [f'## Reflexive verbs and expressions counted as entries ({len(special)})', '',
              ', '.join(f"{x['headword']} (#{x['position']})" for x in special), '']
    additions = [x for x in entries if rank[x['headword']] > 2500 and x['pos'] != 'expression'
                 and not x['headword'].endswith('se')]
    lines += [f'## Entries outside the top 2,500 frequency candidates ({len(additions)})', '',
              'Included for everyday usefulness (topics under-represented in subtitles) or Latin American usage:', '',
              ', '.join(f"{x['headword']} (#{x['position']}, rank {rank[x['headword']] if rank[x['headword']] < 10**6 else '—'})"
                        for x in additions), '']
    grouped = {}
    for row in top:
        reason = reasons.get(row['lemma'], 'lower priority at the 1,500-entry cut-off')
        grouped.setdefault(reason, []).append(f"{row['lemma']} ({row['rank']})")
    lines += ['## Top-2,000 candidates not included, by reason', '']
    for reason, words in sorted(grouped.items(), key=lambda kv: -len(kv[1])):
        lines += [f'### {reason} ({len(words)})', '', ', '.join(words), '']
    (ROOT / 'docs' / 'SELECTION.md').write_text('\n'.join(lines), encoding='utf-8')


# ------------------------------------------------------------------ review checklist
REVIEW_CSS = '''
.review{max-width:900px;margin:0 auto;padding:20px 14px 60px}
.review h1{font-family:"SFZ Literata",serif}
.item{background:#fffdf7;border:1px solid #e3d5c1;border-radius:14px;padding:14px 16px;margin:12px 0}
.item h2{font-family:"SFZ Literata",serif;font-size:24px;margin:0}
.item .es{font-family:"SFZ Literata",serif;font-size:19px}.item .muted{color:#64574b;font-size:14px}
.item select,.item textarea{width:100%;box-sizing:border-box;margin-top:8px;padding:8px;font:inherit;border-radius:8px;border:1px solid #e3d5c1}
.item audio{height:34px;max-width:100%}
.status-approved{border-left:6px solid #1b6762}.status-flagged{border-left:6px solid #a3442a}
'''


def review_page(notes, entries) -> None:
    by_id = {x['id']: x for x in entries}
    corrections = {}
    for path in sorted((ROOT / 'data' / 'review').glob('corrections-*.yaml')):
        for item in yaml.safe_load(path.read_text(encoding='utf-8')) or []:
            corrections.setdefault(item['id'], []).append(item)
    items, data = [], []
    for n in notes:
        entry = by_id[n['id']]
        fixes = corrections.get(n['id'], [])
        data.append({'id': n['id'], 'position': n['position'], 'headword': entry['headword'], 'meaning': entry['meaning'],
                     'example': entry['example'], 'translation': entry['translation'],
                     'automated_checks': 'passed', 'ai_review_corrections': len(fixes),
                     'native_review': 'pending', 'pronunciation_review': 'pending', 'comment': ''})
        fix_html = ''.join(f'<li>{e(f["field"])}: “{e(f["before"])}” → “{e(f["after"])}” ({e(f["reason"])})</li>' for f in fixes)
        items.append(
            f'<section class="item" data-id="{e(n["id"])}" data-search="{e((entry["headword"] + " " + entry["meaning"] + " " + entry["example"] + " " + n["id"]).lower())}">'
            f'<div class="muted">#{n["position"]} · {e(n["id"])} · {e(entry["pos"])}</div>'
            f'<h2 lang="es">{e(entry.get("display") or entry["headword"])}</h2><p><strong>{e(entry["meaning"])}</strong></p>'
            f'<p class="es" lang="es">{n["fields"]["Example"]}</p><p>{e(entry["translation"])}</p>'
            f'<p class="muted">Word: {e(n["fields"]["WordAudioLabel"])}</p><audio controls preload="none" src="media/{e(n["audio"]["word"])}"></audio>'
            f'<p class="muted">Sentence: {e(n["fields"]["SentenceAudioLabel"])}</p><audio controls preload="none" src="media/{e(n["audio"]["sentence"])}"></audio>'
            f'<p class="muted">Usage: {e(entry["usage"])}</p>'
            + (f'<details><summary>{len(fixes)} logged AI-review correction(s)</summary><ul class="muted">{fix_html}</ul></details>' if fixes else '')
            + '<select class="status" aria-label="Native review status"><option value="pending">Native review: pending</option>'
              '<option value="approved">Approved</option><option value="flagged">Needs correction</option></select>'
              '<select class="pron" aria-label="Pronunciation review status"><option value="pending">Pronunciation: pending</option>'
              '<option value="approved">Recordings OK</option><option value="flagged">Recording problem</option></select>'
              '<textarea class="comment" rows="2" placeholder="Correction or note" aria-label="Review note"></textarea></section>')
    (ROOT / 'data' / 'review' / 'checklist.json').write_text(json.dumps(data, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')
    toolbar = ('<div class="toolbar"><strong>Language review</strong>'
               '<input type="search" id="search" placeholder="Search word, meaning, sentence or id" aria-label="Search entries">'
               '<select id="filter" aria-label="Filter"><option value="all">All</option><option value="pending">Pending</option>'
               '<option value="approved">Approved</option><option value="flagged">Needs correction</option></select>'
               '<button id="export">Export review (JSON)</button><span class="count" id="progress" aria-live="polite"></span></div>')
    intro = ('<main class="review"><h1>Language review checklist</h1><p>For a native speaker (ideally Mexican). For each entry, check '
             'the meaning, the example\'s naturalness, the translation, gender/articles, and listen to both recordings. '
             'Marks are saved in this browser; <strong>Export review</strong> downloads a JSON file to send back. '
             'Automated checks passed for every entry; AI-assisted drafting and an independent AI review pass are logged per entry; '
             'native and pronunciation review are <strong>pending</strong>.</p>')
    script = '<script>const originals=' + json.dumps(data, ensure_ascii=False).replace('</', '<\\/') + ''';
const key='sfz-language-review-v1';let saved={};try{saved=JSON.parse(localStorage.getItem(key)||'{}')}catch(e){}
const items=[...document.querySelectorAll('.item')];
function persist(){try{localStorage.setItem(key,JSON.stringify(saved))}catch(e){}refresh()}
function refresh(){const q=document.querySelector('#search').value.trim().toLowerCase(),f=document.querySelector('#filter').value;let a=0,fl=0;
 items.forEach(el=>{const s=el.querySelector('.status').value;a+=s==='approved';fl+=s==='flagged';
  el.className='item status-'+s;el.hidden=(q&&!el.dataset.search.includes(q))||(f!=='all'&&f!==s)});
 document.querySelector('#progress').textContent=a+' approved · '+fl+' flagged · '+items.length+' entries'}
items.forEach(el=>{const id=el.dataset.id,o=saved[id]||{};el.querySelector('.status').value=o.native_review||'pending';
 el.querySelector('.pron').value=o.pronunciation_review||'pending';el.querySelector('.comment').value=o.comment||'';
 el.addEventListener('input',()=>{saved[id]={native_review:el.querySelector('.status').value,pronunciation_review:el.querySelector('.pron').value,
 comment:el.querySelector('.comment').value,updated_at:new Date().toISOString()};persist()})});
document.querySelector('#search').addEventListener('input',refresh);document.querySelector('#filter').addEventListener('change',refresh);
document.querySelector('#export').addEventListener('click',()=>{const out={deck:'Spanish From Zero · 1.5K',exported_at:new Date().toISOString(),
 entries:originals.map(x=>({...x,...(saved[x.id]||{})}))};const url=URL.createObjectURL(new Blob([JSON.stringify(out,null,2)],{type:'application/json'}));
 const a=document.createElement('a');a.href=url;a.download='spanish-from-zero-review.json';a.click();setTimeout(()=>URL.revokeObjectURL(url),1000)});
refresh();</script>'''
    (PREVIEW / 'Language_Review.html').write_text(page('Language review · Spanish From Zero', toolbar + intro + ''.join(items) + '</main>',
                                                       REVIEW_CSS, script), encoding='utf-8')


def main() -> None:
    notes = json.loads((BUILD / 'notes.json').read_text(encoding='utf-8'))
    entries = load_vocabulary()[: len(notes)]
    PREVIEW.mkdir(parents=True, exist_ok=True)
    media_dir = PREVIEW / 'media'
    media_dir.mkdir(exist_ok=True)
    for n in notes:
        for name in n['audio'].values():
            if name and not (media_dir / name).exists():
                shutil.copyfile(deck.MEDIA / name, media_dir / name)
    for font in deck.FONT_FILES:
        shutil.copyfile(deck.FONTS / font, media_dir / font)
    referenced = {name for n in notes for name in n['audio'].values() if name} | set(deck.FONT_FILES)
    for stale in [p for p in media_dir.iterdir() if p.name not in referenced]:
        stale.unlink()
    preview(notes, PREVIEW / 'Card_Preview.html', 'Spanish From Zero · all cards')
    preview(notes[: deck.PILOT_SIZE], PREVIEW / 'Pilot_Preview.html', 'Spanish From Zero · pilot (30 cards)')
    guide()
    wordlist(notes, entries)
    selection(load_vocabulary())
    review_page(notes, entries)
    print(json.dumps({'preview_cards': len(notes), 'wordlist_rows': len(notes)}))


if __name__ == '__main__':
    main()
