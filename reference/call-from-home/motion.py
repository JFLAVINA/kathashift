"""Shared timing for planted steps, weight shifts and their foley."""
import json, math
from pathlib import Path
P=Path(__file__).resolve().parent
S=json.loads((P/'timeline.json').read_text())['starts']
def smooth(x):
 x=min(1,max(0,x));return x*x*(3-2*x)
def travel(t,a,b,d,stride):
 f=smooth((t-a)/(b-a));distance=d*f
 if t<=a or t>=b:return distance,None,0
 return distance,abs(distance)/stride+.30,min(1,f/.12,(1-f)/.12)
def contact_times(a,b,d,stride):
 out=[]
 # Contact occurs when either foot begins its stance interval.
 for q in [k*.5 for k in range(1,20)]:
  f=(q-.30)*stride/abs(d)
  if not 0<f<1:continue
  lo,hi=0.,1.
  for _ in range(24):
   m=(lo+hi)/2
   if smooth(m)<f:lo=m
   else:hi=m
  out.append(a+(b-a)*(lo+hi)/2)
 return out
MOTHER_STRIDE=52*(680/800)*.84
HERO_STRIDE=48*(690/800)*.84
FIRST=(S[1]+.18,S[1]+3.65,86,MOTHER_STRIDE)
SECOND=(S[3]+.15,S[3]+3.8,-48,MOTHER_STRIDE)
RETREAT=(23.85,25.5,-38,HERO_STRIDE)
