"""Original shot-specific scenery for 熄灯以后. All coordinates are world units."""
from functools import lru_cache
from PIL import Image,ImageDraw,ImageFilter,ImageChops
import math, random
import numpy as np
from rig import mix,clamp

W,H=1920,1080
def rgb(c):
    return tuple(bytes.fromhex(c.lstrip('#'))) if isinstance(c,str) else c
def blend(a,b,t):
    return tuple(round(n) for n in mix(rgb(a),rgb(b),t))
def ramp(d,rect,a,b):
    x,y,w,h=rect
    for i in range(h):
        d.line((x,y+i,x+w,y+i),blend(a,b,i/h))
def glint(d,x,y,r,col):
    d.polygon([(x-r,y),(x-r*.2,y-r*.18),(x,y-r*1.6),(x+r*.2,y-r*.18),
               (x+r,y),(x+r*.2,y+r*.18),(x,y+r*1.6),(x-r*.2,y+r*.18)],col)
def bloom(im,rect,col,blur,amount=1):
    l=Image.new('L',(480,270))
    ImageDraw.Draw(l).ellipse(tuple(int(x/4) for x in rect),round(255*amount))
    l=l.filter(ImageFilter.GaussianBlur(blur/4)).resize(im.size,Image.Resampling.BILINEAR)
    im.paste(col,(0,0,W,H),l)
def grain(im):
    a=np.array(im,dtype=np.int16)
    n=np.random.default_rng(7).normal(0,2.4,(H,W,1)).astype(np.int16)
    return Image.fromarray(np.clip(a+n,0,255).astype('uint8'))

@lru_cache(None)
def tower():
    im=Image.new('RGB',(W,H));d=ImageDraw.Draw(im);rnd=random.Random(88)
    ramp(d,(0,0,W,H),'0c1434','5997b4')
    bloom(im,(-300,20,1010,970),'#70c1cc',218,.46)
    bloom(im,(1330,120,2330,820),'#ac89c1',192,.65)
    for i in range(400):
        x,y=rnd.randrange(W),rnd.randrange(520)
        d.point((x,y),'#c9e9fb')
        if i%21==0:glint(d,x,y,rnd.randint(2,5),'#d9f5fa')
    # A real crescent-shaped cutout above the rooftop.
    bloom(im,(1230,-20,1430,166),'#8ab2fc',76,.35)
    d=ImageDraw.Draw(im)
    d.ellipse((1290,31,1360,101),'#ffedbe')
    d.ellipse((1303,22,1367,86),'#202f56')
    for i in range(30):
        x=rnd.randrange(-100,W);y=rnd.randint(270,729);w=rnd.randint(50,180)
        d.rectangle((x,y,x+w,H),'#243b5b')
        for u in range(x+8,x+w-6,16):
            for v in range(y+12,820,19):
                if rnd.random()<.45:d.rectangle((u,v,u+6,v+9),rnd.choice(['#7594b0','#e6ad80','#485e86']))
    # Tank, poles and clotheslines.
    for x,y in [(280,119),(1580,145),(1290,162)]:
        d.rectangle((x,y,x+6,224),'#081126')
        for dy in [3,11,29]:d.line((x-24,y+dy,x+34,y+dy-5),'#111a34',3)
    d.rectangle((468,133,625,188),'#131e39')
    d.polygon([(454,134),(489,119),(600,119),(638,134)],'#1d2a49')
    d.rectangle((501,148,525,170),'#385674')
    for x in range(830,1100,41):d.line((x,166,x,191),'#17213a',3)
    d.line((830,166,1100,166),'#17213a',3)
    ramp(d,(113,184,1694,896),'223354','0a0e23')
    d.rectangle((102,179,1818,190),'#0e152c')
    d.line((102,179,1818,179),'#77a7bd',3)
    d.rectangle((112,194,1809,201),'#10192d')
    for x in (127,155,470,1446,1763,1791):
        d.rectangle((x,192,x+7,1050),'#111932')
        d.line((x,191,x,977),'#314969',2)
    for j in range(7):
        y=252+j*98
        d.rectangle((115,y+40,1805,y+48),'#0b132a')
        d.line((115,y+40,1805,y+40),'#3e4b69',2)
    for j in range(7):
        for i in range(11):
            x,y=960+148*(i-5),252+j*98
            d.rectangle((x-55,y-36,x+55,y+34),'#080e20')
            d.rectangle((x-51,y-32,x+51,y+31),rnd.choice(['#253956','#273956','#182742','#20324e']))
            d.polygon([(x-49,y+26),(x-49,y+12),(x+6,y-32),(x+23,y-32)],'#304466')
            d.line((x,y-32,x,y+34),'#111a32',5)
            d.rectangle((x-56,y+32,x+56,y+36),'#46577a')
            if rnd.random()<.25:
                d.rectangle((x+22,y+20,x+41,y+32),'#121e34')
    # Dark trees frame the lit windows.
    for i in range(440):
        x=rnd.randrange(-24,1950);y=rnd.randint(992,1110)-max(0,260-min(x,W-x))
        r=rnd.randrange(11,68)
        d.ellipse((x-r,y-r,x+r,y+r),rnd.choice(['#080c20','#0d1630','#0b1229']))
    return im

HEART=['00110001100','01111011110','01111111110','00111111100',
       '00011111000','00001110000','00000100000']
@lru_cache(19)
def exterior(state):
    im=tower().copy();d=ImageDraw.Draw(im);rnd=random.Random(28)
    l=Image.new('RGB',(W,H));g=ImageDraw.Draw(l)
    for j in range(7):
        for i in range(11):
            lit=rnd.random()>.39
            center=i==5 and j==2
            on= center and state in ('start','half','one')
            if state in ('start','half') and lit and (state=='start' or j>3):on=True
            if state in ('all','pulse','love','shine'):
                on=state=='all' or HEART[j][i]=='1' or state=='pulse' and j<4
            if not on:continue
            x,y=960+148*(i-5),252+j*98
            warm=state in ('pulse','love','shine')
            fire=warm and HEART[j][i]=='1'
            a,b=('#ff8954','#fff4ad') if not fire else ('#ff7049','#ffe397')
            if not fire and not center and (i+3*j)%4==1:a,b='#cb7893','#ffb78b'
            ramp(d,(x-50,y-31,100,62),a,b)
            curtain='#b85449' if fire else '#a66655'
            for sign in (-1,1):
                v=x+sign*50
                w=10+(i*27+j*13+sign*4)%18
                d.polygon([(v,y-31),(v-sign*w,y-31),(v-sign*8,y+9),(v-sign*15,y+31),(v,y+31)],curtain)
            d.line((x,y-31,x,y+31),'#723742',4)
            d.line((x-49,y-20,x+49,y-20),'#7c4143',2)
            if center:
                d.ellipse((x+13,y-4,x+27,y+10),'#644052')
                d.ellipse((x+15,y-8,x+22,y-2),'#644052')
                d.polygon([(x+9,y+30),(x+13,y+12),(x+23,y+6),(x+32,y+30)],'#614052')
                d.line((x-20,y+10,x-20,y+27),'#8a4145',3)
                d.polygon([(x-33,y+12),(x-26,y+2),(x-14,y+2),(x-7,y+12)],'#fffce1')
            if (i+j)%3==0:d.rectangle((x-39,y+22,x-14,y+30),'#995348')
            g.rectangle((x-48,y-32,x+48,y+32),(230,74,13) if fire else (180,87,24))
    haze=l.resize((480,270)).filter(ImageFilter.GaussianBlur(9)).resize(im.size)
    im=ImageChops.add(im,haze)
    if state in ('all','pulse','shine'):bloom(im,(282,172,1628,920),'#ffae60',200,.13)
    return grain(im)

def state_at(ctx,f):
    seq=[('off1','half'),('off2','one'),('gone','none'),('reply1','one'),('gap','none'),
         ('reply2','one'),('quiet','none'),('reveal','all'),('heart','pulse'),('heart2','love'),('last','shine')]
    return next((v for k,v in reversed(seq) if f>=ctx.t(k)),'start')
def lit(ctx,f):
    return any(ctx.t(a)<=f<ctx.t(b) for a,b in [('click1','up1'),('click2','up2'),('third','out'),('last','end')])

@lru_cache(12)
def room(state,on):
    im=Image.new('RGB',(W,H));d=ImageDraw.Draw(im)
    ramp(d,(0,0,W,H),'14182e','253356')
    im.paste(exterior(state).resize((1290,726),Image.Resampling.LANCZOS),(589,0))
    bloom(im,(300,0,1230,800),'#4f86c9',223,.26)
    d=ImageDraw.Draw(im)
    for x in (574,1560,1834):
        d.rectangle((x-16,0,x+15,734),'#070d21')
        d.line((x+15,0,x+15,734),'#70a2ba',3)
    d.rectangle((519,712,1898,756),'#10152c')
    d.rectangle((520,710,1900,716),'#63869c')
    # Blue linen and a few soft reflections on glass.
    for x in range(2):
        X=lambda z: (z+85 if x==0 else W-z+100)
        d.polygon([(X(-110),0),(X(260),0),(X(167),560),(X(213),909),(X(-110),880)],'#131832')
        for i in range(5):
            u=247-i*53
            d.polygon([(X(u),0),(X(u-38),0),(X(u-92),564),(X(u-60),875),(X(u-59),543)],
                      '#222d4b' if i==0 else '#1c223d')
        d.line((X(0),522,X(176),560),'#434769',17)
    d.rounded_rectangle((280,548,491,1049),radius=73,fill='#383b5a',outline='#70617b',width=4)
    d.rounded_rectangle((290,556,475,1043),radius=58,fill='#272946')
    if on:
        bloom(im,(470,412,1480,948),'#ffa45a',146,.56)
        mask=Image.new('L',im.size)
        ImageDraw.Draw(mask).polygon([(885,535),(1040,527),(1210,819),(550,812)],83)
        im.paste('#ffbe6e',(0,0,W,H),mask.filter(ImageFilter.GaussianBlur(33)))
    return grain(im)
def vista(c,f,s):
    state=state_at(c,f)
    inside=s['indoor']
    pic=room(state,lit(c,f)) if inside else exterior(state)
    cam=c.cam
    x,y=cam.cx,cam.cy
    a,b=960/cam.zoom,540/cam.zoom
    c.im=pic.transform(c.im.size,Image.Transform.EXTENT,(x-a,y-b,x+a,y+b),resample=Image.Resampling.BILINEAR)
    p=c.p
    if not inside:
        for k in range(18):
            x=68+k*103
            glint(p.d,*cam.p(x,40+(k*137)%119),cam.n(2+2*math.sin(f*.05+k)),'#b7e8f7')
        if f>=c.t('reveal'):
            age=f-c.t('reveal')
            for i in range(64):
                t=(age-i%22)*.018
                if t<0:continue
                a=i*2.4
                x=960+math.cos(a)*(185+i%10*62+110*t)
                y=513+math.sin(a)*(90+i%11*26+85*t)-40*t
                glint(p.d,*cam.p(x,y),cam.n(max(0,math.sin(t*3.2))*10),'#fff7c4')
def desk(c,f,s):
    p=c.p;on=lit(c,f)
    color=lambda a,b:b if on else a
    p.rect(170,810,1750,280,color('#292844','#613f40'))
    p.rect(165,810,1755,7,color('#737599','#ffcc83'))
    p.rect(162,863,1760,217,'#101327')
    p.rect(162,862,1760,8,color('#453653','#946048'))
    p.ellipse(952,827,418,22,color('#575678','#eca761'))
    # Loose notebook and fountain pen.
    for k in (-1,1):
        p.poly([(777,791),(777+k*172,784),(799+k*163,833),(783,836)],color('#908da4','#fff0bd'))
        for a in range(6):
            p.line([(793+25*k,795+a*6),(796+132*k,792+a*6)],1.35,color('#6c6986','#bd815a'))
    p.line([(627,831),(791,807)],8,'#14203a')
    p.line([(652,827),(670,824)],8,'#65caca')
    # Lamp base, copper hinges, adjustable shade.
    p.ellipse(1065,816,139,17,'#12162d')
    p.rect(932,781,258,32,'#15213b',12)
    p.rect(937,778,244,11,color('#537798','#df9560'),5)
    for col,width in [('#101937',32),(color('#577490','#bc6951'),19)]:
        p.line([(1114,782),(1237,577),(1042,404)],width,col)
    for x,y in [(1114,782),(1237,577),(1042,404)]:
        p.circle(x,y,25,'#161b35');p.circle(x,y,16,color('#647d93','#eda061'));p.circle(x,y,6,'#243354')
    p.rect(941,769,53,14,color('#6ed7d1','#fff2bb'),6)
    p.ellipse(969,527,107,22,color('#55597a','#ffde76'))
    p.circle(972,518,38,color('#71809b','#fffad2'))
    p.poly([(858,530),(952,403),(979,384),(1048,396),(1074,418),(1082,530)],color('#32667d','#c36337'))
    p.poly([(957,404),(987,385),(1032,393),(999,401),(948,520),(883,522)],color('#457e90','#e7904e'))
    p.ellipse(970,528,113,10,color('#89b5bd','#ffcd70'))
    p.ellipse(970,530,102,7,color('#354660','#fffde6'))
    if on:p.ellipse(970,536,29,14,'#fffdec')
    # Books, index tabs and a potted sprout.
    for j,(w,col) in enumerate([(250,'#564769'),(212,'#965567'),(233,'#30677a')]):
        x,y=1410+13*j,781-j*39
        p.rect(x,y,w,38,col,5)
        p.rect(x+13,y+6,w-14,24,color('#9a93aa','#dbc29e'),4)
        p.line([(x+32,y+19),(x+w-10,y+19)],2,'#706584')
        p.rect(x+52,y+18,28,25,'#e2a954')
    p.poly([(1480,627),(1580,627),(1560,702),(1498,702)],'#815064')
    for i in range(7):
        x,y=1531+math.sin(i*5)*60,581+math.cos(i*5)*34
        p.line([(1530,635),(x,y)],4,'#397d7e')
        p.poly([(x,y+8),(x-18,y-17),(x-14,y-43),(x+6,y-31),(x+9,y-20)],'#51aaa1' if i%2 else '#276d79')
    p.rect(1472,621,115,16,'#b87a7c',4)
def motes(c,f,s):
    p=c.p;cam=c.cam
    for i in range(32):
        x=(i*337+f*.32)%1800+105
        y=(i*271-f*.34)%768
        p.circle(x,y,1.1+i%3*.45,'#f2cd90' if lit(c,f) else '#6385a6')
    for cue in ('click1','click2','third','last'):
        age=f-c.t(cue)
        if 0<=age<17:
            t=age/17
            r=30+66*(1-(1-t)**2)
            for j in range(3):
                a=-1.55+.43*j
                x=974+r*math.cos(a)
                y=752+r*math.sin(a)
                p.line([(x,y),(x+(1-t)*20*math.cos(a),y+(1-t)*20*math.sin(a))],max(1,5*(1-t)),'#fff4bc')
            break
    if lit(c,f):
        x,y=cam.p(968,545)
        r=cam.n(176)
        lamp=glare(2*r)
        c.im.paste(lamp,(x-r,y-r),lamp)
    # A moving reflection on the glasses comes from the window, never before the reveal.
    if c.t('wake')<=f<c.t('again') or f>=c.t('back'):
        age=f-c.t('back') if f>=c.t('back') else f-c.t('wake')
        if age<33:
            geo=c.actor('A')
            hx,hy=geo['head']
            a=geo['tilt']
            xx=hx+1.9*(39*math.cos(a)+2*math.sin(a))
            yy=hy+1.9*(39*math.sin(a)-2*math.cos(a))
            t=age/33
            glint(p.d,*cam.p(xx+28,yy-18),cam.n(19*math.sin(math.pi*t)),'#fff5b6')
            p.line([(xx-19+21*t,yy-10),(xx-11+21*t,yy-19)],3,'#ffdfa4')
    if f>=c.t('back'):
        for k in range(6):
            t=clamp((f-c.t('back')-k*2)/47.)
            glint(p.d,*cam.p(588+k*32+25*t,307+k%3*48-t*98),cam.n(math.sin(t*math.pi)*10),'#fffab6')
@lru_cache(1)
def basic_glow():
    a=Image.new('RGBA',(128,128),'#ffbd69')
    yy,xx=np.mgrid[-64:64,-64:64]
    a.putalpha(Image.fromarray((146*np.maximum(0,1-np.sqrt(yy*yy+xx*xx)/64)**2).astype('uint8')))
    return a
@lru_cache(4)
def glare(n):
    return basic_glow().resize((n,n))
PROPS={'vista':vista,'desk':desk,'motes':motes}
