"""Continuity and acting pass for the short suspense cut."""
from pathlib import Path
P=Path(__file__).resolve().parent
stage=(P/'render_blocking.py').read_text(encoding='utf8').split('def make(t,sub=True):')[0]
exec(compile(stage,str(P/'render_blocking.py'),'exec'),globals())
from polish_face import face
Q=P/'alternate-cut'
lines=json.loads((Q/'words.json').read_text(encoding='utf8'))
D=39.5
original={n:rig[n] for n in ['hero','down']}
ots=Image.open(A/'hero-ots.png').convert('RGBA')
lower=Image.open(A/'hero-half-lower.png').convert('RGBA')
lower=lower.crop(lower.getchannel('A').point(lambda v:255 if v>20 else 0).getbbox())
lower=lower.resize((round(lower.width*800/lower.height),800),Image.Resampling.LANCZOS)
lower_canvas=Image.new('RGBA',(420,820));lower_canvas.alpha_composite(lower,(0,10))
original['down']=([lower_canvas]*3,original['down'][1])
window_sprite=Image.open(A/'hero-window-look.png').convert('RGBA')
window_sprite=window_sprite.crop(window_sprite.getchannel('A').point(lambda v:255 if v>20 else 0).getbbox())
window_sprite=window_sprite.resize((round(window_sprite.width*800/window_sprite.height),800),Image.Resampling.LANCZOS)
window_canvas=Image.new('RGBA',(420,820));window_canvas.alpha_composite(window_sprite,(0,10))

def phrase_groups(line):
 words=line['words'];tokens=line['text'].split()
 ws=[dict(w,label=tokens[i] if len(tokens)==len(words) else w['word']) for i,w in enumerate(words)]
 out=[];buf=[]
 for w in ws:
  buf.append(w)
  if len(buf)>=3 and (w['label'].endswith(('.',',','?','!')) or len(buf)>=5):
   out.append(buf);buf=[]
 if buf:
  if len(buf)<3 and out:out[-1].extend(buf)
  else:out.append(buf)
 return out
groups=[g for l in lines for g in phrase_groups(l)]
def captions(im,t):
 for g in groups:
  if g[0]['start']-.055<=t<=g[-1]['end']+.13:
   d=ImageDraw.Draw(im,'RGBA')
   # Keep short phrases on a stable line, wrapping longer phrases at a word.
   words=[w['label'] for w in g]
   widths=[d.textlength(w+' ',font=F) for w in words]
   rows=[[]];total=0
   for w,wd,meta in zip(words,widths,g):
    if total+wd>575 and rows[-1]:rows.append([]);total=0
    rows[-1].append((w,wd,meta));total+=wd
   y=1010-(len(rows)-1)*39
   widest=max(sum(v[1] for v in row) for row in rows)
   panel(im,((W-widest)/2-18,y-12,(W+widest)/2+16, y+len(rows)*39+10),
         fill=(8,14,23,237),stroke=(66,76,88,225),r=13)
   for j,row in enumerate(rows):
    x=(W-sum(v[1] for v in row))/2
    for w,wd,meta in row:
     color=(255,192,78,255) if meta['start']-.025<=t<meta['end']+.025 else (248,241,224,255)
     txt(d,(x,y+j*39),w,F,color);x+=wd
   return

def acting(im,n,t,x=310,y=382,h=690,gaze=0,vertical=0,alarm=.7,phase=None,amount=0,direction=1):
 variants,weights=original[n]
 f=face(n,variants[0],t,gaze,vertical,alarm)
 rig[n]=([f,f,f],weights)
 try:place(im,n,t,x,y,h,look=gaze,tense=alarm,phase=phase,amount=amount,direction=direction)
 finally:rig[n]=original[n]

def door_life(t,knocks=()):
 im=plates['door'].copy()
 box=(466,545,575,645);patch=im.crop(box);w,h=patch.size
 xs=np.linspace(0,w,9).astype(int);ys=np.linspace(0,h,11).astype(int);mesh=[]
 r=sum(pulse(t,k,.075) for k in knocks)
 for j in range(len(ys)-1):
  for i in range(len(xs)-1):
   quad=[]
   for yy,xx in [(ys[j],xs[i]),(ys[j+1],xs[i]),(ys[j+1],xs[i+1]),(ys[j],xs[i+1])]:
    env=max(0,min(1,xx/14,(w-xx)/14,yy/14,(h-yy)/14))
    lever=math.exp(-((xx-53)/34)**2-((yy-48)/16)**2)
    quad.extend((xx,yy-r*env*lever*4.0))
   mesh.append(((int(xs[i]),int(ys[j]),int(xs[i+1]),int(ys[j+1])),tuple(quad)))
 im.paste(patch.transform((w,h),Image.Transform.MESH,mesh,Image.Resampling.BICUBIC),box[:2])
 return im

def room():
 return plates['room'].copy()

def window_actor(im,t):
 sp=face('window',window_canvas,t,gaze=-.7,vertical=-.5,alarm=1)
 w,h=sp.size;xs=np.linspace(0,w,9).astype(int);ys=np.linspace(0,h,22).astype(int);mesh=[]
 lean=ramp(t,27.35,27.85)-.35*ramp(t,28.25,29.25)
 for j in range(len(ys)-1):
  for i in range(len(xs)-1):
   quad=[]
   for y,x in [(ys[j],xs[i]),(ys[j+1],xs[i]),(ys[j+1],xs[i+1]),(ys[j],xs[i+1])]:
    edge=max(0,min(1,x/25,(w-x)/25,y/25,(h-y)/25))
    upper=max(0,1-y/780)
    quad.extend((x+edge*upper*lean*5,y))
   mesh.append(((int(xs[i]),int(ys[j]),int(xs[i+1]),int(ys[j+1])),tuple(quad)))
 sp=sp.transform((w,h),Image.Transform.MESH,mesh,Image.Resampling.BICUBIC)
 x,y,s=310,382,690/800
 sh=Image.new('RGBA',(W,H));d=ImageDraw.Draw(sh,'RGBA')
 d.ellipse((x+30*s,y+775*s,x+235*s,y+810*s),fill=(5,8,14,125))
 im.paste(Image.alpha_composite(im.convert('RGBA'),sh.filter(ImageFilter.GaussianBlur(6))).convert('RGB'))
 sp=sp.resize((round(w*s),round(h*s)),Image.Resampling.LANCZOS)
 im.paste(sp,(round(x),round(y-10*s)),sp)

def foreground(im,t,amount=1):
 # Independent foreground parallax, with a small breath and phone tremor.
 w=565;h=round(ots.height*w/ots.width)
 sp=ots.resize((w,h),Image.Resampling.LANCZOS)
 xs=np.linspace(0,w,10).astype(int);ys=np.linspace(0,h,11).astype(int);mesh=[]
 for j in range(len(ys)-1):
  for i in range(len(xs)-1):
   quad=[]
   for y,x in [(ys[j],xs[i]),(ys[j+1],xs[i]),(ys[j+1],xs[i+1]),(ys[j],xs[i+1])]:
    edge=max(0,min(1,x/35,(w-x)/35,y/25,(h-y)/25))
    head=math.exp(-((x-210)/150)**2-((y-110)/120)**2)
    hand=math.exp(-((x-430)/65)**2-((y-320)/90)**2)
    quad.extend((x-edge*amount*head*2.2*math.sin(t*2.1),
                 y-edge*amount*hand*1.2*math.sin(t*3.4)))
   mesh.append(((int(xs[i]),int(ys[j]),int(xs[i+1]),int(ys[j+1])),tuple(quad)))
 sp=sp.transform((w,h),Image.Transform.MESH,mesh,Image.Resampling.BICUBIC)
 sp=sp.rotate(.28*math.sin(t*3.4)*amount,Image.Resampling.BICUBIC,expand=False)
 x=-184+round(5*math.sin(t*1.5)*amount)
 y=720+round(3*math.sin(t*2.5)*amount)
 im.paste(sp,(x,y),sp)
 return im

def window_view(t,close=False):
 im=plates['reflection'].copy();reflection_life(im,t+40)
 glass_rain(im,t)
 if close:
  im=crop(im,1.45+.035*ramp(t,25.8,27.35),500,520)
 else:
  a=ramp(t,23.05,24.65)
  im=crop(im,1.68*(1-a)+1.08*a,210*(1-a)+400*a,510*(1-a)+625*a)
 return foreground(im,t)

def glass_rain(im,t):
 # Sparse moving droplets on the two glass panes, in front of the reflection.
 la=Image.new('RGBA',(W,H));d=ImageDraw.Draw(la,'RGBA');rng=np.random.default_rng(65)
 for left,right in [(78,374),(418,704)]:
  for _ in range(26):
   x=left+rng.random()*(right-left);speed=65+rng.random()*90
   y=45+(rng.random()*835+t*speed)%835
   d.line((x,y,x-1,y+9+rng.random()*15),fill=(142,184,212,25),width=1)
 im.paste(la,(0,0),la)

def shot(t):
 if t<.85:
  im=door_life(t,[0,.22,.44])
  shake=sum(pulse(t,k,.065) for k in [0,.22,.44])
  return crop(im,2.22+.09*ramp(t,0,2.95),515+2.4*shake,665)
 if t<2.95:
  im=room();rain(im,t,(12,130,280,690))
  acting(im,'hero',t,265,gaze=.7*ramp(t,.85,1.4),alarm=.9)
  return crop(im,1.85+.03*ramp(t,.85,2.95),384,510)
 if t<5.55:
  im=room();rain(im,t,(12,130,280,690))
  dist,phase,amp=travel(t,3.1,5.5,45,48*(690/800)*.84)
  acting(im,'hero',t,265+dist,gaze=.6*ramp(t,2.95,3.45),alarm=.65,phase=phase,amount=amp)
  return crop(im,1.09+.07*ramp(t,2.95,5.55),407,650)
 if t<8.05:
  im=room();rain(im,t,(12,130,280,690))
  g=ramp(t,5.55,5.85)
  acting(im,'hero',t,310+5*ramp(t,5.55,7.6),gaze=.55+.45*g,alarm=.8+.2*g)
  return crop(im,1.5+.045*ramp(t,5.55,8.05),423,535)
 if t<10.2:
  im=door_life(t,[7.88]);threshold_shadow(im,52)
  return crop(im,1.1+.08*ramp(t,8.05,10.2),408,650)
 if t<12.2:
  im=door_life(t)
  return crop(im,1.78+.08*ramp(t,10.2,12.2),480,690)
 if t<13.9:
  im=plates['reflection'].crop((265,930,555,1246)).resize((W,H),Image.Resampling.BICUBIC)
  return crop(im,1+.045*ramp(t,12.2,13.9),360,640)
 if t<17.15:
  # The ticket stays on the desk. He keeps the same phone in his hand.
  im=room();rain(im,t,(12,130,280,690))
  acting(im,'hero',t,gaze=1-.65*ramp(t,14.2,15.2),alarm=.95)
  return crop(im,1.68+.035*ramp(t,13.9,17.15),416,515)
 if t<18.35:
  im=room();rain(im,t,(12,130,280,690))
  acting(im,'down',t,gaze=.2,vertical=1,alarm=.9)
  return crop(im,1.43+.18*ramp(t,17.15,18.35),425,530+12*ramp(t,17.15,18.35))
 if t<21.85:
  im=plates['phone'].copy();d=ImageDraw.Draw(im,'RGBA')
  for y,st,fo,col in [(324,'CALL HISTORY',SM,(150,170,183,255)),(400,'Mum',BIG,(242,236,222,255)),
   (473,'Call ended',M,(218,221,216,255)),(523,'12 minutes ago',M,(255,183,85,255))]:
   d.text((360,y),st,font=fo,fill=col,anchor='mm')
  # Match the lowering gesture into the phone insert.
  a=ramp(t,17.15,17.65)
  return crop(im,1.02+.08*ramp(t,17.65,21.85),360,640+15*(1-a))
 if t<23.05:
  im=room();rain(im,t,(12,130,280,690))
  acting(im,'down',t,gaze=-ramp(t,22.1,22.5),vertical=1-ramp(t,22.1,22.7),alarm=1)
  return crop(im,1.32+.04*ramp(t,21.85,23.05),425,535)
 if t<25.8:return window_view(t)
 if t<27.35:return window_view(t,True)
 if t<29.4:
  im=room();rain(im,t,(12,130,280,690))
  window_actor(im,t)
  return crop(im,1.62+.06*ramp(t,27.35,29.4),425,535)
 if t<30.35:
  im=door_life(t);threshold_shadow(im,52)
  return crop(im,1.55,490,815)
 if t<32.1:
  return window_view(t)
 if t<34:
  im=room();rain(im,t,(12,130,280,690))
  dist,phase,amp=travel(t,32.12,33.8,-24,48*(690/800)*.84)
  acting(im,'down',t,310+dist,gaze=-1,vertical=-.2,alarm=1,phase=phase,amount=amp,direction=-1)
  return crop(im,1.22+.06*ramp(t,32.1,34),418,600)
 im=plates['reflection'].copy();reflection_life(im,t+40)
 im=crop(im,1.12+.04*ramp(t,34,D),390,620)
 im=foreground(im,t,.65)
 shade=Image.new('RGBA',(W,H),(5,9,17,95));im.paste(shade,(0,0),shade)
 if t>=35.55:
  panel(im,(45,780,675,965),fill=(9,15,25,240),stroke=(158,121,72,235))
  d=ImageDraw.Draw(im,'RGBA')
  txt(d,(68,798),'WHAT WOULD YOU DO?',M,(255,190,76,255))
  txt(d,(68,851),'A  ·  Turn around',M)
  txt(d,(68,906),'B  ·  Watch the door',M)
 return im

def frame(t):
 im=shot(t);captions(im,t);return im
if '--preview' in sys.argv:
 ts=[0,.25,.7,2.2,3.2,3.8,5.7,6.7,8.5,10.3,12.4,14.5,16.2,17.5,18.6,20.5,
     22.2,22.6,23.1,23.8,24.5,25.9,27.5,29.6,30.6,32.4,34.2,35.8,38.5]
 out=Image.new('RGB',(8*180,4*320),'#222')
 for i,t in enumerate(ts):out.paste(frame(t).resize((180,320)),((i%8)*180,(i//8)*320))
 out.save(Q/'polish-preview.jpg',quality=93);sys.exit()
fps=24
cmd=[__import__('imageio_ffmpeg').get_ffmpeg_exe(),'-loglevel','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s','720x1280','-r',str(fps),'-i','-',
 '-i',str(Q/'mix-polished.wav'),'-vf','scale=1080:1920:flags=lanczos','-c:v','libx264','-preset','veryfast','-crf','18',
 '-pix_fmt','yuv420p','-c:a','aac','-b:a','192k','-movflags','+faststart','-shortest',str(Q/'the_call_from_home_cinematic_v3.mp4')]
proc=subprocess.Popen(cmd,stdin=subprocess.PIPE);start=time.time()
for i in range(round(D*fps)):
 proc.stdin.write(frame(i/fps).tobytes())
 if i%(fps*5)==0:print(f'{i/fps:.0f}s rendered in {time.time()-start:.1f}s',flush=True)
proc.stdin.close()
if proc.wait()!=0:raise RuntimeError('FFmpeg failed')
