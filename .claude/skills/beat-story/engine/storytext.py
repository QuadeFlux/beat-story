"""Resolve caption entrances on the source track without retiming the picture."""
import csv
import math
from pathlib import Path

import sync


def align(film, data):
    """Snap visible changes only. Keep the text on screen even across quiet bars."""
    start, fps = float(film.start), film.fps
    attacks = {}
    for tick, strength in zip(data['ticks'], data['strength']):
        t = float(tick) / sync.RATE
        f = round((t - start) * fps)
        if 0 <= f < film.N and start <= t < start + film.N / fps:
            if f not in attacks or strength > attacks[f][1]:
                attacks[f] = (t, float(strength))

    # A quiet bridge can still carry the song's pulse. Keep grid evidence separate.
    seg = getattr(film, 'sync_plan', {}).get('seg', {})
    period = seg.get('period')
    phase = seg.get('phase')
    if not period and not film.sync and film.bpm and film.anchor:
        period, phase = 60 / film.bpm, film.anchor.get('at')
    grid = {}
    if period and .10 <= period <= 5 and phase is not None:
        first = math.ceil((start-phase)/period)
        for j in range(first, first+math.ceil(film.N/fps/period)+1):
            t = phase + j*period
            k = round(t * sync.RATE)
            if t >= start and 0 <= k < len(data['level']) and data['level'][k] > data['threshold']:
                grid[round((t-start)*fps)] = t

    def snap(want, low, high):
        # Do not pre-empt a reveal. A cue already on an attack stays exactly there.
        near = [f for f in attacks if max(low, want) <= f <= min(high, want + round(.8 * fps))]
        if not near:
            return min((f for f in grid if max(low, want) <= f <= min(high, want+round(.8*fps))), default=None)
        if want in near:
            return want
        return max(near, key=lambda f: attacks[f][1] - 1.65 * (f-want)/fps)

    log = []
    for i, c in enumerate(film.captions, 1):
        a, b, h = c['start'], c['end'], c['hit']
        split = h > a and bool(c['key'])
        # A leading hidden keyword must not produce an empty entry.
        hidden = split and c['reveal'] and c['text'].startswith(c['key'])
        if hidden:
            a, split = h, False
        target = snap(a, a, min(b-1, h-1 if split else b-1))
        second = snap(h, h, b-1) if split else target
        if target is None or second is None:
            which = h if second is None and target is not None else a
            raise ValueError(f'字幕 {i}「{c["text"]}」第 {which} 帧附近无可用实测起音。换到相邻重音或调整句子区间。'
                             '无节拍时先询问是否改用 caption_mode="manual" 保留剧情时间。')
        c.update(start=target, hit=second)
        if (b-target)/fps < max(.85, len(c['text'])/8.5) or (split and (b-second)/fps < .6):
            film.caption_warn.append(f'字幕 {i} 对拍后阅读时间较短，建议延长 to 或拆句')
        for kind, f, original in [('入场', target, a)] + ([('关键词', second, h)] if split else []):
            if f in attacks:
                t, strength = attacks[f]
                basis, weight = 'attack', round(strength, 3)
            else:
                t, basis, weight = grid[f], 'grid', ''
                film.caption_warn.append(f'字幕 {i} {kind} 第 {f} 帧用推算拍，附近没有实测起音，请试听')
            log.append([i, kind, original, f, round(f/fps, 4), round(t, 5), basis,
                        weight, c['text']])
    return log


def prepare(film):
    mode = film.d.get('caption_mode', 'story')
    if mode == 'manual' and film.captions:
        film.caption_warn.append('字幕按手动时间显示，未自动核对起音')
        return
    if mode not in ('manual', 'story'):
        raise ValueError('caption_mode 可选 story、manual、off')
    if not film.captions:
        raise ValueError('缺少叙事字幕。请根据故事填写 captions，时间牌不算字幕。'
                         '明确要求纯画面时设 caption_mode="off" 或 build --no-sub。')
    film.caption_beats = align(film, sync.analyze(film.music_path()))


def save(film, directory):
    if not getattr(film, 'caption_beats', None):
        return
    with (Path(directory) / 'caption-beats.csv').open('w', encoding='utf-8-sig', newline='') as fh:
        w = csv.writer(fh)
        w.writerow(['line', 'change', 'requested_frame', 'frame', 'film_s', 'source_s', 'basis', 'strength', 'text'])
        w.writerows(film.caption_beats)
