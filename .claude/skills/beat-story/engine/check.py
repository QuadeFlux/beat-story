"""Automatic checks, contact sheets (check.jpg / stills.jpg) and the episode README."""
import json
import math
import re
import subprocess as sp
import time
from fractions import Fraction as Q
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

import audio
import kit


class CheckError(Exception):
    pass


def probe(path):
    q = ['ffprobe', '-v', 'error', '-show_entries',
         'stream=codec_type,width,height,avg_frame_rate,r_frame_rate,nb_frames,start_time', '-of', 'json', str(path)]
    st = json.loads(sp.check_output(q))['streams']
    v = next((s for s in st if s['codec_type'] == 'video'), None)
    a = next((s for s in st if s['codec_type'] == 'audio'), None)
    if not v:
        raise CheckError(f'{path} 没有视频流')
    return dict(frames=int(v.get('nb_frames', 0) or 0), fps=Q(v['avg_frame_rate']), rfps=Q(v['r_frame_rate']),
                start=float(v.get('start_time', 0) or 0), w=v['width'], h=v['height'], audio=a is not None,
                astart=float(a.get('start_time', 0) or 0) if a else None)


def decode_loudness(path):
    """Full decode of video + audio with EBU R128. Returns (ok, lufs, true_peak, error)."""
    p = sp.run(['ffmpeg', '-hide_banner', '-nostats', '-nostdin', '-v', 'info', '-xerror', '-i', str(path),
                '-af', 'ebur128=peak=true:framelog=verbose', '-f', 'null', '-'], capture_output=True)
    err = p.stderr.decode('utf8', 'replace')
    i = re.findall(r'I:\s+(-?[\d.]+) LUFS', err)
    pk = re.findall(r'Peak:\s+(-?[\d.inf]+) dBFS', err)
    return p.returncode == 0, float(i[-1]) if i else None, float(pk[-1]) if pk and pk[-1] != '-inf' else None, \
        (err.strip().splitlines() or [''])[-1] if p.returncode else ''


def anchor_check(path, frame, fps):
    x = audio.decode(path, 16000, 1)
    t = frame / fps
    db = audio.level_db(x)
    k0 = int(round(t * 100))
    tol = max(1, int(round(3 / fps * 100)))
    jump = -99.0
    for k in range(k0 - tol, k0 + tol + 1):
        if 100 <= k < len(db) - 100:
            jump = max(jump, float(db[k:k + 100].mean() - db[k - 100:k].mean()))
    z = audio.flux(x)
    cand = audio.onsets(z)
    order = sorted(cand, key=lambda i: -z[i])
    rank = next((r + 1 for r, i in enumerate(order) if abs(.012 + i * .005 - t) <= 3 / fps + .003), None)
    return dict(jump=round(jump, 1), rank=rank, ok=jump >= 6 or (rank is not None and rank <= 5))


def grab(path, frames, w, h):
    """Decode the whole video once (also a decode check) and keep the listed frames, scaled to w x h."""
    ids = sorted(set(frames))
    vf = 'select=' + '+'.join(f'eq(n\\,{k})' for k in ids) + f',scale={w}:{h}'
    p = sp.run(['ffmpeg', '-v', 'error', '-nostdin', '-i', str(path), '-an', '-vf', vf, '-fps_mode', 'passthrough',
                '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], capture_output=True)
    if p.returncode:
        raise CheckError('抽帧失败：' + p.stderr.decode('utf8', 'replace').strip()[-200:])
    n = len(p.stdout) // (w * h * 3)
    return {k: Image.frombytes('RGB', (w, h), p.stdout[i * w * h * 3:(i + 1) * w * h * 3]) for i, k in enumerate(ids[:n])}


def sheet(cells, out, cols=4, w=320, h=180):
    """cells: [(image, label)]. Writes a contact sheet with a label strip in each cell."""
    rows = math.ceil(len(cells) / cols)
    im = Image.new('RGB', (cols * w + (cols - 1) * 4, rows * h + (rows - 1) * 4), '#202020')
    d = ImageDraw.Draw(im, 'RGBA')
    ft = kit.font(max(12, w // 22), False)
    for k, (img, label) in enumerate(cells):
        x, y = (k % cols) * (w + 4), (k // cols) * (h + 4)
        im.paste(img.resize((w, h)), (x, y))
        l, t, r, b = d.textbbox((x + 6, y + h - 6), label, font=ft, anchor='lb')
        d.rectangle((l - 4, t - 3, r + 4, b + 3), fill=(0, 0, 0, 170))
        d.text((x + 6, y + h - 6), label, font=ft, fill='#ffe98a', anchor='lb')
    im.save(out, quality=85)
    return out


def caption_overlay(img, film, f):
    """Rough caption preview for stills (the real burn uses scripts/captions.py)."""
    c = next((c for c in film.captions if c['start'] <= f < c['end']), None)
    if not c:
        return img
    W, H = img.size
    size = round(min(W, H) * .078 * c.get('scale', 1))
    x, y = c.get('pos', [.5, .86])
    k = c['text'].find(c['key']) if c['key'] else -1
    text = c['text'][:k] if c['reveal'] and f < c['hit'] and k >= 0 else c['text']
    if not text:
        return img
    d = ImageDraw.Draw(img)
    ft = kit.font(size)
    d.text((x * W, y * H), text, font=ft, fill='#ffffff', anchor='mm', stroke_width=max(2, size // 12), stroke_fill='#090f15')
    if k >= 0 and f >= c['hit']:
        L = ft.getlength(text)
        kx = x * W - L / 2 + ft.getlength(text[:k])
        col = {'gold': '#ffd468', 'red': '#ffa09a', 'blue': '#99e5ff', 'green': '#a6f8ad'}[c['color']]
        d.text((kx, y * H), c['key'], font=ft, fill=col, anchor='lm', stroke_width=max(2, size // 12), stroke_fill='#090f15')
    return img


def caption_box(c, W, H):
    sz = min(W, H) * .078 * c.get('scale', 1)
    x, y = c.get('pos', [.5, .86])
    w = sum(.58 if ord(ch) < 128 else 1 for ch in c['text']) * sz + sz * .4
    h = sz * 1.5
    return int(x * W - w / 2), int(y * H - h / 2), int(x * W + w / 2), int(y * H + h / 2)


# ---------------------------------------------------------------- picture checks (with/without render diffs)
class Probe:
    """Renders small frames with chosen actors / arms / props left out; a pixel diff gives an element's visible mask."""
    def __init__(self, film, width=320):
        from film import Scene  # local import: film imports kit; check is imported by bs
        self.film, self.width, self.Scene, self.scenes = film, width, Scene, {}

    def scene(self, sh):
        if sh.i not in self.scenes:
            self.scenes[sh.i] = self.Scene(self.film, sh, self.width)
        return self.scenes[sh.i]

    def render(self, sc, f, hide=(), who=(), arms=()):
        """who: actors left out together with what they hold."""
        hide = set(hide) | {i for i, p in enumerate(sc.prop_list) if who and held_by(sc, p, f) in who}
        sc.hide, sc.hide_who, sc.hide_arms = hide, set(who), set(arms)
        try:
            return np.asarray(sc.frame(f), np.int16)
        finally:
            sc.hide, sc.hide_who, sc.hide_arms = set(), set(), set()


def mask(a, b):
    return np.abs(a - b).sum(axis=2) > 24


def erode(m):
    e = m.copy()
    e[1:] &= m[:-1]
    e[:-1] &= m[1:]
    e[:, 1:] &= m[:, :-1]
    e[:, :-1] &= m[:, 1:]
    return e


def pname(p):
    return p.get('id', p['type'])


def held_by(sc, p, f):
    return sc.step(p.get('held_by'), None, at=f)


def okd(sh, kind):
    return kind in (sh.spec.get('ok') or [])


def door_checks(film, pr, ign):
    """Actors behind a closing door whose arm / held prop is painted over it, and props listed after the door."""
    out, seen, behind = [], set(), {}
    for sh in film.shots:
        sc = pr.scene(sh)
        for d, door in enumerate(sc.prop_list):
            if door['type'] != 'door':
                continue
            span = [f for f in range(sh.f0, min(sh.f1, film.end), 2) if sc.val(door.get('open'), 1.0, at=f) < .97]
            if not span:
                continue
            picks = sorted(set(span[::max(1, len(span) // 4)][:4] + [span[-1]]))
            every_p, every_w = set(range(len(sc.prop_list))), set(sc.actors)
            for f in picks:
                M = erode(mask(pr.render(sc, f, hide=every_p - {d}, who=every_w), pr.render(sc, f, hide=every_p, who=every_w)))
                if M.sum() < 40:
                    continue
                full, nodoor = pr.render(sc, f), pr.render(sc, f, hide={d})
                for who, a in sc.actors.items():
                    if a.get('front') or (sh.id, who) in seen:
                        continue
                    alone = mask(nodoor, pr.render(sc, f, hide={d}, who={who}))
                    tot = int(alone.sum())
                    if tot < 30 or (alone & M).sum() < .1 * tot:
                        continue                      # not standing behind the door
                    over = int((mask(full, pr.render(sc, f, who={who})) & M).sum())
                    if over < max(10, .01 * tot):
                        continue
                    items = [pname(p) for i, p in enumerate(sc.prop_list) if i != d and held_by(sc, p, f) == who
                             and (mask(full, pr.render(sc, f, hide={i})) & M).sum() >= 6]
                    arm = (mask(full, pr.render(sc, f, arms={who})) & M).sum() >= 6
                    what = '、'.join((['手臂'] if arm else []) + items) or '身体'
                    seen.add((sh.id, who))
                    if okd(sh, 'door'):
                        ign.append(f'{sh.id}@{f}：{who} 的{what}画在门上')
                        continue
                    behind.setdefault(who, []).append(f'{sh.id}@{f}（{what}）')
                for i, p in enumerate(sc.prop_list):
                    if not p.get('clue') or (sh.id, 'clue', i) in seen:
                        continue
                    alone = mask(nodoor, pr.render(sc, f, hide={d, i}))
                    tot = int(alone.sum())
                    if tot >= 20 and (alone & M).sum() > .2 * tot:
                        seen.add((sh.id, 'clue', i))
                        (ign if okd(sh, 'door') else out).append(f'{sh.id}@{f}：线索 {pname(p)} 被 {pname(door)} 挡住 {(alone & M).sum() / tot:.0%} → '
                                   f'把它挪进门缝（改 grip 或手的位置）或把 {pname(door)} 的 open 开大些')
                for i, p in enumerate(sc.prop_list):
                    if i <= d or (sh.id, pname(p)) in seen or held_by(sc, p, f):
                        continue
                    if p.get('layer', film.props[p['type']].layer) != 'front':
                        continue
                    if (mask(full, pr.render(sc, f, hide={i})) & M).sum() >= 10:
                        seen.add((sh.id, pname(p)))
                        (ign if okd(sh, 'door') else out).append(f'{sh.id}@{f}：道具 {pname(p)} 排在 {pname(door)} 之后，画到了门上 → 若它在门后，'
                                   f'在 props 里把它移到 {pname(door)} 之前（like 镜新加的道具排在继承的之后）或写 "layer": "back"')
    for who, hits in behind.items():
        out.insert(0, f'{who} 身体在门后，手臂/手持物却画在门上：{"、".join(hits)} → 这些镜里 {who} 在门里就写 "arms": "back"'
                      f'（手持物一起退后），正出门/站门前就写 "front": true')
    return out


def frame_checks(film, pr, ign):
    """On a shot's first frame: an actor whose head is cut by the frame edge, or a clue prop touching the edge.
    A head fully outside (over-the-shoulder sliver) is taken as intended."""
    out = []
    for sh in film.shots:
        f = sh.f0
        if f >= film.end:
            continue
        sc = pr.scene(sh)
        full = pr.render(sc, f)
        H, W = full.shape[:2]
        dst = ign if okd(sh, 'frame') else out
        for who, a in sc.actors.items():
            if not sc.on(a.get('visible'), True):
                continue
            g = sc.actor(who)
            hx, hy = sc.cam.p(*g['head'])
            r = sc.cam.n(46 * g['s'])
            sides = [s for s, cut in (('左', -r < hx < r), ('右', W - r < hx < W + r), ('上', -r < hy < r))
                     if cut and -r < hy < H + r and -r < hx < W + r]
            if sides:
                dst.append(f"{sh.id}@{f}（首帧）：{who} 的头被{'/'.join(sides)}边裁掉 → 调 {sh.id} 的 cam（拉远或平移）或改 {who} 的 at")
        for i, p in enumerate(sc.prop_list):
            if not p.get('clue'):
                continue
            m = mask(full, pr.render(sc, f, hide={i}))
            sides = [s for s, n in (('上', m[0].sum()), ('下', m[-1].sum()), ('左', m[:, 0].sum()), ('右', m[:, -1].sum()))
                     if n >= 3]
            if m.sum() >= 20 and sides:
                dst.append(f"{sh.id}@{f}（首帧）：线索 {pname(p)} 在{'/'.join(sides)}边出画 → 调 cam 或挪 {pname(p)}")
    return out


def clue_overlap(film, pr, ign):
    """Caption box covering a prop marked "clue": true (prop mask by with/without render)."""
    out = []
    H = round(pr.width * 9 / 16)
    for k, c in enumerate(film.captions, 1):
        hit = c['hit'] if c['start'] <= c['hit'] < c['end'] else c['start']
        for f in sorted({c['start'], hit, (c['start'] + c['end']) // 2, c['end'] - 1}):
            if f >= film.end:
                continue
            sh = film.shot_at(f)
            sc = pr.scene(sh)
            clues = [i for i, p in enumerate(sc.prop_list) if p.get('clue')]
            if not clues:
                continue
            base = pr.render(sc, f)
            box = caption_box(c, pr.width, H)
            hitp = None
            for i in clues:
                m = mask(base, pr.render(sc, f, hide={i}))
                total = int(m.sum())
                if total and m[max(0, box[1]):box[3], max(0, box[0]):box[2]].sum() / total >= .15:
                    hitp = pname(sc.prop_list[i])
                    break
            if hitp:
                y = c.get('pos', [.5, .86])[1]
                (ign if okd(sh, 'caption') else out).append(f"字幕 {k}「{c['text']}」@{f} 盖住线索 {hitp} → 给这句字幕写 \"pos\": [0.5, {.14 if y > .5 else .86}]"
                           ' 或挪道具/镜头')
                break
    return out


def pen_checks(film, pr, ign):
    """A held pen on a write cycle: measure, with the engine's own geometry, how far the nib is from the flat paper
    under it while writing, and give the cycle `at` (the hand) that puts the nib on the page."""
    m = film.motion
    if not m:
        return []
    found = {}   # (cycle, who) -> [(shot id, gap)]: one cycle drives several shots, report it once
    for sh in film.shots:
        sc = pr.scene(sh)
        for who, a in sc.actors.items():
            hs = a.get('hands')
            name = hs[0] if isinstance(hs, list) and hs and isinstance(hs[0], str) else hs if isinstance(hs, str) else None
            if name not in m.cycles or m.cycles[name][0] != 'write':
                continue
            pens = [i for i, p in enumerate(sc.prop_list) if p['type'] == 'pen' and p.get('held_by') in (who, f'{who}.hand')]
            papers = [i for i, p in enumerate(sc.prop_list) if p['type'] == 'paper' and p.get('flat')]
            F = m.cycles[name][5]
            strokes = [(x, y) for x, y in zip(F, F[1:]) if sh.f0 <= x and y < min(sh.f1, film.end)]
            if not pens or not papers or not strokes:
                continue
            gaps = []
            for a0, b0 in strokes[:3]:
                f = a0 + round(.36 * (b0 - a0))   # mid pen-down part of a stroke (the return stroke is lifted)
                sc.frame(f)
                nx, ny = sc.prop_geo(pens[0])['tip']
                for j in papers:
                    g, p = sc.prop_geo(j), sc.prop_list[j]
                    if abs(nx - g['x']) <= p.get('w', 150) / 2 + 10:
                        gaps.append(g['y'] - 8 - ny)   # flat sheet surface ≈ 8 px above its at
                        break
            if gaps:
                found.setdefault((name, who), []).append((sh, sum(gaps) / len(gaps)))
    out = []
    for (name, who), rows in found.items():
        bad = [(sh, g) for sh, g in rows if abs(g) > 8]
        if not bad:
            continue
        gs = sorted(g for _, g in rows)
        gap = gs[len(gs) // 2]
        x, y = m.cycles[name][1:3]
        dst = ign if all(okd(sh, 'pen') for sh, _ in bad) else out
        dst.append(f"{'、'.join(sh.id for sh, _ in bad)}：写字时 {who} 的笔尖{'悬在纸面上方' if gap > 0 else '低于纸面'}"
                   f" 约 {abs(gap):.0f} px → motion.cycles.{name}.at 改成 [{x:g}, {y + gap:.0f}]（at 是手的位置，笔尖在手的下方）")
    return out


def picture_checks(film, captions=True, width=320):
    """→ (warnings, ignored): ignored = warnings of a kind listed in that shot's "ok"."""
    pr, ign = Probe(film, width), []
    out = (door_checks(film, pr, ign) + frame_checks(film, pr, ign) + pen_checks(film, pr, ign)
           + (clue_overlap(film, pr, ign) if captions else []))
    return out, ign


def label(film, f):
    sh = film.shot_at(f)
    cue = film.cue_at(f)
    return f"{f:04d} · {f / film.fps:.2f}s · {sh.id if sh else '黑场'}" + (f" · {cue[0]}" if cue else '')


def check_frames(film, changed=()):
    """Shot starts, the payoff ±1 and the last frame, plus the cues this revision added or changed (up to 6)."""
    picks = {film.end - 1} | set(list(changed)[:6])
    if film.anchor_frame is not None:
        picks |= {film.anchor_frame - 1, film.anchor_frame, film.anchor_frame + 1}
    for sh in film.shots[:8]:
        if len(picks) >= 12:
            break
        picks.add(sh.f0)
    return sorted(p for p in picks if 0 <= p < film.N)


# ---------------------------------------------------------------- README
ITEMS_START, ITEMS_END = '<!-- items:start -->', '<!-- items:end -->'


def shot_rows(film):
    rows = []
    for sh in film.shots:
        s = sh.spec
        content = s.get('note') or '；'.join(c.get('action', c['id']) for c in film.cues if sh.f0 <= c['frame_'] < sh.f1)
        var = s.get('variant')
        var = var if isinstance(var, str) else ('多段' if var else '')
        rows.append((sh, content, f"{s['set']}{'/' + var if var else ''}"))
    return rows


def knobs(sh):
    s = sh.spec
    out = ['cam'] if 'cam' in s else []
    for a in s.get('actors', []):
        ks = [k for k in ('lean', 'tilt', 'gaze', 'hands', 'drop') if k in a]
        if ks:
            out.append(f"{a['who']}.{'/'.join(ks)}")
    for p in s.get('props', []):
        ks = [k for k in p if k not in ('type', 'id', 'at', 'layer', 'clue')]
        out.append(f"{p.get('id', p['type'])}" + (f".{'/'.join(ks[:3])}" if ks else ''))
    out += [x['type'] for x in s.get('fx', [])]
    return '、'.join(out[:6]) or '—'


def readme(film, run, music, info):
    path = film.ep / 'README.md'
    old = path.read_text(encoding='utf8') if path.is_file() else ''
    m = re.search(re.escape(ITEMS_START) + r'(.*?)' + re.escape(ITEMS_END), old, re.S)
    item_rows = [ln for ln in (m.group(1).splitlines() if m else []) if re.match(r'^\|\s*\d+\s*\|', ln)]
    have = {re.split(r'\s*\|\s*', ln.strip('| '))[1] for ln in item_rows}
    nxt = max([int(re.match(r'^\|\s*(\d+)', ln).group(1)) for ln in item_rows] or [0]) + 1
    fps = film.fps
    for sh, content, _ in shot_rows(film):
        if sh.id not in have:
            item_rows.append(f"| {nxt} | {sh.id} | {run.name} · {sh.f0 / fps:.2f}–{sh.f1 / fps:.2f} s | {content} | 改 film.json 镜头 {sh.id}：{knobs(sh)} |")
            nxt += 1
    a = film.anchor
    L = [f"# 《{film.title}》 · Beat Story 3.0 工程说明", '',
         '> 由 `bs.py build` 自动生成。“可调项清单”可以手改，重建时保留并追加新镜头；其余各节每次重写。', '']
    if film.d.get('note'):
        L += [f"> {film.d['note']}", '']
    L += [f"**最新版本 {run.name}**（{time.strftime('%Y-%m-%d %H:%M')}）：{info['w']}×{info['h']}，{fps} fps，"
          f"{film.N / fps:.2f} s（{film.N} 帧），预演。",
          '', f"- 成片：`runs/{run.name}/film.mp4`；检查图：`runs/{run.name}/check.jpg`；版本快照：`runs/{run.name}/film.json`",
          f"- 音乐：`{Path(music).name}`（只引用本机文件，不复制），原曲 {float(film.start):.3f}–{film.source_s(film.N):.3f} s 连续，"
          f"第 {film.end} 帧切黑，{film.tail} s 淡出"]
    if a and film.anchor_frame is not None:
        L.append(f"- 锚点：`{a.get('cue')}` = 第 {film.anchor_frame} 帧（{film.anchor_frame / fps:.3f} s）= 原曲 {a['at']} s")
    sp = getattr(film, 'sync_plan', None)
    if sp:
        names = dict(attack='实测起音', fall='音乐收住', grid='推算拍', story='剧情时间', start='片头', fixed='固定', manual='指定')
        L.append('- 排拍（cue 写 pos，换歌自动重排）：' + '，'.join(f"{names.get(k, k)} {v} 个" for k, v in sp['counts'].items())
                 + f"；逐个落点见 `runs/{run.name}/timing.json`；附近鼓点：`bs.py beats <工程> <cue>`")
        for w in sp['warnings'][:3]:
            L.append(f'- 提示：{w}')
    L += ['', '## 镜头表', '', '| 镜头 | 帧 | 成片秒 | 场景 | 内容 |', '|---|---|---|---|---|']
    for sh, content, setv in shot_rows(film):
        L.append(f"| {sh.id} | {sh.f0}–{sh.f1 - 1} | {sh.f0 / fps:.2f}–{sh.f1 / fps:.2f} | {setv} | {content} |")
    if film.end < film.N:
        L.append(f"| 黑场 | {film.end}–{film.N - 1} | {film.end / fps:.2f}–{film.N / fps:.2f} | — | 切黑，音乐淡出 |")
    if film.captions:
        L += ['', '## 字幕', '', '| # | 帧 | 文字 | 关键词（帧） |', '|---|---|---|---|']
        for i, c in enumerate(film.captions, 1):
            kw = f"{c['key']}（{c['hit']}）" if c['key'] else '—'
            L.append(f"| {i} | {c['start']}–{c['end'] - 1} | {c['text']} | {kw} |")
    L += ['', '## 检查', ''] + [f'- {x}' for x in info['checks']]
    L += ['', f'## 可调项清单', '', '说“改第 N 项”即可；编号跨版本不变。', '', ITEMS_START,
          '| # | 镜头 | 版本 · 成片秒 | 现在的表现 | 可以怎么改 |', '|---|---|---|---|---|'] + item_rows + [ITEMS_END]
    L += ['', '## 重建与返修', '', '```powershell',
          f'python .claude/skills/beat-story/engine/bs.py build "{film.ep}"' + (f' --music "{music}"' if music else ''),
          '```', '',
          '只改 film.json 再 build：未改动的镜头直接复用缓存，只重渲改过的镜头；只改拟音或字幕时画面全部复用。'
          '每次 build 输出到新的 `runs/vNN/`，旧版本不覆盖。', '',
          '| 想改什么 | 改 film.json 的哪里 |', '|---|---|',
          '| 动作发生在哪一拍 | `cues[].beat` / `at` / `frame` |', '| 拟音与音量 | `cues[].fx`：`[音色, 偏移帧, 相对音乐 dB, {pan,pitch}]` |',
          '| 镜头、表演、道具 | `shots[]`（见 ref/guide.md） |', '| 字幕 | `captions[]` |', '| 人物外形 | `cast` |']
    path.write_text('\n'.join(L) + '\n', encoding='utf8')
    return path
