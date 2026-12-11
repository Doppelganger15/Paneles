"""Genera las capturas del manual con un proyecto de ejemplo y guarda la posición de cada marcador."""
import asyncio, json
from pathlib import Path
from playwright.async_api import async_playwright
M=Path(__file__).resolve().parent; R=M.parent.parent; IMG=M/'img'
APP=(R/'dist/diseno-fv-bluetti.html').as_uri()
fx=json.load(open(IMG/'ejemplo_satelite.json'))
GEN_TECHO=[168,142,137,110,88,72,80,104,121,148,158,171]
GEN_TERR=[170,143,136,106,83,67,75,99,118,148,160,174]
marks={}
async def main():
    async with async_playwright() as p:
        b=await p.chromium.launch()
        ctx=await b.new_context(viewport={'width':1180,'height':1500},device_scale_factor=2)
        pg=await ctx.new_page(); errs=[]; pg.on('pageerror',lambda e:errs.append(str(e)))
        await pg.goto(APP); await pg.wait_for_timeout(400)
        await pg.add_style_tag(content='#toast{display:none!important}')
        async def box(sel,nth=0):
            l=pg.locator(sel).nth(nth); await l.scroll_into_view_if_needed(); return await l.bounding_box()
        async def cap(name,sel,items,nth=0,pad=0):
            """items: (número, selector o caja absoluta, posición 'l'|'r'|'t'|'c', índice)"""
            await pg.wait_for_timeout(150)
            loc=pg.locator(sel).nth(nth); await loc.scroll_into_view_if_needed(); bb=await loc.bounding_box()
            await loc.screenshot(path=str(IMG/f'{name}.png'))
            out=[]
            for it in items:
                n,t,pos=it[0],it[1],it[2]; k=it[3] if len(it)>3 else 0
                if isinstance(t,str): e=await pg.locator(t).nth(k).bounding_box()
                else: e={'x':t[0],'y':t[1],'width':t[2],'height':t[3]}
                if pos=='l': x,y=e['x']-19,e['y']+e['height']/2
                elif pos=='r': x,y=e['x']+e['width']+13,e['y']+e['height']/2
                elif pos=='t': x,y=e['x']+12,e['y']-2
                elif pos=='b': x,y=e['x']+e['width']/2,e['y']+e['height']+6
                elif pos=='tl': x,y=e['x']+2,e['y']+2
                else: x,y=e['x']+e['width']/2,e['y']+e['height']/2
                out.append({'n':n,'x':round((x-bb['x'])/bb['width']*100,2),'y':round((y-bb['y'])/bb['height']*100,2)})
            marks[name]={'w':bb['width'],'h':bb['height'],'m':out}
        async def img_pt(ip):
            return await pg.evaluate("(ip)=>{const r=FV.cv.el.getBoundingClientRect();return [r.left+window.scrollX+FV.cv.x+ip[0]*FV.cv.k, r.top+window.scrollY+FV.cv.y+ip[1]*FV.cv.k];}",ip)
        async def click_img(ip):
            x,y=await pg.evaluate("(ip)=>{const r=FV.cv.el.getBoundingClientRect();return [r.left+FV.cv.x+ip[0]*FV.cv.k, r.top+FV.cv.y+ip[1]*FV.cv.k];}",ip)
            await pg.mouse.click(x,y); await pg.wait_for_timeout(60)
        # ---------- Paso 1
        await pg.fill('[data-k="proyecto.nombre"]','Galpón de ejemplo')
        await pg.fill('[data-k="proyecto.cliente"]','Cliente de ejemplo S.A.')
        await pg.fill('[data-k="proyecto.direccion"]','Calle de ejemplo 1234, Vicente López, Buenos Aires')
        await pg.fill('[data-k="proyecto.coords"]','-34.5275, -58.4740')
        await pg.fill('[data-k="proyecto.instalador"]','Instalaciones de ejemplo')
        await pg.fill('[data-k="proyecto.matricula"]','Mat. 0000')
        await pg.wait_for_timeout(150)
        await cap('p1_proyecto','section[data-step="proyecto"] .card',[
            (1,'[data-k="proyecto.nombre"]','l'),(2,'[data-k="proyecto.coords"]','l'),(3,'#coordOut a','r'),(4,'[data-k="proyecto.instalador"]','l'),(5,'[data-k="proyecto.notas"]','l')])
        # ---------- Paso 2
        await pg.click('[data-go="equipo"]'); await pg.wait_for_timeout(150)
        await pg.fill('[data-k="panel.marca"]','Panel de ejemplo'); await pg.fill('[data-k="panel.modelo"]','M550')
        await pg.select_option('[data-k="equipo.modelo"]','EP2000'); await pg.wait_for_timeout(100)
        await pg.select_option('#eqCant','2'); await pg.wait_for_timeout(150)
        await cap('p2_panel','section[data-step="equipo"] .card',[
            (1,'#panLib','l'),(2,'[data-k="panel.voc"]','l'),(3,'[data-k="panel.bvoc"]','l'),(4,'[data-k="panel.largo"]','l'),(5,'#panOut .msg.in','l')],nth=0)
        await cap('p2_equipo','section[data-step="equipo"] .card',[
            (6,'[data-k="equipo.modelo"]','l'),(7,'#eqCant','l'),(8,'#eqSpec table','tl'),(9,'#eqSpec p','l')],nth=1)
        await cap('p2_criterios','section[data-step="equipo"] .card',[
            (10,'[data-k="crit.tcelda"]','l'),(11,'[data-k="crit.perdidas"]','l'),(12,'[data-k="crit.retiro"]','l'),(13,'[data-k="crit.filas"]','l')],nth=2)
        # ---------- Paso 3
        await pg.click('[data-go="superficies"]'); await pg.wait_for_timeout(200)
        await pg.set_input_files('#fPlano',str(IMG/'ejemplo_satelite.png')); await pg.wait_for_timeout(800)
        await pg.locator('#planoCard').scroll_into_view_if_needed()
        await pg.click('[data-cvmode="escala"]'); await click_img(fx['scale'][0]); await click_img(fx['scale'][1])
        await pg.fill('#escM','10'); await pg.click('#bEscOk'); await pg.wait_for_timeout(100)
        await pg.fill('[data-k="sup.0.nombre"]','Techo norte'); await pg.wait_for_timeout(80)
        await pg.click('[data-cvmode="dibujar"]')
        for q in fx['roof']: await click_img(q)
        await click_img(fx['roof'][0]); r=fx['roof']; await click_img([(r[0][0]+r[1][0])/2,(r[0][1]+r[1][1])/2]); await pg.wait_for_timeout(200)
        await pg.click('[data-usefit]'); await pg.wait_for_timeout(150)
        await pg.click('#bSupAdd'); await pg.wait_for_timeout(100)
        await pg.select_option('[data-k="sup.1.montaje"]','plano'); await pg.fill('[data-k="sup.1.nombre"]','Terraza'); await pg.fill('[data-k="sup.1.incl"]','15'); await pg.wait_for_timeout(100)
        await pg.select_option('#cvSup',index=1); await pg.click('[data-cvmode="dibujar"]')
        for q in fx['terr']: await click_img(q)
        await click_img(fx['terr'][0]); await pg.wait_for_timeout(200)
        b1=pg.locator('[data-usefit]'); 
        if await b1.count(): await b1.first.click(); await pg.wait_for_timeout(150)
        await pg.select_option('#cvSup',index=0); await pg.wait_for_timeout(100)
        await pg.evaluate("window.scrollTo(0,0)")
        # marcadores sobre el lienzo
        e0=await img_pt(fx['roof'][0]); e1=await img_pt(fx['roof'][1]); mid=[(e0[0]+e1[0])/2,(e0[1]+e1[1])/2]
        t0=await img_pt([fx['terr'][0][0]+80,fx['terr'][0][1]+30])
        await cap('p3_lienzo','#planoCard',[
            (1,'#bPlano','l'),(2,'[data-cvmode="escala"]','b'),(3,'label:has(#norteIn)','b'),(4,'#cvSup','b'),(5,'[data-cvmode="dibujar"]','b'),(6,'[data-cvmode="borde"]','b'),
            (7,[mid[0]-18,mid[1]-30,1,1],'c'),(8,[t0[0],t0[1],1,1],'c'),(9,'#cvZoom','l'),(10,'#cvMsg','l')])
        await cap('p3_superficie','#supList .card',[
            (11,'[data-k="sup.0.montaje"]','l'),(12,'[data-k="sup.0.incl"]','l'),(13,'[data-k="sup.0.orient"]','l'),(14,'[data-k="sup.0.paneles"]','l'),(15,'[data-k="sup.0.nStr"]','l'),(16,'[data-fitout]','l'),(17,'[data-cvsel]','l')],nth=0)
        # ---------- Paso 4
        await pg.click('[data-go="sombras"]'); await pg.wait_for_timeout(150)
        await pg.click('#bObsAdd'); await pg.wait_for_timeout(80)
        await pg.fill('[data-k="obs.0.nombre"]','Edificio vecino'); await pg.fill('[data-k="obs.0.dir"]','330'); await pg.fill('[data-k="obs.0.altura"]','9'); await pg.fill('[data-k="obs.0.dist"]','18'); await pg.fill('[data-k="obs.0.ancho"]','20')
        await pg.evaluate("document.querySelector('#mesSel').value=6;document.querySelector('#mesSel').dispatchEvent(new Event('input'))"); await pg.wait_for_timeout(200)
        await cap('p4_obstaculo','#obsList .card',[(1,'[data-k="obs.0.dir"]','l'),(2,'[data-k="obs.0.altura"]','l'),(3,'[data-k="obs.0.dist"]','l'),(4,'[data-k="obs.0.ancho"]','l'),(5,'[data-obsout]','l')])
        await cap('p4_sol','section[data-step="sombras"] .card',[(6,'#mesSel','l'),(7,'#sunOut svg','t')],nth=1)
        await cap('p4_horas','section[data-step="sombras"] .card',[(8,'#shadeOut svg','t'),(9,'#shadeOut p','l')],nth=2)
        # ---------- Paso 5
        await pg.click('[data-go="generacion"]'); await pg.wait_for_timeout(200)
        await pg.fill('[data-k="temp.manual"]','-2'); await pg.wait_for_timeout(100)
        for i,v in enumerate([GEN_TECHO,GEN_TERR]):
            await pg.locator('[data-pvman]').nth(i).click(); await pg.locator('[data-mantext]').nth(i).fill(' '.join(map(str,v))); await pg.locator('[data-mansave]').nth(i).click(); await pg.wait_for_timeout(150)
        await pg.evaluate("FV.S.sup.forEach(s=>{if(s.pv)s.pv.archivo='PVcalc_ejemplo.json'})"); await pg.click('[data-go="generacion"]'); await pg.wait_for_timeout(200)
        await pg.locator('[data-pvurl]').first.click(); await pg.wait_for_timeout(150)
        await cap('p5_web','#pvWeb',[(1,'#pvWeb a.btn','l'),(2,'#pvMode','l')])
        await cap('p5_drop','#dropAll',[(3,'#bPvFiles','l')])
        await cap('p5_temp','section[data-step="generacion"] > .card',[(4,'#lTmy','l'),(5,'[data-k="temp.manual"]','l'),(6,'#tOut','l')],nth=1)
        await cap('p5_sup','#genList .card',[(7,'[data-pvlink]','l'),(8,'[data-pvfile]','b'),(9,'[data-pvman]','b'),(10,'[data-pvurl]','b'),(11,'[data-genpill]','l'),(12,'[data-urlbox]','l')],nth=0)
        await cap('p5_total','section[data-step="generacion"] > .card',[(13,'#genOut svg','t')],nth=2)
        # ---------- Paso 6
        await pg.click('[data-go="strings"]'); await pg.wait_for_timeout(200)
        await cap('p6_strings','#strOut',[(1,'#strOut .msg.in','l'),(2,'#strOut .msg.av','l'),(3,'#strOut table','tl')])
        sx=await pg.evaluate("(()=>{const r=FV.designStrings();return {mppts:r.mppts.map(m=>[m.unit,m.inp,m.sup,m.strs,m.n,m.w]),msgs:r.msgs.concat(...r.sups.map(s=>s.msgs)),w:r.w}})()")
        # ---------- resumen y barra
        await pg.evaluate("window.scrollTo(0,0)")
        await pg.screenshot(path=str(IMG/'p0_barra.png'),clip={'x':0,'y':0,'width':1180,'height':175})
        bars=[]
        for n,sel in [(1,'#bNew'),(2,'#bOpen'),(3,'#bSave'),(4,'#bCot'),(5,'#bPrint'),(6,'#steps button[data-go="superficies"]'),(7,'#sum .k:nth-child(3)'),(8,'#sum .k:nth-child(5)')]:
            e=await pg.locator(sel).bounding_box(); bx=e['x']+e['width']/2 if n<6 else (e['x']+16 if n==6 else e['x']+e['width']-16); by=58 if n<6 else (e['y'] if n==6 else e['y']+e['height']/2)
            bars.append({'n':n,'x':round(bx/1180*100,2),'y':round(by/175*100,2)})
        marks['p0_barra']={'w':1180,'h':175,'m':bars}
        # ---------- Paso 7
        await pg.click('[data-go="informe"]'); await pg.wait_for_timeout(700)
        pages=pg.locator('#report .page')
        await pages.nth(0).screenshot(path=str(IMG/'p7_pag1.png')); await pages.nth(1).screenshot(path=str(IMG/'p7_pag2.png'))
        b0=await pages.nth(0).bounding_box()
        rm=[]
        for n,sel,k in [(1,'#report [data-ed="dist"]',0),(2,'#report img.dlogo',0),(3,'#report .siteimg',0),(4,'#report [data-ed="empresa"]',0),(5,'#report [data-ed="asesor"]',0)]:
            e=await pg.locator(sel).nth(k).bounding_box(); x={2:e['x']+e['width']+28,3:e['x']+14}.get(n,e['x']-28); y=e['y']+e['height']/2 if n!=3 else e['y']+14
            rm.append({'n':n,'x':round((x-b0['x'])/b0['width']*100,2),'y':round((y-b0['y'])/b0['height']*100,2)})
        marks['p7_pag1']={'w':b0['width'],'h':b0['height'],'m':rm}
        async with pg.expect_download() as d: await pg.click('#bSave')
        await (await d.value).save_as(str(M/'ejemplo_proyecto.json'))
        json.dump(marks,open(IMG/'marcadores.json','w'),indent=1)
        json.dump(sx,open(IMG/'strings_ejemplo.json','w'),indent=1,ensure_ascii=False)
        print('sum:',(await pg.inner_text('#sum')).replace('\n',' '))
        print('ERRS',errs); await b.close()
asyncio.run(main())
