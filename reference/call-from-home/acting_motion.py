"""Shared blocking for walking to the chair, sitting and rising."""
from pathlib import Path
import json
from motion import travel,smooth
P=Path(__file__).resolve().parent
S=json.loads((P/'timeline.json').read_text())['starts']
STRIDE=52*(645/800)*.84
APPROACH=(S[1]-.15,11.65,205,STRIDE)
DEPART=(27.65,S[3]+3.8,-62,STRIDE)
SIT_START,SIT_END=11.65,13.25
RISE_START,RISE_END=25.9,27.65
def ease(t,a,b):return smooth((t-a)/(b-a))
def sit_amount(t):
 if t<S[2]:return ease(t,SIT_START,SIT_END)
 return 1-ease(t,RISE_START,RISE_END)
def walking(t,second=False):
 return travel(t,*(DEPART if second else APPROACH))
