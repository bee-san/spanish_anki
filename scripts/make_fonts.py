"""Prepare the bundled card fonts (SIL Open Font License 1.1).

* Literata (variable: optical size + weight) for Spanish text.
* Atkinson Hyperlegible Next (variable weight) for English text and labels.

Both are downloaded from the google/fonts repository, subset to the Latin
characters the deck uses, and written as WOFF2 files with Anki's underscore
prefix (so Anki never deletes them as unused media). Licence texts go to licenses/.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

import requests
from fontTools import subset
from fontTools.ttLib import TTFont

ROOT = Path(__file__).resolve().parents[1]
CACHE = ROOT / '.cache' / 'fonts'
OUT = ROOT / 'fonts'
LICENSES = ROOT / 'licenses'
BASE = 'https://raw.githubusercontent.com/google/fonts/main/ofl'
FONTS = {
    '_sfz-literata.woff2': ('literata', 'Literata[opsz,wght].ttf'),
    '_sfz-atkinson.woff2': ('atkinsonhyperlegiblenext', 'AtkinsonHyperlegibleNext[wght].ttf'),
}
UNICODES = ([*range(0x20, 0x7F), *range(0xA0, 0x180), 0x2010, 0x2011, 0x2013, 0x2014, 0x2018, 0x2019,
             0x201C, 0x201D, 0x2022, 0x2026, 0x2032, 0x2033, 0x2190, 0x2192, 0x2212, 0x25B8, 0x25BE, 0x2009, 0x200B])


def fetch(url: str, dest: Path) -> Path:
    if not dest.exists():
        dest.parent.mkdir(parents=True, exist_ok=True)
        response = requests.get(url, timeout=60)
        response.raise_for_status()
        dest.write_bytes(response.content)
    return dest


def main() -> None:
    OUT.mkdir(exist_ok=True)
    LICENSES.mkdir(exist_ok=True)
    report = {}
    for output, (family, filename) in FONTS.items():
        source = fetch(f'{BASE}/{family}/{filename.replace("[", "%5B").replace("]", "%5D")}', CACHE / filename)
        licence = fetch(f'{BASE}/{family}/OFL.txt', CACHE / f'{family}-OFL.txt')
        (LICENSES / f'{family}-OFL.txt').write_text(licence.read_text(encoding='utf-8'), encoding='utf-8')
        font = TTFont(str(source))
        options = subset.Options()
        options.flavor = 'woff2'
        options.layout_features = ['*']
        options.name_IDs = ['*']
        options.notdef_outline = True
        subsetter = subset.Subsetter(options)
        subsetter.populate(unicodes=UNICODES)
        subsetter.subset(font)
        destination = OUT / output
        font.flavor = 'woff2'
        font.save(str(destination))
        report[output] = {'source': f'{BASE}/{family}/{filename}', 'licence': 'SIL Open Font License 1.1',
                          'bytes': destination.stat().st_size,
                          'sha256': hashlib.sha256(destination.read_bytes()).hexdigest()}
    (OUT / 'fonts.json').write_text(json.dumps(report, indent=2) + '\n')
    print(json.dumps(report, indent=2))


if __name__ == '__main__':
    main()
