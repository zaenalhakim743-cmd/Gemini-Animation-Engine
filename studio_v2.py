"""Studio 2 • Linux headless. Coordinates: Y up, camera on +Z."""
import json, subprocess as sp, wave, os
from pathlib import Path
from math import sin, cos, pi, ceil, exp
import numpy as np
import moderngl as gl
from PIL import Image, ImageDraw, ImageFont
os.chdir(Path(__file__).resolve().parent)
W,H,F,R=1080,1920,60,48000
data=json.loads(Path('adegan.json').read_text(encoding='utf-8-sig'))
D=data['durasi']; scenes=data['adegan']
if not 0<D<=60 or not scenes or scenes[0]['mulai']!=0: raise ValueError('Durasi 0–60 detik, mulai dari 0')
N=ceil(D*F); samples=N*800
voice=next((p for p in ['narasi.wav','narasi.mp3'] if Path(p).is_file()),None)
signal=np.zeros(samples,dtype='f')
if voice:
    v=np.frombuffer(sp.check_output(['ffmpeg','-v','error','-i',voice,'-t',str(D+1),'-ac','1','-ar',str(R),'-f','f32le','-']),dtype='<f4')
    if len(v)>samples+R*.1: raise ValueError('Narasi lebih panjang. Tambah durasi di adegan.json')
    signal[:min(samples,len(v))]=v[:samples]*.82
lips=np.sqrt((signal.reshape(N,800)**2).mean(1))
rng=np.random.default_rng(19)
cards=[]
for i,s in enumerate(scenes):
    start=round(s['mulai']*F); pose=s['pose']
    if not (0<=start<N and (i==0 or start>scenes[i-1]['frame']) and pose in ['diam','kaget','lompat']): raise ValueError('Periksa waktu dan pose')
    s['frame']=start
    n=start*800; x=np.arange(min(samples-n,24000))/R
    noise=rng.normal(size=len(x))
    if pose=='lompat': fx=.23*np.sin(2*pi*(175*x+790*x*x))*np.exp(-9*x)
    elif pose=='kaget': fx=(.35*np.sin(2*pi*(63*x+4*(1-np.exp(-25*x))))+.15*noise*np.exp(-50*x))*np.exp(-10*x)
    else: fx=.18*noise*(np.exp(-48*x)+np.exp(-75*abs(x-.14)))
    signal[n:n+len(x)]+=fx*(.45 if voice else 1)
    print('Cue',pose,'frame',start,'sample',n,flush=True)
    card=Image.new('RGBA',(W,300));draw=ImageDraw.Draw(card)
    title=' '.join(s['teks'].split())
    if not 1<=len(title)<=38: raise ValueError('Teks 1–38 karakter')
    for size in range(74,29,-2):
        font=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',size)
        lines=['']
        for word in title.split():
            if draw.textlength((lines[-1]+' '+word).strip(),font=font)>870: lines.append('')
            lines[-1]=(lines[-1]+' '+word).strip()
        if len(lines)<=2 and all(draw.textlength(k,font=font)<=870 for k in lines): break
    h=46+len(lines)*86
    draw.rounded_rectangle((48,150-h//2,1032,150+h//2),42,fill='#10192af6')
    draw.rounded_rectangle((470,144-h//2,610,156-h//2),6,fill='#ffc850')
    draw.multiline_text((540,146),'\n'.join(lines),font=font,fill='white',anchor='mm',align='center',spacing=8)
    cards.append(card)
with wave.open('mix_v2.wav','wb') as out:
    out.setparams((1,2,R,0,'NONE','NONE'))
    out.writeframes((np.clip(signal,-.98,.98)*32767).astype('<i2').tobytes())
ctx=gl.create_standalone_context(backend='egl')
fb=ctx.simple_framebuffer((W,H));fb.use();ctx.enable(gl.DEPTH_TEST)
prog=ctx.program(vertex_shader="""
#version 330
in vec3 pos, col;
uniform vec3 eye,right,up,forward;
out vec3 rgb;
out vec3 world;
void main(){
 vec3 p=pos-eye; float z=dot(forward,p);
 gl_Position=vec4(4.35*dot(right,p),2.447*dot(up,p),1.004*z-.2,z);
 rgb=col;world=pos;
}
""",fragment_shader="""
#version 330
in vec3 rgb,world;
uniform float jump;
out vec4 frag;
void main(){
 vec3 c=rgb;
 if(abs(world.y)<.001){
 vec2 d=world.xz-vec2(.12,-.07);
 c*=1.-.52*exp(-dot(d,d)*1.75)/(1.+jump*3.);
 }
 vec2 uv=gl_FragCoord.xy/vec2(1080,1920);
 c*=1.05-.27*dot(uv-.5,uv-.5);
 c+=vec3(.12,.085,.035)*pow(uv.y*(1.-uv.x),3.);
 frag=vec4(c,1.);
}
""")
buf=ctx.buffer(reserve=2000000)
vao=ctx.vertex_array(prog,[(buf,'3f 3f','pos','col')])
cube=[];light=[]
for axis in range(3):
    for sign in [-1,1]:
        for a,b in [(-1,-1),(1,-1),(1,1),(-1,-1),(1,1),(-1,1)]:
            cube.append(np.roll([sign,a,b],axis))
            light.append([(.99,.72),(.58,1.13),(.67,.93)][axis][sign>0])
cube=np.array(cube)*.5;light=np.array(light)[:,None]
def box(x,y,z,w,h,d,c,angle=0):
    p=cube*[w,h,d]
    if angle: p[:,:2]=p[:,:2]@np.array([[cos(angle),sin(angle)],[-sin(angle),cos(angle)]])
    rgb=np.array(list(bytes.fromhex(c)))/255
    parts.append(np.column_stack((p+[x,y,z],light*rgb*(1+.055*cube[:,1:2]))))
parts=[]
ink='232238';wood='af633f';cream='fff1ce';jade='165258'
box(0,3,-3.8,16,7,.2,'f4bc80')
for i in range(-10,11): box(i*.65,-.06,0,.642,.12,10,['dfa269','e9b079','d89763'][i%3])
box(0,3,-3.55,6.2,3.5,.15,wood);box(0,3,-3.44,5.95,3.25,.1,jade)
box(0,1.34,-3.32,6.2,.12,.28,wood)
for x in [-2.55,2.1]:
    for j,w in enumerate([.64,1,.73]):box(x+w/2,3.8-j*.26,-3.37,w,.036,.03,'aedbc8')
for x in [-3.7,3.7]:
    box(x,3,-3.4,1,3.2,.1,'b2ebed')
    for y in [2,3,4]:box(x,y,-3.32,1,.07,.1,cream)
for x in [-2.4,0,2.4]:
    for z in [-2.6,-1.3]:
        box(x,1.02,z,1.8,.14,.79,wood);box(x,1.11,z,1.84,.08,.82,'ffc376')
        for side in [-.75,.75]:box(x+side,.5,z,.09,1,.13,jade)
        box(x+.42,1.175,z,.55,.05,.4,cream)
static=parts[:]
cmd=['ffmpeg','-y','-v','error','-f','rawvideo','-pix_fmt','rgb24','-s','1080x1920','-r','60','-i','-','-i','mix_v2.wav','-c:v','libx264','-preset','veryfast','-crf','17','-pix_fmt','yuv420p','-c:a','aac','-b:a','160k','-movflags','+faststart','hasil-v2.mp4']
proc=sp.Popen(cmd,stdin=sp.PIPE)
for k in range(N):
    parts=static[:]; t=k/F; q=k/N
    i=max(j for j,s in enumerate(scenes) if s['frame']<=k)
    s=scenes[i]; u=(k-s['frame'])/F
    span=((scenes[i+1]['frame'] if i+1<len(scenes) else N)-s['frame'])/F
    startled=s['pose']=='kaget'; happy=s['pose']=='lompat'
    phase=min(1,u/min(.87,span))
    jump=.69*sin(pi*phase)**2 if happy else 0
    lift=jump+.024*sin(t*5)+(.11*sin(22*u)*exp(-6*u) if startled else 0)
    skin='ffac72';blue='255b82'
    for side in [-1,1]:
        x=side*.23
        box(x,.48+jump,0,.415,.78,.49,blue)
        box(x,.16+jump,.065,.44,.29,.66,ink)
        box(x,.07+jump,.065,.46,.12,.68,cream)
    def B(x,y,z,w,h,d,c,a=0):box(x,y+lift,z,w,h,d,c,a)
    B(0,1.31,0,1.05,1.05,.64,'ed7635')
    B(0,1.72,0,1.16,.32,.72,'ffac29')
    B(0,1.04,.34,.72,.25,.07,'b94632')
    for side in [-1,1]:
        B(.14*side,1.5,.378,.033,.34,.032,cream)
        a=side*(.14+.05*sin(t*4)+(2.38*sin(pi*phase)**2 if happy else 1.38*(1-exp(-13*u)) if startled else 0))
        for r,l,c in [(.29,.62,'ff962a'),(.74,.32,skin)]:
            B(side*.66+r*sin(a),1.64-r*cos(a),0,.34,l,.44,c,a)
    B(0,2.38,0,1.42,1.27,1.12,skin)
    B(0,3,0,1.54,.36,1.22,ink)
    B(-.47,2.8,.55,.51,.24,.16,ink)
    B(.39,2.91,.59,.65,.16,.1,'493046')
    for side in [-1,1]:
        B(side*.73,2.31,0,.17,.31,.34,'ed855d')
        x=.302*side
        B(x,2.62+(.09 if startled else 0),.583,.28,.054,.05,ink,side*(.26 if startled else -.12))
        blink=abs(t-1.1)<.05 or abs(t-4.96)<.05
        B(x,2.39,.587,.148,.035 if blink else .276 if startled else .205,.064,ink)
        if not blink:B(x-.027,2.44,.623,.044,.055,.02,'ffffff')
        B(.49*side,2.19,.57,.17,.075,.03,'f07859')
    mouth=.22 if startled else .13 if happy else .046
    B(0,2.065,.584,.18 if startled else .29,mouth+min(.13,float(lips[k])),.057,'57263a')
    if happy:B(0,2.1,.62,.25,.05,.02,cream)
    if startled:
        for side in [-1,1]:
            B(side*.98,3.15,.02,.1,.34,.11,'ffcf32',-side*.32)
            B(side*.89,2.86,.02,.1,.1,.11,'ffcf32')
    angle=-.34+.68*(.5-.5*cos(pi*q));rad=6.24-.89*(.5-.5*cos(pi*q))
    eye=np.array([rad*sin(angle),2.15+.22*sin(q*pi),rad*cos(angle)])
    forward=np.array([0,1.70+.6*jump,0])-eye;forward/=np.linalg.norm(forward)
    right=np.cross(forward,[0,1,0]);right/=np.linalg.norm(right)
    for name,val in [('eye',eye),('forward',forward),('right',right),('up',np.cross(right,forward))]:prog[name].value=tuple(val)
    prog['jump'].value=jump
    verts=np.concatenate(parts).astype('f');buf.write(verts.tobytes())
    fb.clear(.95,.78,.59);vao.render(vertices=len(verts))
    im=Image.frombytes('RGB',(W,H),fb.read(components=3),'raw','RGB',0,-1)
    im.paste(cards[i],(0,1450),cards[i])
    proc.stdin.write(im.tobytes())
proc.stdin.close()
if proc.wait():raise SystemExit('FFmpeg gagal')
