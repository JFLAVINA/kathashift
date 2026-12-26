"""Three-pose, landmark-warped sit with a planted floor and speech acting."""
from pathlib import Path
from functools import lru_cache
import numpy as np
from PIL import Image
from scipy.interpolate import RBFInterpolator
from facial_motion import clean_mouth, speaking, BOX, CX, CY

P=Path(__file__).resolve().parent
# Coordinates are in the original 800-pixel-high painted poses, before padding.
NAMES=['mother-walk','mother-half-sit','mother']
LANDMARKS=[
 # crown, back hair, face front, chin, eye, mouth, phone, wrist, elbow,
 # shoulder, free elbow, free wrist, fingertips, waist left/right, hip,
 # front thigh, knee, hem left/right, back ankle/toe, front ankle/toe
 [(145,8),(35,132),(217,105),(186,166),(195,96),(196,126),(108,160),(111,204),(77,299),
  (55,206),(205,307),(265,282),(316,257),(25,398),(175,405),(90,427),
  (161,482),(177,553),(18,701),(217,704),(36,767),(79,790),(218,763),(292,783)],
 [(141,8),(32,134),(224,106),(188,169),(199,98),(201,142),(110,160),(108,205),(75,320),
  (57,218),(179,393),(239,426),(295,450),(8,398),(161,419),(73,463),
  (178,495),(256,521),(68,695),(245,692),(92,764),(147,790),(190,762),(244,783)],
 [(141,8),(30,133),(214,108),(184,170),(193,100),(191,144),(104,160),(105,207),(70,342),
  (52,218),(204,379),(206,421),(189,445),(7,419),(171,429),(72,467),
  (196,489),(280,508),(104,691),(294,679),(118,763),(167,787),(208,756),(263,781)]
]
MOUTHS=[(196,126),(201,142),(191,144)]
def target(pose,pts):
 out=np.array(pts,dtype=float)
 shift=[0,60,110][pose]; slope=[1,.83,1-110/350][pose]
 y=out[:,1];out[:,1]=10+shift+np.where(y<=450,y,450+(y-450)*slope)
 return out

@lru_cache(None)
def assets():
 out=[]
 for n,(mx,my) in zip(NAMES,MOUTHS):
  im=Image.open(P/'assets'/(n+'.png')).convert('RGBA')
  if n=='mother-half-sit':
   im=im.crop(im.getchannel('A').point(lambda v:255 if v>20 else 0).getbbox())
  im=im.resize((round(im.width*800/im.height),800),Image.Resampling.LANCZOS)
  canvas=Image.new('RGBA',(420,820));canvas.alpha_composite(im,(0,10))
  # Translate the face into the shared mouth patch's coordinate system.
  dx=round(CX-mx);dy=round(CY-(my+10))
  shifted=Image.new('RGBA',canvas.size);shifted.paste(canvas,(dx,dy))
  clean=clean_mouth(shifted)
  out.append((canvas,shifted,clean,dx,dy))
 return out

def speaking_pose(i,t):
 base,shifted,clean,dx,dy=assets()[i]
 if not (8.7<t<14.5 or 25.5<t<33):return base
 patch=speaking(shifted,clean,t).crop(BOX)
 out=base.copy();out.paste(patch,(BOX[0]-dx,BOX[1]-dy))
 return out

X=np.linspace(0,419,15).astype(int);Y=np.linspace(0,819,29).astype(int)
GRID=np.array([(x,y) for y in Y for x in X],float)
EDGE=np.array([(0,0),(210,0),(419,0),(0,205),(419,205),(0,410),(419,410),
               (0,615),(419,615),(0,819),(210,819),(419,819)],float)
SRC=[np.array([(x,y+10) for x,y in p],float) for p in LANDMARKS]
DST=[target(i,p) for i,p in enumerate(LANDMARKS)]

@lru_cache(maxsize=160)
def meshes(q):
 # q spans standing, halfway, seated in 64 increments.
 p=q/64*2; a=min(1,int(p)); f=p-a
 f=f*f*(3-2*f)
 dst=DST[a]*(1-f)+DST[a+1]*f
 result=[]
 for i in [a,a+1]:
  src=SRC[i]
  fit=RBFInterpolator(np.vstack([dst,EDGE])/800,np.vstack([src,EDGE]),kernel='thin_plate_spline',smoothing=1e-5)
  coords=fit(GRID/800).reshape(len(Y),len(X),2)
  mesh=[]
  for y in range(len(Y)-1):
   for x in range(len(X)-1):
    quad=tuple(v for yy,xx in [(y,x),(y+1,x),(y+1,x+1),(y,x+1)] for v in coords[yy,xx])
    mesh.append(((int(X[x]),int(Y[y]),int(X[x+1]),int(Y[y+1])),quad))
  result.append(mesh)
 return a,f,result

def pose(progress,t):
 q=max(0,min(64,round(progress*64)))
 a,f,ms=meshes(q)
 first=speaking_pose(a,t).transform((420,820),Image.Transform.MESH,ms[0],Image.Resampling.BICUBIC)
 second=speaking_pose(a+1,t).transform((420,820),Image.Transform.MESH,ms[1],Image.Resampling.BICUBIC)
 # Switch the dominant drawing near the midpoint. A brief dissolve avoids
 # double faces and hands when the two painted silhouettes differ.
 w=max(0,min(1,(f-.42)/.16))
 if w<=0:return first
 if w>=1:return second
 mixed=Image.blend(first,second,w)
 mixed.putalpha((first if w<.5 else second).getchannel('A'))
 return mixed
