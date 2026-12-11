"""Paneles a instalar: elegir cantidades de la lista en un galpón a dos aguas con ES60 y ver strings y dibujo. Uso: python3 test/t_cantidad.py 60 51 85 ""  (vacío = máximo)"""
import asyncio,json,sys
sys.path.insert(0,'test')
from pathlib import Path
from playwright.async_api import async_playwright
T=Path('test'); FX=T/'fixtures'; fx=json.load(open(FX/'galpon_dos_aguas.json'))
PANEL=dict(marca='Trina',modelo='Vertex 650',pmax=650,voc=45.5,vmp=37.9,isc=18.39,imp=17.15,bvoc=-0.25,bvmp=-0.34,largo=2384,ancho=1303,ejemplo=False)
async def main():
    async with async_playwright() as p:
        b=await p.chromium.launch(); pg=await b.new_page(viewport={'width':1180,'height':1300}); errs=[]; pg.on('pageerror',lambda e:errs.append(str(e)))
        await pg.goto(Path('dist/diseno-fv-bluetti.html').resolve().as_uri()); await pg.wait_for_timeout(300)
        await pg.add_style_tag(content='#toast{display:none!important}')
        await pg.evaluate("(panel)=>{const S=FV.S; S.proyecto.coords='-34.5275, -58.4740'; S.panel=panel; S.equipo.modelo='ES60'; S.temp.manual=-2; S.sup[0].nombre='Galpón'; S.sup[0].incl=10;}",PANEL)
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
        sel=pg.locator('[data-pan]').first
        print('opciones:',(await sel.locator('option').all_inner_texts())[:8],'...')
        for v in sys.argv[1:]:
            await sel.select_option(v); await pg.wait_for_timeout(300)
            st=await pg.evaluate("FV.designStrings().sups.map(r=>[r.nombre,r.auto,r.P,r.used,r.s+'x'+r.n])")
            print(v,'→',st,'| campo:',repr(await sel.input_value()),'| tag:',await pg.evaluate("FV.S.sup[0].paneles"))
            print('   card:',(await pg.locator('#supList > .card').nth(0).inner_text()).replace('\n',' | ')[:600])
            await pg.locator('#cvWrap').screenshot(path=f'test/out/cant_{v or "auto"}.png')
        print('ERRS',errs); await b.close()
asyncio.run(main())
