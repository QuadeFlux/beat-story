"""Music sync: one cached analysis per song (pulse, accents, stops) and the cue scheduler.

Derived from Beat Story Music Sync 0.1 (Codex): the feature extraction, accent ranking, pulse estimate and the
dynamic-programming placement are kept. Changed on integration: cues come from film.json (no 2.1.6 cue sheet),
there is one analyzer and one cache for the song, Foley levels stay in audio.py (measured on the real mix),
the payoff is chosen by trying the strongest accents and keeping the one the whole cue list fits best, and
cues may be pinned (frame / at / beat) next to scheduled ones (pos + role).
"""
import hashlib
import math
import os
import subprocess as sp
import tempfile
from pathlib import Path

import numpy as np

SR, HOP, RATE = 16000, 80, 200          # analysis: 16 kHz mono, 5 ms hops
REV = 'bs3.0-1'                        # bump when features change: invalidates cached analyses
CACHE = Path(__file__).resolve().parent.parent / 'cache'
ROLES = ('action', 'impact', 'detail', 'cut', 'hold', 'motion')


class SyncError(Exception):
    pass


def need(ok, msg):
    if not ok:
        raise SyncError(msg)


# ---------------------------------------------------------------- analysis (cached)
def song_key(path):
    h = hashlib.sha256(REV.encode())
    with open(path, 'rb') as f:
        for chunk in iter(lambda: f.read(1 << 20), b''):
            h.update(chunk)
    return h.hexdigest()[:20]


def features(path):
    path = Path(path)
    need(path.is_file(), f'找不到音频：{path}')
    key = song_key(path)
    CACHE.mkdir(exist_ok=True)
    dst = CACHE / f'sync-{key}.npz'
    if dst.is_file():
        with np.load(dst, allow_pickle=False) as z:
            return dict(z), True
    r = sp.run(['ffmpeg', '-v', 'error', '-nostdin', '-xerror', '-i', str(path.resolve()), '-map', '0:a:0', '-t', '901',
                '-ac', '1', '-ar', str(SR), '-f', 'f32le', '-'], capture_output=True)
    need(r.returncode == 0, '无法解码音频：' + r.stderr.decode('utf8', 'replace').strip()[-300:])
    x = np.frombuffer(r.stdout, '<f4')
    need(2 * SR <= len(x) <= 900 * SR and np.isfinite(x).all(), '音频要在 2–900 秒之间')
    n = len(x) // HOP
    power = np.mean(x[:n * HOP].reshape(n, HOP).astype(float) ** 2, axis=1)
    ref = np.sqrt(max(np.quantile(power, .98), max(power) * .001, 1e-12))
    sig = np.pad(x / ref, (256, 256))
    frames = np.lib.stride_tricks.sliding_window_view(sig, 512)[::HOP][:n]
    window = np.hanning(512)
    flux = np.zeros((n, 3))
    for i in range(0, n, 800):
        z = np.abs(np.fft.rfft(frames[max(0, i - 2):i + 800] * window, axis=1))
        d = np.maximum(0, np.diff(np.log1p(z * .07), axis=0))
        if i:
            d = d[1:]
        j = max(1, i)
        for k, (lo, hi) in enumerate(((1, 7), (7, 65), (65, 251))):   # < 220 Hz, 220 Hz–2 kHz, > 2 kHz
            flux[j:j + len(d), k] = d[:, lo:hi].mean(axis=1)
    out = dict(power=power, flux=flux, duration=np.array(len(x) / SR))
    with tempfile.NamedTemporaryFile(dir=CACHE, delete=False, suffix='.npz') as tmp:
        np.savez(tmp, **out)
    os.replace(tmp.name, dst)
    return out, False


def spans(mask):
    return np.flatnonzero(np.diff(np.r_[0, mask, 0])).reshape(-1, 2)


def detect(data):
    power, flux = data['power'], data['flux']
    n = len(power)
    cs = np.r_[0, power.cumsum()]

    def db(i, j):
        i, j = np.clip(i, 0, n), np.clip(j, 0, n)
        return 10 * np.log10(1e-12 + np.maximum(0, cs[j] - cs[i]) / np.maximum(1, j - i))
    ix = np.arange(n)
    level = db(ix - 5, ix + 5)
    loud = np.percentile(level, 95)
    threshold = max(-68, loud - 34)
    gaps = [(round(i / RATE, 3), round(j / RATE, 3)) for i, j in spans(level < threshold) if j - i >= 50]
    scale = np.maximum(.001, np.quantile(flux, .993, axis=0))
    bands = flux / scale
    curve = np.convolve(bands @ np.array([.33, .40, .27]), [.22, .56, .22], 'same')
    base = np.convolve(curve, np.ones(51) / 51, 'same')
    sal = np.maximum(0, curve - 1.2 * base)
    idx = np.where((sal[1:-1] > sal[:-2]) & (sal[1:-1] >= sal[2:]))[0] + 1
    idx = idx[(sal[idx] > max(.045, np.percentile(sal, 99) * .12)) & (level[idx] > threshold) & (idx > 4)]
    used = np.zeros(n, bool)
    picks = []
    for j in idx[np.argsort(-sal[idx])]:
        if not used[j]:
            picks.append(int(j))
            used[max(0, j - 13):j + 14] = True
    picks = np.array(sorted(picks), dtype=int)
    ticks = np.minimum(n - 1, picks + 1)          # positive spectral change leads the waveform centre slightly
    strength = np.minimum(1, sal[picks] / max(.1, np.quantile(sal[picks], .96) if len(picks) else 1))
    rises = db(ticks, ticks + 320) - db(ticks - 320, ticks)
    lc = np.r_[0, level.cumsum()]

    def mdb(i, j):   # mean of dB (not of power): a short near-silence counts, as a listener hears a stop
        i, j = np.clip(i, 0, n), np.clip(j, 0, n)
        return (lc[j] - lc[i]) / np.maximum(1, j - i)
    stop1 = mdb(ix - 200, ix) - mdb(ix, ix + 200)
    falls = np.maximum(db(ix - 85, ix) - db(ix, ix + 85), stop1 - 1.5)   # 0.4 s or 1 s contraction
    accents = []
    for k, t in enumerate(ticks):
        if t < 90 or t > n - 65:
            continue
        sustain = db(t + 40, t + 220) - loud      # prefer sustained entrances over an isolated loud hit
        local = db(t, t + 40) - db(t - 40, t)
        score = min(14, rises[k]) * .82 + np.clip(local, -6, 12) * .18 + strength[k] * 1.8 + min(0, sustain + 2) * .7
        accents.append((float(score), int(t), round(float(rises[k]), 2)))
    ranked = []
    for row in sorted(accents, reverse=True):
        if all(abs(row[1] - j) > RATE * 1.6 for _, j, _ in ranked):
            ranked.append(row)
        if len(ranked) >= 24:
            break
    punch = flux[picks].sum(axis=1) if len(picks) else np.zeros(0)   # absolute onset size: strength alone is relative to the song
    d = dict(dur=float(data['duration']), level=level, threshold=threshold, gaps=gaps, ticks=ticks, strength=strength, stop1=stop1, punch=punch,
             bands=bands[picks], rises=rises, falls=falls, ranked=ranked, sal=sal)
    d['pulse'] = pulse(d, 0, d['dur'])
    return d


def pulse(d, lo, hi):
    """Repeat period from onset autocorrelation; None when the evidence is too thin (never forces a beat)."""
    a, b = max(0, int(lo * RATE)), min(len(d['sal']), int(hi * RATE))
    x = d['sal'][a:b].copy()
    mask = (d['ticks'] >= a) & (d['ticks'] < b)
    hits = d['ticks'][mask] - a
    if len(hits) < 6 or len(x) < RATE * 3:
        return None
    x = np.minimum(x, 2 * np.quantile(x, .995) + .01)
    x = np.convolve(x, [.1, .2, .4, .2, .1], 'same')
    x -= x.mean()
    size = 1 << (2 * len(x) - 1).bit_length()
    ac = np.fft.irfft(abs(np.fft.rfft(x, size)) ** 2, size)[:640]
    ac /= max(1e-9, ac[0])
    steps = np.arange(60, 186, .1)

    def corr(m):
        lag = steps * m
        return np.maximum.reduce([np.interp(lag + i, np.arange(len(ac)), ac, right=0) - abs(i) * .015 for i in (-1, 0, 1)])
    score = corr(1) + .44 * corr(2) + .26 * corr(3) + .14 * corr(4) + .08 * corr(.5)
    score *= 1 - .18 * np.abs(np.log2(steps / 108))
    j = score.argmax()
    half = int(np.argmin(abs(steps - steps[j] / 2)))   # fast regular pulse: do not count only alternate attacks
    if steps[j] >= 120 and corr(1)[half] > .68 and score[half] > .88 * score[j]:
        j = half
    period = steps[j]
    if score[j] < .19:
        return None
    ratios, weights = [], []
    for k in range(1, 9):
        mid = round(k * period)
        if mid + 5 >= len(ac):
            break
        q = mid + int(np.argmax(ac[mid - 4:mid + 5])) - 4
        if ac[q] > .085:
            ratios.append(q / k)
            weights.append(ac[q] * k)
    if ratios:
        period = np.average(ratios, weights=weights)
    phases = np.arange(round(period))
    hist = np.zeros(len(phases))
    np.add.at(hist, np.rint(hits / period * len(phases)).astype(int) % len(phases), d['strength'][mask])
    distance = np.minimum(phases, len(phases) - phases)
    phase = int(np.argmax(np.fft.irfft(np.fft.rfft(hist) * np.fft.rfft(np.exp(-.5 * (distance / 4) ** 2)), len(hist))))
    fit = np.abs((hits - phase + period / 2) % period - period / 2) < 7
    support = len(np.unique(np.round((hits[fit] - phase) / period))) / max(1, len(x) / period)
    if support < .32:
        return None
    return dict(bpm=round(float(12000 / period), 2), support=round(min(1, float(support)), 2),
                phase=round((phase + a) / RATE, 4), quality='stable' if score[j] > .34 and support > .62 else 'weak')


def analyze(path):
    data, cached = features(path)
    d = detect(data)
    d['cached'], d['name'] = cached, Path(path).name
    return d


# ---------------------------------------------------------------- summary for `bs.py music` / `new --music`
def sections(d, min_db=4.0):
    """Level jumps (1 s before vs after), for matching a hand-verified preset map."""
    lv = 10 ** (d['level'] / 10)
    n2 = len(lv) // 2
    db = 10 * np.log10(lv[:n2 * 2].reshape(n2, 2).mean(axis=1) + 1e-12)   # 100 Hz
    n = len(db)
    out = []
    if n <= 200:
        return out
    c = np.concatenate([[0], np.cumsum(db)])
    t = np.arange(100, n - 100)
    jump = (c[t + 100] - c[t]) / 100 - (c[t] - c[t - 100]) / 100
    for sign, kind in ((1, 'lift'), (-1, 'drop')):
        picked = []
        for i in np.argsort(-sign * jump):
            if sign * jump[i] < min_db:
                break
            if all(abs(t[i] - q) >= 300 for q in picked):
                picked.append(int(t[i]))
        for q in picked:
            out.append([round(q * .01, 2), kind, round(float(jump[q - 100]), 1)])
    return sorted(out)


def stops(d, k=8):
    """Where the music empties out, away from the song's ends: 1 s contractions first (a held stop), then short ones."""
    keep = []
    for arr, thr, bias in ((d['stop1'], 3.5, 10), (d['falls'], 3.5, 0)):
        out = []
        for i, j in spans(arr > thr):
            q = int(i + arr[i:j].argmax())
            if RATE <= q < len(arr) - 3 * RATE:
                out.append((float(arr[q]) + bias, q / RATE))
        for v, t in sorted(out, reverse=True):
            if all(abs(t - u) > 1.0 for _, u in keep):
                keep.append((v, t))
    return sorted((round(t, 2), round(v % 10 if v >= 10 else v, 1)) for v, t in keep[:k])


def density(d, t0, t1):
    ts = d['ticks'] / RATE
    return float(((ts >= t0) & (ts < t1)).sum()) / max(.1, t1 - t0)


SOFT = .15   # q90 of onset size below this: sustained/pad-like material (calibrated on synthetic tests only)


def soft(d):
    return not len(d['punch']) or float(np.quantile(d['punch'], .9)) < SOFT


def tier(d):
    p = d['pulse']
    rate = len(d['ticks']) / max(1, d['dur'])
    if soft(d):
        return 'D', '起音很软（持续音色、铺底为主）：自动落点只作参考 → 请用户给高潮秒数（music.anchor.at），其余按剧情时间'
    if p and p['quality'] == 'stable':
        return 'A', f"稳定节拍约 {p['bpm']:g} BPM（支持度 {p['support']}）"
    if p:
        return 'B', f"节拍偏弱约 {p['bpm']:g} BPM（只作参考，推算的拍要试听）"
    if rate >= .5 and d['ranked']:
        return 'C', '没有稳定节拍（自由速度/变速/稀疏律动）：只用实测起音和剧情时间，不推算网格'
    return 'D', '起音很少：自动选点不可靠 → 请用户指定高潮秒数（music.anchor.at），其余按剧情时间'


def preset_match(d, preset):
    ref = preset.get('sections', [])
    mine = sections(d)
    devs = []
    for t, kind, _ in ref:
        near = [s[0] for s in mine if s[1] == kind and abs(s[0] - t) < .5]
        devs.append(min((abs(s - t) for s in near), default=None))
    hit = [v for v in devs if v is not None]
    dd = abs(d['dur'] - preset.get('duration', d['dur']))
    return len(hit) >= .8 * len(ref) and max(hit, default=9) <= .05 and dd < .2


def summary(path, presets=()):
    """≤ 10 lines."""
    d = analyze(path)
    t, txt = tier(d)
    L = [f"音乐：{d['name']}  {d['dur']:.2f} s  {len(d['ticks'])} 个起音{'（缓存）' if d['cached'] else ''}",
         f"卡点等级 {t}：{txt}"]
    avg = len(d['ticks']) / max(1, d['dur'])
    rows = []
    for score, k, rise in d['ranked'][:10]:
        s = k / RATE
        if s < 3 or s > d['dur'] - 3:
            continue
        pre = density(d, s - 4, s) / max(.01, avg)
        rows.append(f"{s:.2f}s {rise:+.1f}dB{'（前 4 s 起音稀疏）' if pre < .45 else '（前面密）' if pre > 1.3 else ''}")
    if rows:
        L.append('高潮候选（原曲秒 能量跳升）：' + '  '.join(rows[:6]))
    falls = stops(d)
    if falls:
        L.append('收住点（音乐突然变空，适合停顿、抬头）：' + '  '.join(f'{s:.2f}s' for s, _ in falls))
    if d['gaps']:
        L.append('静音段：' + '  '.join(f'{a:.2f}–{b:.2f}s' for a, b in d['gaps'][:4]))
    for p in presets:
        if preset_match(d, p):
            L.append(f"已识别参考曲 {p['name']}：{p.get('verified', '')}")
    L.append('排拍：cue 写 pos（0–1 进度）+ role，build 自动对到音乐上；music.anchor 不写 at 就从上面的候选里自动挑。')
    return L[:10]


# ---------------------------------------------------------------- scheduling
def audible(d, t):
    a = round(t * RATE)
    return d['level'][a:a + 20].max() > d['threshold']


def candidates(d, dur, ratio, start=None, k=6):
    """Payoff accents that can sit near `ratio` of the film; strongest first, ≥ 1.6 s apart."""
    last = d['dur'] - dur
    need(last >= 0, f"音乐只有 {d['dur']:.1f} s，比片长 {dur:.1f} s 短 → 缩短 music.seconds（默认不循环、不拼接）")
    lim = min(.13, ratio * .6, (1 - ratio) * .65)
    out = []
    pool = list(d['ranked']) + [(float(w) - 20, int(t), 0) for t, w in zip(d['ticks'], d['strength'])]
    for score, t, rise in pool:
        v = t / RATE
        s = start if start is not None else min(last, max(0, v - ratio * dur))
        pen = abs((v - s) / dur - ratio)
        if pen > lim or not s <= v < s + dur:
            continue
        out.append((score - 32 * pen - (0 if audible(d, s) else 7), v, rise))
    out.sort(reverse=True)
    picked = []
    for row in out:
        if all(abs(row[1] - p[1]) > 1.6 for p in picked):
            picked.append(row)
        if len(picked) >= k:
            break
    return picked


def window(d, dur, ratio, anchor, start=None, bpm=None):
    """Music window and beat grid for a payoff at source second `anchor`."""
    last = d['dur'] - dur
    need(last >= 0, f"音乐只有 {d['dur']:.1f} s，比片长 {dur:.1f} s 短 → 缩短 music.seconds（默认不循环、不拼接）")
    need(start is None or 0 <= start <= last, f'music.start 要在 0–{last:.2f} s 之间（后面要留够片长）')
    need(0 <= anchor < d['dur'], f"music.anchor.at 超出音乐 0–{d['dur']:.1f} s")
    seed = min(last, max(0, anchor - ratio * dur)) if start is None else start
    local = pulse(d, seed - 5, seed + dur + 5)
    glob = d['pulse']
    quality, use = None, None
    if bpm:
        period, phase, quality = 60 / bpm, anchor, 'given'
    else:
        if local and local['quality'] == 'stable':
            use, quality = local, 'stable'
        elif glob and glob['quality'] == 'stable' and local and abs(glob['bpm'] / local['bpm'] - 1) < .035:
            use, quality = glob, 'borrowed'
        period = 60 / use['bpm'] if use else None
        phase = (local or use)['phase'] if use else None
        if period and abs(((anchor - phase + period / 2) % period) - period / 2) < .065:
            phase = anchor
    if start is None:
        shift = round(ratio * dur / period) * period if period else ratio * dur
        if abs(shift - ratio * dur) > .06 * dur:
            shift = ratio * dur
        start = min(last, max(0, anchor - shift))
        if not audible(d, start):
            steps = np.arange(0, min(.11 * dur, 1.6), .025)
            ok = [start + sg * dt for dt in steps for sg in (1, -1) if 0 <= start + sg * dt <= last and audible(d, start + sg * dt)]
            if ok:
                start = ok[0]
    start = round(float(start), 6)
    need(start <= anchor < start + dur, f'高潮 {anchor:.2f} s 不在选段 {start:.2f}–{start + dur:.2f} s 内 → 改 music.start 或 anchor')
    return dict(start=start, anchor=float(anchor), period=period, phase=phase, quality=quality,
                local_bpm=local['bpm'] if local else None)


def place(d, seg, cues, N, fps, anchor_id, ratio):
    """Dynamic programming over candidate frames. cues: dicts with id and either `frame` (pinned) or `pos`, plus
    role, min (s), window (s), lead/lag (frames of Foley before/after the cue). Returns frames, rows, fit, counts."""
    s, anchor, period = seg['start'], seg['anchor'], seg['period']
    dur = N / fps
    af = round((anchor - s) * fps)
    need(0 < af < N, f'高潮落在第 {af} 帧，太靠边 → 调整 anchor 的 pos 或 music.start')
    ts = d['ticks'] / RATE
    sub = np.flatnonzero((ts >= s) & (ts < s + dur))
    grid = []
    if period:
        ph = seg['phase']
        grid = np.arange(ph + math.ceil((s - ph) / period) * period, s + dur, period)

    def target(c):
        return c['frame'] if 'frame' in c else float(np.interp(c['pos'], [0, ratio, 1], [0, af, N]))
    order = sorted(range(len(cues)), key=lambda i: (target(cues[i]), i))
    tables = []
    for j in order:
        c = cues[j]
        tgt = target(c)
        options = {}
        if 'frame' in c:
            need(0 <= c['frame'] < N, f"cue {c['id']}：在第 {c['frame']} 帧，超出成片 0..{N - 1}")
            options[c['frame']] = (0., s + c['frame'] / fps, c.get('basis', 'fixed'))
            gap = 0
        else:
            role = c.get('role', 'action')
            gap = max(1, math.ceil(float(c.get('min', .18)) * fps))
            span = round(float(c.get('window', min(.85, dur * .07))) * fps)
            lo = max(0, round(tgt) - span, c.get('lead', 0))
            hi = min(N - 1, round(tgt) + span, N - 1 - c.get('lag', 0))

            def propose(time, kind, bonus):
                f = round((time - s) * fps)
                if not lo <= f <= hi:
                    return
                u = bonus - 1.45 * ((f - tgt) / max(1, span)) ** 2
                if f not in options or options[f][0] < u:
                    options[f] = (u, float(time), kind)
            if c['id'] == anchor_id:
                options[af] = (0., anchor, seg.get('basis', 'attack'))
            elif c['pos'] == 0:
                options[0] = (0., s, 'start')
            else:
                for f in range(lo, hi + 1):
                    propose(s + f / fps, 'story', 0.)
                if role == 'hold':
                    for f in range(lo, hi + 1):
                        t = s + f / fps
                        k = min(len(d['falls']) - 1, round(t * RATE))
                        if d['falls'][k] > 3:
                            propose(t, 'fall', min(3, float(d['falls'][k]) * .23))
                for t in grid:
                    if 0 <= round(t * RATE) < len(d['level']) and d['level'][round(t * RATE)] > d['threshold']:
                        propose(t, 'grid', .42 if role == 'hold' else 1.1)
                for k in sub:
                    t = ts[k]
                    if abs(t - (s + tgt / fps)) > (span + 1) / fps:
                        continue
                    low, _, high = np.minimum(d['bands'][k], 1)
                    edge = low * .55 if role == 'impact' else high * .42 if role == 'detail' else 0
                    near = period and abs((t - seg['phase'] + period / 2) % period - period / 2) < .045
                    bonus = .20 if role == 'hold' else 1.05 + d['strength'][k] * .9 + edge + (.47 if near else 0)
                    propose(t, 'attack', bonus * min(1., float(d['punch'][k]) / .12))   # very soft onsets barely pull
            need(options, f"cue {c['id']}：在第 {round(tgt)} 帧附近放不下（Foley 前后需要 {c.get('lead', 0)}/{c.get('lag', 0)} 帧）")
        cur = {}
        if tables:
            prev = iter(sorted(tables[-1].items()))
            item, best, parent = next(prev, None), -math.inf, None
        else:
            best, parent = 0, None
        for f, (value, time, kind) in sorted(options.items()):
            if tables:
                while item and item[0] <= f - gap:
                    if item[1][0] > best:
                        best, parent = item[1][0], item[0]
                    item = next(prev, None)
            if best > -math.inf:
                cur[f] = (value + best, parent, time, kind)
        if not cur:
            prev_id = cues[order[len(tables) - 1]]['id'] if tables else '?'
            raise SyncError(f"cue {c['id']} 和前一个 {prev_id} 挤在一起：间隔至少 {gap} 帧 → 拉开两者的 pos、减小 min 或加长片子")
        tables.append(cur)
    f = max(tables[-1], key=lambda a: tables[-1][a][0])
    fit = tables[-1][f][0]
    frames, rows = {}, []
    for j, table in zip(reversed(order), reversed(tables)):
        _, parent, time, kind = table[f]
        frames[cues[j]['id']] = f
        rows.append(dict(id=cues[j]['id'], frame=f, film_s=round(f / fps, 4), source_s=round(time, 4), basis=kind))
        f = parent
    rows.reverse()
    counts = {}
    for r in rows:
        counts[r['basis']] = counts.get(r['basis'], 0) + 1
    return dict(frames=frames, rows=rows, fit=float(fit), counts=counts, af=af)


def plan(d, cues, N, fps, anchor_id, ratio, anchor_at=None, start=None, bpm=None, pinned=None):
    """Pick the music window and place every cue. `pinned(seg)` returns {id: frame} for frame/at/beat cues."""
    dur = N / fps
    if anchor_at is not None:
        cands = [(0., float(anchor_at), None)]
    else:
        cands = candidates(d, dur, ratio, start)
        need(cands, '这段音乐里找不到可信的重音 → 指定 music.anchor.at（原曲秒），或换一段/换一首')
    best, err, tried = None, None, []
    roles = {c['id']: c.get('role', 'action') for c in cues}

    def credit(rows):
        """How much of the story really lands on the music: a hit on an inferred beat with no onset is a weak sync for
        impacts/actions (nothing audible to land on) but fine for pauses and motion."""
        v = 0.
        for r in rows:
            if r['basis'] in ('attack', 'fall'):
                v += 1
            elif r['basis'] == 'grid':
                v += .6 if roles.get(r['id']) in ('hold', 'motion', 'cut') else .25
        return v
    for score, t, rise in cands:
        try:
            seg = window(d, dur, ratio, t, start, bpm)
            seg['basis'] = 'manual' if anchor_at is not None else 'attack'
            seg['rise'] = rise
            fixed = pinned(seg) if pinned else {}
            cs = [dict(c, frame=fixed[c['id']]) if c['id'] in fixed else c for c in cues]
            res = place(d, seg, cs, N, fps, anchor_id, ratio)
        except SyncError as e:
            err = err or e
            continue
        total = score + 1.2 * credit(res['rows'])
        tried.append((total, t, rise, res['counts']))
        if best is None or total > best[0]:
            best = (total, seg, res)
    if best is None:
        raise err
    _, seg, res = best
    res['seg'], res['alternatives'] = seg, sorted(tried, reverse=True)[1:3]
    res['warnings'] = warnings(d, seg, res, N, fps, anchor_at is not None)
    if start is not None and anchor_at is None and (seg.get('rise') or 0) < 3:
        # the user fixed the opening and this stretch has no real payoff: name the nearest one and the start that holds it
        last = d['dur'] - dur
        big = sorted(((abs(t / RATE - (start + ratio * dur)), t / RATE, r) for _, t, r in d['ranked'] if (r or 0) >= 6),
                     key=lambda x: x[0])
        if big:
            _, v, r = big[0]
            s2 = min(last, max(0., v - ratio * dur))
            res['warnings'].insert(0, f"从 {start:.2f} s 开始的这段里没有明显爆发；离它最近的爆发在 {v:.2f} s（{r:+.1f} dB）"
                                      f" → music.start={s2:.2f} 能让它落在故事高潮，或者直接写 music.anchor.at={v:.2f}")
    top = cands[0][1]
    if anchor_at is None and abs(seg['anchor'] - top) > .05:
        why = next((f"{c.get('grid', 0)} 个落在推算拍、只有 {c.get('attack', 0)} 个对上实测起音" for _, t, _, c in tried if t == top),
                   '放不下')
        res['warnings'].insert(0, f"高潮没选全曲最强的 {top:.2f} s：那样排，{why}。要用最强那下：music.anchor.at={top:.2f}")
    return res


def warnings(d, seg, res, N, fps, manual):
    w = []
    s, dur = seg['start'], N / fps
    if seg['quality'] is None:
        w.append('这段没有稳定节拍：只用实测起音和剧情时间，不推算网格')
    elif seg['quality'] == 'borrowed':
        w.append('这段节拍偏弱，网格借全曲速度推算（basis=grid），要试听')
    ts = d['ticks'] / RATE
    sub = np.flatnonzero((ts >= s) & (ts < s + dur))
    if not manual and seg['quality'] is None and len(sub) < 6:
        w.append('起音稀少：高潮请试听，必要时写 music.anchor.at')
    if soft(d):
        w.append('这首歌起音很软（铺底、持续音为主）：落点只作参考，请用户确认高潮秒数')
    if d['level'][round(s * RATE):round(s * RATE) + 20].max() <= d['threshold']:
        w.append('片头 100 ms 偏安静')
    if not manual and (seg.get('rise') or 0) < 3:
        w.append(f"高潮前后能量只差 {seg.get('rise') or 0:+.1f} dB，不明显 → 试听或换候选")
    c = res['counts']
    if c.get('story'):
        w.append(f"{c['story']} 个 cue 附近没有可对的起音，按剧情时间放（timing.json 里 basis=story）")
    if c.get('grid'):
        w.append(f"{c['grid']} 个 cue 落在推算的拍上（附近没有实测起音，basis=grid）")
    return w


def near(d, seg, N, fps, t, span=2.5):
    """Musical events around source second t, for local revisions (`bs.py beats`)."""
    s, period = seg['start'], seg['period']
    out = []
    ts = d['ticks'] / RATE
    for k in np.flatnonzero((ts >= t - span) & (ts <= t + span)):
        f = round((ts[k] - s) * fps)
        if d['strength'][k] < .45 and d['rises'][k] <= 3 and abs(ts[k] - t) > .01:
            continue   # list only hits a listener would call a beat
        if 0 <= f < N:
            low, _, high = np.minimum(d['bands'][k], 1)
            kind = '重（低频）' if low > .6 and d['strength'][k] > .5 else '亮（高频）' if high > .6 else ''
            out.append((ts[k], f, f"起音 强度 {d['strength'][k]:.2f} {kind}" + (f" 跳升{d['rises'][k]:+.1f}dB" if d['rises'][k] > 3 else '')))
    if period:
        ph = seg['phase']
        for g in np.arange(ph + math.ceil((t - span - ph) / period) * period, t + span, period):
            f = round((g - s) * fps)
            if 0 <= f < N and not any(abs(g - o[0]) < .03 for o in out):
                out.append((float(g), f, '推算拍'))
    k0, k1 = max(0, round((t - span) * RATE)), round((t + span) * RATE)
    fl = d['falls'][k0:k1]
    for i, j in spans(fl > 4):
        k = k0 + int(i + fl[i:j].argmax())
        f = round((k / RATE - s) * fps)
        if 0 <= f < N:
            out.append((k / RATE, f, f'收住 {d["falls"][k]:.1f}dB'))
    return sorted(sorted(out, key=lambda o: abs(o[0] - t))[:14])
