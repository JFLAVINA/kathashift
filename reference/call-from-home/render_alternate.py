"""A 39.5-second suspense edit using the existing illustrated stage and rigs."""
from pathlib import Path
P=Path(__file__).resolve().parent
# Reuse the reviewed stage, character rig, lighting and camera helpers.
stage=(P/'render_blocking.py').read_text(encoding='utf8').split('def make(t,sub=True):')[0]
exec(compile(stage,str(P/'render_blocking.py'),'exec'),globals())
Q=P/'alternate-cut'
lines=json.loads((Q/'words.json').read_text(encoding='utf8'))
D=39.5
groups=[]
for line in lines:
 words=line['words'];tokens=line['text'].split()
 for i,w in enumerate(words):
  w['label']=tokens[i] if len(tokens)==len(words) else w['word']
 groups.extend(words[i:i+4] for i in range(0,len(words),4))

def captions(im,t):
 for g in groups:
  if g[0]['start']-.035<=t<=g[-1]['end']+.10:
   d=ImageDraw.Draw(im,'RGBA');ws=[w['label'] for w in g]
   widths=[d.textlength(w+' ',font=F) for w in ws]
   x=(W-sum(widths))/2;y=1120
   panel(im,(max(12,x-16),y-9,min(W-12,x+sum(widths)+14),y+46),
         fill=(9,15,24,234),stroke=(75,82,91,230))
   for w,wd,meta in zip(ws,widths,g):
    col=(255,190,76,255) if meta['start']-.02<=t<meta['end']+.03 else (249,242,226,255)
    txt(d,(x,y),w,F,col);x+=wd
   return
def hero(t,kind='hero',look=0,tense=1,x=310):
 im=plates['room'].copy();rain(im,t,(12,130,280,690))
 place(im,kind,t,x,382,690,look=look,tense=tense)
 return im
def shot(t):
 if t<2.95:
  im=plates['door'].copy()
  shake=sum(pulse(t,k,.06) for k in [0,.22,.44])
  return crop(im,2.22+.09*ramp(t,0,2.95),515+1.8*shake,665)
 if t<5.55:
  im=plates['room'].copy();rain(im,t,(12,130,280,690))
  dist,phase,amp=travel(t,3.1,5.5,45,48*(690/800)*.84)
  place(im,'hero',t,265+dist,382,690,look=.4,tense=.7,
        phase=phase,amount=amp)
  return crop(im,1.09+.07*ramp(t,2.95,5.55),407,650)
 if t<8.05:
  im=hero(t,'hero',look=1,tense=1,x=310+16*ramp(t,5.55,7.6))
  return crop(im,1.55,423,535)
 if t<10.2:
  im=plates['door'].copy();threshold_shadow(im,t+39)
  return crop(im,1.1+.08*ramp(t,8.05,10.2),408,650)
 if t<12.2:
  im=plates['door'].copy()
  return crop(im,2.1+.08*ramp(t,10.2,12.2),515,665)
 if t<13.9:
  im=plates['reflection'].crop((265,930,555,1246)).resize((W,H),Image.Resampling.BICUBIC)
  return crop(im,1+.045*ramp(t,12.2,13.9),360,640)
 if t<17.15:
  im=hero(t,'daniel',look=-.2,tense=.75)
  return crop(im,1.28+.08*ramp(t,13.9,17.15),430,545)
 if t<18.35:
  im=hero(t,'down',look=-.5,tense=1)
  return crop(im,1.4,425,530)
 if t<21.85:
  im=plates['phone'].copy()
  d=ImageDraw.Draw(im,'RGBA')
  for y,st,fo,col in [(324,'CALL HISTORY',SM,(150,170,183,255)),(400,'Mum',BIG,(242,236,222,255)),
   (473,'Call ended',M,(218,221,216,255)),(523,'12 minutes ago',M,(255,183,85,255))]:
   d.text((360,y),st,font=fo,fill=col,anchor='mm')
  return crop(im,1.02+.11*ramp(t,18.35,21.85),360,640)
 if t<24.1:
  im=hero(t,'down',look=-1,tense=1)
  return crop(im,1.35+.08*ramp(t,21.85,24.1),425,535)
 if t<29.4:
  im=plates['reflection'].copy();reflection_life(im,t+40)
  a=ramp(t,24.1,25.45)
  z=(1.75*(1-a)+1.12*a)+.05*ramp(t,25.45,29.4)
  return crop(im,z,210*(1-a)+400*a,510*(1-a)+625*a)
 if t<32.1:
  im=plates['door'].copy();threshold_shadow(im,52)
  return crop(im,1.55+.18*ramp(t,29.4,32.1),490,815)
 if t<34.0:
  im=plates['room'].copy();rain(im,t,(12,130,280,690))
  dist,phase,amp=travel(t,32.12,33.8,-24,48*(690/800)*.84)
  place(im,'down',t,310+dist,382,690,look=-1,tense=1,phase=phase,direction=-1,amount=amp)
  return crop(im,1.22+.06*ramp(t,32.1,34),418,600)
 im=plates['reflection'].copy();reflection_life(im,t+40)
 im=crop(im,1.12+.055*ramp(t,34,D),390,620)
 # Dim the background locally to keep the choice readable.
 shade=Image.new('RGBA',(W,H),(5,9,17,75));im.paste(shade,(0,0),shade)
 if t>=35.35:
  panel(im,(45,825,675,1045),fill=(9,15,25,237),stroke=(158,121,72,235))
  d=ImageDraw.Draw(im,'RGBA')
  txt(d,(68,846),'WHAT WOULD YOU DO?',M,(255,190,76,255))
  txt(d,(68,905),'A  ·  Turn around',M)
  txt(d,(68,966),'B  ·  Watch the door',M)
 return im
def frame(t):
 im=shot(t);captions(im,t);return im
if '--preview' in sys.argv:
 ts=[0,.8,2.2,3.2,5.4,5.7,7.9,8.5,10.3,12.4,14.2,17.4,18.5,21.7,23.8,24.2,24.8,25.6,28,29.5,32.2,34.3,35.8,39]
 out=Image.new('RGB',(8*180,3*320))
 for i,t in enumerate(ts):out.paste(frame(t).resize((180,320)),((i%8)*180,(i//8)*320))
 out.save(Q/'preview.jpg',quality=92);sys.exit()
fps=24
cmd=[__import__('imageio_ffmpeg').get_ffmpeg_exe(),'-loglevel','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s','720x1280','-r',str(fps),'-i','-',
 '-i',str(Q/'mix.wav'),'-vf','scale=1080:1920:flags=lanczos','-c:v','libx264','-preset','veryfast','-crf','18',
 '-pix_fmt','yuv420p','-c:a','aac','-b:a','192k','-movflags','+faststart','-shortest',str(Q/'the_call_from_home_40s.mp4')]
proc=subprocess.Popen(cmd,stdin=subprocess.PIPE);start=time.time()
for i in range(round(D*fps)):
 proc.stdin.write(frame(i/fps).tobytes())
 if i%(fps*5)==0:print(f'{i/fps:.0f}s rendered in {time.time()-start:.1f}s',flush=True)
proc.stdin.close()
if proc.wait()!=0:raise RuntimeError('FFmpeg failed')
