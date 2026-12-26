"""Speech-timed mouth shapes for the painted walking mother sprite."""
import json, re, math
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw
P=Path(__file__).resolve().parent
words=[w for s in json.loads((P/'audio/voice.json').read_text(encoding='utf8'))['segments'] for w in s.get('words',[])]
# Only the on-screen speaker's two lines. The third line is heard through the door.
spoken=[w for w in words if 8.7<=w['start']<14.2 or 25.5<=w['start']<33]
keys=[(0.,0.,0.)]
for w in spoken:
 text=re.sub('[^a-z]','',w['word'].lower())
 if not text:continue
 start=w['start'];span=min(max(w['end']-start,.09),.58)
 keys.append((start-.025,0.,0.))
 chunks=list(re.finditer(r'[aeiouy]+|[^aeiouy]+',text))
 for c in chunks:
  part=c.group();mid=start+span*(c.start()+c.end())/(2*len(text))
  if part[0] in 'aeiouy':
   v=part[0];op={'a':.82,'e':.48,'i':.36,'o':.76,'u':.54,'y':.4}[v]
   rnd={'a':.18,'e':0.,'i':0.,'o':.95,'u':.85,'y':.1}[v]
   keys.append((mid,op,rnd))
  elif part[-1:] in 'mbpfv':keys.append((mid,.03,0.))
 keys.append((start+span+.025,0.,0.))
keys.sort(); kt=np.array([k[0] for k in keys]);ko=np.array([k[1] for k in keys]);kr=np.array([k[2] for k in keys])
def viseme(t):
 return float(np.interp(t,kt,ko)),float(np.interp(t,kt,kr))

BOX=(176,120,214,153)  # coordinates in the 420x820 padded rig canvas
CX,CY=196,136          # mouth center, including the 10px canvas padding
def clean_mouth(cv):
 out=cv.copy();x0,y0,x1,y1=BOX;a=np.array(cv.crop(BOX)).astype(float)
 yy,xx=np.mgrid[y0:y1,x0:x1];ang=math.radians(27)
 u=(xx-CX)*math.cos(ang)-(yy-CY)*math.sin(ang)
 v=(xx-CX)*math.sin(ang)+(yy-CY)*math.cos(ang)
 radius=(u/13.2)**2+(v/7.5)**2
 mask=radius<1
 rgb=a[:,:,:3].copy()
 # Harmonic interpolation preserves the surrounding painted skin and lighting.
 for _ in range(220):
  avg=(np.roll(rgb,1,0)+np.roll(rgb,-1,0)+np.roll(rgb,1,1)+np.roll(rgb,-1,1))/4
  rgb[mask]=avg[mask]
 blend=np.clip((1-radius)*5,0,1)[:,:,None]
 a[:,:,:3]=a[:,:,:3]*(1-blend)+rgb*blend
 out.paste(Image.fromarray(a.clip(0,255).astype('uint8'),'RGBA'),(x0,y0))
 return out
def bez(p0,p1,p2,p3):
 return [((1-u)**3*p0[0]+3*(1-u)**2*u*p1[0]+3*(1-u)*u*u*p2[0]+u**3*p3[0],
          (1-u)**3*p0[1]+3*(1-u)**2*u*p1[1]+3*(1-u)*u*u*p2[1]+u**3*p3[1]) for u in np.linspace(0,1,25)]
def mouth_patch(opening,roundness):
 scale=6;size=(BOX[2]-BOX[0],BOX[3]-BOX[1]);layer=Image.new('RGBA',(size[0]*scale,size[1]*scale))
 d=ImageDraw.Draw(layer)
 theta=math.radians(-26)
 def transform(p):
  x,y=p;return ((CX-BOX[0]+x*math.cos(theta)-y*math.sin(theta))*scale,
                (CY-BOX[1]+x*math.sin(theta)+y*math.cos(theta))*scale)
 def poly(pts,c):d.polygon([transform(p) for p in pts],fill=c)
 def line(pts,c,w):d.line([transform(p) for p in pts],fill=c,width=round(w*scale),joint='curve')
 w=9-2.7*roundness;h=.55+5.1*opening
 upper=bez((-w,0),(-w*.5,-h*.8),(w*.35,-h*1.05),(w,0))
 lower=bez((w,0),(w*.35,h*.9),(-w*.4,h*.95),(-w,0))
 if opening>.09:
  poly(upper+lower,(70,31,25,255))
  if opening>.43:
   poly(bez((-w*.65,-h*.18),(-w*.2,-h*.75),(w*.4,-h*.72),(w*.73,-h*.14))+
        bez((w*.73,-h*.14),(w*.2,-h*.18),(-w*.25,-h*.25),(-w*.65,-h*.18)),(223,175,138,230))
   poly(bez((-w*.46,h*.5),(0,h*.15),(w*.4,h*.25),(w*.58,h*.42))+
        bez((w*.58,h*.42),(0,h*.8),(-w*.2,h*.8),(-w*.46,h*.5)),(158,77,63,225))
  line(upper,(113,56,39,235),.6)
  line(lower,(149,78,53,210),.65)
 else:
  line(bez((-w,0),(-w*.3,.8),(w*.35,.5),(w,0)),(114,57,40,235),.85)
 line(bez((-w*.45,h+1),(0,h+1.6),(w*.35,h+1.5),(w*.62,h+.7)),(231,157,107,150),.55)
 return layer.resize(size,Image.Resampling.LANCZOS)
def speaking(cv,clean,t):
 op,r=viseme(t)
 out=cv.copy();patch=clean.copy()
 patch.alpha_composite(mouth_patch(op,r),BOX[:2])
 out.paste(patch.crop(BOX),BOX[:2])
 return out
