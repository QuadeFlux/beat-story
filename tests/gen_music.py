"""Original synthetic test music for Beat Story 3.0 (no samples, no third-party material).

  python gen_music.py <out_dir>
writes stress-*.wav (hard cases for the analyzer) and paper-rain-92.wav (the Test C track).
"""
import sys
import wave
from pathlib import Path

import numpy as np

SR = 44100
rng = np.random.default_rng(7)


def env(n, a=.002, d=.2):
    t = np.arange(n) / SR
    return np.minimum(1, t / a) * np.exp(-t / d)


def kick(n=int(.45 * SR)):
    t = np.arange(n) / SR
    f = 50 + 110 * np.exp(-t / .045)
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * env(n, .001, .16)


def snare(n=int(.3 * SR)):
    t = np.arange(n) / SR
    noise = rng.standard_normal(n)
    noise = np.diff(np.r_[0, noise]) * .5
    return (noise * env(n, .001, .09) + .5 * np.sin(2 * np.pi * 190 * t) * env(n, .001, .05)) * .8


def hat(n=int(.08 * SR), dec=.025):
    x = rng.standard_normal(n)
    x = np.diff(np.r_[0, np.diff(np.r_[0, x])])
    return x * env(n, .0005, dec) * .18


def tone(freq, dur, kind='saw', dec=None, amp=.2):
    n = int(dur * SR)
    t = np.arange(n) / SR
    if kind == 'saw':
        x = sum(np.sin(2 * np.pi * freq * k * t) / k for k in range(1, 9))
    elif kind == 'pluck':
        x = sum(np.sin(2 * np.pi * freq * k * t) * .6 ** k for k in range(1, 6))
    else:
        x = np.sin(2 * np.pi * freq * t)
    e = np.minimum(1, t / .01) * (np.exp(-t / dec) if dec else np.minimum(1, (dur - t) / .08))
    return x * e * amp


def pad(freqs, dur, amp=.06):
    n = int(dur * SR)
    t = np.arange(n) / SR
    x = sum(np.sin(2 * np.pi * f * d * t) for f in freqs for d in (1, 1.004, .996))
    e = np.minimum(1, t / .6) * np.minimum(1, (dur - t) / .6)
    return x * e * amp / len(freqs)


def put(buf, x, t):
    i = int(round(t * SR))
    if i >= len(buf):
        return
    j = min(len(buf), i + len(x))
    buf[i:j] += x[:j - i]


def write(path, x):
    x = x / max(1e-9, np.abs(x).max()) * .89
    st = np.stack([x, x], axis=1)
    with wave.open(str(path), 'wb') as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes((st * 32767).astype('<i2').tobytes())


def drums(buf, times, swing=0., hats=True, period=None):
    for k, t in enumerate(times):
        put(buf, kick() if k % 2 == 0 else snare(), t)
        if hats and period:
            put(buf, hat(), t)
            put(buf, hat() * .7, t + period * (.5 + swing))


# ---------------------------------------------------------------- stress set
def stress(out):
    D = 40
    cases = {}
    # 1 accelerando 90 -> 140 BPM
    b = np.zeros(D * SR); t, k = .5, 0
    while t < D - .5:
        bpm = 90 + 50 * t / D
        put(b, kick() if k % 2 == 0 else snare(), t); put(b, hat(), t + 30 / bpm)
        t += 60 / bpm; k += 1
    cases['ramp-90-140'] = b
    # 2 rubato around 100 BPM (+-30 %)
    b = np.zeros(D * SR); t, k = .5, 0
    while t < D - .5:
        put(b, tone(220 * 2 ** (rng.integers(0, 12) / 12), .5, 'pluck', .25, .4), t)
        if k % 4 == 0:
            put(b, kick() * .6, t)
        t += .6 * rng.uniform(.7, 1.3); k += 1
    cases['rubato'] = b
    # 3 swing 100 BPM
    b = np.zeros(D * SR); p = .6
    drums(b, np.arange(.5, D - .5, p), swing=.17, period=p)
    cases['swing-100'] = b
    # 4 syncopated offbeats 110 BPM (accents between the beats, weak downbeats)
    b = np.zeros(D * SR); p = 60 / 110
    for t in np.arange(.5, D - .5, p):
        put(b, kick() * .35, t); put(b, snare() * .9 + 0, t + p / 2)
        put(b, tone(330, .15, 'pluck', .06, .3), t + p / 2)
    cases['offbeat-110'] = b
    # 5 half-time feel: hats in 16ths at 140, snare every 2nd beat at 70
    b = np.zeros(D * SR); p = 60 / 140
    for k, t in enumerate(np.arange(.5, D - .5, p / 2)):
        put(b, hat(dec=.015), t)
        if k % 8 == 0:
            put(b, kick(), t)
        if k % 8 == 4:
            put(b, snare(), t)
    cases['halftime-70-140'] = b
    # 6 pad only
    b = np.zeros(D * SR)
    for i, ch in enumerate(([220, 277, 330], [196, 247, 294], [175, 220, 262], [196, 247, 294])):
        put(b, pad(ch, 10.6), i * 10)
    cases['pad-only'] = b
    # 7 sparse piano
    b = np.zeros(D * SR); t = 1
    while t < D - 2:
        put(b, tone(262 * 2 ** (rng.integers(-5, 8) / 12), 2.5, 'pluck', .8, .35), t)
        t += rng.uniform(1.5, 4)
    cases['sparse-piano'] = b
    # 8 waltz 3/4 at 150 BPM (strong 1)
    b = np.zeros(D * SR); p = .4
    for k, t in enumerate(np.arange(.5, D - .5, p)):
        put(b, kick() if k % 3 == 0 else tone(392, .2, 'pluck', .08, .25), t)
    cases['waltz-150'] = b
    # 9 groove with 2 s silences
    b = np.zeros(D * SR); p = .5
    for t in np.arange(.5, D - .5, p):
        if not (12 <= t < 14 or 26 <= t < 28):
            put(b, kick(), t); put(b, hat(), t + p / 2)
    cases['gaps-120'] = b
    for name, x in cases.items():
        write(out / f'stress-{name}.wav', x + rng.standard_normal(len(x)) * 1e-4)


# ---------------------------------------------------------------- Test C track: "Paper Rain" 92 BPM, swung, with a stop and a drop
def paper_rain(out):
    bpm = 92; p = 60 / bpm; bar = 4 * p
    sections = [('intro', 4), ('groove', 8), ('build', 4), ('stop', 1), ('drop', 8), ('outro', 2)]
    total = sum(n for _, n in sections) * bar + 2
    b = np.zeros(int(total * SR))
    chords = ([220, 262, 330], [175, 220, 262], [196, 247, 294], [165, 208, 247])
    roots = (55, 43.65, 49, 41.2)
    t0 = 0.
    for name, nbars in sections:
        for i in range(nbars):
            t = t0 + i * bar
            ch = chords[i % 4]
            if name != 'stop':
                put(b, pad(ch, bar + .5, .05 if name != 'drop' else .07), t)
            if name in ('groove', 'build', 'drop'):
                for k in range(4):
                    bt = t + k * p
                    put(b, kick() * (1 if k in (0, 2) else .0), bt)
                    if k in (1, 3):
                        put(b, snare() * (1.1 if name == 'drop' else .9), bt)
                    put(b, hat() * (1.3 if name == 'drop' else 1), bt)
                    put(b, hat() * .8, bt + p * .66)              # swung 8th
                    put(b, tone(roots[i % 4] * 2, p * .9, 'saw', .18, .16 if name == 'drop' else .12), bt)
            if name == 'build':                                    # snare roll speeding up into the stop
                div = (2, 4, 8, 16)[i]
                for k in range(4 * div // 2):
                    put(b, snare() * (.25 + .5 * k / (4 * div / 2)), t + k * bar / (4 * div / 2))
            if name == 'drop':
                put(b, kick() * 1.4, t)
                for k in range(8):
                    put(b, tone(ch[k % 3] * 2, p * .45, 'pluck', .12, .12), t + k * p / 2)
            if name == 'intro':
                for k in range(4):
                    put(b, tone(ch[k % 3] * 2, p * .9, 'pluck', .3, .1), t + k * p)
            if name == 'outro':
                put(b, tone(ch[0] * 2, bar, 'pluck', .9, .12), t)
        if name == 'stop':                                          # near silence: one riser
            n = int(bar * .9 * SR)
            r = rng.standard_normal(n) * np.linspace(0, .05, n)
            put(b, r, t0 + bar * .05)
        t0 += nbars * bar
    write(out / 'paper-rain-92.wav', b)
    edges, t = [], 0
    for name, n in sections:
        edges.append((name, round(t, 3)))
        t += n * bar
    print('paper-rain-92: %.1f s, %d BPM, bar %.3f s, sections %s' % (total, bpm, bar, edges))


if __name__ == '__main__':
    o = Path(sys.argv[1])
    o.mkdir(parents=True, exist_ok=True)
    stress(o)
    paper_rain(o)
