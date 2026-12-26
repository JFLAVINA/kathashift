"""Landmark-guided transitions between the painted acting poses."""
import numpy as np
from PIL import Image, ImageFilter
from scipy.interpolate import RBFInterpolator

SIZE=(460,820)
# Head, phone grip, near elbow, shoulders, torso, free arm, knees and soles.
HERO=[(120,12),(30,90),(190,90),(140,165),(165,108),(65,140),(85,170),
      (25,265),(55,185),(185,195),(135,250),(130,350),(130,440),
      (200,325),(215,410),(217,460),(85,565),(160,565),(65,745),(155,745),
      (105,795),(210,785)]
CAUTIOUS=[(220,30),(130,100),(310,115),(240,190),(260,135),(160,130),(175,165),
          (70,260),(100,175),(220,210),(185,265),(155,350),(135,435),
          (245,315),(275,350),(315,375),(110,560),(240,550),(60,745),(190,745),
          (100,795),(250,790)]
DOWN=[(120,12),(20,90),(185,90),(135,165),(145,110),(160,185),(150,215),
      (45,280),(55,180),(180,190),(130,260),(125,355),(125,440),
      (195,290),(205,265),(215,245),(85,565),(160,565),(65,745),(155,745),
      (105,795),(210,785)]
TURN=[(120,12),(20,90),(205,95),(120,170),(75,115),(160,220),(145,260),
      (45,280),(55,180),(185,190),(130,260),(125,355),(125,440),
      (205,290),(230,260),(245,240),(85,565),(160,565),(65,745),(155,745),
      (105,795),(210,785)]

def canvas(sprite,offset=0):
    im=Image.new('RGBA',SIZE)
    im.alpha_composite(sprite,(offset,0))
    return im

def transition(a,b,points_a,points_b,amount,offset_a=0,offset_b=0,phone_arc=0):
    if amount<=0: return a.copy()
    if amount>=1: return b.copy()
    pa=np.asarray(points_a,dtype=float);pb=np.asarray(points_b,dtype=float)
    pa[:,0]+=offset_a;pb[:,0]+=offset_b
    w,h=SIZE
    anchors=[(0,0),(w/2,0),(w,0),(0,h/4),(w,h/4),(0,h/2),(w,h/2),
             (0,3*h/4),(w,3*h/4),(0,h),(w/2,h),(w,h)]
    pa=np.vstack((pa,anchors));pb=np.vstack((pb,anchors))
    mid=pa*(1-amount)+pb*amount
    # The handset travels beneath the jaw as it comes away from the ear.
    if phone_arc:
        arc=4*amount*(1-amount)*phone_arc
        mid[5,1]+=arc
        mid[6,1]+=arc*.8
        mid[7,1]+=arc*.35
    # Both paintings are sampled in the intermediate pose. Feet and the canvas
    # boundary are anchored by their corresponding landmarks.
    field=RBFInterpolator(mid/800,np.hstack((pa-mid,pb-mid)),
                          kernel='thin_plate_spline',smoothing=1e-6)
    xs=np.linspace(0,w,21).astype(int);ys=np.linspace(0,h,37).astype(int)
    grid=np.array([(x,y) for y in ys for x in xs],float)
    shifts=field(grid/800).reshape(len(ys),len(xs),4)
    meshes=[[],[]]
    for j in range(len(ys)-1):
        for i in range(len(xs)-1):
            quads=[[],[]]
            for yy,xx in [(j,i),(j+1,i),(j+1,i+1),(j,i+1)]:
                for k in (0,1):
                    dx,dy=shifts[yy,xx,k*2:k*2+2]
                    quads[k].extend((xs[xx]+dx,ys[yy]+dy))
            rect=(int(xs[i]),int(ys[j]),int(xs[i+1]),int(ys[j+1]))
            for k in (0,1): meshes[k].append((rect,tuple(quads[k])))
    # Premultiplied alpha avoids dark fringes around the silhouette.
    # Use one painted exposure at a time. Cross-dissolving the two paintings
    # produces doubled eyes and translucent hands midway through a turn.
    index=0 if amount<.5 else 1
    src=a if index==0 else b
    out=src.convert('RGBa').transform(SIZE,Image.Transform.MESH,meshes[index],
                                          Image.Resampling.BICUBIC)
    # A brief motion softness bridges the two painted exposures.
    blur=max(0,1-abs(amount-.5)/.13)*1.8
    if blur>.1:out=out.filter(ImageFilter.GaussianBlur(blur))
    return out.convert('RGBA')
