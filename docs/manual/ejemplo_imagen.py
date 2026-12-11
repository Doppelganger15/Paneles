"""Imagen aérea de ejemplo para las capturas del manual (sintética, 0,04 m por píxel, norte arriba)."""
from PIL import Image, ImageDraw, ImageFilter
import random, math, json
random.seed(7)
W,H=1600,1000; MPP=0.04
im=Image.new('RGB',(W,H),(124,128,112)); d=ImageDraw.Draw(im)
for _ in range(9000):  # textura de suelo
    x,y=random.randrange(W),random.randrange(H); r=random.randint(1,4); g=random.randint(-14,14)
    d.ellipse([x-r,y-r,x+r,y+r],fill=(124+g,128+g,110+g))
# calles
d.rectangle([0,850,W,960],fill=(78,80,82)); d.rectangle([0,840,W,850],fill=(170,168,160)); d.rectangle([0,960,W,970],fill=(170,168,160))
for x in range(0,W,90): d.rectangle([x,902,x+45,907],fill=(225,222,210))
d.rectangle([960,0,1040,840],fill=(80,82,84)); d.rectangle([950,0,960,840],fill=(170,168,160)); d.rectangle([1040,0,1050,840],fill=(170,168,160))
# veredas con árboles
def arbol(x,y,r):
    sh=Image.new('L',(W,H),0); ImageDraw.Draw(sh).ellipse([x-r+r*0.45,y-r+r*0.25,x+r+r*0.45,y+r+r*0.25],fill=110)
    im.paste((40,44,40),(0,0),sh.filter(ImageFilter.GaussianBlur(4)))
    for k in range(5):
        rr=r*(1-k*0.13); g=70+k*12
        d.ellipse([x-rr-k,y-rr-k,x+rr-k,y+rr-k],fill=(46,g,44))
for x in range(60,W,170): arbol(x,815,26)
for y in range(80,820,160): arbol(925,y,22)
# galpón: techo de chapa a dos aguas, alero norte (20 m × 12 m de pendiente a 20°)
L=20/MPP; Wp=12*math.cos(math.radians(20))/MPP; cx,cy=470,265; a=math.radians(15)
rot=lambda px,py:(cx+px*math.cos(a)-py*math.sin(a), cy+px*math.sin(a)+py*math.cos(a))
sur=[rot(-L/2,Wp/2),rot(L/2,Wp/2),rot(L/2,Wp*1.5),rot(-L/2,Wp*1.5)]
d.polygon(sur,fill=(150,154,158))  # faldón sur, más oscuro
roof=[rot(-L/2,-Wp/2),rot(L/2,-Wp/2),rot(L/2,Wp/2),rot(-L/2,Wp/2)]
d.polygon(roof,fill=(196,200,203))
for t in range(0,int(L),9):
    p0=rot(-L/2+t,-Wp/2); p1=rot(-L/2+t,Wp/2); d.line([p0,p1],fill=(176,180,184),width=2)
d.line([rot(-L/2,Wp/2),rot(L/2,Wp/2)],fill=(120,124,128),width=4)  # cumbrera
# sombra del galpón hacia el sur-este
shp=[rot(L/2,-Wp/2),rot(L/2+40,-Wp/2+30),rot(L/2+40,Wp*1.5+30),rot(L/2,Wp*1.5)]
d.polygon(shp,fill=(70,72,68))
d.polygon(sur,fill=(150,154,158)); d.polygon(roof,fill=(196,200,203))
for t in range(0,int(L),9):
    p0=rot(-L/2+t,-Wp/2); p1=rot(-L/2+t,Wp/2); d.line([p0,p1],fill=(176,180,184),width=2)
d.line([rot(-L/2,Wp/2),rot(L/2,Wp/2)],fill=(120,124,128),width=4)
# edificio con terraza plana en L (16 × 10 m menos 6 × 4 m)
ox,oy=1120,200
P=[(0,0),(16,0),(16,10),(10,10),(10,6),(0,6)]
terr=[(ox+x/MPP,oy+y/MPP) for x,y in P]
d.polygon([(x+22,y+16) for x,y in terr],fill=(66,68,64))
d.polygon(terr,fill=(214,212,204),outline=(150,148,140))
for (ax,ay) in [(ox+60,oy+40),(ox+120,oy+40)]: d.rectangle([ax,ay,ax+34,ay+24],fill=(170,172,170),outline=(120,120,120))  # equipos de aire
d.rectangle([ox+300,oy+210,ox+330,oy+240],fill=(150,150,148))  # salida de escalera
# casas vecinas
for (x,y,w,h,c) in [(40,700,180,110,(178,92,70)),(1150,560,240,170,(170,88,66)),(1420,600,150,190,(186,182,176)),(640,700,220,110,(176,96,74))]:
    d.rectangle([x+14,y+10,x+w+14,y+h+10],fill=(70,72,68)); d.rectangle([x,y,x+w,y+h],fill=c)
    for t in range(y+8,y+h,12): d.line([x,t,x+w,t],fill=tuple(max(0,v-14) for v in c),width=2)
im=im.filter(ImageFilter.GaussianBlur(0.6))
d=ImageDraw.Draw(im)
# barra de escala estilo mapa: 10 m
bx,by=1250,985; d.rectangle([bx-12,by-22,bx+10/MPP+46,by+8],fill=(255,255,255)); d.line([bx,by,bx+10/MPP,by],fill=(30,30,30),width=3)
d.line([bx,by-8,bx,by],fill=(30,30,30),width=2); d.line([bx+10/MPP,by-8,bx+10/MPP,by],fill=(30,30,30),width=2); d.text((bx+10/MPP+8,by-14),"10 m",fill=(30,30,30))
im.save('img/ejemplo_satelite.png')
json.dump({'mpp':MPP,'roof':roof,'terr':terr,'scale':[[bx,by],[bx+10/MPP,by]]},open('img/ejemplo_satelite.json','w'))
print('ok')
