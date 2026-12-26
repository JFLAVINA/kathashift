"""Continuity and finishing pass for The Call From Home."""
from pathlib import Path
import sys
P=Path(__file__).resolve().parent
src=(P/'render_refined_angles.py').read_text(encoding='utf8').rsplit("if '--preview' in sys.argv:",1)[0]
exec(compile(src,str(P/'render_refined_angles.py'),'exec'),globals())
import acting_morph as morph
morph.np=np
v5_frame=refined_frame
SCALE=690/800

def final_door(t,knocks=()):
    im=base_door(t,knocks)
    im.paste(clean,box[:2])
    turn=ramp(t,10.05,10.72)-ramp(t,11.48,12.10)
    first=6*(ramp(t,0,.22)-ramp(t,.50,.85))
    r=sum(pulse(t,k+.055,.065) for k in knocks)
    lever=bar.rotate(19*turn+first+2.2*r,Image.Resampling.BICUBIC,center=(61,19))
    im.paste(lever,box[:2],lever)
    return im
door_life=final_door

def speaking_pose(n,t,gaze=0,vertical=0,alarm=1):
    variants,weights=original[n]
    f=face(n,variants[0],t,gaze,vertical,alarm)
    rig[n]=([f,f,f],weights)
    try:return actor(n,t,look=gaze,tense=alarm)
    finally:rig[n]=original[n]

def cautious_pose(t):
    reach=ramp(t,14.52,15.28)-.65*ramp(t,16.12,17.12)
    recoil=pulse(t,16.5,.36)
    def move(x,y):
        head=gaussian(x,y,200,110,95,100)
        shoulder=gaussian(x,y,155,240,100,120)
        elbow=gaussian(x,y,224,320,63,80)
        wrist=gaussian(x,y,300,380,58,74)
        return (head*(5*reach-7*recoil)+shoulder*5*reach+elbow*9*reach+wrist*16*reach,
                head*(-2*reach+math.sin(t*2)*.8)+wrist*7*reach)
    return local_warp(pose,move,16,30)

def composite_actor(im,sp):
    x,y,s=287,382,SCALE
    sh=Image.new('RGBA',(W,H));d=ImageDraw.Draw(sh,'RGBA')
    d.ellipse((x+25*s,y+773*s,x+265*s,y+810*s),fill=(5,8,14,135))
    sh=sh.filter(ImageFilter.GaussianBlur(6));im.paste(sh,(0,0),sh)
    sp=sp.resize((round(sp.width*s),round(sp.height*s)),Image.Resampling.LANCZOS)
    im.paste(sp,(x,round(y-10*s)),sp)

def acting_scene(t):
    im=room();rain(im,t,(12,130,280,690))
    if t<15.20:
        a=morph.canvas(speaking_pose('hero',t,.35,0,.95),27)
        b=morph.canvas(cautious_pose(t))
        m=ramp(t,14.40,15.20)
        sp=morph.transition(a,b,morph.HERO,morph.CAUTIOUS,m,27,0)
        z=1.68*(1-m)+1.70*m;cx=416*(1-m)+435*m;cy=515*(1-m)+535*m
    elif t<16.90:
        a=morph.canvas(cautious_pose(t))
        sp=a
        z=1.70+.065*ramp(t,14.55,17.15)
        cx=435-8*ramp(t,16.1,17.15);cy=535
    elif t<17.35:
        a=morph.canvas(cautious_pose(t))
        b=morph.canvas(speaking_pose('hero',t,.2,0,.95),27)
        m=ramp(t,16.90,17.35)
        sp=morph.transition(a,b,morph.CAUTIOUS,morph.HERO,m,0,27)
        z=1.765*(1-m)+1.70*m;cx=427*(1-m)+425*m;cy=535
    else:
        a=morph.canvas(speaking_pose('hero',t,.2,0,.95),27)
        b=morph.canvas(speaking_pose('down',t,.2,1,.9),27)
        # Start the withdrawal, then cut to the phone on the action.
        m=.40*ramp(t,17.35,17.80)
        sp=morph.transition(a,b,morph.HERO,morph.DOWN,m,27,27,phone_arc=30)
        z=1.70*(1-m)+1.61*m;cx=425;cy=535*(1-m)+542*m
    composite_actor(im,sp)
    return crop(im,z,cx,cy)

def choice_card(im,t):
    if t<35.55:return im
    # Keep the choices below the face, phone and gesturing hands.
    panel(im,(45,920,675,1125),fill=(9,15,25,240),stroke=(158,121,72,235))
    d=ImageDraw.Draw(im,'RGBA')
    txt(d,(68,934),'WHAT WOULD YOU DO?',M,(255,190,76,255))
    txt(d,(68,986),'A  ·  Turn around',M)
    txt(d,(68,1038),'B  ·  Watch the door',M)
    return im

def final_ending(t):
    if t<36.55:
        im=plates['reflection'].copy();reflection_life(im,t+40);glass_rain(im,t)
        im=crop(im,1.12+.06*ramp(t,34,36.55),390,620)
        im=foreground(im,t,.65)
    else:
        im=room();rain(im,t,(12,130,280,690))
        a=morph.canvas(speaking_pose('down',t,-.2,-.2,1),27)
        b=morph.canvas(turn_pose,27)
        m=ramp(t,36.55,37.9)
        sp=morph.transition(a,b,morph.DOWN,morph.TURN,m,27,27)
        if m>.5:
            settle=ramp(t,37.4,38.5)-.4*ramp(t,38.8,39.5)
            def follow(x,y):
                head=gaussian(x,y,160,100,85,90)
                shoulder=gaussian(x,y,165,240,105,110)
                return -head*3*settle-shoulder*2*settle,shoulder*1.5*settle
            sp=local_warp(sp,follow,16,30)
        composite_actor(im,sp)
        im=crop(im,1.32+.04*ramp(t,36.55,39.5),425-10*m,535)
    return choice_card(im,t)

def phone_reveal(t):
    im=plates['phone'].copy();d=ImageDraw.Draw(im,'RGBA')
    d.text((360,324),'CALL HISTORY',font=SM,fill=(150,170,183),anchor='mm')
    d.text((360,400),'Mum',font=BIG,fill=(242,236,222),anchor='mm')
    if t>=19.55:
        d.text((360,473),'Call ended',font=M,fill=(218,221,216),anchor='mm')
        d.text((360,523),'12 minutes ago',font=M,fill=(255,183,85),anchor='mm')
    settle=math.exp(-max(0,t-17.8)*2)*math.sin((t-17.8)*10)
    def movement(x,y):
        grip=gaussian(x,y,355,590,210,390)
        return grip*(2.5*math.sin(t*2)+5*settle),grip*(1.8*math.sin(t*2.4)+5*settle)
    im=local_warp(im,movement,14,24)
    if t<19.55:
        return crop(im,1.01+.04*ramp(t,17.8,19.55),360,640)
    return crop(im,1.28+.025*ramp(t,19.55,21.85),360,565-12*ramp(t,19.55,21.85))

def listening(t):
    im=room();rain(im,t,(12,130,280,690))
    gaze=.55+.45*ramp(t,6.15,6.65)
    sp=speaking_pose('hero',t,gaze,0,.8+.2*ramp(t,6.15,6.8))
    notice=ramp(t,6.25,6.85)-.25*ramp(t,7.35,8.05)
    def follow(x,y):
        head=gaussian(x,y,145,100,80,85)
        grip=gaussian(x,y,85,170,75,105)
        shoulder=gaussian(x,y,140,235,105,110)
        return (notice*(head*6+grip*5+shoulder*3),
                notice*(head*-2+grip*-1.5)+shoulder*math.sin(t*2.1))
    sp=local_warp(sp,follow,14,24)
    composite_actor(im,morph.canvas(sp,27))
    return crop(im,1.5+.045*ramp(t,5.55,8.05),423,535)

def final_frame(t):
    if 5.55<=t<8.05:im=listening(t)
    elif 14.40<=t<17.8:im=acting_scene(t)
    elif 17.8<=t<21.85:im=phone_reveal(t)
    elif t>=34:
        im=final_ending(t)
    else:return v5_frame(t)
    captions(im,t)
    return im

if '--preview' in sys.argv:
    ts=[14.35,14.4,14.55,14.7,14.85,15.0,15.2,16.5,17.2,17.4,17.6,17.8,
        18,18.2,18.35,34.5,35.6,36.5,36.6,36.9,37.2,37.5,37.9,39]
    out=Image.new('RGB',(8*180,3*345),'#222');d=ImageDraw.Draw(out)
    for i,t in enumerate(ts):
        x=(i%8)*180;y=(i//8)*345
        out.paste(final_frame(t).resize((180,320)),(x,y))
        d.text((x+4,y+321),f'{t:.2f}s',font=SM,fill='white')
    out.save(Q/'final-pass-preview.jpg',quality=94)
    sys.exit()

fps=24
cmd=[__import__('imageio_ffmpeg').get_ffmpeg_exe(),'-loglevel','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s','720x1280',
     '-r',str(fps),'-i','-','-i',str(Q/'mix-final-pass.wav'),
     '-vf','scale=1080:1920:flags=lanczos','-c:v','libx264','-preset','veryfast','-crf','18',
     '-pix_fmt','yuv420p','-c:a','aac','-b:a','192k','-movflags','+faststart','-shortest',
     str(Q/'the_call_from_home_final_pass_v6.mp4')]
proc=subprocess.Popen(cmd,stdin=subprocess.PIPE);start=time.time()
for i in range(round(D*fps)):
    proc.stdin.write(final_frame(i/fps).tobytes())
    if i%(fps*5)==0:print(f'{i/fps:.0f}s rendered in {time.time()-start:.1f}s',flush=True)
proc.stdin.close()
if proc.wait()!=0:raise RuntimeError('FFmpeg failed')
