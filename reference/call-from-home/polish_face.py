"""Localized eye, eyelid and jaw acting for the silent lead character."""
from functools import lru_cache
import numpy as np
from PIL import Image
from scipy.ndimage import binary_fill_holes,binary_dilation,gaussian_filter

BOXES={
 'hero':([(138,97,158,130),(174,90,189,122)],(148,134,171,150)),
 'down':([(101,115,125,147),(142,116,164,147)],(118,152,136,165)),
 'window':([(59,72,79,105),(93,83,115,116)],(74,120,96,136)),
}
def clean_patch(im,box):
 p=np.array(im.crop(box)).astype(float)
 lum=p[:,:,:3]@np.array([.2126,.7152,.0722])
 mask=binary_fill_holes(lum<115)
 mask=binary_dilation(mask,iterations=1)
 rgb=p[:,:,:3].copy()
 for _ in range(140):
  avg=(np.roll(rgb,1,0)+np.roll(rgb,-1,0)+np.roll(rgb,1,1)+np.roll(rgb,-1,1))/4
  rgb[mask]=avg[mask]
 blend=gaussian_filter(mask.astype(float),.65)[:,:,None]
 clean=p.copy();clean[:,:,:3]=p[:,:,:3]*(1-blend)+rgb*blend
 ink=p.copy()
 core=binary_fill_holes(lum<115)
 alpha=gaussian_filter(core.astype(float),.38)
 ink[:,:,3]=p[:,:,3]*alpha
 return Image.fromarray(clean.clip(0,255).astype('uint8')),Image.fromarray(ink.clip(0,255).astype('uint8'))
_prepared={}
def prepared(n,base):
 if n in _prepared:return _prepared[n]
 eyes,mouth=BOXES[n]
 patches=[clean_patch(base,b) for b in eyes+[mouth]]
 out=base.copy()
 for b,(clean,ink) in zip(eyes+[mouth],patches):out.paste(clean,b[:2])
 _prepared[n]=(out,patches)
 return out,patches
def face(n,base,t,gaze=0,vertical=0,alarm=.7):
 blank,patches=prepared(n,base)
 out=blank.copy();eyes,mouth=BOXES[n]
 # A short close and slightly slower reopen, with pauses at the reveal.
 blink=0
 for b in [3.8,6.7,10.7,14.5,18.05,22.65,30.8,33.5]:
  dt=t-b
  if -.075<dt<.15:
   blink=max(blink,1-abs(dt)/(.075 if dt<0 else .15))
 for b,(clean,ink) in zip(eyes,patches[:2]):
  w,h=ink.size
  sy=max(.065,1-.95*blink)
  eye=ink.resize((w,max(2,round(h*sy))),Image.Resampling.LANCZOS)
  dx=round(2.4*gaze*(1-blink));dy=round(1.6*vertical*(1-blink)+(h-eye.height)*.55)
  out.alpha_composite(eye,(b[0]+dx,b[1]+dy))
 clean,ink=patches[2]
 # The jaw opens slightly as fear rises and relaxes between beats.
 w,h=ink.size
 sy=.72+.35*alarm+.07*alarm*np.sin(t*5)
 m=ink.resize((w,max(2,round(h*sy))),Image.Resampling.LANCZOS)
 out.alpha_composite(m,(mouth[0],mouth[1]+round((h-m.height)/2)))
 return out
