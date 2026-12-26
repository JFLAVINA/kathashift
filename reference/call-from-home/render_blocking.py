from pathlib import Path
import math,json,subprocess,sys,time
import numpy as np
from PIL import Image,ImageDraw,ImageFont,ImageFilter
from scipy.interpolate import RBFInterpolator
from scipy.ndimage import distance_transform_edt
from facial_motion import clean_mouth,speaking
from motion import travel,FIRST,SECOND,RETREAT
from seated_motion import pose as seated_pose
from acting_motion import walking,sit_amount,APPROACH,DEPART
P=Path(__file__).resolve().parent; A=P/'assets'; W,H=720,1280
T=json.loads((P/'timeline.json').read_text()); S=T['starts']; D=T['duration']; K=T['knocks'][1]; R=T['reveal']
plates={n:Image.open(A/(n+'.png')).convert('RGB').resize((W,H),Image.Resampling.LANCZOS)
        for n in ['room','home','door','reflection','phone']}
J={
 'daniel':[(115,75),(110,155),(56,185),(150,184),(43,310),(213,280),(30,414),(248,208),(82,440),(160,440),(70,600),(165,600),(64,746),(164,745),(81,786),(213,784)],
 'hero':[(150,75),(145,155),(70,185),(185,184),(65,300),(205,310),(100,150),(218,420),(92,440),(165,440),(85,600),(165,600),(83,746),(164,745),(108,786),(213,784)],
 'down':[(145,75),(142,155),(65,185),(180,184),(65,300),(210,280),(150,225),(225,235),(90,440),(165,440),(85,600),(165,600),(83,746),(164,745),(108,786),(213,784)],
 'mother':[(145,82),(147,165),(69,197),(202,198),(75,310),(215,326),(100,150),(200,422),(89,480),(177,493),(163,590),(232,590),(132,740),(233,739),(155,788),(275,785)],
 'mother-walk':[(154,75),(151,160),(87,190),(185,190),(96,310),(222,310),(117,145),(303,262),(92,425),(157,425),(75,600),(182,600),(46,745),(221,745),(66,785),(248,780)]}
edge=[(0,0),(210,0),(419,0),(0,200),(419,200),(0,410),(419,410),(0,610),(419,610),(0,819),(210,819),(419,819)]
gx=np.linspace(0,420,13).astype(int);gy=np.linspace(0,820,25).astype(int)
grid=np.array([(x,y) for y in gy for x in gx],float);rig={}
for n,j in J.items():
 im=Image.open(A/(n+'.png')).convert('RGBA');im=im.resize((round(im.width*800/im.height),800),Image.Resampling.LANCZOS)
 cv=Image.new('RGBA',(420,820));cv.alpha_composite(im,(0,10))
 pts=np.array(j+edge,float);pts[:,1]+=10
 weights=RBFInterpolator(pts/800,np.eye(len(pts)),kernel='thin_plate_spline',smoothing=1e-5)(grid/800)
 boxes={'daniel':[(146,92,167,127),(178,94,197,126)],
        'hero':[(151,92,173,129),(185,91,205,126)],
        'down':[(135,91,155,125),(170,87,190,123)],
        'mother':[(170,67,192,103),(202,66,220,99)],
        'mother-walk':[(176,77,192,108),(202,70,216,103)]}[n]
 variants=[cv]
 for amount in [.48,1.0]:
  out=cv.copy()
  for x0,y0,x1,y1 in boxes:
   y0+=10;y1+=10;src=cv.crop((x0,y0,x1,y1));a=np.array(src)
   lum=a[:,:,:3]@np.array([.2126,.7152,.0722]);mask=np.clip((105-lum)/38,0,1)*(a[:,:,3]/255)
   if mask.max()<.2:continue
   _,idx=distance_transform_edt(mask>.15,return_indices=True)
   clean=a.copy();clean[:,:,:3]=(a[:,:,:3]*(1-mask[:,:,None])+a[idx[0],idx[1],:3]*mask[:,:,None]).astype('uint8')
   out.paste(Image.fromarray(clean),(x0,y0))
   ink=a.copy();ink[:,:,3]=(a[:,:,3]*mask).astype('uint8')
   eye=Image.fromarray(ink).resize((x1-x0,max(2,round((y1-y0)*(1-.96*amount)))),Image.Resampling.LANCZOS)
   out.alpha_composite(eye,(x0,y0+(y1-y0-eye.height)//2))
  variants.append(out)
 rig[n]=(variants,weights)
walk_clean=[clean_mouth(im) for im in rig['mother-walk'][0]]
def smooth(x):
 x=min(1,max(0,x));return x*x*(3-2*x)
def ramp(t,a,b):return smooth((t-a)/max(.01,b-a))
def pulse(t,c,w):return math.exp(-((t-c)/w)**2)
def actor(n,t,look=0,tense=0,phase=None,direction=1,amount=0,gesture=0):
 variants,weights=rig[n]
 bl=max(max(0,1-abs(t-b)/.15) for b in [1.8,5.2,9.1,13.4,17.6,22.8,27.2,31.5,36.1,40.2,45.7,50.1,55.4,60.5])
 im=variants[0 if bl<.22 else 1 if bl<.72 else 2]
 if n=='mother-walk':
  vi=0 if bl<.22 else 1 if bl<.72 else 2
  im=speaking(im,walk_clean[vi],t)
 d=np.zeros((len(J[n])+len(edge),2));b=1.7*math.sin(t*2.15)
 d[0]=[look*8+tense*4,b*.55-tense*2];d[1]=[look*4,b*.5]
 d[2:4]=[look*3,b*.65];d[4]=[look*3,b]
 d[5]=[look*2,b*.6];d[6]=[look*5,b*.6];d[7]=[look*2,b*.7]
 d[8:10]=[look*1.5,b*.3]
 if n=='mother-walk':
  # Keep the phone and gripping hand attached to the head.
  d[6]=d[0]*.85;d[4]=d[1]*.7
  d[5]+=[gesture*4,-gesture*3];d[7]+=[gesture*9,-gesture*7]
 if phase is not None and amount>0:
  stride=52 if n=='mother-walk' else 48
  for side,off in [(0,0),(1,.5)]:
   q=(phase+off)%1;stance=.62
   if q<stance:dx=stride*(stance/2-q);lift=0
   else:
    v=(q-stance)/(1-stance);dx=stride*stance*(smooth(v)-.5);lift=12*math.sin(math.pi*v)
   dx*=direction*amount;lift*=amount
   d[10+side]+=[dx*.55,-lift*.65]
   d[12+side]+=[dx,-lift];d[14+side]+=[dx,-lift]
  d[8:10]+=[direction*2*math.sin(phase*math.tau)*amount,-2*abs(math.sin(phase*math.tau))*amount]
  d[0,1]-=1.5*abs(math.sin(phase*math.tau))*amount
 offsets=(weights@d).reshape(len(gy),len(gx),2);mesh=[]
 for y in range(len(gy)-1):
  for x in range(len(gx)-1):
   quad=[]
   for yy,xx in [(y,x),(y+1,x),(y+1,x+1),(y,x+1)]:
    dx,dy=offsets[yy,xx];quad.extend((float(gx[xx]-dx),float(gy[yy]-dy)))
   mesh.append(((int(gx[x]),int(gy[y]),int(gx[x+1]),int(gy[y+1])),tuple(quad)))
 return im.transform((420,820),Image.Transform.MESH,mesh,Image.Resampling.BICUBIC)
def place(im,n,t,x,y,h,look=0,tense=0,phase=None,direction=1,amount=0,gesture=0):
 s=h/800;sp=actor(n,t,look,tense,phase,direction,amount,gesture)
 sh=Image.new('RGBA',(W,H));d=ImageDraw.Draw(sh,'RGBA')
 if n=='mother':d.ellipse((x+75*s,y+770*s,x+310*s,y+805*s),fill=(8,11,18,100))
 elif n=='mother-walk':
  d.polygon([(x+26*s,y+779*s),(x+255*s,y+778*s),(x+300*s,y+808*s),(x+52*s,y+812*s)],fill=(8,11,18,85))
  d.ellipse((x+23*s,y+779*s,x+112*s,y+802*s),fill=(5,8,14,115))
  d.ellipse((x+185*s,y+777*s,x+257*s,y+800*s),fill=(5,8,14,115))
 else:
  d.polygon([(x+48*s,y+780*s),(x+260*s,y+780*s),(x+340*s,y+820*s),(x+80*s,y+814*s)],fill=(8,12,20,85))
  d.ellipse((x+48*s,y+778*s,x+240*s,y+800*s),fill=(5,8,14,125))
 im.paste(Image.alpha_composite(im.convert('RGBA'),sh.filter(ImageFilter.GaussianBlur(7))).convert('RGB'))
 sp=sp.resize((round(420*s),round(820*s)),Image.Resampling.LANCZOS);im.paste(sp,(round(x),round(y-10*s)),sp)

def mother_blocked(im,t,second=False):
 dist,phase,amp=walking(t,second)
 x=(325+dist) if second else (120+dist)
 progress=sit_amount(t)
 y=355;h=645;s=h/800
 if progress<.001:
  place(im,'mother-walk',t,x,y,h,look=.5,tense=.4,phase=phase,
        direction=-1 if second else 1,amount=amp,
        gesture=.55*pulse(t,10,.5))
  return
 # Ground shadow follows the feet, and the chair receives a contact shadow.
 sh=Image.new('RGBA',(W,H));d=ImageDraw.Draw(sh,'RGBA')
 d.ellipse((x+30*s,y+775*s,x+245*s,y+809*s),fill=(8,11,18,115))
 if progress>.55:
  d.ellipse((345,790,530,838),fill=(15,9,5,round(90*(progress-.55)/.45)))
 im.paste(Image.alpha_composite(im.convert('RGBA'),sh.filter(ImageFilter.GaussianBlur(6))).convert('RGB'))
 sp=seated_pose(progress,t).resize((round(420*s),round(820*s)),Image.Resampling.LANCZOS)
 im.paste(sp,(round(x),round(y-10*s)),sp)
 # The near wooden armrest passes in front of the seated figure.
 mask=Image.new('L',(W,H));md=ImageDraw.Draw(mask)
 md.polygon([(481,735),(589,714),(602,721),(600,736),(517,766),
             (516,996),(487,1005),(485,761),(478,754)],fill=255)
 plate=plates['home']
 im.paste(plate,(0,0),mask)
def font(n,b=False):
 for name in (['C:/Windows/Fonts/seguisb.ttf','/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'] if b else ['C:/Windows/Fonts/segoeui.ttf','/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf']):
  if Path(name).is_file():return ImageFont.truetype(name,n)
 return ImageFont.load_default(size=n)
F=font(31,True);SM=font(20,True);M=font(29,True);BIG=font(41,True)
def panel(im,box,fill=(10,17,26,225),stroke=(163,128,80,210),r=15):
 la=Image.new('RGBA',(W,H));d=ImageDraw.Draw(la);d.rounded_rectangle(box,r,fill=fill,outline=stroke,width=2);im.paste(la,(0,0),la)
def txt(d,xy,s,f,c=(248,239,220,255)):d.text(xy,s,font=f,fill=c)
def crop(im,z,cx,cy):
 w=W/z;h=H/z;cx=min(W-w/2,max(w/2,cx));cy=min(H-h/2,max(h/2,cy))
 return im.crop((round(cx-w/2),round(cy-h/2),round(cx+w/2),round(cy+h/2))).resize((W,H),Image.Resampling.BICUBIC)
def rain(im,t,box):
 la=Image.new('RGBA',(W,H));d=ImageDraw.Draw(la);rng=np.random.default_rng(22)
 x0,y0,x1,y1=box
 for _ in range(65):
  x=x0+rng.random()*(x1-x0);v=130+rng.random()*170;y=y0+(rng.random()*(y1-y0)+t*v)%(y1-y0)
  d.line((x,y,x-3,y+10),fill=(151,198,221,55),width=1)
 im.paste(la,(0,0),la)
def threshold_shadow(im,t):
 # A shape interrupts the light beneath the closed door before the voice arrives.
 a=ramp(t,S[5]-1.35,S[5]-.25)
 if a<=0:return
 la=Image.new('RGBA',(W,H));d=ImageDraw.Draw(la,'RGBA')
 d.polygon([(343,975),(460,975),(529,1009),(477,1025),(362,1002)],fill=(4,8,13,round(110*a)))
 la=la.filter(ImageFilter.GaussianBlur(5));im.paste(la,(0,0),la)
def reflection_life(im,t):
 # Small local deformation of the reflected head and shoulders. The glass frame stays fixed.
 box=(395,238,642,712);patch=im.crop(box);w,h=patch.size
 mesh=[];xs=np.linspace(0,w,10).astype(int);ys=np.linspace(0,h,18).astype(int)
 def shift(x,y):
  edge=min(1,x/35,(w-x)/35,y/35,(h-y)/35)
  edge=max(0,edge)
  head=math.exp(-((x-140)/62)**2-((y-103)/83)**2)
  body=math.exp(-((x-135)/90)**2-((y-315)/125)**2)
  turn=ramp(t,R+.4,R+2.1)-.35*ramp(t,R+3,R+5)
  return edge*(head*(3.2*turn+1.1*math.sin(t*1.8))+body*.9*math.sin(t*2.0)),edge*body*.8*math.sin(t*2.0)
 for j in range(len(ys)-1):
  for i in range(len(xs)-1):
   quad=[]
   for y,x in [(ys[j],xs[i]),(ys[j+1],xs[i]),(ys[j+1],xs[i+1]),(ys[j],xs[i+1])]:
    dx,dy=shift(x,y);quad.extend((x-dx,y-dy))
   mesh.append(((int(xs[i]),int(ys[j]),int(xs[i+1]),int(ys[j+1])),tuple(quad)))
 im.paste(patch.transform((w,h),Image.Transform.MESH,mesh,Image.Resampling.BICUBIC),box[:2])
caps=[]
if (P/'audio/voice.json').exists():
 j=json.loads((P/'audio/voice.json').read_text(encoding='utf8'))
 words=[w for seg in j['segments'] for w in seg.get('words',[])]
 for i in range(0,len(words),5):caps.append(words[i:i+5])
def caption(im,t):
 d=ImageDraw.Draw(im,'RGBA')
 for g in caps:
  if g[0]['start']-.07<=t<=g[-1]['end']+.12:
   ws=[v['word'].strip() for v in g];active=min(range(len(g)),key=lambda i:abs(t-(g[i]['start']+g[i]['end'])/2))
   widths=[d.textlength(w+' ',font=F) for w in ws];x=(W-sum(widths))/2;y=1160
   panel(im,(max(10,x-14),y-8,min(W-10,x+sum(widths)+12),y+44),stroke=(62,73,83,220))
   for i,w in enumerate(ws):
    txt(d,(x,y),w,F,(255,188,73,255) if i==active else (248,239,220,255));x+=widths[i]
   return
def make(t,sub=True):
 # Clear screen direction moves from the room to the door, then into the viewer's hands.
 if t<S[1]-.22:
  im=plates['room'].copy();rain(im,t,(12,130,280,690))
  place(im,'daniel',t,310,382,690,look=-.4);im=crop(im,1.05+.1*ramp(t,0,S[1]),420,650)
 elif t<S[1]+.18:
  im=plates['room'].copy();rain(im,t,(12,130,280,690))
  place(im,'hero',t,310,382,690,look=.2,tense=.2);im=crop(im,1.32,425,535)
 elif t<S[2]:
  im=plates['home'].copy();rain(im,t,(0,220,282,720))
  mother_blocked(im,t)
  im=crop(im,1.12,310,650)
 elif t<K-.18:
  im=plates['room'].copy();rain(im,t,(12,130,280,690))
  look=.2+.8*ramp(t,T['knocks'][0]-.1,T['knocks'][0]+.55)
  place(im,'hero',t,310,382,690,look=look,tense=ramp(t,S[2],K));im=crop(im,1.38,425,535)
 elif t<23.85:
  im=plates['door'].copy();rain(im,t,(0,160,92,630))
  shake=sum(pulse(t,K+j*.43,.09) for j in range(3))
  im=crop(im,1.12+.18*ramp(t,K,23.85),405+shake*1.5,635)
 elif t<S[3]-.15:
  im=plates['room'].copy();rain(im,t,(12,130,280,690))
  dist,phase,amp=travel(t,*RETREAT)
  place(im,'hero',t,310+dist,382,690,look=1,tense=1,phase=phase,direction=-1,amount=amp)
  im=crop(im,1.06,390+dist*.35,650)
 elif t<S[3]+3.8:
  im=plates['home'].copy();rain(im,t,(0,220,282,720))
  mother_blocked(im,t,True)
  im=crop(im,1.15,310,650)
 elif t<S[4]:
  im=plates['door'].copy()
  im=crop(im,1.65,520,650)
 elif t<S[4]+2.1:
  # Ticket insert from the desk, cropped clear of the later reflection.
  im=plates['reflection'].crop((265,930,555,1246)).resize((W,H),Image.Resampling.BICUBIC)
  im=crop(im,1+.025*ramp(t,S[4],S[4]+2.1),360,640)
 elif t<S[6]-.1:
  im=plates['door'].copy();rain(im,t,(0,160,92,630))
  threshold_shadow(im,t)
  if t>=S[5]-2 and t<S[5]:
   im=crop(im,1.52,402,926)
  elif t>=S[5]:
   im=crop(im,1.48+.04*ramp(t,S[5],S[6]),485,650)
  else:im=crop(im,1.13+.12*ramp(t,S[4]+2.1,S[6]),395,635)
 elif t<S[6]+.8:
  im=plates['room'].copy();place(im,'down',t,310,382,690,look=-.6,tense=1)
  im=crop(im,1.42,425,530)
 elif t<R-.5:
  im=plates['phone'].copy();im=crop(im,1.01+.025*ramp(t,S[6]+.8,R-.5),360,640)
  d=ImageDraw.Draw(im,'RGBA')
  # Screen typography follows the phone's perspective in this straight-on insert.
  for y,st,fo,col in [(324,'CALL HISTORY',SM,(150,170,183,255)),(400,'Mum',BIG,(242,236,222,255)),
   (473,'Call ended',M,(218,221,216,255)),(523,'12 minutes ago',M,(255,183,85,255))]:
   d.text((360,y),st,font=fo,fill=col,anchor='mm')
 else:
  if t<S[7]+3.8:
   im=plates['reflection'].copy();reflection_life(im,t)
   im=crop(im,1.05+.13*ramp(t,R,D),385,625)
  else:
   im=plates['door'].copy();threshold_shadow(im,t)
   im=crop(im,1.16,395,640)
  if t>=S[7]:
   panel(im,(40,930,680,1117))
   d=ImageDraw.Draw(im,'RGBA')
   txt(d,(63,947),'A  ·  Turn around',M)
   txt(d,(63,994),'B  ·  Keep watching the door',M)
   txt(d,(63,1055),'What would you do?',SM,(255,188,73,255))
 if t<2.7:
  panel(im,(38,66,363,119));txt(ImageDraw.Draw(im,'RGBA'),(54,77),'THE CALL FROM HOME',SM)
 if sub:caption(im,t)
 return im
if '--blocking-preview' in sys.argv:
 ts=[8.8,9.4,10.1,10.8,11.5,11.85,12.1,12.35,12.6,12.85,13.1,13.4,
     25.8,26.2,26.5,26.8,27.1,27.4,27.7,28.2,28.8,29.4]
 out=Image.new('RGB',(6*240,4*450),'#222')
 for i,t in enumerate(ts):
  tile=make(t,False).resize((240,426));out.paste(tile,((i%6)*240,(i//6)*450))
  ImageDraw.Draw(out).text(((i%6)*240+8,(i//6)*450+426),f'{t:.2f}s',fill='white')
 out.save(P/'blocking-preview.jpg',quality=92);sys.exit()
if '--preview' in sys.argv:
 ts=[0,S[1]+.3,S[1]+.8,S[1]+1.3,S[1]+2,S[1]+2.7,S[1]+3.3,S[2],K+.4,24.2,24.8,S[3]+.4,S[3]+1.2,S[3]+2.1,S[3]+3.2,S[3]+4.5,S[4]+1,S[5]+1,S[6]+2,R+1,S[7]+2]
 out=Image.new('RGB',(7*180,3*320))
 for i,t in enumerate(ts):out.paste(make(t).resize((180,320)),((i%7)*180,(i//7)*320))
 out.save(P/'preview-living.jpg',quality=90);sys.exit()
fps=24
cmd=[__import__('imageio_ffmpeg').get_ffmpeg_exe(),'-loglevel','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s','720x1280','-r',str(fps),'-i','-',
 '-i',str(P/'audio/mix-blocking.wav'),'-vf','scale=1080:1920:flags=lanczos','-c:v','libx264','-preset','veryfast','-crf','18',
 '-pix_fmt','yuv420p','-c:a','aac','-b:a','192k','-movflags','+faststart','-shortest',str(P/'the_call_from_home_blocked.mp4')]
proc=subprocess.Popen(cmd,stdin=subprocess.PIPE);start=time.time()
for i in range(D*fps):
 proc.stdin.write(make(i/fps).tobytes())
 if i%(fps*5)==0:print(f'{i//fps}/{D}s elapsed {time.time()-start:.1f}s',flush=True)
proc.stdin.close()
if proc.wait()!=0:raise RuntimeError('ffmpeg failed')
