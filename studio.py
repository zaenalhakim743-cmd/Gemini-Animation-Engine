import json,math,os,subprocess,shutil
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
os.chdir(Path(__file__).resolve().parent)
ff=shutil.which('ffmpeg')
if not ff:
    from imageio_ffmpeg import get_ffmpeg_exe
    ff=get_ffmpeg_exe()
data=json.loads(Path('adegan.json').read_text(encoding='utf-8-sig'))
a=data['adegan']
end=data['durasi']
if not (0<end<=180 and a and a[0]['mulai']==0 and all(0<=s['mulai']<end and (i==0 or s['mulai']>a[i-1]['mulai']) and s['pose'] in ['diam','lompat','kaget'] and 0<len(s['teks'])<=38 for i,s in enumerate(a))):
    raise ValueError('Periksa waktu, pose dan teks sesuai GEMINI.md. Maksimal 180 detik.')
font=next(p for p in ['C:/Windows/Fonts/arialbd.ttf','/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf','/System/Library/Fonts/Supplemental/Arial Bold.ttf'] if Path(p).exists())
def f(n):return ImageFont.truetype(font,n)
small=f(20)
audio=next((x for x in ['narasi.wav','narasi.mp3'] if Path(x).exists()),None)
cmd=[ff,'-loglevel','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s','540x960','-r','30','-i','-']
if audio:cmd+=['-i',audio,'-af','apad','-c:a','aac']
proc=subprocess.Popen(cmd+['-t',str(end),'-c:v','libx264','-pix_fmt','yuv420p','-movflags','+faststart','hasil.mp4'],stdin=subprocess.PIPE)
base=Image.new('RGB',(540,960),'#f8dfad')
d=ImageDraw.Draw(base)
d.rectangle((0,570,540,960),'#cb7857')
for x in range(-800,1400,150):d.line((270+(x-270)*.3,570,x,960),'#ae624b',3)
d.rounded_rectangle((-10,86,550,480),15,'#104449','#904c32',14)
d.text((270,147),'K E L A S   /   0 7',font=small,anchor='mm',fill='#9fead1')
d.rectangle((402,456,467,465),'white')
for k in range(math.ceil(end*30)):
    t=k/30
    i=max(j for j,s in enumerate(a) if s['mulai']<=t)
    s=a[i];u=t-s['mulai'];shock=s['pose']=='kaget'
    im=base.copy();d=ImageDraw.Draw(im)
    d.ellipse((125,651,415,696),'#924632')
    y=round(360+4*math.sin(t*5)-(85*abs(math.sin(u*6)) if s['pose']=='lompat' else 0)- (25*math.exp(-6*u)*math.sin(u*19) if shock else 0))
    def box(x,b,w,h,c,r=8):d.rounded_rectangle((270+x,y+b,270+x+w,y+b+h),r,c)
    ink='#192138'
    for side in [-1,1]:
        box(side*46-32,206,64,100,ink)
        box(side*46-38,278,76,32,'#fff4dc')
        box(side*115-23,5 if shock or s['pose']=='lompat' else 119,46,115,'#ffb577')
    box(-93,82,186,152,'#f3a71c',18)
    box(-45,170,90,44,'#d98120')
    box(-111,-105,222,213,'#ffc188',28)
    box(-117,-122,234,76,ink,19)
    box(-114,-80,35,69,ink)
    for x in [-48,48]:
        box(x-13,-13,26,42 if shock else 26,ink,12)
        box(x-7,-9,8,8,'white',4)
    if shock:box(-19,43,38,46,ink,18)
    else:d.arc((232,y+9,308,y+67),15,165,ink,6)
    d.rounded_rectangle((20,747,520,877),22,ink)
    lines=[''];ft=f(32)
    for word in s['teks'].split():
        if d.textlength(lines[-1]+word,font=ft)>450 and lines[-1]:lines.append('')
        lines[-1]+=word+' '
    txt='\n'.join(l.strip() for l in lines)
    size=32
    while d.multiline_textbbox((0,0),txt,font=ft)[2]>460:
        size-=1;ft=f(size)
    d.multiline_text((270,810),txt,font=ft,anchor='mm',align='center',fill='white')
    d.rectangle((40,907,40+460*t/end,913),'#ffda68')
    proc.stdin.write(im.tobytes())
proc.stdin.close()
if proc.wait():raise SystemExit('Render gagal')
print('Selesai: hasil.mp4')
