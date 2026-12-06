"""Burn the recorded timing captions into the actual demonstration video."""
import json
from pathlib import Path
import shutil
import subprocess
import textwrap
from PIL import Image,ImageDraw,ImageFont
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'deliverables';TMP=ROOT/'data/demo/captions';TMP.mkdir(parents=True,exist_ok=True)
font_path='/System/Library/Fonts/Supplemental/Arial.ttf'
try:font=ImageFont.truetype(font_path,26)
except OSError:font=ImageFont.load_default(size=26)
captions=json.loads((ROOT/'evidence/demo_recording.json').read_text())['captions']
ffmpeg=shutil.which('ffmpeg') or '/opt/homebrew/bin/ffmpeg'
args=[ffmpeg,'-y','-hide_banner','-loglevel','error','-i',str(OUT/'demo_etapa3.webm')]
filters=[]
for i,(start,end,text) in enumerate(captions):
    im=Image.new('RGBA',(1440,110),(0,0,0,0));draw=ImageDraw.Draw(im)
    draw.rectangle((0,0,1440,110),fill=(25,43,34,240))
    lines=[]
    for part in text.split('\n'):lines+=textwrap.wrap(part,width=100)
    y=(110-len(lines)*34)/2
    for line in lines:
        box=draw.textbbox((0,0),line,font=font)
        draw.text(((1440-(box[2]-box[0]))/2,y),line,font=font,fill='white');y+=34
    path=TMP/f'{i}.png';im.save(path)
    args+=['-loop','1','-framerate','15','-i',str(path)]
    previous='0:v' if i==0 else f'v{i-1}'
    filters.append(f'[{previous}][{i+1}:v]overlay=0:H-h:enable=\'between(t,{start:.3f},{end:.3f})\'[v{i}]')
duration=float(subprocess.check_output([ffmpeg.replace('ffmpeg','ffprobe'),'-v','error','-show_entries','format=duration','-of','default=noprint_wrappers=1:nokey=1',str(OUT/'demo_etapa3.webm')],text=True))
args+=['-filter_complex',';'.join(filters),'-map',f'[v{len(captions)-1}]','-t',str(duration),'-r','15','-c:v','libx264','-preset','fast','-crf','23','-pix_fmt','yuv420p','-movflags','+faststart',str(OUT/'demo_etapa3.mp4')]
subprocess.run(args,check=True)
print('Encoded',round(duration,1),'seconds')
