"""Imagen sintética de un galpón a dos aguas (40 x 30 m, cumbrera este-oeste) a 0,05 m/px, con barra de escala de 10 m."""
from PIL import Image, ImageDraw
from pathlib import Path
import json, random
M=0.05; W,H=1200,900
im=Image.new('RGB',(W,H),(118,128,104)); d=ImageDraw.Draw(im)
random.seed(3)
for _ in range(2500):
    x,y=random.randint(0,W),random.randint(0,H); g=random.randint(-14,14); d.point((x,y),fill=(118+g,128+g,104+g))
x0,y0=200,150; w,h=int(40/M),int(30/M)
roof=[[x0,y0],[x0+w,y0],[x0+w,y0+h],[x0,y0+h]]
d.rectangle([x0,y0,x0+w,y0+h/2],fill=(176,182,186))      # agua norte (iluminada)
d.rectangle([x0,y0+h/2,x0+w,y0+h],fill=(146,152,158))    # agua sur
for i in range(0,w,12): d.line([(x0+i,y0),(x0+i,y0+h)],fill=(160,166,170),width=1)  # chapa
d.line([(x0,y0+h/2),(x0+w,y0+h/2)],fill=(90,96,100),width=3)  # cumbrera
d.rectangle([980,860,980+int(10/M),868],fill=(255,255,255)); d.text((980,840),'10 m',fill=(255,255,255))
out=Path(__file__).resolve().parent/'fixtures'
im.save(out/'galpon_dos_aguas.png')
json.dump({'mpp':M,'roof':roof,'ridge':[[x0,y0+h/2],[x0+w,y0+h/2]],'scale':[[980,864],[980+int(10/M),864]]},open(out/'galpon_dos_aguas.json','w'))
print('ok')
