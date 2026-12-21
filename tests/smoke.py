"""End-to-end smoke test that runs on Windows, macOS and Linux with no commercial music.

  python tests/smoke.py [--keep DIR] [--width 640]

Synthesizes the original "Paper Rain" track, then for every recipe and template runs `bs.py new` + `bs.py build`
and checks the finished film (frame count, fps, project files). Extra cases: the pen-nib check fires when the hand
is put on the page, copying a project keeps every frame, a beatless tone degrades instead of inventing beats.
Exit code 0 = all passed. With --keep, the episodes (films, check.jpg) are left in DIR for a look.
"""
import argparse
import csv
import json
import os
import re
import shutil
import subprocess as sp
import sys
import tempfile
import time
import wave
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
SKILL = ROOT / '.claude' / 'skills' / 'beat-story'
BS = SKILL / 'engine' / 'bs.py'
sys.path.insert(0, str(HERE))
import gen_music  # noqa: E402

ENV = dict(os.environ, PYTHONIOENCODING='utf-8')
FAILS = []


def say(*a):
    print(*a, flush=True)


def bs(*args):
    r = sp.run([sys.executable, '-B', str(BS), *map(str, args)], capture_output=True, text=True, encoding='utf-8',
               errors='replace', env=ENV)
    return r.returncode, r.stdout + r.stderr


def probe(mp4):
    out = sp.run(['ffprobe', '-v', 'error', '-select_streams', 'v:0', '-count_packets', '-show_entries',
                  'stream=nb_read_packets,r_frame_rate,width,height', '-of', 'json', str(mp4)],
                 capture_output=True, text=True, check=True).stdout
    s = json.loads(out)['streams'][0]
    a, b = s['r_frame_rate'].split('/')
    return int(s['nb_read_packets']), float(a) / float(b), s['width'], s['height']


def check(name, ok, detail=''):
    say(('PASS ' if ok else 'FAIL ') + name + ('' if ok else f'  -- {detail}'))
    if not ok:
        FAILS.append(name)


def latest(ep):
    runs = sorted((ep / 'runs').glob('v[0-9]*'))
    return runs[-1] if runs else None


def build(name, ep, width, expect_ok=True):
    t = time.time()
    code, out = bs('build', ep, '--width', width)
    run = latest(ep)
    m = re.search(r'(\d+) 帧，(\d+) fps', out)
    if code != 0 or not run or not (run / 'film.mp4').is_file() or not m:
        check(f'{name}: build', False, out.strip().splitlines()[-3:] if out.strip() else f'exit {code}')
        return None, out
    n, fps, w, h = probe(run / 'film.mp4')
    want_n, want_fps = int(m.group(1)), int(m.group(2))
    files = [f for f in ('cues.csv', 'fx.csv', 'check.jpg') if not (run / f).is_file()]
    warn = [l.strip() for l in out.splitlines() if l.startswith('警告') and '警告：无' not in l]
    check(f'{name}: build {time.time() - t:.1f} s, {n} frames @ {fps:g} fps, {w}x{h}'
          + (f'  [warnings: {" | ".join(warn)}]' if warn else ''),
          n == want_n and abs(fps - want_fps) < 1e-6 and w == width and not files,
          f'frames {n}/{want_n}, fps {fps}/{want_fps}, width {w}/{width}, missing {files}')
    return run, out


def tone(path, seconds=40):
    t = np.arange(int(seconds * 22050)) / 22050
    x = (.2 * np.sin(2 * np.pi * 220 * t) * (.6 + .4 * np.sin(2 * np.pi * .05 * t))).astype(np.float64)
    with wave.open(str(path), 'wb') as f:
        f.setparams((1, 2, 22050, 0, 'NONE', 'NONE'))
        f.writeframes((np.clip(x, -.99, .99) * 32767).astype('<i2').tobytes())


def check_rig():
    from PIL import Image, ImageDraw
    sys.path.insert(0, str(SKILL / 'scripts'))
    from rig import Arm, Cam, Look, Painter, person

    def draw(look):
        im = Image.new('RGB', (480, 270))
        p = Painter(ImageDraw.Draw(im), Cam(480))
        args = dict(lean=34, tilt=-.16, swing=.2, gaze=(360, 440),
                    arms=[Arm((22, 34), (1060, 520)), Arm((-14, 30), (900, 600), hand=0)])
        return person(p, look, 920, 450, **args), im.tobytes()

    matches = True
    for facing in (-1, 0, 1):
        for hair in ('short', 'side', 'bun'):
            anchors, image = draw(Look(facing=facing, hair=hair))
            legacy, before = draw(Look(facing=facing, hair=hair, style='classic'))
            matches &= anchors == legacy and image != before
    check('default profile changes the drawing and preserves head and both wrist targets', matches)


def main():
    if hasattr(sys.stdout, 'reconfigure'):
        sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    ap = argparse.ArgumentParser()
    ap.add_argument('--keep', type=Path, help='keep the test episodes here (must not exist yet)')
    ap.add_argument('--width', type=int, default=640, choices=(640, 960, 1280, 1920))
    a = ap.parse_args()
    for tool in ('ffmpeg', 'ffprobe'):
        if not shutil.which(tool):
            sys.exit(f'{tool} not found on PATH')
    tmp = tempfile.TemporaryDirectory()
    work = a.keep.resolve() if a.keep else Path(tmp.name)
    work.mkdir(parents=True, exist_ok=bool(not a.keep))
    check_rig()
    music = work / 'music'
    music.mkdir()
    gen_music.paper_rain(music)
    song = music / 'paper-rain-92.wav'
    eps = work / 'episodes'
    t0 = time.time()

    # every story skeleton and every template that is not tied to one particular song
    cases = [('recipe', r) for r in ('short', 'build-drop', 'wait-reveal', 'repeat')] + \
            [('template', t) for t in ('homework', 'window', 'blank')]
    runs = {}
    for kind, name in cases:
        ep = eps / f'{kind}-{name}'
        code, out = bs('new', ep, f'--{kind}', name, '--music', song)
        if code != 0:
            check(f'{kind} {name}: new', False, out.strip().splitlines()[-3:])
            continue
        runs[name], out = build(f'{kind} {name}', ep, a.width)
        if name == 'homework' and runs[name]:
            check('homework: no pen-nib warning on a correct template', '笔尖' not in out, out)

    # Entrances and delayed keywords must be auditable even after changing songs.
    for name, path in runs.items():
        if not path:
            continue
        with (path / 'caption-beats.csv').open(encoding='utf-8-sig') as fh:
            changes = list(csv.DictReader(fh))
        with (path / 'captions.csv').open(encoding='utf-8-sig') as fh:
            lines = list(csv.DictReader(fh))
        check(name + ': caption beat log', bool(changes) and
              [int(r['frame']) for r in changes] ==
              [f for c in lines for f in sorted({int(c['start']), int(c['hit'])})] and
              all(r['basis'] in ('attack', 'grid') and int(r['frame']) >= int(r['requested_frame'])
                  for r in changes))
    if runs.get('short'):
        ep = eps / 'missing-captions'
        code, out = bs('new', ep, '--from', runs['short'])
        conf = ep / 'film.json'
        d = json.loads(conf.read_text(encoding='utf-8-sig'))
        d['captions'] = []
        conf.write_text(json.dumps(d), encoding='utf-8')
        code, out = bs('check', ep)
        check('no accidental captionless film', code != 0 and '缺少叙事字幕' in out)
        d['caption_mode'] = 'off'
        conf.write_text(json.dumps(d), encoding='utf-8')
        code, out = bs('check', ep)
        check('explicit caption opt-out', code == 0, out[-250:])

    # the pen-nib check: hand put right on the page (the mistake from the RC2 test) must be reported with a fix
    if runs.get('homework'):
        ep = eps / 'pen-on-page'
        ep.mkdir(parents=True)
        d = json.loads((runs['homework'] / 'film.json').read_text(encoding='utf-8-sig'))
        cyc = d['motion']['cycles']['scribble']
        cyc['at'] = [cyc['at'][0], cyc['at'][1] + 40]
        (ep / 'film.json').write_text(json.dumps(d, ensure_ascii=False), encoding='utf-8')
        code, out = bs('build', ep, '--width', a.width, '--music', song)
        check('pen-nib check reports a nib below the page and the at to use',
              code == 0 and re.search(r'笔尖低于纸面.*cycles\.scribble\.at 改成', out) is not None, out[-600:])

    # copying a confirmed project for an art pass keeps the song and every frame
    if runs.get('build-drop'):
        src = runs['build-drop']
        ep = eps / 'copy-of-build-drop'
        code, out = bs('new', ep, '--from', src)
        run, _ = build('copy of build-drop (no --music)', ep, a.width) if code == 0 else (None, out)
        same = run is not None and all((run / f).read_bytes() == (src / f).read_bytes()
                                       for f in ('cues.csv', 'fx.csv'))
        check('copy keeps cues.csv and fx.csv byte-identical', same, out[-400:])

    # music without a beat: graded C/D, no invented grid
    flat = music / 'tone.wav'
    tone(flat)
    code, out = bs('music', flat)
    check('beatless tone is graded C or D, not given a tempo', code == 0 and re.search(r'卡点等级 [CD]', out) is not None,
          out[-400:])

    say(f'\n{len(FAILS)} failed, total {time.time() - t0:.0f} s' + (f'; episodes kept in {work}' if a.keep else ''))
    if FAILS:
        say('failed: ' + '; '.join(FAILS))
    tmp.cleanup() if not a.keep else None
    sys.exit(1 if FAILS else 0)


if __name__ == '__main__':
    main()
