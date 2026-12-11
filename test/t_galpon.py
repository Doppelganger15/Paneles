"""Galpón a dos aguas con ES60 y panel de 650 W: paneles, strings y dibujo."""
import asyncio, json, base64, sys
from pathlib import Path
from playwright.async_api import async_playwright
T=Path(__file__).resolve().parent; FX=T/'fixtures'
fx=json.load(open(FX/'galpon_dos_aguas.json'))
SRC='data:image/png;base64,'+base64.b64encode((FX/'galpon_dos_aguas.png').read_bytes()).decode()
PANEL=dict(marca='Trina',modelo='Vertex 650',pmax=650,voc=45.5,vmp=37.9,isc=18.39,imp=17.15,bvoc=-0.25,bvmp=-0.34,largo=2384,ancho=1303,ejemplo=False)
SETUP="""([src,fx,panel,modo])=>{const S=FV.S; S.proyecto.coords='-34.5275, -58.4740'; S.panel=panel; S.equipo.modelo='ES60'; S.equipo.cant=1; S.temp.manual=-2;
 S.plano={src,w:1200,h:900,nombre:'galpon',tipo:'imagen',esc:{a:fx.scale[0],b:fx.scale[1],m:10},norte:0};
 const s=S.sup[0]; s.nombre='Galpón'; s.montaje='inclinado'; s.incl=10; s.poly=fx.roof; s.edge=2; s.orient=0;
 return true;}"""
async def main(tag):
    async with async_playwright() as p:
        b=await p.chromium.launch(); pg=await b.new_page(viewport={'width':1180,'height':1300}); errs=[]; pg.on('pageerror',lambda e:errs.append(str(e)))
        await pg.goto((T.parent/'dist/diseno-fv-bluetti.html').as_uri()); await pg.wait_for_timeout(300)
        await pg.evaluate(SETUP,[SRC,fx,PANEL,tag])
        await pg.click('[data-go="superficies"]'); await pg.wait_for_timeout(700)
        print('fit:',await pg.inner_text('[data-fitout]'))
        b1=pg.locator('[data-usefit]')
        if await b1.count(): await b1.first.click(); await pg.wait_for_timeout(300)
        r=await pg.evaluate("(()=>{const r=FV.designStrings();return {used:r.used,kwp:r.dcW/1000,lvl:r.level,mppts:r.mppts.map(m=>[m.unit,m.inp,m.sup,m.strs,m.n]),msgs:r.msgs.concat(...r.sups.map(s=>s.msgs)).map(m=>m[0]+': '+m[1])}})()")
        print(json.dumps(r,ensure_ascii=False,indent=1))
        print('sum:',(await pg.inner_text('#sum')).replace('\n',' '))
        await pg.locator('#cvWrap').screenshot(path=str(T/f'out/galpon_{tag}.png'))
        await pg.click('[data-zoom="in"]'); await pg.click('[data-zoom="in"]'); await pg.click('[data-zoom="in"]'); await pg.wait_for_timeout(100)
        await pg.locator('#cvWrap').screenshot(path=str(T/f'out/galpon_{tag}_zoom.png'))
        print('ERRS',errs); await b.close()
asyncio.run(main(sys.argv[1] if len(sys.argv)>1 else 'antes'))
