from pathlib import Path
import numpy as np
from scipy.io import wavfile
from scipy.signal import butter,sosfilt
from motion import FIRST,SECOND,RETREAT,contact_times
P=Path(__file__).resolve().parent;sr,x=wavfile.read(P/'audio/mix.wav')
if x.dtype==np.int16:x=x.astype(float)/32768
elif x.dtype==np.int32:x=x.astype(float)/2147483648
else:x=x.astype(float)
if x.ndim==1:x=np.column_stack([x,x])
rng=np.random.default_rng(103)
def noise(n,lo,hi):
 return sosfilt(butter(2,[lo,hi],fs=sr,btype='bandpass',output='sos'),rng.normal(size=n))
def foot(sandal):
 t=np.arange(round(sr*.29))/sr
 heel=np.sin(2*np.pi*(90*t-66*t*t))*np.exp(-t*32)
 scrape=noise(len(t),300,2500)*np.exp(-t*26)
 tap=.26*np.sin(2*np.pi*135*np.maximum(t-.035,0))*np.exp(-np.maximum(t-.035,0)*52)*(t>.035)
 y=heel+.42*scrape+tap
 if sandal:y+=.24*noise(len(t),1000,4200)*np.exp(-t*40)
 y+=.16*np.roll(y,round(sr*.028))+.07*np.roll(y,round(sr*.067))
 return y/np.max(abs(y))
for spec,pan,sandal in [(FIRST,-.22,True),(SECOND,-.22,True),(RETREAT,.22,False)]:
 for k,at in enumerate(contact_times(*spec)):
  y=foot(sandal)*(.074 if sandal else .085)
  n=round(at*sr);z=min(len(y),len(x)-n)
  if z>0:
   p=pan+(.08 if k%2 else -.08)
   x[n:n+z,0]+=y[:z]*(1-p*.6);x[n:n+z,1]+=y[:z]*(1+p*.6)
peak=np.max(abs(x))
if peak>.95:x*=.95/peak
wavfile.write(P/'audio/mix-living.wav',sr,(x.clip(-1,1)*32767).astype('int16'))
