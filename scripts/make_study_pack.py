"""Bundle the downloadable study pack and the original-media archive, with checksums.

Outputs (build/):
  Spanish_From_Zero_Study_Pack.zip   packages, Start Here, previews, review checklist, word list,
                                     docs, media manifest, licences, SHA256SUMS
  Spanish_From_Zero_Media_Originals.zip   unprocessed source audio (provenance)
  SHA256SUMS                          checksums of every release asset
"""
from __future__ import annotations

import hashlib
import json
import sys
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from sfz import deck  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
BUILD = deck.BUILD
PREVIEW = BUILD / 'preview'
PACK = BUILD / 'Spanish_From_Zero_Study_Pack.zip'
ORIGINALS = BUILD / 'Spanish_From_Zero_Media_Originals.zip'
PACKAGES = [BUILD / 'Spanish_From_Zero_1.5K.apkg', BUILD / 'Spanish_From_Zero_Pilot.apkg']


def sha(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open('rb') as handle:
        for block in iter(lambda: handle.read(1 << 20), b''):
            digest.update(block)
    return digest.hexdigest()


def main() -> None:
    package_sums = ''.join(f'{sha(p)}  {p.name}\n' for p in PACKAGES)
    with zipfile.ZipFile(PACK, 'w', compression=zipfile.ZIP_DEFLATED) as z:
        for package in PACKAGES:
            z.write(package, package.name)
        for page in ('Start_Here.html', 'Card_Preview.html', 'Pilot_Preview.html', 'Language_Review.html',
                     'Native_Anki_Render.html'):
            if (PREVIEW / page).exists():
                z.write(PREVIEW / page, page)
        for media in sorted((PREVIEW / 'media').iterdir()):
            z.write(media, f'media/{media.name}', compress_type=zipfile.ZIP_STORED)
        for doc in ['README.md', 'SOURCES.md', *[str(p.relative_to(ROOT)) for p in sorted((ROOT / 'docs').glob('*.md'))]]:
            z.write(ROOT / doc, f'docs/{Path(doc).name}' if doc.startswith('docs/') else doc)
        for image in sorted((ROOT / 'docs' / 'images').glob('*.png')):
            z.write(image, f'docs/images/{image.name}')
        for data in ('data/wordlist.csv', 'data/media-manifest.json', 'data/review/checklist.json',
                     'data/review/spot-check-50.yaml', 'data/curriculum/retired-ids.yaml'):
            z.write(ROOT / data, data)
        for licence in sorted((ROOT / 'licenses').iterdir()):
            z.write(licence, f'licenses/{licence.name}')
        for report in sorted((ROOT / 'reports').glob('*')):
            z.write(report, f'reports/{report.name}')
        if (BUILD / 'asr-report.json').exists():
            z.write(BUILD / 'asr-report.json', 'reports/asr-report-full.json')
        z.writestr('SHA256SUMS', package_sums)
    with zipfile.ZipFile(PACK) as z:
        assert z.testzip() is None
    originals = ROOT / '.cache' / 'media' / 'originals'
    manifest = json.loads((ROOT / 'data' / 'media-manifest.json').read_text(encoding='utf-8'))
    wanted = {r['original_sha256'] for r in manifest}
    with zipfile.ZipFile(ORIGINALS, 'w', compression=zipfile.ZIP_STORED) as z:
        for path in sorted(originals.rglob('*')):
            if path.is_file() and sha(path) in wanted:
                z.write(path, str(path.relative_to(originals)))
        z.writestr('README.txt', 'Unprocessed source audio for Spanish From Zero · 1.5K. Each file is listed in '
                                 'data/media-manifest.json by original_sha256, with its source, speaker, licence and '
                                 'the processing applied.\n')
    with zipfile.ZipFile(ORIGINALS) as z:
        assert z.testzip() is None
    assets = [*PACKAGES, PACK, ORIGINALS]
    (BUILD / 'SHA256SUMS').write_text(''.join(f'{sha(p)}  {p.name}\n' for p in assets))
    print(json.dumps({p.name: p.stat().st_size for p in assets}, indent=2))


if __name__ == '__main__':
    main()
