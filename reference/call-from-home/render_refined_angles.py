"""Refine held angles in The Call From Home, keeping the v4 master intact."""
from pathlib import Path
P=Path(__file__).resolve().parent
src=(P/'render_continuous.py').read_text(encoding='utf8').rsplit("if '--preview' in sys.argv:",1)[0]
exec(compile(src,str(P/'render_continuous.py'),'exec'),globals())
from scipy.ndimage import binary_dilation, gaussian_filter

base_frame=continuous_frame
base_door=door_life
base_reflection=reflection_life
base_window=window_actor

# Separate the handle from the painted door so it rotates about its spindle.
box=(490,575,565,635)
door_patch=plates['door'].crop(box)
mw,mh=door_patch.size
mask=Image.new('L',(mw,mh))
md=ImageDraw.Draw(mask)
md.polygon([(x-box[0],y-box[1]) for x,y in
    [(498,592),(503,589),(540,589),(546,587),(552,588),(557,592),
     (558,597),(553,601),(546,601),(540,599),(502,599),(498,596)]],fill=255)
ma=np.asarray(mask)>0
fillmask=binary_dilation(ma,iterations=2)
rgb=np.asarray(door_patch).astype(float).copy()
for _ in range(240):
    avg=(np.roll(rgb,1,0)+np.roll(rgb,-1,0)+np.roll(rgb,1,1)+np.roll(rgb,-1,1))/4
    rgb[fillmask]=avg[fillmask]
clean=Image.fromarray(rgb.clip(0,255).astype('uint8'))
bar=door_patch.convert('RGBA')
bar.putalpha(Image.fromarray((gaussian_filter(ma.astype(float),.55)*255).astype('uint8')))

def articulated_door(t,knocks=()):
    im=base_door(t,knocks)
    # The mounting plate and the surrounding wood remain in place.
    im.paste(clean,box[:2])
    turn=ramp(t,10.05,10.72)-ramp(t,11.48,12.10)
    r=sum(pulse(t,k+.055,.065) for k in knocks)
    angle=19*turn+2.2*r
    rotated=bar.rotate(angle,Image.Resampling.BICUBIC,center=(61,19))
    im.paste(rotated,box[:2],rotated)
    return im
door_life=articulated_door

sprite=Image.open(A/'hero-cautious-v5.png').convert('RGBA')
sprite=sprite.crop(sprite.getchannel('A').point(lambda v:255 if v>80 else 0).getbbox())
sprite=sprite.resize((round(sprite.width*800/sprite.height),800),Image.Resampling.LANCZOS)
pose=Image.new('RGBA',(420,820))
pose.alpha_composite(sprite,(0,10))
turn_sprite=Image.open(A/'hero-turn-v5.png').convert('RGBA')
turn_sprite=turn_sprite.crop(turn_sprite.getchannel('A').point(lambda v:255 if v>80 else 0).getbbox())
turn_sprite=turn_sprite.resize((round(turn_sprite.width*800/turn_sprite.height),800),Image.Resampling.LANCZOS)
turn_pose=Image.new('RGBA',(420,820))
turn_pose.alpha_composite(turn_sprite,(0,10))

def cautious_shot(t):
    im=room();rain(im,t,(12,130,280,690))
    reach=ramp(t,14.52,15.28)-.65*ramp(t,16.12,17.12)
    recoil=pulse(t,16.5,.36)
    def move(x,y):
        head=gaussian(x,y,200,110,95,100)
        shoulder=gaussian(x,y,155,240,100,120)
        elbow=gaussian(x,y,224,320,63,80)
        wrist=gaussian(x,y,300,380,58,74)
        return (head*(5*reach-7*recoil)+shoulder*5*reach+elbow*9*reach+wrist*16*reach,
                head*(-2*reach+math.sin(t*2)*.8)+wrist*7*reach)
    sp=local_warp(pose,move,16,30)
    x,y,s=287,382,690/800
    sh=Image.new('RGBA',(W,H));d=ImageDraw.Draw(sh,'RGBA')
    d.ellipse((x+25*s,y+773*s,x+265*s,y+810*s),fill=(5,8,14,135))
    sh=sh.filter(ImageFilter.GaussianBlur(6))
    im.paste(sh,(0,0),sh)
    sp=sp.resize((round(420*s),round(820*s)),Image.Resampling.LANCZOS)
    im.paste(sp,(x,round(y-10*s)),sp)
    # Cut from the ticket to a tighter three-quarter reaction.
    return crop(im,1.70+.065*ramp(t,14.55,17.15),435-8*ramp(t,16.1,17.15),535)

def refined_reflection(im,t):
    base_reflection(im,t)
    scene=t-40
    # A restrained turn of the reflected head, with shoulders following.
    turn=ramp(scene,24.4,25.7)-.65*ramp(scene,29.8,31.8)
    box=(395,238,642,712);patch=im.crop(box)
    def move(x,y):
        head=gaussian(x,y,140,105,54,75)
        shoulders=gaussian(x,y,135,235,75,85)
        hands=gaussian(x,y,112,330,60,72)
        return -turn*(head*8+shoulders*3),hands*3*pulse(scene,31.15,.8)
    im.paste(local_warp(patch,move,16,24),box[:2])
reflection_life=refined_reflection

def phone_detail(t):
    im=phone_shot(t)
    if t<19.55:
        return im
    # A motivated cut to the call status as the narrator says "the call ended".
    return crop(im,1.23+.025*ramp(t,19.55,21.85),360,565-12*ramp(t,19.55,21.85))

def ending(t):
    if t<36.55:
        im=plates['reflection'].copy();reflection_life(im,t+40);glass_rain(im,t)
        im=crop(im,1.12+.06*ramp(t,34,36.55),390,620)
        return foreground(im,t,.65)
    im=room();rain(im,t,(12,130,280,690))
    # The head turns first; the raised hand and shoulders settle afterward.
    turn=ramp(t,36.55,38.3)
    settle=ramp(t,37.2,38.6)
    def recoil(x,y):
        head=gaussian(x,y,140,95,85,90)
        shoulder=gaussian(x,y,145,235,105,110)
        hand=gaussian(x,y,235,250,65,80)
        return (-head*8*turn-shoulder*5*settle+hand*4*settle,
                shoulder*2*settle-hand*5*settle)
    sp=local_warp(turn_pose,recoil,16,30)
    x,y,s=310,382,690/800
    sh=Image.new('RGBA',(W,H));sd=ImageDraw.Draw(sh,'RGBA')
    sd.ellipse((x+20*s,y+775*s,x+240*s,y+810*s),fill=(5,8,14,135))
    sh=sh.filter(ImageFilter.GaussianBlur(6));im.paste(sh,(0,0),sh)
    sp=sp.resize((round(420*s),round(820*s)),Image.Resampling.LANCZOS)
    im.paste(sp,(x,round(y-10*s)),sp)
    im=crop(im,1.32+.04*ramp(t,36.55,39.5),425-10*turn,535)
    shade=Image.new('RGBA',(W,H),(5,9,17,45));im.paste(shade,(0,0),shade)
    panel(im,(45,780,675,965),fill=(9,15,25,240),stroke=(158,121,72,235))
    d=ImageDraw.Draw(im,'RGBA')
    txt(d,(68,798),'WHAT WOULD YOU DO?',M,(255,190,76,255))
    txt(d,(68,851),'A  ·  Turn around',M)
    txt(d,(68,906),'B  ·  Watch the door',M)
    return im

def refined_frame(t):
    if 14.55<=t<17.15: im=cautious_shot(t)
    elif 18.35<=t<21.85: im=phone_detail(t)
    elif 30.35<=t<32.1:
        im=plates['reflection'].copy();reflection_life(im,t+40);glass_rain(im,t)
        im=crop(im,1.55+.025*ramp(t,30.35,32.1),500,520)
        im=foreground(im,t,.75)
    elif t>=34: im=ending(t)
    else: return base_frame(t)
    captions(im,t)
    return im

if '--preview' in sys.argv:
    ts=[9.9,10.3,10.7,11.8,13.9,14.5,14.6,15.2,16.1,16.8,17.3,18.5,
        19.4,19.6,20.5,21.7,24.4,25.8,26.7,30.6,31.6,34.5,36.6,38.8]
    out=Image.new('RGB',(8*180,3*320),'#222')
    for i,t in enumerate(ts):
        out.paste(refined_frame(t).resize((180,320)),((i%8)*180,(i//8)*320))
    out.save(Q/'refined-angles-preview.jpg',quality=93)
    sys.exit()
fps=24
cmd=[__import__('imageio_ffmpeg').get_ffmpeg_exe(),'-loglevel','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s','720x1280',
     '-r',str(fps),'-i','-','-i',str(Q/'mix-continuous.wav'),
     '-vf','scale=1080:1920:flags=lanczos','-c:v','libx264','-preset','veryfast','-crf','18',
     '-pix_fmt','yuv420p','-c:a','aac','-b:a','192k','-movflags','+faststart','-shortest',
     str(Q/'the_call_from_home_refined_angles_v5.mp4')]
proc=subprocess.Popen(cmd,stdin=subprocess.PIPE);start=time.time()
for i in range(round(D*fps)):
    proc.stdin.write(refined_frame(i/fps).tobytes())
    if i%(fps*5)==0: print(f'{i/fps:.0f}s rendered in {time.time()-start:.1f}s',flush=True)
proc.stdin.close()
if proc.wait()!=0: raise RuntimeError('FFmpeg failed')
