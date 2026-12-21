"""Small front-end helpers. Safe to import before Pillow and NumPy are installed."""
import json
import math
import shutil
import subprocess
import sys
from pathlib import Path

SKILL = Path(__file__).resolve().parents[1]


def doctor():
    """Read-only: check the interpreter actually used and return one line per problem."""
    issues = []
    if sys.version_info < (3, 10):
        issues.append("需要 Python 3.10+")
    try:
        import numpy
        import PIL
        from PIL import Image, ImageFont
        if tuple(map(int, numpy.__version__.split('.')[:2])) < (1, 23) or int(PIL.__version__.split('.')[0]) < 10:
            raise ImportError('依赖版本过旧')
    except (ImportError, OSError) as e:
        issues.append(f'{e} → 用项目虚拟环境的 Python 执行 -m pip install -r requirements.txt')
    else:
        import kit
        try:
            for bold in (True, False):
                font = ImageFont.truetype(str(kit.font_file(bold)), 24)
                if bytes(font.getmask('人')) == bytes(font.getmask('书')):
                    raise kit.KitError('当前字体缺少中文，请安装 Noto Sans CJK 等中文字体')
        except (kit.KitError, OSError) as e:
            issues.append(f'字体：{e}，可设置 BEATSTORY_FONT')
    for tool in ('ffmpeg', 'ffprobe'):
        if not shutil.which(tool):
            issues.append(f'PATH 缺 {tool}')
    if shutil.which('ffmpeg'):
        for flag, names in [('-filters', ('ass',)), ('-encoders', ('libx264', 'aac'))]:
            r = subprocess.run(['ffmpeg', '-hide_banner', flag], capture_output=True)
            found = {row.split()[1] for row in r.stdout.splitlines() if len(row.split()) > 1}
            issues += [f'FFmpeg 缺 {name}' for name in names if name.encode() not in found]
    if issues:
        print('\n'.join(issues))
        return 1
    print(f'可用：Python {sys.version.split()[0]} / NumPy {numpy.__version__} / Pillow {PIL.__version__} / FFmpeg ass libx264 aac / ffprobe / 字体文件')
    return 0


def configure(src, a):
    """Apply fresh-project overrides before the very first timing pass."""
    params = (a.seconds, a.climax, a.start)
    if a.align and (a.climax is None or a.start is not None or not a.music):
        raise ValueError('--align 需要 --music 和 --climax，不能同时指定 --start')
    if all(v is None for v in params) and a.reveal_pos is None:
        return None
    if a.source:
        raise ValueError('复制或换歌请在新副本中修改 music，保留原工程')
    if any(v is not None and (not math.isfinite(v) or v < 0) for v in params):
        raise ValueError('时间必须是非负有限秒数')
    d = json.loads(src.read_text(encoding='utf-8-sig'))
    m = d['music']
    if not any('pos' in c and c['id'] == (m.get('anchor') or {}).get('cue') for c in d['cues']):
        raise ValueError('固定拍号模板不能直接改编排，请使用 --recipe 创建 pos 工程')
    if a.reveal_pos is not None:
        if not 0 < a.reveal_pos < 1:
            raise ValueError('--reveal-pos 必须在 0 和 1 之间')
        target = next(c for c in d['cues'] if c['id'] == m['anchor']['cue'])
        old = target['pos']
        if not 0 < old < 1:
            raise ValueError('原骨架的高潮位置必须在片中')

        for cue in d['cues']:
            if 'pos' not in cue:
                continue
            x = cue['pos']
            cue['pos'] = round(x / old * a.reveal_pos if x <= old else
                               a.reveal_pos + (x-old)/(1-old)*(1-a.reveal_pos), 8)
        target['pos'] = a.reveal_pos
    if a.seconds is not None:
        if a.seconds < 2:
            raise ValueError('--seconds 至少 2 秒')
        m['seconds'] = a.seconds
    if a.start is not None:
        m['start'] = a.start
        if a.climax is None:
            m['anchor'].pop('at', None)
    if a.climax is not None:
        m['anchor']['at'] = a.climax
        if a.start is None:
            m.pop('start', None)
        elif not a.start < a.climax < a.start + m['seconds']:
            raise ValueError('高潮必须在指定的选段内部')
    return d


def timing_line(film, seg):
    at = seg['anchor']
    t = film.anchor_frame / film.fps
    err = (seg['start'] + t - at)*1000
    line = f'成片 {t:.6f}s，帧起点相对目标 {err:+.3f}ms（帧从 0 数）'
    if seg['basis'] == 'manual' and film.music.get('start') is None and abs(err) > .001 and at >= t:
        line += f'；如需对齐帧首，可设 music.start={at-t:.6f} 后复查片长和落点'
    return line


def onsets(a):
    """Independent of an episode. Reuse the engine's 5 ms spectral grid."""
    import numpy as np
    import sync
    start, end = a.begin, a.end
    if not 0 <= start < end or not math.isfinite(end):
        raise ValueError('时间范围应为 0 ≤ 起点 < 终点，单位秒')
    if not 1 <= a.limit <= 2000:
        raise ValueError('--limit 应为 1–2000')
    data, _ = sync.features(Path(a.audio))
    if end > float(data['duration']) + 1e-6:
        raise ValueError(f"区间越界，原曲长 {float(data['duration']):.3f} 秒")
    d = sync.detect(data)
    hz = sync.RATE
    power = data['power']
    flux = data['flux']
    bands = flux / np.maximum(.001, np.quantile(flux, .993, axis=0))
    def level(x):
        return f'{10 * math.log10(max(1e-12, float(np.mean(x)))):.1f}' if len(x) else '—'
    def peak(i, band):
        # Local flux peak for this attack. Exclude a stronger, unrelated neighbour.
        lo, hi = max(0, i-5), min(len(power), i+10)
        x = bands[lo:hi, band]
        j = int(np.argmax(x))
        if x[j] < .12 or j in (0, len(x)-1):
            return '—'
        t = (lo+j+1)/hz
        return f'{t:.3f}' if start <= t < end else '—'
    hits = [(int(i), float(v)) for i, v in zip(d['ticks'], d['strength']) if start <= i/hz < end]
    print('原曲秒 | 强度 | 低频峰 | 高频峰 | 前→后 dBFS（相邻各 50ms，边界截短）')
    print('5ms 网格，频带列为附近谱变化峰估计；— 表示证据不足或在区间外。')
    if not hits:
        print('区间内未检出明显起音。')
    if len(hits) > a.limit:
        print(f'共 {len(hits)} 个，仅按时间列出最强 {a.limit} 个。')
        hits = sorted(sorted(hits, key=lambda p: -p[1])[:a.limit])
    for i, strength in hits:
        print(f'{i/hz:.3f} | {strength:.2f} | {peak(i,0)} | {peak(i,2)} | '
              f'{level(power[max(0,i-10):i])} → {level(power[i:i+10])}')


def reference(topics):
    """Read only the requested reference, using the same tables as the full guide."""
    guide = (SKILL/'ref/guide.md').read_text(encoding='utf8')
    parts = {'sets': ('| set · variant', '**人物**'), 'actor': ('**人物**', '**道具**'),
             'props': ('**道具**', '**图层**'), 'fx': ('**图层**', '**custom.py**'),
             'revise': ('## 5 ', None), 'json': ('## 3 ', '## 4 ')}
    files = {'quick':'QUICKSTART.md', 'custom':'custom.md', 'motion':'motion.md'}
    for topic in topics:
        if topic in parts:
            a, b = parts[topic]
            print(guide[guide.index(a):guide.index(b) if b else None].strip())
        elif topic in files:
            print((SKILL/'ref'/files[topic]).read_text(encoding='utf8').strip())
        else:
            raise ValueError('可查：' + ' '.join([*parts, *files]))
