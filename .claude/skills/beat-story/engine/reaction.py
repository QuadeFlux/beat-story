"""Opt-in cue responses. No imports of the shot renderer; no hidden song times."""
import math, bisect
from rig import ease

def clamp(x):
    return max(0.,min(1.,x))

def opt(s,fields,where):
    if not isinstance(s,dict) or set(s)-set(fields.split()):
        raise ValueError(where+' 可用字段 '+fields)
def number(x,lo=0,hi=3):
    if type(x) not in (int,float) or not lo<=x<=hi:
        raise ValueError(f'参数 {x!r} 应在 {lo}–{hi} 之间')
    return x

class Motion:
    def __init__(self,film):
        cfg=film.d['motion']
        opt(cfg,'hits lens cycles','motion')
        self.hits=sorted((film.t(k),number(v)) for k,v in cfg.get('hits',{}).items())
        self.lens=number(cfg.get('lens',0))
        self.cycles={}
        self.events=[]
        self.trace=[]
        for name,s in cfg.get('cycles',{}).items():
            if not name.isidentifier() or name in film.cast:
                raise ValueError('动作 ID 应唯一且不能与人物重名')
            opt(s,'kind at marks rate span lift db sound','cycle '+name)
            kind=s['kind']
            if kind not in ('write','wipe','type'):raise ValueError('kind = write / wipe / type')
            x,y=s['at'];number(x,-4000,4000);number(y,-4000,4000)
            span=number(s.get('span',72),1,1600)
            lift=number(s.get('lift',18),0,300)
            marks=s['marks']; keys=[film.t(k) for k in marks]
            if len(keys)<2 or keys[0]<0 or keys[-1]>film.end or any(b<=a for a,b in zip(keys,keys[1:])):
                raise ValueError('marks 必须按时间递增，至少两个有效锚点')
            rates=s.get('rate',1)
            if not isinstance(rates,list):rates=[rates]*(len(keys)-1)
            if len(rates)!=len(keys)-1:raise ValueError('rate 按相邻 marks 分段')
            frames=[]; meta=[]
            for a,b,rate in zip(keys,keys[1:],rates):
                number(rate,.125,8)
                # Interpolate only between real story contacts. Never invent musical hits.
                count=round((b-a)*film.bpm*rate/(60*film.fps)) if film.bpm else 1
                count=max(1,min(count,int((b-a)*7/film.fps)))
                frames.extend(round(a+i*(b-a)/count) for i in range(count))
            frames.append(keys[-1])
            self.cycles[name]=(kind,x,y,span,lift,frames)
            if type(s.get('sound',True))!=bool:raise ValueError('sound 为 true/false')
            for i,(a,b) in enumerate(zip(frames,frames[1:])):
                # A pen starts on the page, a key bottoms out, a wipe reverses direction.
                contact=a
                free=not any(abs(a-t)<.085*film.fps for t,gain in self.hits if gain)
                fx=s.get('sound',True) and free
                self.trace.append((name,kind,contact,b,'subdivision' if film.bpm else 'story',fx))
                if fx:
                    db=number(s.get('db',1 if kind!='type' else 3),-30,12)
                    self.events.append(dict(frame=contact,sound={'write':'pencil','wipe':'cloth','type':'tap'}[kind],
                        db=db,pan=0,pitch=1+.065*math.sin(i*7.8),level=None,cue=name,seconds=(b-a)/film.fps))
    def point(self,name,f):
        kind,x,y,w,l,F=self.cycles[name]
        i=max(0,min(len(F)-2,bisect.bisect_right(F,f)-1))
        u=clamp((f-F[i])/(F[i+1]-F[i]))
        if kind=='wipe':return x+w*((1-math.cos(math.pi*(u+i)))*.5-.5),y-l*math.sin(math.pi*u)
        if kind=='type':return x+math.sin((i+u)*2.4)*w/2,y-l*math.sin(math.pi*u)
        r=clamp((u-.72)/.28)
        # Return stroke lifted above the page.
        return x+w*(min(u/.72,1)-ease(r)),y-l*math.sin(math.pi*r)-2*math.sin(8*math.pi*min(u/.72,1))
    def response(self,f,fps,kind):
        val=0.
        for t,k in self.hits:
            u=(f-t)*60/fps
            if not 0<=u<110:continue
            if kind=='swing': val+=k*.43*math.sin(.15*u)*math.exp(-u/35)
            if kind=='hop': val+=k*4*clamp(u/16)*(1-clamp(u/16))
            if kind=='flinch':val+=k*math.sin(math.pi*clamp((u-1)/19))
            if kind=='lens':val+=k*math.cos(u*.6)*math.exp(-u/4) if u<20 else 0
        return val

def response(c,kind):
    m=c.film.motion
    return m.response(c.f,c.fps,kind) if m else 0

def toss(c,s):
    """One prop, one trajectory. Sample source at release, not at current hand position."""
    p=s['toss']
    opt(p,'from release land arc bounce','toss')
    release,land=c.t(p['release']),c.t(p['land'])
    if not c.f0<=release<land<c.f1:raise ValueError('toss 的 release 和 land 应在同一镜内按时间递增')
    if c.f<=release:return c.pos(p['from'])
    x,y=c.pos(s['at'])
    if c.f>=land:
        v=(c.f-land)*60/c.fps
        return x,y-number(p.get('bounce',12),0,120)*abs(math.sin(v*.48))*math.exp(-v/5)
    old=c.f,c._memo
    try:
        c.f,c._memo=release,{}
        sx,sy=c.pos(p['from'])
    finally:c.f,c._memo=old
    u=(c.f-release)/(land-release)
    return sx+(x-sx)*u,sy+(y-sy)*u-number(p.get('arc',50),0,1600)*4*u*(1-u)

def sound(e,rng,sr):
    import numpy as np
    pencil=e['sound']=='pencil'
    length=min(.48,e['seconds']*(.69 if pencil else .91))
    t=np.arange(max(64,round(sr*length)))/sr; u=t/length
    n=rng.standard_normal(len(u))
    def blur(k):return np.convolve(n,np.ones(k)/k,'same')
    if pencil:
        y=(blur(6)-blur(28))*(.45+.55*np.sin(2*np.pi*2.5*u)**2)
        y+=.035*np.sin((1700*t+2*np.sin(36*t))*math.tau*e['pitch'])
    else:y=(blur(16)-blur(105))*np.sin(math.pi*u)**.6
    y*=np.minimum(1,u*20)*np.minimum(1,(1-u)*12)
    return y/max(.0001,max(abs(y)))

def pencilcup(c,s,g):
    p=c.p;x,y=g['x'],g['y'];v=response(c,'swing')
    for i,col in enumerate(['#e59969','#f9d16a','#95ddd6']):
        a=x+(i-1)*11;b=x+(i-1)*27+v*34;h=y-109+12*i
        p.line([(a,y-21),(b,h)],8,col)
        p.line([(b,h),(b,h-6)],5,'#f7e1c2')
    p.poly([(x-34,y-64),(x+34,y-64),(x+27,y),(x-27,y)],'#315179')
    p.rect(x-34,y-66,68,7,'#9bdedf',3)
    p.rect(x-23,y-40,46,18,'#e6aa55',3)
    p.line([(x-16,y-31),(x+7,y-31)],3,'#774348')

def charm(c,s,g):
    p=c.p; x,y=g['x'],g['y']; v=response(c,'swing')*s.get('strength',1)
    L=s.get('length',160); a=x+L*math.sin(v); b=y+L*math.cos(v)
    p.line([(x,y),(a,b)],3,'#95acc5')
    p.circle(a,b-21,5,'#fff4da')
    p.poly([(a+math.sin(i*math.pi/5+v)*r,b-math.cos(i*math.pi/5+v)*r)
            for i,r in enumerate([26,12]*5)],s.get('color','#ffd180'))
def register(kit):
    return {'pencilcup':kit.PropDef(kit.simple_geo(28),pencilcup),
            'charm':kit.PropDef(kit.simple_geo(0),charm,layer='back',keys=['length','color','strength'])}
