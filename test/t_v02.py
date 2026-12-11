import asyncio, json, sys, re
from pathlib import Path
from playwright.async_api import async_playwright
T=Path(__file__).resolve().parent; F=T/'fixtures'; O=T/'out'
APP=(T.parent/'dist/diseno-fv-bluetti.html').as_uri()
import os
PDFJS=Path(os.environ.get('PDFJS_DIR','/tmp/pdfjs/package/build'))
fx=json.load(open(F/'satelite_prueba.json'))
async def scr(pg,ip):
    return await pg.evaluate("""(ip)=>{const r=FV.cv.el.getBoundingClientRect();return [r.left+FV.cv.x+ip[0]*FV.cv.k, r.top+FV.cv.y+ip[1]*FV.cv.k];}""",ip)
async def click_img(pg,ip):
    x,y=await scr(pg,ip); await pg.mouse.click(x,y); await pg.wait_for_timeout(60)
async def main():
    async with async_playwright() as p:
        b=await p.chromium.launch()
        pg=await b.new_page(viewport={'width':1280,'height':1700})
        errs=[]; pg.on('pageerror',lambda e:errs.append(str(e))); pg.on('console',lambda m:errs.append('console:'+m.text) if m.type=='error' else None)
        async def route_pdfjs(route):
            name=route.request.url.split('/build/')[-1]
            await route.fulfill(path=str(PDFJS/name),headers={'Access-Control-Allow-Origin':'*','Content-Type':'text/javascript'})
        await pg.route('https://cdn.jsdelivr.net/npm/pdfjs-dist@4.10.38/build/*',route_pdfjs)
        await pg.goto(APP); await pg.wait_for_timeout(300)
        await pg.fill('[data-k="proyecto.nombre"]','Prueba v0.2')
        await pg.fill('[data-k="proyecto.cliente"]','Cliente de prueba')
        await pg.fill('[data-k="proyecto.coords"]','-34.5275, -58.4740')
        await pg.click('[data-go="superficies"]'); await pg.wait_for_timeout(200)
        await pg.set_input_files('#fPlano',str(F/'satelite_prueba.png')); await pg.wait_for_timeout(700)
        print('img:',await pg.evaluate("[FV.S.plano.w,FV.S.plano.h,FV.S.plano.tipo]"))
        # escala
        await pg.click('[data-cvmode="escala"]')
        await click_img(pg,fx['scale'][0]); await click_img(pg,fx['scale'][1])
        await pg.fill('#escM','10'); await pg.click('#bEscOk'); await pg.wait_for_timeout(100)
        print('mpp:',await pg.evaluate("FV.mpp()"))
        # techo inclinado
        await pg.click('[data-cvmode="dibujar"]')
        for q in fx['roof']: await click_img(pg,q)
        await click_img(pg,fx['roof'][0])
        print('mode after close:',await pg.evaluate("FV.cv.mode"))
        r=fx['roof']; await click_img(pg,[(r[0][0]+r[1][0])/2,(r[0][1]+r[1][1])/2])
        await pg.wait_for_timeout(200)
        print('orient:',await pg.evaluate("FV.S.sup[0].orient"))
        print('fit0:',await pg.inner_text('[data-fitout]'))
        # comparar con medidas a mano
        lay=await pg.evaluate("(()=>{const l=FV.layoutPoly(FV.S.sup[0]);return [l.n,l.disp,l.rows,Math.round(l.areaPlan*10)/10,Math.round(l.areaReal*10)/10]})()")
        print('layout:',lay)
        await pg.click('[data-usefit]'); await pg.wait_for_timeout(100)
        # superficie 2: terraza plana en L
        await pg.click('#bSupAdd'); await pg.wait_for_timeout(100)
        await pg.select_option('[data-k="sup.1.montaje"]','plano'); await pg.fill('[data-k="sup.1.nombre"]','Terraza'); await pg.fill('[data-k="sup.1.incl"]','15'); await pg.wait_for_timeout(100)
        await pg.select_option('#cvSup',index=1)
        await pg.click('[data-cvmode="dibujar"]')
        for q in fx['terr']: await click_img(pg,q)
        x,y=await scr(pg,fx['terr'][2]); await pg.mouse.dblclick(x+30,y+30)  # cierre con doble clic (agrega un punto extra cerca)
        await pg.wait_for_timeout(200)
        outs=await pg.query_selector_all('[data-fitout]')
        print('poly1 len:',await pg.evaluate("FV.S.sup[1].poly&&FV.S.sup[1].poly.length"))
        print('fit1:',await outs[1].inner_text())
        await pg.screenshot(path=str(O/'v2_s3.png'),full_page=True)
        # deshacer y dibujar bien (sin doble clic)
        await pg.click('[data-cvmode="dibujar"]')
        for q in fx['terr']: await click_img(pg,q)
        await click_img(pg,fx['terr'][0]); await pg.wait_for_timeout(200)
        outs=await pg.query_selector_all('[data-fitout]')
        print('fit1b:',await outs[1].inner_text())
        b1=[q for q in await pg.query_selector_all('[data-usefit]')]
        for bb in b1:
            await bb.click(); await pg.wait_for_timeout(100); break
        b1=await pg.query_selector_all('[data-usefit]')
        if b1: await b1[0].click(); await pg.wait_for_timeout(100)
        print('paneles:',await pg.evaluate("FV.S.sup.map(s=>s.paneles)"))
        await pg.screenshot(path=str(O/'v2_s3b.png'),full_page=False)
        # vértice arrastrado
        await pg.select_option('#cvSup',index=1); await pg.wait_for_timeout(50)
        x,y=await scr(pg,fx['terr'][1]); await pg.mouse.move(x,y); await pg.mouse.down(); await pg.mouse.move(x+40,y,steps=5); await pg.mouse.up(); await pg.wait_for_timeout(150)
        print('drag vtx:',await pg.evaluate("FV.S.sup[1].poly[1]"), 'n:',await pg.evaluate("FV.layoutPoly(FV.S.sup[1]).n"))
        # Paso 5
        await pg.click('[data-go="generacion"]'); await pg.wait_for_timeout(200)
        print('lead:',(await pg.inner_text('#genLead'))[:90])
        print('mode:',await pg.inner_text('#pvMode'))
        await pg.click('[data-pvurl]'); await pg.wait_for_timeout(100)
        print('url:',(await pg.inner_text('[data-urlbox]'))[:120])
        await pg.screenshot(path=str(O/'v2_s5.png'),full_page=True)
        # Informe
        await pg.click('[data-go="informe"]'); await pg.wait_for_timeout(600)
        ed=pg.locator('[data-ed="dist"]').first; await ed.click(); await pg.keyboard.press('Control+A'); await pg.keyboard.type('Instalador autorizado'); await pg.keyboard.press('Enter')
        a=pg.locator('[data-ed="asesor"]').nth(1); await a.click(); await pg.keyboard.press('Control+A'); await pg.keyboard.type('Juan Pérez · 11 5555-0000 · juan@ejemplo.com')
        await pg.wait_for_timeout(100)
        print('marca:',await pg.evaluate("FV.S.marca.dist+' | '+FV.S.marca.asesor"))
        print('asesor p1:',await pg.locator('[data-ed="asesor"]').first.inner_text())
        await pg.set_input_files('#fLogo',str(F/'logo_prueba.png')); await pg.wait_for_timeout(400)
        print('logo:',(await pg.get_attribute('img.dlogo','src'))[:30])
        await pg.screenshot(path=str(O/'v2_s7.png'),full_page=True)
        print('overflow:',await pg.evaluate("[...document.querySelectorAll('#report .page')].map(p=>Math.round(p.querySelector('.foot').getBoundingClientRect().top-p.querySelector('.bd').getBoundingClientRect().bottom))"))
        await pg.emulate_media(media='print')
        await pg.pdf(path=str(O/'v2_informe.pdf'),format='A4',print_background=True,margin={'top':'0','bottom':'0','left':'0','right':'0'})
        await pg.emulate_media(media='screen')
        async with pg.expect_download() as d: await pg.click('#bSave')
        await (await d.value).save_as(str(O/'v2_proyecto.json'))
        async with pg.expect_download() as d: await pg.click('#bCot')
        await (await d.value).save_as(str(O/'v2_cot.json'))
        # recarga: borrador, marca
        await pg.reload(); await pg.wait_for_timeout(500)
        print('reload marca:',await pg.evaluate("FV.S.marca.dist"), 'polys:',await pg.evaluate("FV.S.sup.map(s=>s.poly?s.poly.length:0)"))
        # nuevo proyecto conserva la marca
        pg.on('dialog',lambda dlg: asyncio.ensure_future(dlg.accept()))
        await pg.click('#bNew'); await pg.wait_for_timeout(300)
        print('new marca:',await pg.evaluate("FV.S.marca.dist"))
        # PDF
        await pg.fill('[data-k="proyecto.coords"]','-34.5275, -58.4740')
        await pg.click('[data-go="superficies"]'); await pg.wait_for_timeout(200)
        await pg.set_input_files('#fPlano',str(F/'plano_prueba.pdf')); await pg.wait_for_timeout(2500)
        print('pdf plano:',await pg.evaluate("[FV.S.plano.w,FV.S.plano.h,FV.S.plano.tipo,FV.S.plano.nombre]"))
        k=2400/297
        P=lambda x,y:[x*k,(210-y)*k]
        await pg.click('[data-cvmode="escala"]'); await click_img(pg,P(60,45)); await click_img(pg,P(210,45))
        await pg.fill('#escM','30'); await pg.press('#escM','Enter'); await pg.wait_for_timeout(100)
        await pg.click('[data-cvmode="norte"]'); await click_img(pg,P(240,170)); await click_img(pg,P(272,170)); await pg.wait_for_timeout(100)
        print('norte:',await pg.evaluate("FV.S.plano.norte"),'mpp:',await pg.evaluate("FV.mpp()"))
        await pg.select_option('[data-k="sup.0.montaje"]','plano'); await pg.fill('[data-k="sup.0.incl"]','10'); await pg.wait_for_timeout(100)
        await pg.click('[data-cvmode="dibujar"]')
        for q in [P(60,135),P(210,135),P(210,60),P(60,60)]: await click_img(pg,q)
        await pg.keyboard.press('Enter'); await pg.wait_for_timeout(200)
        print('fitpdf:',await pg.inner_text('[data-fitout]'))
        print('lay:',await pg.evaluate("(()=>{const l=FV.layoutPoly(FV.S.sup[0]);return [l.n,l.disp,l.rows,l.bearing,Math.round(l.areaPlan)]})()"))
        await pg.screenshot(path=str(O/'v2_pdf.png'),full_page=False)
        print('ERRS',errs)
        await b.close()
asyncio.run(main())
