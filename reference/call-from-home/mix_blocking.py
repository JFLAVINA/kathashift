"""Contact-timed footsteps, fabric and chair creaks for the seated edit."""
from pathlib import Path
import numpy as np
from scipy.io import wavfile
from scipy.signal import butter,sosfilt
from motion import RETREAT,contact_times
from acting_motion import APPROACH,DEPART,SIT_END,SIT_START,RISE_START,RISE_END
P=Path(__file__).resolve().parent
sr,x=wavfile.read(P/'audio/mix.wav')
x=x.astype(float)/32768 if x.dtype==np.int16 else x.astype(float)/2147483648 if x.dtype==np.int32 else x.astype(float)
if x.ndim==1:x=np.column_stack([x,x])
rng=np.random.default_rng(103)
def noise(n,lo,hi):
 return sosfilt(butter(2,[lo,hi],fs=sr,btype='bandpass',output='sos'),rng.normal(size=n))
def add(at,y,level,pan):
 n=round(at*sr);k=min(len(y),len(x)-n)
 if n<0 or k<=0:return
 y=y[:k]*level/max(1e-9,np.max(abs(y)))
 x[n:n+k,0]+=y*(1-pan*.6);x[n:n+k,1]+=y*(1+pan*.6)
def foot(sandal):
 t=np.arange(round(sr*.29))/sr
 y=np.sin(2*np.pi*(90*t-66*t*t))*np.exp(-t*32)
 y+=.42*noise(len(t),300,2500)*np.exp(-t*26)
 if sandal:y+=.24*noise(len(t),1000,4200)*np.exp(-t*40)
 return y
for spec,pan,sandal in [(APPROACH,-.22,True),(DEPART,-.22,True),(RETREAT,.22,False)]:
 for k,at in enumerate(contact_times(*spec)):
  add(at,foot(sandal),.074 if sandal else .085,pan+(.08 if k%2 else -.08))
for at in [SIT_START+.12,RISE_START+.1]:
 t=np.arange(round(sr*.55))/sr
 add(at,noise(len(t),500,3000)*np.sin(np.pi*t/.55)**2,.035,-.2)
for at in [SIT_END-.3,RISE_START+.2]:
 t=np.arange(round(sr*.42))/sr
 y=(np.sin(2*np.pi*(110*t+36*t*t))+.24*noise(len(t),180,1100))*np.sin(np.pi*t/.42)**2
 add(at,y,.045,-.25)
peak=np.max(abs(x))
if peak>.95:x*=.95/peak
wavfile.write(P/'audio/mix-blocking.wav',sr,(x.clip(-1,1)*32767).astype('int16'))
