"""可直接复制到单片工程。bs.py ref quick 给出配套镜头。"""
import math
from kit import SetDef, PropDef, shape_geo


def room(ctx, spec, variant):
    p = ctx.p
    p.rect(0, 0, 1920, 1080, '#243452')
    p.rect(140, 112, 1640, 456, '#16223e', 24)
    for i in range(19):
        h = 90 + (i * 61) % 164
        p.rect(196+i*81, 532-h, 69, h, ('#304865', '#394660', '#375776')[i % 3], 6)
    p.rect(0, 940, 1920, 140, '#172239')


def desk(ctx, spec, variant):
    ctx.p.rect(250, 690, 1440, 390, '#52394a', 16)
    ctx.p.rect(238, 690, 1464, 28, '#dda872', 10)


def divider(ctx, spec, g):
    x, y = g['default']
    ctx.p.rect(x-12, y-440, 24, 440, '#83b1cb', 9)
    ctx.p.rect(x-56, y-14, 112, 14, '#b6dae6', 4)


def fan(ctx, spec, g):
    x, y = g['default']
    p = ctx.p
    p.rect(x-56, y-12, 112, 12, '#b6dae6', 6)
    p.rect(x-9, y-160, 18, 150, '#83b1cb')
    y -= 170
    p.circle(x, y, 111, '#b6dae6')
    p.circle(x, y, 104, '#294366')
    for i in range(3):
        a = math.tau * (ctx.f / ctx.fps * spec.get('speed', 1.4) + i/3)
        p.line([(x, y), (x+72*math.cos(a), y+72*math.sin(a))], 38, '#75ced3')
    p.circle(x, y, 21, '#ffe3a6')


def page(ctx, spec, g):
    x, y = g['default']
    p = ctx.p
    p.rect(x-126, y-17, 252, 17, '#e98162', 6)
    p.rect(x-120, y-34, 240, 21, '#fff3d6', 6)
    # 用拍点标记落纸帧。前 0.25 秒开始翻动。
    for hit in spec['hits']:
        t = 1 + (ctx.f - ctx.t(hit)) / (.25 * ctx.fps)
        if 0 <= t <= 1:
            a = t * math.pi
            p.line([(x, y-33), (x+115*math.cos(a), y-33-115*math.sin(a))], 9, '#ffdf9b')


def rays(ctx, f, spec):
    t = (f - ctx.t(spec['at'])) / (.24 * ctx.fps)
    if not 0 <= t < 1:
        return
    x, y = ctx.pos(spec['center'])
    for i in range(8):
        a = i * math.tau / 8
        ctx.p.line([(x+r*math.cos(a), y+r*math.sin(a)) for r in (98+77*t, 148+36*t)],
                   8*(1-t), '#ffd479')


SETS = {'reading': SetDef('reading', ['night'], {'seat': (560, 465), 'desk': (1078, 690)},
                          back=room, occlude=desk)}
PROPS = {'fan': PropDef(shape_geo, fan, keys={'speed'}),
         'page': PropDef(shape_geo, page, keys={'hits'}),
         'divider': PropDef(shape_geo, divider, layer='over')}
FX = {'rays': rays}
