"""Late-night study set. One cached backdrop, procedural moving accents."""
from PIL import Image, ImageDraw, ImageFilter
import math,random
import reaction

def room():
    from kit import gradient, clock_face
    im=Image.new('RGB',(1920,1080),'#16182e')
    d=ImageDraw.Draw(im)
    gradient(d,(0,0,1920,1080),(24,26,53),(78,55,72))
    d.polygon([(0,0),(1300,0),(0,844)],fill='#232843')
    d.polygon([(0,670),(800,292),(800,570),(0,1020)],fill='#353957')
    rng=random.Random(412)
    # Distant windows, a crescent in a violet gradient and reflected strips of street light.
    d.rectangle((92,81,838,589),fill='#10162f')
    gradient(d,(112,100,818,566),(23,41,89),(211,122,121))
    for i in range(57):
        x,y=rng.randrange(116,810),rng.randrange(104,410)
        d.ellipse((x-1,y-1,x+1,y+1),'#ece5c7')
    for j,col in enumerate(['#695385','#383965','#202b50']):
        x=112
        while x<818:
            w=rng.randrange(38,102);h=rng.randrange(320,492)+j*36
            d.rectangle((x,h,min(x+w,818),565),fill=col)
            for r in range(x+7,min(x+w-8,812),14):
                for y in range(h+13,556,20):
                    if rng.random()<.28:d.rectangle((r,y,r+5,y+9),fill=rng.choice(['#f4b877','#f7da95','#729cd7']))
            x+=w+2
    d.rectangle((150,100,158,568),fill='#53608a')
    d.rectangle((314,100,331,565),fill='#10192f')
    d.rectangle((806,100,818,565),fill='#56688b')
    d.rectangle((70,565,860,602),fill='#181a35')
    d.rectangle((70,565,860,571),fill='#8283a1')
    d.polygon([(0,0),(180,0),(170,65),(86,450),(137,700),(0,725)],'#122038')
    # Soft pool on the wall.
    mask=Image.new('L',im.size,0)
    ImageDraw.Draw(mask).ellipse((650,251,1600,891),fill=185)
    im.paste('#af6952',(0,0,1920,1080),mask.filter(ImageFilter.GaussianBlur(166)))
    d=ImageDraw.Draw(im)
    for x in [1514,1800]:
        d.rectangle((x,90,x+200,1003),'#171932')
        d.rectangle((x+6,90,x+14,1003),'#2b2a42')
    for y in [273,475,679]:
        x=1520
        while x<1908:
            h=rng.randint(85,146); w=rng.randint(23,44)
            d.rectangle((x,y-h,x+w,y),'#393352' if x%3 else '#744458')
            d.rectangle((x+5,y-h+12,x+w-5,y-h+15),'#966466')
            x+=w+4
        d.rectangle((1500,y,1920,y+15),'#15152c')
    d.rectangle((0,1006,1920,1079),'#16162d')
    d.ellipse((392,983,1770,1052),'#111128')
    for x in [900,1548]:
        d.rectangle((x,702,x+47,1050),'#231b32')
        d.rectangle((x,722,x+9,1050),'#784842')
    d.rounded_rectangle((862,688,1624,727),7,'#4e2d37')
    d.rectangle((872,695,1616,709),'#ab5a43')
    d.rectangle((868,688,1618,695),'#ffd599')
    d.rectangle((934,728,1548,834),'#2f2338')
    d.rectangle((964,738,1518,803),'#67404a')
    d.rounded_rectangle((1203,758,1283,772),7,'#d89b64')
    clock_face(d,1080,230,65,'#fff0c9','#312441')
    d.arc((1014,164,1146,296),20,145,fill='#ffca81',width=4)
    # Hanging brass light.
    d.line((1280,0,1280,99),fill='#160f22',width=7)
    d.rounded_rectangle((1254,78,1306,131),12,'#c97849')
    d.polygon([(1242,104),(1318,104),(1365,174),(1195,174)],'#e69a50')
    d.ellipse((1194,158,1366,184),'#ffcf7a')
    d.ellipse((1255,162,1305,203),'#ffefad')
    return im

def sky(c):
    p=c.p
    u=c.f/c.film.end
    x=716-258*u; y=238-62*math.sin(u*math.pi)
    p.circle(x,y,44,'#fff8cc')
    p.circle(x+18,y-14,41,'#374882')
    for i in range(3):
        a=x-84+i*54
        p.line([(a-6,y+65+i*10),(a+45,y+65+i*10)],3,'#a398b2')
    p.line([(371,130),(401,130)],3,'#b7d6ea')

def lighting(c,s):
    from kit import glow
    if not c.on(s.get('lamp'),True):return
    p=c.p
    v=reaction.response(c,'lens')
    glow(c,[('poly',[(1199,171),(1361,171),(1600,693),(756,693)])],'#ffbb5e',.075+.038*v,24)
    glow(c,[('ell',1280,171,72,44)],'#ffca6c',.73-.21*abs(v),43)
    for i in range(15):
        t=c.f/c.fps
        x=966+(i*73)%460+20*math.sin(t*.7+i)
        y=302+(i*137-t*16)%340
        if i%3 or math.cos(t*3+i)>0:p.circle(x,y,1.55,'#ffd28c')
