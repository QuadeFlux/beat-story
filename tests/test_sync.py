"""Regression checks for engine/sync.py (ported from Music Sync 0.1 test_sync.py by Codex).

  python tests/test_sync.py [chaikovsky.flac]
Synthetic signals and the original Paper Rain track are generated in a temp folder; a local copy of
Chaikovsky (not distributed) adds the real-song checks.
"""
import json
import sys
import tempfile
import wave
from pathlib import Path

import numpy as np

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / '.claude' / 'skills' / 'beat-story' / 'engine'))
import sync  # noqa: E402

DESK = [('open', 0, 'action'), ('clock', .105, 'detail'), ('one', .21, 'impact'), ('two', .365, 'impact'),
        ('three', .47, 'impact'), ('done', .55, 'action'), ('wait', .66, 'hold'), ('reveal', .78, 'impact'),
        ('extra', .835, 'impact'), ('again', .94, 'impact')]


def specs(**over):
    return [dict(dict(id=i, pos=p, role=r, min=.18, lead=0, lag=0), **over) for i, p, r in DESK]


def write(p, x):
    with wave.open(str(p), 'wb') as f:
        f.setparams((1, 2, 16000, 0, 'NONE', 'NONE'))
        f.writeframes((np.clip(x, -.99, .99) * 32767).astype('<i2').tobytes())


def make(times, n=16):
    x = np.zeros(n * 16000)
    u = np.arange(3600) / 16000
    for i, t in enumerate(times):
        a = round(t * 16000)
        buf = np.sin(2 * np.pi * 100 * u) * np.exp(-30 * u) * (.64 if i % 4 == 0 else .35)
        x[a:a + len(u)] += buf[:len(x[a:a + len(u)])]
    return x


def rejected(fn):
    try:
        fn()
    except sync.SyncError:
        return
    raise AssertionError('expected SyncError')


def run(chai=None, rain=None):
    with tempfile.TemporaryDirectory() as tmp:
        sync.CACHE = Path(tmp) / 'cache'
        p = Path(tmp) / 'test.wav'

        def analyze(x):
            write(p, x)
            return sync.analyze(p)

        fps, N = 30, 360
        for bpm in (72, 84, 96, 120, 132, 150, 165):
            times = np.arange(.31, 15.75, 60 / bpm)
            d = analyze(make(times))
            rate = sync.pulse(d, 0, 16)
            print(f'{bpm:4d} BPM -> {rate["bpm"] if rate else None}  ticks {len(d["ticks"])}  tier {sync.tier(d)[0]}')
            assert rate and abs(rate['bpm'] - bpm) < 1
            assert max(min(abs(d['ticks'] / 200 - t)) for t in times) < .015
            r = sync.plan(d, specs(), N, fps, 'reveal', .78)
            fr = [r['frames'][i] for i, *_ in DESK]
            assert len(r['rows']) == 10 and all(a < b for a, b in zip(fr, fr[1:]))
            assert r['frames']['reveal'] == round((r['seg']['anchor'] - r['seg']['start']) * fps)
        rejected(lambda: sync.plan(analyze(np.zeros(256000)), specs(), N, fps, 'reveal', .78))
        tone = analyze(.18 * np.sin(2 * np.pi * 440 * np.arange(256000) / 16000))
        assert sync.pulse(tone, 0, 16) is None and sync.tier(tone)[0] in 'CD'
        few = analyze(make([1.2, 4.13, 10.7, 14.3]))
        assert not sync.pulse(few, 0, 16)
        r = sync.plan(few, specs(), N, fps, 'reveal', .78, anchor_at=10.7, start=1.5)
        assert r['frames']['reveal'] == 276 and 'grid' not in [x['basis'] for x in r['rows']]
        rejected(lambda: sync.plan(few, specs(), N, fps, 'reveal', .78, anchor_at=10, start=9))
        rejected(lambda: sync.plan(few, specs(), 19 * fps, fps, 'reveal', .78))
        rejected(lambda: sync.plan(few, specs(min=4), N, fps, 'reveal', .78, anchor_at=10.7, start=1.5))
        for f in (24, 30, 60):
            r = sync.plan(few, specs(), 12 * f, f, 'reveal', .78, anchor_at=10.7, start=1.5)
            assert abs(r['frames']['reveal'] / f - 9.2) <= .5 / f + 1e-9
        sync.CACHE = Path(tmp) / 'cache2'
        assert not sync.features(p)[1] and sync.features(p)[1]
        write(p, make([1.23, 7.4]))
        assert not sync.features(p)[1]
        print('synthetic: PASS')

        if chai:
            d = sync.analyze(chai)
            assert abs(d['pulse']['bpm'] - 132) < .3
            # few hits before the payoff: the biggest entrance (91.634 s, 13.7 s without drums before it)
            short = [dict(id=i, pos=p, role=r, min=.18, lead=0, lag=0) for i, p, r in
                     (('open', 0, 'action'), ('try', .22, 'action'), ('hold', .52, 'hold'), ('turn', .64, 'motion'),
                      ('reveal', .72, 'impact'), ('react', .84, 'action'), ('black', .96, 'cut'))]
            r = sync.plan(d, short, 12 * fps, fps, 'reveal', .72)
            assert abs(r['seg']['anchor'] - 91.634) < .02, r['seg']
            # many impacts before the payoff: an entrance with real onsets before it (48.0 s), and say why
            r = sync.plan(d, specs(), N, fps, 'reveal', .78)
            assert abs(r['seg']['anchor'] - 48.0) < .02 and '91.64' in r['warnings'][0], (r['seg'], r['warnings'])
            r = sync.plan(d, specs(), N, fps, 'reveal', .78, anchor_at=91.634, bpm=132)
            assert r['seg']['quality'] == 'given' and r['frames']['reveal'] == round((91.634 - r['seg']['start']) * fps)
            st = [t for t, _ in sync.stops(d)]
            assert all(min(abs(np.array(st) - t)) < .1 for t in (7.21, 14.48, 21.75, 29.02)), st
            print(f'chaikovsky: PASS (BPM {d["pulse"]["bpm"]}; auto climax 91.64 s for a short story, 48.0 s for a hit-heavy one)')
        if rain:
            d = sync.analyze(rain)
            assert sync.tier(d)[0] == 'A' and abs(d['pulse']['bpm'] - 92) < .5
            r = sync.plan(d, specs(), 16 * fps, fps, 'reveal', .74)
            assert abs(r['seg']['anchor'] - 44.348) < .1, r['seg']
            print(f'paper-rain: PASS (BPM {d["pulse"]["bpm"]}, auto climax {r["seg"]["anchor"]:.3f} s)')
    print('PASS')


if __name__ == '__main__':
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import gen_music  # noqa: E402
    with tempfile.TemporaryDirectory() as music:
        gen_music.paper_rain(Path(music))
        run(sys.argv[1] if len(sys.argv) > 1 else None, Path(music) / 'paper-rain-92.wav')
