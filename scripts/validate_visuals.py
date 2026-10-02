"""Browser validation of the rendered cards, guide and review checklist (headless Chromium).

Checks every card at 320 px, 390 px and desktop widths in light and dark mode: bundled
fonts load, no horizontal overflow, answer hierarchy present, details expand. Plays
representative human and synthetic recordings through real <audio> elements, exercises
the review checklist (status persistence and JSON export), checks WCAG contrast of the
palette, and saves screenshots to docs/images/.

Usage: CHROMIUM_PATH=/path/to/chrome python scripts/validate_visuals.py
"""
from __future__ import annotations

import json
import os
import re
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
BUILD = ROOT / 'build'
PREVIEW = BUILD / 'preview'
IMAGES = ROOT / 'docs' / 'images'
CSS = (ROOT / 'templates' / 'style.css').read_text(encoding='utf-8')


def luminance(hex_colour: str) -> float:
    hex_colour = hex_colour.lstrip('#')
    channels = [int(hex_colour[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    linear = [c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in channels]
    return 0.2126 * linear[0] + 0.7152 * linear[1] + 0.0722 * linear[2]


def contrast(a: str, b: str) -> float:
    la, lb = sorted((luminance(a), luminance(b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)


def palette(block: str) -> dict:
    return dict(re.findall(r'--([\w-]+):\s*(#[0-9a-fA-F]{6})', block))


def contrast_report() -> dict:
    light = palette(CSS[CSS.index('.card {'):CSS.index('.card.nightMode')])
    dark = palette(CSS[CSS.index('.card.nightMode'):CSS.index('.sfz {')])
    pairs = [('ink', 'paper', 4.5), ('muted', 'paper', 4.5), ('ink', 'surface', 4.5), ('muted', 'surface', 4.5),
             ('terracotta', 'paper', 4.5), ('teal', 'paper', 4.5), ('teal', 'surface', 4.5), ('ink', 'hl-bg', 4.5),
             ('ink', 'panel', 4.5), ('muted', 'panel', 4.5), ('terracotta', 'surface', 4.5), ('surface', 'teal', 3.0)]
    report = {}
    for name, colours in (('light', light), ('dark', dark)):
        rows = {}
        for fg, bg, minimum in pairs:
            ratio = round(contrast(colours[fg], colours[bg]), 2)
            rows[f'{fg} on {bg}'] = ratio
            assert ratio >= minimum, f'{name}: {fg} on {bg} contrast {ratio} < {minimum}'
        report[name] = rows
    return report


def main() -> None:
    IMAGES.mkdir(parents=True, exist_ok=True)
    notes = json.loads((BUILD / 'notes.json').read_text(encoding='utf-8'))
    total = len(notes)
    report = {'contrast_wcag': contrast_report(), 'actual_mobile_clients_tested': False}
    errors = []
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=os.environ.get('CHROMIUM_PATH') or None, headless=True,
                                     args=['--autoplay-policy=no-user-gesture-required'])
        context = browser.new_context(accept_downloads=True, device_scale_factor=2)
        page = context.new_page()
        page.on('pageerror', lambda err: errors.append(str(err)))
        page.goto((PREVIEW / 'Card_Preview.html').as_uri())
        page.evaluate('document.fonts.ready')
        assert page.locator('.pair').count() == total
        layouts = []
        for width, label in ((320, '320'), (390, '390'), (1280, 'wide')):
            page.set_viewport_size({'width': width, 'height': 900})
            page.locator('#width').select_option('wide' if label == 'wide' else label)
            for dark in (False, True):
                page.locator('#night').set_checked(dark)
                page.evaluate('document.fonts.ready')
                fonts = page.evaluate('''async () => { const out = [];
                    for (const f of ["SFZ Literata", "SFZ Atkinson"]) {
                      const loaded = await document.fonts.load('24px "' + f + '"', 'Ñañá');
                      out.push(loaded.length > 0 && document.fonts.check('24px "' + f + '"', 'Ñañá')); }
                    return out; }''')
                assert all(fonts), ('fonts not loaded', width, dark)
                overflow = page.evaluate('''() => [...document.querySelectorAll('.frame .card')]
                    .filter(el => el.scrollWidth > el.clientWidth + 1).map(el => el.closest('.pair').id)''')
                assert not overflow, (width, dark, overflow[:10])
                assert page.evaluate('document.documentElement.scrollWidth <= window.innerWidth + 1'), ('page overflow', width)
                missing = page.evaluate('''() => [...document.querySelectorAll('.pair')].filter(p =>
                    !p.querySelector('.sfz-front .sfz-target') || !p.querySelector('.sfz-front .sfz-hl') ||
                    !p.querySelector('.sfz-meaning') || p.querySelectorAll('.back-frame .sfz-audio audio').length !== 2 ||
                    p.querySelectorAll('.back-frame .sfz-audio .sfz-play').length !== 2 || p.querySelector('.sfz-front audio') ||
                    !p.querySelector('#answer')).map(p => p.id)''')
                assert not missing, ('missing card parts', missing[:10])
                night = page.locator('.card.nightMode').count()
                assert night == (2 * total if dark else 0)
                layouts.append({'width': width, 'mode': 'dark' if dark else 'light', 'cards': total,
                                'horizontal_overflow': 0, 'fonts_loaded': True})
        report['layouts'] = layouts
        page.locator('#night').set_checked(False)
        # Search and answer toggle.
        page.locator('#search').fill('agua')
        visible = page.locator('.pair:visible').count()
        assert 1 <= visible < total
        page.locator('#search').fill('')
        page.locator('#answers').set_checked(False)
        assert not page.locator('.back-frame').first.is_visible()
        page.locator('#answers').set_checked(True)
        report['preview_controls'] = {'search': True, 'answer_toggle': True, 'night_toggle': True}
        # Expanded details fit on a narrow screen.
        page.set_viewport_size({'width': 320, 'height': 900})
        page.locator('#width').select_option('320')
        page.evaluate("document.querySelectorAll('details').forEach(d => d.open = true)")
        overflow = page.evaluate('''() => [...document.querySelectorAll('.frame .card')]
            .filter(el => el.scrollWidth > el.clientWidth + 1).length''')
        assert overflow == 0
        report['expanded_details_overflow_320'] = 0
        longest = max(notes, key=lambda n: len(n['headword']))
        page.locator(f'[id="card-{longest["id"]}"]').screenshot(path=str(IMAGES / 'narrow-320-long-word.png'))
        report['longest_headword_checked'] = longest['headword']
        page.evaluate("document.querySelectorAll('details').forEach(d => d.open = false)")
        # Screenshots.
        page.add_style_tag(content='.toolbar{display:none}.frame-label{display:none}')

        def set_width(value):
            page.locator('#width').evaluate('(el, v) => { el.value = v; el.dispatchEvent(new Event("change")); }', value)
        page.set_viewport_size({'width': 390, 'height': 900})
        set_width('390')
        pick = lambda pos: next(n['id'] for n in notes if n['position'] == pos)  # noqa: E731
        shots = {'front-phone.png': (pick(min(17, total)), '.frame >> nth=0'),
                 'answer-phone.png': (pick(min(17, total)), '.back-frame .frame')}
        for name, (cid, selector) in shots.items():
            page.locator(f'[id="card-{cid}"] {selector}').screenshot(path=str(IMAGES / name))
        page.locator('#night').evaluate('(el) => { el.checked = true; el.dispatchEvent(new Event("change")); }')
        page.locator(f'[id="card-{pick(min(15, total))}"] .back-frame .frame').screenshot(path=str(IMAGES / 'answer-phone-dark.png'))
        page.locator('#night').evaluate('(el) => { el.checked = false; el.dispatchEvent(new Event("change")); }')
        noun = next((n for n in notes if n['pos'] == 'noun' and n['position'] > 100), notes[14])
        page.locator(f'[id="card-{noun["id"]}"] .back-frame details').evaluate('d => d.open = true')
        page.locator(f'[id="card-{noun["id"]}"] .back-frame .frame').screenshot(path=str(IMAGES / 'answer-details-phone.png'))
        page.set_viewport_size({'width': 1280, 'height': 1000})
        set_width('wide')
        page.locator(f'[id="card-{pick(min(28, total))}"]').screenshot(path=str(IMAGES / 'desktop-front-and-answer.png'))
        report['screenshots'] = sorted(p.name for p in IMAGES.glob('*.png'))
        # Real playback of human and synthetic recordings.
        played = []
        wanted = []
        for kind in ('human', 'synthetic'):
            for role in ('word', 'sentence'):
                n = next((n for n in notes if n['audio_kind'][role] == kind), None)
                if n:
                    wanted.append((n['id'], role, kind))
        for cid, role, kind in wanted:
            index = 0 if role == 'word' else 1
            result = page.locator(f'[id="card-{cid}"] .back-frame .sfz-audio audio').nth(index).evaluate(
                '''async el => { el.muted = true; el.load(); await el.play(); await new Promise(r => setTimeout(r, 400));
                   const s = {duration: el.duration, played: el.currentTime, error: el.error ? el.error.message : null};
                   el.pause(); return s; }''')
            assert result['duration'] > 0 and result['played'] > 0 and not result['error'], (cid, role, result)
            played.append({'card': cid, 'role': role, 'kind': kind, **result})
        report['browser_audio_playback'] = played
        # Review checklist: persistence and export.
        page.set_viewport_size({'width': 390, 'height': 900})
        page.goto((PREVIEW / 'Language_Review.html').as_uri())
        assert page.locator('.item').count() == total
        page.locator('#search').fill(notes[0]['headword'])
        assert page.locator('.item:visible').count() >= 1
        item = page.locator(f'[data-id="{notes[0]["id"]}"]')
        item.locator('.status').select_option('flagged')
        item.locator('.comment').fill('Validation-only note')
        page.reload()
        item = page.locator(f'[data-id="{notes[0]["id"]}"]')
        assert item.locator('.comment').input_value() == 'Validation-only note'
        with page.expect_download() as download:
            page.locator('#export').click()
        exported = json.loads(Path(download.value.path()).read_text(encoding='utf-8'))
        chosen = next(x for x in exported['entries'] if x['id'] == notes[0]['id'])
        assert chosen['native_review'] == 'flagged' and chosen['comment'] == 'Validation-only note'
        page.evaluate('localStorage.clear()')
        report['review_checklist'] = {'entries': total, 'search': True, 'persistence': True, 'json_export': True}
        page.screenshot(path=str(IMAGES / 'language-review-phone.png'))
        # Guide.
        for width in (320, 1280):
            page.set_viewport_size({'width': width, 'height': 900})
            page.goto((PREVIEW / 'Start_Here.html').as_uri())
            assert page.evaluate('document.documentElement.scrollWidth <= window.innerWidth + 1'), width
        page.set_viewport_size({'width': 390, 'height': 900})
        page.goto((PREVIEW / 'Start_Here.html').as_uri())
        page.screenshot(path=str(IMAGES / 'start-here-phone.png'))
        report['guide'] = {'phone_and_desktop_no_overflow': True}
        # Native Anki render (HTML produced by Anki's own template engine).
        native = PREVIEW / 'Native_Anki_Render.html'
        if native.exists():
            page.goto(native.as_uri())
            page.evaluate('document.fonts.ready')
            assert '[anki:play' not in page.locator('body').inner_text()
            count = page.locator('.native-card').count()
            assert count > 0
            page.locator('.native-card').first.screenshot(path=str(IMAGES / 'native-anki-render.png'))
            report['native_anki_render_cards'] = count
        assert not errors, errors
        report['browser_script_errors'] = []
        browser.close()
    (BUILD / 'visual-validation.json').write_text(json.dumps(report, indent=2) + '\n')
    print(json.dumps(report, indent=2))


if __name__ == '__main__':
    sys.exit(main())
