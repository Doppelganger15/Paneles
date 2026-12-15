"""Filas alineadas al techo: sin cumbrera ni alero siguen el borde que mejor coincide con la orientación;
con cumbrera, el alero no la reemplaza."""
import asyncio, json
from pathlib import Path
from playwright.async_api import async_playwright
T=Path('test'); FX=T/'fixtures'; fx=json.load(open(FX/'galpon_dos_aguas.json'))
async def main():
    async with async_playwright() as p:
        b=await p.chromium.launch(); pg=await b.new_page(viewport={'width':1180,'height':1300}); errs=[]; pg.on('pageerror',lambda e:errs.append(str(e)))
        await pg.goto(Path('dist/diseno-fv-bluetti.html').resolve().as_uri()); await pg.wait_for_timeout(300)
        await pg.add_style_tag(content='#toast{display:none!important}')
        await pg.evaluate("()=>{const S=FV.S; S.proyecto.coords='-34.5275, -58.4740'; S.equipo.modelo='ES60'; S.temp.manual=-2; S.sup[0].nombre='Galpón'; S.sup[0].incl=10;}")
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
        # sin cumbrera ni alero, orientación cargada desviada 8° del borde
        base=await pg.evaluate("()=>{const s=FV.S.sup[0]; s.orient=0; return FV.layoutPoly(s);}")
        res=[]
        for o in [base['bearing']+8, base['bearing']-12, base['bearing']+40]:
            r=await pg.evaluate("(o)=>{const s=FV.S.sup[0]; s.orient=((o%360)+360)%360; const l=FV.layoutPoly(s); return [s.orient,l.bearing,l.snapped,l.n];}",o)
            res.append(r)
        print('borde base',base['bearing'],base.get('snapped'),'\nprueba',res)
        assert res[0][2] and abs(res[0][1]-base['bearing'])<0.5, 'con 8° no se alineó al borde'
        assert res[1][2] and abs(res[1][1]-base['bearing'])<0.5, 'con -12° no se alineó al borde'
        assert res[2][2] and abs(res[2][1]-base['bearing'])<0.5, 'con 40° también va al borde más cercano'
        # cumbrera: el alero no reemplaza la dirección de la cumbrera
        await pg.evaluate("()=>{FV.S.sup[0].orient=0;}")
        await pg.click('[data-cvmode="cumbrera"]'); r=fx['ridge']; await click_img(r[0]); await click_img(r[1]); await pg.wait_for_timeout(300)
        b0=await pg.evaluate("FV.S.sup.map(s=>[s.nombre,FV.layoutPoly(s).bearing,FV.layoutPoly(s).fromRidge])")
        await pg.click('[data-cvmode="borde"]'); await click_img(fx['roof'][0]); await pg.wait_for_timeout(200)
        b1=await pg.evaluate("FV.S.sup.map(s=>[s.nombre,FV.layoutPoly(s).bearing,FV.layoutPoly(s).fromRidge,s.edge])")
        print('cumbrera',b0,'\ndespués del alero',b1)
        assert all(x[2] for x in b1) and [x[1] for x in b0]==[x[1] for x in b1]
        print('ERRS',errs); assert not errs; await b.close()
asyncio.run(main())
