"""Obstáculos dentro del techo: los paneles dejan el despeje alrededor y el obstáculo se puede borrar."""
import asyncio, json, sys
from pathlib import Path
from playwright.async_api import async_playwright
T=Path('test'); FX=T/'fixtures'; fx=json.load(open(FX/'galpon_dos_aguas.json'))
PANEL=dict(marca='Trina',modelo='Vertex 650',pmax=650,voc=45.5,vmp=37.9,isc=18.39,imp=17.15,bvoc=-0.25,bvmp=-0.34,largo=2384,ancho=1303,ejemplo=False,bifacial=True,peso=38.3)
async def main():
    async with async_playwright() as p:
        b=await p.chromium.launch(); pg=await b.new_page(viewport={'width':1180,'height':1300}); errs=[]; pg.on('pageerror',lambda e:errs.append(str(e)))
        await pg.goto(Path('dist/diseno-fv-bluetti.html').resolve().as_uri()); await pg.wait_for_timeout(300)
        await pg.add_style_tag(content='#toast{display:none!important}')
        await pg.evaluate("(panel)=>{const S=FV.S; S.proyecto.coords='-34.5275, -58.4740'; S.panel=panel; S.equipo.modelo='ES60'; S.equipo.cant=2; S.temp.manual=-2; S.sup[0].nombre='Galpón'; S.sup[0].incl=10;}",PANEL)
        await pg.click('[data-go="superficies"]'); await pg.wait_for_timeout(300)
        await pg.set_input_files('#fPlano',str(FX/'galpon_dos_aguas.png')); await pg.wait_for_timeout(700)
        async def click_img(ip):
            x,y=await pg.evaluate("(ip)=>{const r=FV.cv.el.getBoundingClientRect();return [r.left+FV.cv.x+ip[0]*FV.cv.k, r.top+FV.cv.y+ip[1]*FV.cv.k];}",ip)
            await pg.mouse.click(x,y); await pg.wait_for_timeout(60)
        await pg.locator('#planoCard').scroll_into_view_if_needed()
        await pg.click('[data-cvmode="escala"]'); await click_img(fx['scale'][0]); await click_img(fx['scale'][1]); await pg.fill('#escM','10'); await pg.click('#bEscOk')
        await pg.click('[data-cvmode="dibujar"]')
        for q in fx['roof']: await click_img(q)
        await click_img(fx['roof'][0]); await pg.wait_for_timeout(200)
        await pg.click('#cvMsg [data-cvmode="cumbrera"]'); r=fx['ridge']; await click_img(r[0]); await click_img(r[1]); await pg.wait_for_timeout(300)
        n0=await pg.evaluate("FV.designStrings().sups.map(r=>[r.nombre,r.fit,r.P])")
        # tanque de agua 3x3 m en el agua norte y un equipo de aire 2x1 m
        await pg.click('[data-cvmode="zona"]')
        for q in [[500,250],[560,250],[560,310],[500,310]]: await click_img(q)
        await click_img([500,250]); await pg.wait_for_timeout(200)
        for q in [[800,330],[840,330],[840,350],[800,350]]: await click_img(q)
        await click_img([800,330]); await pg.wait_for_timeout(200)
        await pg.click('#bCvCancel'); await pg.wait_for_timeout(100)
        n1=await pg.evaluate("FV.designStrings().sups.map(r=>[r.nombre,r.fit,r.P,r.txt])")
        print('sin obstáculos',n0,'\ncon obstáculos',n1)
        print('msg:',await pg.inner_text('#cvMsg'))
        await pg.locator('#cvWrap').screenshot(path='test/out/zona.png')
        await pg.evaluate("()=>{const c=FV.cv,k=c.k*3.2; c.x=c.W/2-520*k; c.y=c.H/2-290*k; c.k=k; FV.cvDraw();}")
        await pg.locator('#cvWrap').screenshot(path='test/out/zona_zoom.png')
        await click_img([530,280]); await pg.wait_for_timeout(100)
        print('sel:',await pg.inner_text('#cvMsg'))
        await pg.click('#bZoneDel'); await pg.wait_for_timeout(200)
        nz=await pg.evaluate("FV.S.plano.zonas.length"); print('zonas:',nz); assert nz==1
        print('ERRS',errs); await b.close()
        assert n1[0][1]<n0[0][1], 'el tanque no achicó el agua norte'
        assert not errs
asyncio.run(main())
