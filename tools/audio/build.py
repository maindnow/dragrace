#!/usr/bin/env python3
"""Render the SFX into public/assets/audio and write manifest.json.

usage: python3 tools/audio/build.py [sfx|music] [name ...]      (needs numpy, scipy, ffmpeg; default: sfx)
`music` renders the old numpy tracks and OVERWRITES the shipped ACE-Step tracks (see acestep/README.md).
Deterministic: every item has its own random seed. Entries of kinds that are not rebuilt are kept.
"""
import json
import sys
import zlib
from pathlib import Path

import numpy as np

import dsp
import music
import sfx

OUT = Path(__file__).resolve().parents[2] / 'public' / 'assets' / 'audio'
PAD = 0.5  # seconds of periodic extension on both ends: codec priming cannot break the loop


def seed(name):
    r = np.random.default_rng(zlib.crc32(name.encode()))
    for mod in (dsp, sfx, music):
        mod.RNG = r


def main():
    args = sys.argv[1:]
    what = args[0] if args else 'sfx'
    only = set(args[1:])
    path = OUT / 'manifest.json'
    manifest = json.loads(path.read_text()) if path.exists() else {}
    manifest.setdefault('music', {})
    manifest.setdefault('sfx', {})

    if what == 'sfx':
        for name, (_, variants, _, _) in sfx.SFX.items():
            files = []
            for v in range(variants):
                f = f'sfx/{name}_{v}.ogg'
                files.append(f)
                if only and name not in only:
                    continue
                seed(f'{name}{v}')
                dsp.encode(sfx.render(name, v), OUT / f, 96)
            manifest['sfx'][name] = files
            print('sfx', name, sum((OUT / f).stat().st_size for f in files), 'B')

    if what == 'music':
        for name, (kind, build) in music.TRACKS.items():
            f = f'music/{name}.ogg'
            if only and name not in only:
                continue
            seed(name)
            x = build()
            p = dsp.n_of(PAD)
            size = dsp.encode(np.concatenate([x[-p:], x, x[:p]]), OUT / f, 112)
            entry = {'file': f, 'loopStart': PAD, 'loopEnd': round(PAD + len(x) / dsp.SR, 6)}
            entries = [e for e in manifest['music'].get(kind, []) if (e if isinstance(e, str) else e['file']) != f]
            manifest['music'][kind] = sorted(entries + [entry], key=lambda e: e if isinstance(e, str) else e['file'])
            y = dsp.decode(OUT / f)
            print(f'music {name}: {len(x) / dsp.SR:.1f} s, {size / 1e6:.2f} MB, {dsp.lufs(y):.1f} LUFS, '
                  f'peak {20 * np.log10(np.abs(y).max()):.1f} dBFS')

    OUT.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(manifest, indent=1) + '\n')
    total = sum(p.stat().st_size for p in OUT.rglob('*') if p.is_file())
    print(f'total {total / 1e6:.2f} MB')


if __name__ == '__main__':
    main()
