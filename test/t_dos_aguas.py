"""Galpón a dos aguas dibujado con clics: polígono, cumbrera, cantidades automáticas, strings por agua e informe."""
import asyncio, json, base64, sys
from pathlib import Path
from playwright.async_api import async_playwright
T=Path(__file__).resolve().parent; FX=T/'fixtures'
fx=json.load(open(FX/'galpon_dos_aguas.json'))
PANEL=dict(marca='Trina',modelo='Vertex 650',pmax=650,voc=45.5,vmp=37.9,isc=18.39,imp=17.15,bvoc=-0.25,bvmp=-0.34,largo=2384,ancho=1303,ejemplo=False,bifacial=True,peso=38.3,fusible=35)
EQ=sys.argv[1] if len(sys.argv)>1 else 'ES60'; CANT=int(sys.argv[2]) if len(sys.argv)>2 else 1
async def main():
    async with async_playwright() as p:
        b=await p.chromium.launch(); pg=await b.new_page(viewport={'width':1180,'height':1300}); errs=[]; pg.on('pageerror',lambda e:errs.append(str(e)))
        await pg.goto((T.parent/'dist/diseno-fv-bluetti.html').as_uri()); await pg.wait_for_timeout(300)
        await pg.add_style_tag(content='#toast{display:none!important}')
        await pg.evaluate("""([panel,eq,cant])=>{const S=FV.S; S.proyecto.coords='-34.5275, -58.4740'; S.panel=panel; S.equipo.modelo=eq; S.equipo.cant=cant; S.temp.manual=-2; S.sup[0].nombre='Galpón'; S.sup[0].incl=10;}""",[PANEL,EQ,CANT])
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
        print('msg tras cerrar:',(await pg.inner_text('#cvMsg'))[:200])
        await pg.click('#cvMsg [data-cvmode="cumbrera"]')
        r=fx['ridge']; await click_img([r[0][0]+3,r[0][1]+2]); await click_img([r[1][0]-3,r[1][1]-2]); await pg.wait_for_timeout(300)
        info=await pg.evaluate("""(()=>{const st=FV.designStrings(); return {sups:FV.S.sup.map(s=>[s.nombre,s.orient,s.paneles,s.dir]),plan:st.sups.map(r=>[r.nombre,r.fit,r.P,r.s+'x'+r.n]),mppts:st.mppts.map(m=>[m.unit,m.inp,m.sup,m.strs,m.n]),kwp:st.dcW/1000,lvl:st.level,msgs:st.msgs.concat(...st.sups.map(r=>r.msgs.map(m=>r.nombre+' · '+m[0]+': '+m[1])))};})()""")
        print(json.dumps(info,ensure_ascii=False,indent=1))
        print('sum:',(await pg.inner_text('#sum')).replace('\n',' '))
        for i in range(2): print('fit',i,':',await pg.locator('[data-fitout]').nth(i).inner_text()); print('out',i,':',await pg.locator('[data-supout]').nth(i).inner_text())
        await pg.locator('#cvWrap').screenshot(path=str(T/f'out/dos_aguas_{EQ}_{CANT}.png'))
        await pg.click('[data-go="informe"]'); await pg.wait_for_timeout(800)
        await pg.locator('#report .page').nth(0).screenshot(path=str(T/f'out/dos_aguas_{EQ}_{CANT}_inf1.png'))
        await pg.locator('#report .page').nth(1).screenshot(path=str(T/f'out/dos_aguas_{EQ}_{CANT}_inf2.png'))
        if await pg.locator('#report .page').count()>2: await pg.locator('#report .page').nth(2).screenshot(path=str(T/f'out/dos_aguas_{EQ}_{CANT}_inf3.png'))
        print('páginas:',await pg.locator('#report .page').count())
        print('ERRS',errs); await b.close()
asyncio.run(main())
