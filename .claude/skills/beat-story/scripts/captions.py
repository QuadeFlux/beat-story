"""Frame-locked story captions for a finished CFR MP4. Keep the original audio."""
import argparse, csv, json, subprocess as sp, math
from pathlib import Path
from fractions import Fraction as Q

def stamp(ms,ass=False):
    v=ms//10 if ass else ms
    t,frac=divmod(v,100 if ass else 1000)
    m,s=divmod(t,60)
    h,m=divmod(m,60)
    return f'{h}:{m:02}:{s:02}.{frac:02}' if ass else f'{h:02}:{m:02}:{s:02},{frac:03}'

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('video',type=Path)
    p.add_argument('plan',type=Path)
    p.add_argument('--out',type=Path,required=True)
    p.add_argument('--text-only',action='store_true')
    args=p.parse_args()
    data=json.loads(args.plan.read_text(encoding='utf-8-sig'))
    video=args.video.resolve(strict=True)
    stream=json.loads(sp.check_output(['ffprobe','-v','error','-select_streams','v:0','-show_entries',
        'stream=width,height,avg_frame_rate,nb_frames,start_time,r_frame_rate','-of','json',str(video)]))['streams'][0]
    fps=Q(stream['avg_frame_rate'])
    n=int(stream['nb_frames'])
    if fps!=Q(str(data['fps'])) or fps!=Q(stream['r_frame_rate']) or abs(float(stream.get('start_time',0)))>.001:
        p.error('Use matching CFR video and plan fps with a zero start.')
    if data.get('frames',n)!=n:p.error('plan length differs from video')
    W,H=stream['width'],stream['height']
    font=data.get('font','Microsoft YaHei')
    if any(ch in font for ch in ',{}\r\n'):p.error('invalid font name')
    size=round(min(W,H)*.078)
    ass=[f"""[Script Info]
ScriptType: v4.00+
PlayResX: {W}
PlayResY: {H}
WrapStyle: 2
ScaledBorderAndShadow: yes
YCbCr Matrix: TV.709

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Story,{font},{size},&H00FFFFFF,&H00FFFFFF,&H22160E08,&H88050302,-1,0,0,0,100,100,0,0,1,{max(1.4,round(size*.048,2))},{max(1,round(size*.04))},5,0,0,0,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text"""]
    srt=[];rows=[];prev=0
    # ASS times in centiseconds. Switch in the interval just before frame f.
    def when(f):return max(0,math.floor((f-Q(1,5))*100/fps))*10
    def event(a,b,t):ass.append(f'Dialogue: 0,{stamp(when(a),True)},{stamp(when(b),True)},Story,,0,0,0,,{t}')
    for i,r in enumerate(data['captions'],1):
        a,b=r['start'],r['end']
        if type(a)!=int or type(b)!=int or not prev<=a<b<=n:p.error(f'bad interval or overlap at {i}')
        prev=b
        line=r['text'];key=r.get('key','');hit=r.get('hit',a)
        if not line or any(v in line for v in '{}\\\r\n') or key not in line or type(hit)!=int or not a<=hit<b:p.error(f'bad text/key/hit at {i}')
        x,y=r.get('pos',[.5,.86]);sz=round(size*r.get('scale',1))
        if not (.08<=y<=.92 and .1<=x<=.9 and sz>0):p.error('invalid position or size')
        width=sum(.58 if ord(c)<128 else 1 for c in line)
        if width*sz>2*W*min(x-.045,.955-x):p.error(f'caption {i} too wide, split it or reduce scale')
        if width*float(fps)/(b-a)>8.5:print('WARN: check reading time',i)
        col={'gold':'59CCFF','blue':'FFE599','red':'9AA0FF','green':'ADF8A6'}.get(r.get('color','gold'),'68D4FF')
        # The first visible frame is full opacity. Settle once, then hold still.
        settle=min(160, max(1, when(b)-when(a)-10))
        X,Y=round(x*W),round(y*H)
        style=rf'{{\an5\fs{sz}\fsp{round(sz*.028,2)}\blur0.4}}'
        position=rf'{{\pos({X},{Y})}}'
        lift=rf'{{\move({X},{Y+round(.16*sz)},{X},{Y},0,{settle})}}'
        enter=rf'{{\fscx104\fscy104\t(0,{settle},0.55,\fscx100\fscy100)}}'
        white=r'{\1c&HEBFAFF&}'
        accent=rf'{{\1c&HA8F5FF&\t(0,155,\1c&H{col}&)}}'
        reveal=r.get('reveal',False)
        if reveal and not key:p.error('reveal requires a keyword: '+str(i))
        first=line[:line.index(key)] if reveal else line
        if hit>a and first:
            # Reserve the suffix width so the first words never jump sideways.
            hidden=r'{\alpha&HFF&}'+line[len(first):] if reveal else ''
            event(a,hit,style+lift+enter+white+first+hidden)
        marked=line.replace(key,accent+key+white,1) if key else line
        event(hit,b,style+(position if hit>a and first else lift+enter)+white+marked)
        for lo,hi,txt in ([(a,hit,first),(hit,b,line)] if reveal else [(a,b,line)]):
            if hi>lo and txt:srt.append(f'{len(srt)+1}\n{stamp(round(lo*1000/fps))} --> {stamp(round(hi*1000/fps))}\n{txt}\n')
        rows.append([a,b,hit,round(float(hit/fps),4),line,key,r.get('role','')])
    if not rows:p.error('empty plan')
    out=args.out.resolve()
    out.mkdir(parents=True,exist_ok=False)
    (out/'story.ass').write_text('\n'.join(ass)+'\n',encoding='utf-8-sig')
    (out/'story.srt').write_text('\n'.join(srt)+'\n',encoding='utf-8-sig')
    (out/'captions.json').write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding='utf8')
    with (out/'captions.csv').open('w',encoding='utf-8-sig',newline='') as fh:
        w=csv.writer(fh);w.writerow(['start','end_exclusive','hit','hit_s','text','keyword','role']);w.writerows(rows)
    if not args.text_only:
        result = sp.run(['ffmpeg','-v','error','-xerror','-nostdin','-n','-i',str(video),'-map','0:v:0','-map','0:a?',
                '-vf','ass=story.ass','-c:v','libx264','-preset','veryfast','-crf','15','-pix_fmt','yuv420p',
                '-c:a','copy','-movflags','+faststart','film.mp4'],cwd=out, stderr=sp.PIPE)
        if result.returncode:
            error = result.stderr.decode('utf8', 'replace').strip().splitlines()
            p.exit(1, (' | '.join(error[:3]) or f'FFmpeg exited with code {result.returncode}') + '\n')
    print(len(rows),'captions',n,'frames',fps,'fps')
if __name__=='__main__':main()
