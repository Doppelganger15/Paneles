"""Genera las capturas del manual con un proyecto de ejemplo y guarda la posición de cada marcador."""
import asyncio, json
from pathlib import Path
from playwright.async_api import async_playwright
M=Path(__file__).resolve().parent; R=M.parent.parent; IMG=M/'img'
APP=(R/'dist/diseno-fv-bluetti.html').as_uri()
fx=json.load(open(IMG/'ejemplo_satelite.json'))
GEN_TECHO=[168,142,137,110,88,72,80,104,121,148,158,171]
GEN_TERR=[170,143,136,106,83,67,75,99,118,148,160,174]
GEN_SUR=[152,119,104,74,52,39,46,67,89,123,141,157]
r0=fx['roof']; GALPON=[r0[0],r0[1],[2*r0[2][0]-r0[1][0],2*r0[2][1]-r0[1][1]],[2*r0[3][0]-r0[0][0],2*r0[3][1]-r0[0][1]]]; RIDGE=[r0[3],r0[2]]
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
        await pg.fill('[data-k="panel.peso"]','27,5'); await pg.fill('[data-k="panel.fusible"]','25'); await pg.wait_for_timeout(100)
        await cap('p2_panel','section[data-step="equipo"] .card',[
            (1,'#panLib','l'),(2,'[data-k="panel.voc"]','l'),(3,'[data-k="panel.bvoc"]','l'),(4,'[data-k="panel.largo"]','l'),(5,'[data-k="panel.peso"]','l'),(6,'label:has([data-k="panel.bifacial"])','l'),(7,'#panOut .msg.in','l')],nth=0)
        await cap('p2_equipo','section[data-step="equipo"] .card',[
            (8,'[data-k="equipo.modelo"]','l'),(9,'#eqCant','l'),(10,'#eqSpec table','tl'),(11,'#eqSpec p','l')],nth=1)
        await cap('p2_criterios','section[data-step="equipo"] .card',[
            (12,'[data-k="crit.tcelda"]','l'),(13,'[data-k="crit.perdidas"]','l'),(14,'[data-k="crit.retiro"]','l'),(15,'[data-k="crit.pasillo"]','l'),(16,'[data-k="crit.filas"]','l'),(17,'[data-k="crit.despeje"]','l'),(18,'[data-k="crit.calorTecho"]','l'),(19,'[data-k="crit.tolU"]','l')],nth=2)
        # ---------- Paso 3
        await pg.click('[data-go="superficies"]'); await pg.wait_for_timeout(200)
        await pg.set_input_files('#fPlano',str(IMG/'ejemplo_satelite.png')); await pg.wait_for_timeout(800)
        await pg.locator('#planoCard').scroll_into_view_if_needed()
        await pg.click('[data-cvmode="escala"]'); await click_img(fx['scale'][0]); await click_img(fx['scale'][1])
        await pg.fill('#escM','10'); await pg.click('#bEscOk'); await pg.wait_for_timeout(100)
        await pg.fill('[data-k="sup.0.nombre"]','Galpón'); await pg.wait_for_timeout(80)
        await pg.click('[data-cvmode="dibujar"]')
        for q in GALPON: await click_img(q)
        await click_img(GALPON[0]); await pg.wait_for_timeout(200)
        await pg.click('#cvMsg [data-cvmode="cumbrera"]'); await click_img(RIDGE[0]); await click_img(RIDGE[1]); await pg.wait_for_timeout(250)
        await pg.click('#bSupAdd'); await pg.wait_for_timeout(100)
        await pg.select_option('[data-k="sup.2.montaje"]','plano'); await pg.fill('[data-k="sup.2.nombre"]','Terraza'); await pg.fill('[data-k="sup.2.incl"]','15'); await pg.wait_for_timeout(100)
        await pg.select_option('#cvSup',index=2); await pg.click('[data-cvmode="dibujar"]')
        for q in fx['terr']: await click_img(q)
        await click_img(fx['terr'][0]); await pg.wait_for_timeout(200)
        # equipos de aire de la terraza como obstáculos del techo
        await pg.evaluate("(P)=>{const xs=P.map(p=>p[0]),ys=P.map(p=>p[1]),x0=Math.min(...xs),x1=Math.max(...xs),y0=Math.min(...ys),y1=Math.max(...ys),c=FV.cv,k=Math.min(c.W/(x1-x0),c.H/(y1-y0))*0.9; c.k=k; c.x=c.W/2-(x0+x1)/2*k; c.y=c.H/2-(y0+y1)/2*k; FV.cvDraw();}",fx['terr'])
        await pg.click('[data-cvmode="zona"]')
        for (ax,ay) in [(1180,240),(1240,240)]:
            Z=[(ax,ay),(ax+34,ay),(ax+34,ay+24),(ax,ay+24)]
            for q in Z: await click_img(q)
            await click_img(Z[0]); await pg.wait_for_timeout(150)
        await pg.click('#bCvCancel'); await pg.click('[data-zoom="fit"]'); await pg.wait_for_timeout(150)
        print('zonas:',await pg.evaluate("FV.S.plano.zonas.length"))
        await pg.select_option('#cvSup',index=0); await pg.wait_for_timeout(100)
        await pg.evaluate("window.scrollTo(0,0)")
        # marcadores sobre el lienzo
        r0p=await img_pt(RIDGE[0]); r1p=await img_pt(RIDGE[1]); rm=[r0p[0]*0.75+r1p[0]*0.25,r0p[1]*0.75+r1p[1]*0.25]
        t0=await img_pt([r0[0][0]*0.62+r0[2][0]*0.38,r0[0][1]*0.62+r0[2][1]*0.38]); z0=await img_pt([1227,236])
        cvb=await pg.locator('#cv').bounding_box()
        await cap('p3_lienzo','#planoCard',[
            (1,'#bPlano','l'),(2,'[data-cvmode="escala"]','b'),(3,'label:has(#norteIn)','b'),(4,'#cvSup','b'),(5,'[data-cvmode="dibujar"]','b'),(6,'[data-cvmode="borde"]','b'),(7,'.tools [data-cvmode="cumbrera"]','b'),
            (8,'[data-cvmode="zona"]','l'),(9,[rm[0],rm[1]-16,1,1],'c'),(10,[t0[0],t0[1],1,1],'c'),(11,[z0[0],z0[1]-6,1,1],'c'),(12,[cvb['x']+14,cvb['y']+cvb['height']-60,1,1],'c'),(13,'#cvZoom','l'),(14,'#cvMsg','l')])
        await cap('p3_superficie','#supList > .card',[
            (15,'[data-k="sup.1.montaje"]','l'),(16,'[data-k="sup.1.incl"]','l'),(17,'[data-az="1"]','l'),(18,'#supList > .card:nth-child(2) [data-panfield]','l'),(19,'[data-k="sup.1.nStr"]','l'),(20,'#supList > .card:nth-child(2) [data-supup]','l'),(21,'#supList > .card:nth-child(2) [data-supout] .msg','l'),(22,'#supList > .card:nth-child(2) [data-fitout] b','l'),(23,'#supList > .card:nth-child(2) [data-cvsel]','l')],nth=1)
        # dos aguas: acercar el galpón
        await pg.evaluate("(P)=>{const xs=P.map(p=>p[0]),ys=P.map(p=>p[1]),x0=Math.min(...xs),x1=Math.max(...xs),y0=Math.min(...ys),y1=Math.max(...ys),c=FV.cv,k=Math.min(c.W/(x1-x0),c.H/(y1-y0))*0.9; c.k=k; c.x=c.W/2-(x0+x1)/2*k; c.y=c.H/2-(y0+y1)/2*k; FV.cvDraw();}",GALPON)
        await pg.locator('#cvWrap').scroll_into_view_if_needed(); await pg.wait_for_timeout(150)
        async def vp_pt(ip):
            return await pg.evaluate("(ip)=>{const r=FV.cv.el.getBoundingClientRect();return [r.left+FV.cv.x+ip[0]*FV.cv.k, r.top+FV.cv.y+ip[1]*FV.cv.k];}",ip)
        cvb=await pg.locator('#cv').bounding_box()
        g=await pg.evaluate("(()=>{const s=FV.S.sup[1],l=FV.layoutPoly(s),pk=l._pp?l._pp.val.idx:(l._pk?l._pk.idx:[]);const free=l.px.map((r,i)=>i).filter(i=>!pk.includes(i));const c=r=>[(r[0][0]+r[2][0])/2,(r[0][1]+r[2][1])/2];return {free:free.length?c(l.px[free[0]]):null,used:c(l.px[pk[0]])};})()")
        rq0=await vp_pt(RIDGE[0]); rq1=await vp_pt(RIDGE[1]); rq=[rq0[0]*0.82+rq1[0]*0.18,rq0[1]*0.82+rq1[1]*0.18]
        fr=await vp_pt(g['free']) if g['free'] else None
        items=[(1,[rq[0],rq[1],1,1],'c')]
        if fr: items.append((2,[fr[0],fr[1],1,1],'c'))
        items.append((3,[cvb['x']+14,cvb['y']+cvb['height']-50,1,1],'c'))
        await cap('p3_dosaguas','#cvWrap',items)
        # ---------- cadenas: un lugar bloqueado, un string elegido para mover y la fila de ajustes
        sid1=await pg.evaluate("FV.S.sup[1].id")
        CTR="(r)=>[(r[0][0]+r[2][0])/2,(r[0][1]+r[2][1])/2]"
        blk=await pg.evaluate("()=>{const p=FV.panelPaint(FV.designStrings()).get(FV.S.sup[1].id), l=p.lay, ch=p.chains[p.chains.length-1], r=l.px[ch.ix[ch.ix.length-1]]; return [(r[0][0]+r[2][0])/2,(r[0][1]+r[2][1])/2];}")
        await pg.click('[data-cvmode="bloq"]'); await click_img(blk); await pg.click('[data-cvmode="bloq"]')
        sel=await pg.evaluate("()=>{const p=FV.panelPaint(FV.designStrings()).get(FV.S.sup[1].id), l=p.lay, ch=p.chains[0], r=l.px[ch.ix[Math.min(2,ch.ix.length-1)]]; return [(r[0][0]+r[2][0])/2,(r[0][1]+r[2][1])/2];}")
        await pg.click('[data-cvmode="mover"]'); await click_img(sel); await pg.wait_for_timeout(150)
        b1=await vp_pt(blk); s1=await vp_pt(sel)
        await cap('p3_cadenas','#planoCard',[(1,'[data-cvmode="bloq"]','b'),(2,'[data-cvmode="mover"]','b'),(3,[b1[0],b1[1],1,1],'c'),(4,[s1[0],s1[1],1,1],'c'),(5,'#cvMsg','l')])
        fre=await pg.evaluate("()=>{const p=FV.panelPaint(FV.designStrings()).get(FV.S.sup[1].id), l=p.lay, u=new Set(p.idx), i=l.px.findIndex((_,j)=>!u.has(j)); if(i<0)return null; const r=l.px[i]; return [(r[0][0]+r[2][0])/2,(r[0][1]+r[2][1])/2];}")
        if fre: await click_img(fre)
        await pg.click('[data-cvmode="mover"]'); await pg.wait_for_timeout(150)
        await cap('p3_cadenas_tarjeta',f'[data-fitout="{sid1}"] .cadrow',[(6,f'[data-cad="{sid1}|desde"]','l'),(7,f'[data-cad="{sid1}|lado"]','l'),(8,f'[data-cadreset="{sid1}"]','l')])
        await pg.evaluate("()=>{const s=FV.S.sup[1]; s.bloq=[]; if(s.cad)s.cad.pins={};}")
        await pg.click('[data-go="proyecto"]'); await pg.click('[data-go="superficies"]'); await pg.wait_for_timeout(200)
        await pg.click('[data-zoom="fit"]'); await pg.wait_for_timeout(100)
        # ---------- Paso 4
        await pg.click('[data-go="sombras"]'); await pg.wait_for_timeout(150)
        await pg.click('#bObsAdd'); await pg.wait_for_timeout(80)
        await pg.fill('[data-k="obs.0.nombre"]','Edificio vecino'); await pg.fill('[data-k="obs.0.dir"]','330'); await pg.fill('[data-k="obs.0.altura"]','9'); await pg.fill('[data-k="obs.0.dist"]','18'); await pg.fill('[data-k="obs.0.ancho"]','20')
        await pg.evaluate("document.querySelector('#mesSel').value=6;document.querySelector('#mesSel').dispatchEvent(new Event('input'))"); await pg.wait_for_timeout(200)
        await cap('p4_obstaculo','#obsList .card',[(1,'[data-k="obs.0.dir"]','l'),(2,'[data-k="obs.0.altura"]','l'),(3,'[data-k="obs.0.dist"]','l'),(4,'[data-k="obs.0.ancho"]','l'),(5,'[data-obsout]','l')])
        await cap('p4_sol','section[data-step="sombras"] .card',[(6,'#mesSel','l'),(7,'#sunOut svg','t')],nth=2)
        await cap('p4_horas','section[data-step="sombras"] .card',[(8,'#shadeOut svg','t'),(9,'#shadeOut p','l')],nth=3)
        await pg.set_input_files('#fPv',str(IMG/'Horizonte_PVGIS_ejemplo.json')); await pg.wait_for_timeout(300)
        await cap('p4_relieve','section[data-step="sombras"] .card.soft',[(10,'#lHz','l'),(11,'#bHzFile','b'),(12,'#hzOut','l')])
        # ---------- Paso 5
        await pg.click('[data-go="generacion"]'); await pg.wait_for_timeout(200)
        await pg.fill('[data-k="temp.manual"]','-2'); await pg.wait_for_timeout(100)
        for i,v in enumerate([GEN_TECHO,GEN_SUR,GEN_TERR]):
            await pg.locator('[data-pvman]').nth(i).click(); await pg.locator('[data-mantext]').nth(i).fill(' '.join(map(str,v))); await pg.locator('[data-mansave]').nth(i).click(); await pg.wait_for_timeout(150)
        await pg.evaluate("FV.S.sup.forEach((s,i)=>{if(!s.pv)return; const f='PVcalc_superficie_'+(i+1)+'.json'; s.pv.mod='crystSi2025'; s.pv.archivo=f; s.pv.slope=+s.incl; s.pv.azi=(((+s.orient-180)%360)+540)%360-180; s.pv.mods={free:{esp:s.pv.esp,archivo:f,fecha:s.pv.fecha}};})")
        await pg.click('[data-go="sombras"]'); await pg.click('[data-go="generacion"]'); await pg.wait_for_timeout(200)
        await cap('p5_web','#pvWeb',[(1,'#pvWeb a.btn','l'),(2,'#pvMode','l')])
        await cap('p5_drop','#dropAll',[(3,'#bPvFiles','l')])
        await cap('p5_temp','section[data-step="generacion"] > .card',[(4,'#lTmy','l'),(5,'[data-k="temp.manual"]','l'),(6,'#tOut','l')],nth=1)
        await cap('p5_sup','#genList .card',[(7,'[data-pvlink]','b'),(8,'[data-pvfile]','b'),(9,'[data-pvman]','b'),(10,'[data-pvurl]','b'),(11,'[data-genpill]','l'),(12,'[data-genout]','l')],nth=0)
        await cap('p5_total','section[data-step="generacion"] > .card',[(13,'#genOut svg','t')],nth=2)
        # ---------- Paso 6
        await pg.click('[data-go="strings"]'); await pg.wait_for_timeout(200)
        await cap('p6_strings','#strOut',[(1,'#strOut .msg.in','l'),(2,'#strOut .msg.av','l'),(3,'#strOut table','tl')])
        sx=await pg.evaluate("(()=>{const r=FV.designStrings();return {mppts:r.mppts.map(m=>[m.unit,m.inp,m.sup,m.strs,m.n,m.w]),msgs:r.msgs.concat(...r.sups.map(s=>s.msgs)),w:r.w}})()")
        # ---------- resumen y barra
        await pg.evaluate("window.scrollTo(0,0)")
        await pg.screenshot(path=str(IMG/'p0_barra.png'),clip={'x':0,'y':0,'width':1180,'height':175})
        bars=[]
        for n,sel in [(1,'#bNew'),(2,'#bOpen'),(3,'#bSave'),(4,'#bCot'),(5,'#bPrint'),(6,'#steps button[data-go="superficies"]'),(7,'#sum .k:nth-child(3)'),(8,'#sum .k:nth-child(5)'),(9,'#bManual')]:
            e=await pg.locator(sel).bounding_box(); top=n<6 or n==9; bx=e['x']+e['width']/2 if top else (e['x']+16 if n==6 else e['x']+e['width']-16); by=58 if top else (e['y'] if n==6 else e['y']+e['height']/2)
            bars.append({'n':n,'x':round(bx/1180*100,2),'y':round(by/175*100,2)})
        marks['p0_barra']={'w':1180,'h':175,'m':bars}
        # ---------- Paso 7
        await pg.click('[data-go="informe"]'); await pg.wait_for_timeout(700)
        pages=pg.locator('#report .page')
        await pages.nth(0).screenshot(path=str(IMG/'p7_pag1.png')); await pages.nth(1).screenshot(path=str(IMG/'p7_pag2.png'))
        await pages.nth(2).screenshot(path=str(IMG/'p7_pag3.png')); b2=await pages.nth(2).bounding_box()
        am=[]
        P3=pages.nth(2)
        for n,loc in [(1,P3.locator('.siteimg')),(2,P3.locator('svg').last),(3,P3.locator('table.tb').nth(0)),(4,P3.locator('table.tb').nth(1))]:
            if not await loc.count(): continue
            e=await loc.first.bounding_box(); am.append({'n':n,'x':round((e['x']+14-b2['x'])/b2['width']*100,2),'y':round((e['y']+12-b2['y'])/b2['height']*100,2)})
        marks['p7_pag3']={'w':b2['width'],'h':b2['height'],'m':am}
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
