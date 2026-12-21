"""Run with python tests/test_quick.py. Uses only local synthetic audio."""
import json
import tempfile
from pathlib import Path

from smoke import SKILL, bs, gen_music, probe


def run(*args, fail=False):
    status, output = bs(*args)
    assert (status == 1 if fail else status == 0), (args, status, output)
    return output


def test_first_cut():
    with tempfile.TemporaryDirectory() as temp:
        base = Path(temp)
        gen_music.paper_rain(base)
        wav = base / 'paper-rain-92.wav'
        assert 'FFmpeg' in run('doctor')
        assert '44.345' in run('onsets', wav, 44, 45)
        run('onsets', wav, 45, 44, fail=True)
        run('onsets', wav, 45, 99, fail=True)
        assert 'glasses_slip' in run('ref', 'actor')
        assert 'SetDef' in run('ref', 'custom')
        run('ref', 'sets', 'props', 'fx', 'json', 'motion', 'revise')
        shot = json.loads(run('ref', 'quick').split('```json')[1].split('```')[0])
        print('PASS doctor, references and independent onsets')
        ep = base / 'episode'
        new = ('new', ep, '--recipe', 'short', '--music', wav, '--seconds', 20, '--brief')
        for invalid in [('--align',), ('--start', 2, '--climax', 44), ('--reveal-pos', 1),
                        ('--seconds', 'nan'), ('--align', '--start', 30, '--climax', 44)]:
            run(*new, *invalid, fail=True)
            assert not ep.exists()
        run(*new, '--start', 32)
        start = json.loads((ep/'film.json').read_text(encoding='utf8'))['music']
        assert start['start'] == 32 and 'at' not in start['anchor']
        ep = base / 'reading'
        # Deliberately off the strong 44.345 s attack.
        run('new', ep, *new[2:], '--climax', 44.3, '--reveal-pos', .8, '--align', '--extras')
        path = ep / 'film.json'
        d = json.loads(path.read_text(encoding='utf8'))
        assert (ep/'custom.py').read_bytes() == (SKILL/'examples/custom.py').read_bytes()
        assert next(c['pos'] for c in d['cues'] if c['id'] == 'reveal') == .8
        d['shots'] = [shot]
        d['captions'] = [{'from':'try', 'to':'hold', 'text':'他已经翻了十页。', 'key':'十页'},
                         {'from':'reveal', 'to':'black', 'text':'原来是风扇翻的。', 'key':'风扇'}]
        path.write_text(json.dumps(d), encoding='utf8')
        run('build', ep, '--width', 640, '--jobs', 2)
        out = ep / 'runs/v01'
        assert probe(out/'film.mp4') == (1200, 60, 640, 360)
        plan = json.loads((out/'timing.json').read_text(encoding='utf8'))
        assert plan['seg']['anchor'] == 44.3
        assert abs(plan['seg']['start'] + plan['frames']['reveal']/60 - 44.3) < .000001
        print('PASS start, manual anchor, frame alignment and 20 s reading scene')
        a = shot['actors'][0]
        a['facing'] = -1
        path.write_text(json.dumps(d), encoding='utf8')
        run('still', ep, 'hold', 'react')
        a.update(eyes='sleep', slump=2, glasses_slip=-1)
        path.write_text(json.dumps(d), encoding='utf8')
        msg = run('check', ep, fail=True)
        assert all(key in msg for key in ['eyes', 'slump', 'glasses_slip']), msg
        print('PASS both facings and invalid pose diagnostics')


if __name__ == '__main__':
    test_first_cut()
