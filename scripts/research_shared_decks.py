"""Research helper: render the AnkiWeb shared-deck pages named in the README.

AnkiWeb pages need JavaScript, so the page is rendered once in headless Chromium and
its visible text, sample-image URLs and download link (if any) are saved to
`.cache/research/`. Only two pages are loaded; nothing is redistributed.
"""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / '.cache' / 'research'
DECKS = {'spanish-top-5000': 241428882, 'spanish-sentences': 1169967797}


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    chrome = os.environ.get('CHROMIUM_PATH')
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=chrome, headless=True)
        page = browser.new_page()
        for slug, deck_id in DECKS.items():
            url = f'https://ankiweb.net/shared/info/{deck_id}'
            page.goto(url, timeout=60000, wait_until='networkidle')
            text = page.locator('body').inner_text(timeout=30000)
            images = page.eval_on_selector_all('img', 'els => els.map(e => e.src)')
            links = page.eval_on_selector_all('a', 'els => els.map(e => [e.innerText.trim(), e.href])')
            page.screenshot(path=str(OUT / f'{slug}.png'), full_page=True)
            record = {'url': url, 'text': text, 'images': images, 'links': links}
            (OUT / f'{slug}.json').write_text(json.dumps(record, ensure_ascii=False, indent=2))
            print(f'== {slug}\n{text[:3000]}\n', file=sys.stdout)
        browser.close()


if __name__ == '__main__':
    main()
