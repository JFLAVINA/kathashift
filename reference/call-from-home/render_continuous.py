"""Continuous acting pass. Preserves the preceding cut and its score."""
from pathlib import Path
P = Path(__file__).resolve().parent
source = (P/'render_polished.py').read_text(encoding='utf8').split("if '--preview' in sys.argv:")[0]
exec(compile(source, str(P/'render_polished.py'), 'exec'), globals())

old_shot, old_actor, old_door, old_reflection = shot, actor, door_life, reflection_life
hand = Image.open(A/'hero-ticket-hand.png').convert('RGBA')
hand = hand.crop(hand.getchannel('A').point(lambda v: 255 if v > 20 else 0).getbbox())
hand = hand.resize((460, round(hand.height*460/hand.width)), Image.Resampling.LANCZOS)
hand_shadow = Image.new('RGBA', hand.size, (7, 5, 4, 0))
hand_shadow.putalpha(hand.getchannel('A').point(lambda v: round(v*.48)).filter(ImageFilter.GaussianBlur(9)))

def local_warp(im, displacement, nx=12, ny=24):
    w,h=im.size
    xs=np.linspace(0,w,nx+1).astype(int); ys=np.linspace(0,h,ny+1).astype(int)
    mesh=[]
    for j in range(ny):
        for i in range(nx):
            quad=[]
            for y,x in [(ys[j],xs[i]),(ys[j+1],xs[i]),(ys[j+1],xs[i+1]),(ys[j],xs[i+1])]:
                dx,dy=displacement(x,y)
                edge=max(0,min(1,x/18,(w-x)/18,y/18,(h-y)/18))
                quad.extend((x-dx*edge,y-dy*edge))
            mesh.append(((int(xs[i]),int(ys[j]),int(xs[i+1]),int(ys[j+1])),tuple(quad)))
    return im.transform(im.size,Image.Transform.MESH,mesh,Image.Resampling.BICUBIC)

def gaussian(x,y,cx,cy,sx,sy):
    return math.exp(-((x-cx)/sx)**2-((y-cy)/sy)**2)

def living_actor(n,t,look=0,tense=0,phase=None,direction=1,amount=0,gesture=0):
    sp=old_actor(n,t,look,tense,phase,direction,amount,gesture)
    if n not in ('hero','down'): return sp
    # Follow the gaze with a shoulder lean. The free wrist reaches toward the
    # ticket, hesitates, and draws back. Lower legs and planted feet stay anchored.
    reach=ramp(t,14.0,14.85)-ramp(t,15.15,16.15) if n=='hero' else 0
    recoil=pulse(t,2.0,.38)+pulse(t,7.0,.45)+pulse(t,22.45,.35)
    breath=math.sin(t*2.1)
    def displacement(x,y):
        head=gaussian(x,y,145,100,80,85)
        shoulders=gaussian(x,y,145,220,110,110)
        if n=='hero':
            elbow=gaussian(x,y,207,315,66,90)
            wrist=gaussian(x,y,218,430,57,82)
            return (head*(look*2+recoil*3)+shoulders*(look*1.6+recoil*3)
                    +reach*(elbow*5+wrist*12),
                    -shoulders*breath*1.4+reach*(elbow*3+wrist*11))
        grip=gaussian(x,y,154,225,65,85)
        return (head*look*2+shoulders*recoil*3+grip*breath,
                -shoulders*breath*1.4+grip*recoil*2)
    return local_warp(sp,displacement,10,20)

def living_door(t,knocks=()):
    im=old_door(t,knocks)
    # A passing shape interrupts the strip of light under the door.
    # Its motion stays on the floor and behind the closed door.
    if 8.05<=t<12.2 or 29.4<=t<30.35:
        local=t-8.05 if t<12.2 else t-29.4
        a=ramp(local,0,.6)*(1-ramp(local,3.5,4.15)) if t<12.2 else .7
        x=(350+65*math.sin(local*1.45) if t<12.2
           else 345+105*ramp(t,29.4,30.35))
        sh=Image.new('RGBA',(W,H)); d=ImageDraw.Draw(sh,'RGBA')
        d.polygon([(x,977),(x+77,977),(x+135,1008),(x+49,1002)],
                  fill=(3,7,13,round(145*a)))
        im.paste(sh.filter(ImageFilter.GaussianBlur(3)),(0,0),
                 sh.filter(ImageFilter.GaussianBlur(3)))
    # The lever rotates about its mounting plate, then returns slowly.
    turn=(ramp(t,10.05,10.72)-ramp(t,11.48,12.10))
    if turn>0:
        box=(466,545,575,645); patch=im.crop(box)
        def lever(x,y):
            strength=gaussian(x,y,48,49,30,13)
            return 0,turn*strength*(53-x)*.26
        im.paste(local_warp(patch,lever,10,12),box[:2])
    return im

def living_reflection(im,t):
    old_reflection(im,t)
    scene=t-40
    turn=ramp(scene,24.2,25.6)-.5*ramp(scene,28.0,30.0)
    box=(395,238,642,712); patch=im.crop(box)
    def movement(x,y):
        head=gaussian(x,y,140,105,52,68)
        hand=gaussian(x,y,105,330,53,70)
        return head*(turn*3.5+math.sin(scene*1.3)*.8),hand*(pulse(scene,31.1,1.1)*3)
    im.paste(local_warp(patch,movement,12,20),box[:2])

def ticket_shot(t):
    im=plates['reflection'].crop((265,930,555,1246)).resize((W,H),Image.Resampling.BICUBIC)
    approach=ramp(t,12.22,12.98)-ramp(t,13.29,13.90)
    x=round(657-270*approach); y=round(850-210*approach)
    im.paste(hand_shadow,(x-5,y+10),hand_shadow)
    im.paste(hand,(x,y),hand)
    return crop(im,1+.025*ramp(t,12.2,13.9),360,640)

def phone_shot(t):
    im=plates['phone'].copy();d=ImageDraw.Draw(im,'RGBA')
    for y,st,fo,col in [(324,'CALL HISTORY',SM,(150,170,183,255)),(400,'Mum',BIG,(242,236,222,255)),
        (473,'Call ended',M,(218,221,216,255)),(523,'12 minutes ago',M,(255,183,85,255))]:
        d.text((360,y),st,font=fo,fill=col,anchor='mm')
    # The wrist settles after lowering the phone; the screen and its text move together.
    settle=math.exp(-max(0,t-18.35)*1.8)*math.sin((t-18.35)*10)
    def movement(x,y):
        grip=gaussian(x,y,355,590,210,390)
        return grip*(2.5*math.sin(t*2)+5*settle),grip*(1.8*math.sin(t*2.4)+5*settle)
    im=local_warp(im,movement,14,24)
    return crop(im,1.02+.08*ramp(t,17.65,21.85),360,640)

actor=living_actor
door_life=living_door
reflection_life=living_reflection

def continuous_frame(t):
    if 12.2<=t<13.9: im=ticket_shot(t)
    elif 18.35<=t<21.85: im=phone_shot(t)
    elif 29.4<=t<30.35:
        # Follow the shadow retreating beneath the door after the knock.
        im=door_life(t,[29.4])
        move=ramp(t,29.4,30.35)
        im=crop(im,1.55+.035*move,490-16*move,815+12*move)
    else: im=old_shot(t)
    captions(im,t)
    return im

if '--preview' in sys.argv:
    ts=[0,.25,.7,2.0,3.2,4.1,5.8,7.0,8.5,10.3,10.8,11.5,12.25,12.65,13.1,13.6,
        14.5,15.1,16.2,17.6,18.5,19.5,20.8,22.4,23.8,24.5,25.9,27.5,29.6,31,33,38.5]
    out=Image.new('RGB',(8*180,4*320),'#222')
    for i,t in enumerate(ts):
        out.paste(continuous_frame(t).resize((180,320)),((i%8)*180,(i//8)*320))
    out.save(Q/'continuous-preview.jpg',quality=93)
    sys.exit()

fps=24
cmd=[__import__('imageio_ffmpeg').get_ffmpeg_exe(),'-loglevel','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s','720x1280',
     '-r',str(fps),'-i','-','-i',str(Q/'mix-continuous.wav'),
     '-vf','scale=1080:1920:flags=lanczos','-c:v','libx264','-preset','veryfast','-crf','18',
     '-pix_fmt','yuv420p','-c:a','aac','-b:a','192k','-movflags','+faststart','-shortest',
     str(Q/'the_call_from_home_continuous_v4.mp4')]
proc=subprocess.Popen(cmd,stdin=subprocess.PIPE);start=time.time()
for i in range(round(D*fps)):
    proc.stdin.write(continuous_frame(i/fps).tobytes())
    if i%(fps*5)==0: print(f'{i/fps:.0f}s rendered in {time.time()-start:.1f}s',flush=True)
proc.stdin.close()
if proc.wait()!=0: raise RuntimeError('FFmpeg failed')
