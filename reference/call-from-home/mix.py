from pathlib import Path
import subprocess,json
import numpy as np
from scipy.io import wavfile
from scipy.signal import butter,sosfilt
P=Path(__file__).resolve().parent; A=P/'audio'; sr=24000
def ff(*a):subprocess.run([__import__('imageio_ffmpeg').get_ffmpeg_exe(),'-loglevel','error','-y',*map(str,a)],check=True)
def read(p,channels=1):
 q=A/'decode.wav';ff('-i',p,'-ac',channels,'-ar',sr,q)
 _,x=wavfile.read(q);return x.astype(float)/32768
def rms(x):return np.sqrt(np.mean(x*x)+1e-12)
def norm(x,db):return x*min(0.86/np.max(abs(x)),10**(db/20)/rms(x))
clips=[norm(read(A/f'line{i}.mp3'),-22) for i in range(8)]
# The voice outside the door is the same speaker, heard through the wood.
x=sosfilt(butter(2,[250,1900],fs=sr,btype='bandpass',output='sos'),clips[5])
x=norm(x,-23); echo=np.zeros(int(.19*sr));echo[int(.065*sr)]=.22;echo[int(.14*sr)]=.12
clips[5]=np.convolve(x,echo,mode='full')[:len(x)]+x
starts=[];cursor=.55
gaps=[.55,.55,1.0,.75,1.0,.9,1.0,1.7]
for i,x in enumerate(clips):starts.append(cursor);cursor+=len(x)/sr+gaps[i]
dur=int(np.ceil(cursor));N=dur*sr
voice=np.zeros(N)
for s,x in zip(starts,clips):
 n=round(s*sr);voice[n:n+len(x)]+=x
wavfile.write(A/'voice.wav',sr,(voice.clip(-1,1)*32767).astype('int16'))
rng=np.random.default_rng(51);t=np.arange(N)/sr
score=read(A/'score.wav',2)
if len(score)<N:score=np.pad(score,((0,N-len(score)),(0,0)))
score=score[:N];score=norm(score,-30)
score*=np.minimum(1,t/1.5)[:,None]*np.clip((dur-t)/2.5,0,1)[:,None]
# Lower the bed at the reflection reveal.
reveal=starts[6]+(len(clips[6])/sr)*.68
score*= (1-.65*np.exp(-((t-reveal)/1.3)**2))[:,None]
fx=np.zeros((N,2))
def noise(n,lo,hi):return sosfilt(butter(2,[lo,hi],fs=sr,btype='bandpass',output='sos'),rng.normal(size=n))
def add(at,x,peak,pan=0):
 n=round(at*sr);k=min(len(x),N-n)
 if n<0 or k<=0:return
 x=x[:k]*peak/max(abs(x));fx[n:n+k,0]+=x*(1-pan*.6);fx[n:n+k,1]+=x*(1+pan*.6)
def knock():
 q=np.arange(round(.24*sr))/sr
 return np.sin(2*np.pi*(150*q-100*q*q))*np.exp(-q*29)+.65*noise(len(q),250,2300)*np.exp(-q*55)
def step():
 q=np.arange(round(.28*sr))/sr
 return .8*np.sin(2*np.pi*(78*q-45*q*q))*np.exp(-q*30)+.5*noise(len(q),180,1400)*np.exp(-q*26)
def rustle():
 q=np.arange(round(.35*sr))/sr
 return noise(len(q),500,3600)*np.sin(np.pi*q/.35)**2
# Two matched sets of three knocks, first on the call and then on the door.
k0=starts[2]+1.8;k1=starts[2]+5.8
for j in range(3):
 add(k0+j*.43,knock(),.11,-.65)
 add(k1+j*.43,knock(),.22,.65)
add(starts[0]+.3,rustle(),.05,-.2)
q=np.arange(round(.32*sr))/sr
for at in [starts[1]-.62,starts[1]-.28]:
 add(at,(np.sin(2*np.pi*620*q)+.28*np.sin(2*np.pi*930*q))*np.sin(np.pi*q/.32)**2,.045,.35)
add(starts[1]-.35,rustle(),.045,.2)
add(starts[6]-.1,rustle(),.055,.1)
# Rain is a quiet continuous room tone.
rain=noise(N,700,5200);rain*=.012/max(abs(rain))
fx[:,0]+=rain;fx[:,1]+=rain*.8
# A distant floor creak as the reflection appears.
q=np.arange(round(.6*sr))/sr
add(reveal, np.sin(2*np.pi*(95*q+28*q*q))*np.sin(np.pi*q/.6)**2+.15*noise(len(q),200,950)*np.sin(np.pi*q/.6),.07,-.5)
add(reveal+.32,step(),.085,-.7)
add(starts[5]-1.1,step(),.09,.55)
add(starts[5]-.55,step(),.10,.55)
mix=np.clip(voice[:,None]+score+fx,-.96,.96)
wavfile.write(A/'mix-raw.wav',sr,(mix*32767).astype('int16'))
ff('-i',A/'mix-raw.wav','-af','loudnorm=I=-16:TP=-1.5:LRA=11','-ar',48000,A/'mix.wav')
(P/'timeline.json').write_text(json.dumps(dict(starts=starts,lengths=[len(x)/sr for x in clips],duration=dur,knocks=[k0,k1],reveal=reveal),indent=2))
