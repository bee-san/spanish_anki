"""Show Tatoeba sentences by id: text, owner, English translations (with ids), audio.

Usage: python tools/tatoeba_show.py 1502706 382058 ...
       python tools/tatoeba_show.py --find "texto exacto"
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from sfz import tatoeba  # noqa: E402
from sfz.text import nfc  # noqa: E402


def show(sentence) -> None:
    audio = '; '.join(f"audio {a['audio_id']} by {a['user']} ({a['license'] or 'no licence'})" for a in sentence.audio)
    print(f'tatoeba:{sentence.id} [{sentence.owner}] {sentence.text}  {audio}')
    for eid, text, owner in sentence.translations:
        print(f'    eng:{eid} [{owner}] {text}')
    if sentence.tags:
        print('    tags:', ', '.join(sorted(sentence.tags)))


def main() -> None:
    corpus = tatoeba.load()
    args = sys.argv[1:]
    if args and args[0] == '--find':
        wanted = {nfc(a) for a in args[1:]}
        for sentence in corpus.values():
            if nfc(sentence.text) in wanted:
                show(sentence)
        return
    for arg in args:
        sid = int(arg.split(':')[-1])
        if sid in corpus:
            show(corpus[sid])
        else:
            print(f'tatoeba:{sid} not found')


if __name__ == '__main__':
    main()
