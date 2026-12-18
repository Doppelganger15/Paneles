"""Ajustes y edición de cadenas: desde dónde se arman, lado de las vueltas en U, lugares bloqueados y mover un string."""
import asyncio, json, sys
from pathlib import Path
from playwright.async_api import async_playwright
T=Path(__file__).resolve().parent; FX=T/'fixtures'; OUT=T/'out'
fx=json.load(open(FX/'galpon_dos_aguas.json'))
PANEL=dict(marca='Trina',modelo='Vertex 650',pmax=650,voc=45.5,vmp=37.9,isc=18.39,imp=17.15,bvoc=-0.25,bvmp=-0.34,largo=2384,ancho=1303,ejemplo=False)
CH="""()=>{const st=FV.designStrings(), pp=FV.panelPaint(st), s=FV.S.sup[0], p=pp.get(s.id), lay=p.lay;
  return {n:lay.px.length, bl:(lay.blocked||[]).length, ch:p.chains.map(c=>({sn:c.sn,key:c.key,pin:c.pin,rows:[...new Set(c.ix.map(i=>lay.row[i]))],first:c.ix[0],u0:Math.min(...c.ix.map(i=>lay.uv[i][0])),u1:Math.max(...c.ix.map(i=>lay.uv[i][2])),us:c.us.length,ix:c.ix}))};}"""
async def main():
    async with async_playwright() as p:
        b=await p.chromium.launch(); pg=await b.new_page(viewport={'width':1180,'height':1300}); errs=[]; pg.on('pageerror',lambda e:errs.append(str(e)))
        await pg.goto((T.parent/'dist/diseno-fv-bluetti.html').as_uri()); await pg.wait_for_timeout(300)
        await pg.add_style_tag(content='#toast{display:none!important}')
        await pg.evaluate("""(panel)=>{const S=FV.S; S.proyecto.coords='-34.5275, -58.4740'; S.panel=panel; S.equipo.modelo='ES60'; S.equipo.cant=2; S.temp.manual=-2; S.sup[0].nombre='Galpón'; S.sup[0].incl=10;}""",PANEL)
        await pg.click('[data-go="superficies"]'); await pg.wait_for_timeout(300)
        await pg.set_input_files('#fPlano',str(FX/'galpon_dos_aguas.png')); await pg.wait_for_timeout(700)
        async def scr(ip): return await pg.evaluate("(ip)=>{const r=FV.cv.el.getBoundingClientRect();return [r.left+FV.cv.x+ip[0]*FV.cv.k, r.top+FV.cv.y+ip[1]*FV.cv.k];}",ip)
        async def click_img(ip): x,y=await scr(ip); await pg.mouse.click(x,y); await pg.wait_for_timeout(80)
        await pg.locator('#planoCard').scroll_into_view_if_needed()
        await pg.click('[data-cvmode="escala"]'); await click_img(fx['scale'][0]); await click_img(fx['scale'][1]); await pg.fill('#escM','10'); await pg.click('#bEscOk')
        await pg.click('[data-cvmode="dibujar"]')
        for q in fx['roof']: await click_img(q)
        await click_img(fx['roof'][0]); await pg.wait_for_timeout(200)
        await pg.click('#cvMsg [data-cvmode="cumbrera"]')
        r=fx['ridge']; await click_img([r[0][0]+3,r[0][1]+2]); await click_img([r[1][0]-3,r[1][1]-2]); await pg.wait_for_timeout(300)
        base=await pg.evaluate(CH); rows0=sorted({x for c in base['ch'] for x in c['rows']}); print('automático: filas usadas',rows0,'· con U:',[c['sn'] for c in base['ch'] if c['us']])
        sid=await pg.evaluate("FV.S.sup[0].id")
        # nivel 1: desde el alero (filas de índice más alto) y desde la cumbrera
        await pg.select_option(f'[data-cad="{sid}|desde"]','alero'); await pg.wait_for_timeout(200)
        a=await pg.evaluate(CH); ra=sorted({x for c in a['ch'] for x in c['rows']}); print('desde el alero: filas',ra)
        await pg.select_option(f'[data-cad="{sid}|desde"]','cumbrera'); await pg.wait_for_timeout(200)
        c2=await pg.evaluate(CH); rc=sorted({x for c in c2['ch'] for x in c['rows']}); print('desde la cumbrera: filas',rc)
        assert max(ra)>=max(rc) and min(rc)<=min(ra), 'alero y cumbrera deberían usar filas distintas'
        await pg.select_option(f'[data-cad="{sid}|desde"]',''); await pg.wait_for_timeout(200)
        # lado de las vueltas en U
        uD=[c for c in (await pg.evaluate(CH))['ch'] if c['us']]
        await pg.select_option(f'[data-cad="{sid}|lado"]','izq'); await pg.wait_for_timeout(200)
        uI=[c for c in (await pg.evaluate(CH))['ch'] if c['us']]
        print('U lado 1:',[(c['sn'],round(c['u0'],1),round(c['u1'],1)) for c in uD],' lado 2:',[(c['sn'],round(c['u0'],1),round(c['u1'],1)) for c in uI])
        assert uD and uI and uI[0]['u0']<uD[0]['u0'], 'la vuelta en U no cambió de lado'
        opts=await pg.evaluate(f"[...document.querySelectorAll('[data-cad=\"{sid}|lado\"] option')].map(o=>o.textContent)"); print('opciones de lado:',opts)
        await pg.select_option(f'[data-cad="{sid}|lado"]',''); await pg.wait_for_timeout(200)
        # bloquear un lugar usado por S1 y volver a habilitarlo
        b0=await pg.evaluate(CH); s1=[c for c in b0['ch'] if c['sn']==1][0]
        ctr=await pg.evaluate("(i)=>{const l=FV.layoutPoly(FV.S.sup[0]), P=l.px[i]; return [(P[0][0]+P[2][0])/2,(P[0][1]+P[2][1])/2];}",s1['ix'][3])
        await pg.click('[data-cvmode="bloq"]'); await click_img(ctr)
        b1=await pg.evaluate(CH); print('bloquear: lugares',b0['n'],'→',b1['n'],'· bloqueados',b1['bl']); assert b1['n']==b0['n']-1 and b1['bl']==1
        await pg.locator('#cvWrap').screenshot(path=str(OUT/'editar_bloqueado.png'))
        await click_img(ctr); b2=await pg.evaluate(CH); print('habilitar:',b2['n'],'· bloqueados',b2['bl']); assert b2['n']==b0['n'] and b2['bl']==0
        await pg.click('[data-cvmode="bloq"]')
        # mover S1: tocar uno de sus paneles y después un lugar libre
        free=await pg.evaluate("()=>{const st=FV.designStrings(), p=FV.panelPaint(st).get(FV.S.sup[0].id), used=new Set(p.idx), l=p.lay; const i=l.px.findIndex((_,j)=>!used.has(j)); const P=l.px[i]; return [i,[(P[0][0]+P[2][0])/2,(P[0][1]+P[2][1])/2]];}")
        s1c=await pg.evaluate("(i)=>{const l=FV.layoutPoly(FV.S.sup[0]), P=l.px[i]; return [(P[0][0]+P[2][0])/2,(P[0][1]+P[2][1])/2];}",s1['ix'][0])
        await pg.click('[data-cvmode="mover"]'); await click_img(s1c)
        msg=await pg.inner_text('#cvMsg'); print('mover, paso 1:',msg[:70])
        await click_img(free[1]); await pg.wait_for_timeout(200)
        m1=await pg.evaluate(CH); s1b=[c for c in m1['ch'] if c['sn']==1][0]; print('S1 empieza en',s1b['first'],'(lugar elegido',free[0],') · fijado:',s1b['pin'])
        assert s1b['first']==free[0] and s1b['pin']
        await pg.evaluate("()=>{const s=FV.S.sup[0], xs=s.poly.map(p=>p[0]), ys=s.poly.map(p=>p[1]), c=FV.cv, x0=Math.min(...xs),x1=Math.max(...xs),y0=Math.min(...ys),y1=Math.max(...ys), k=Math.min(c.W/(x1-x0),c.H/(y1-y0))*0.95; c.k=k; c.x=c.W/2-(x0+x1)/2*k; c.y=c.H/2-(y0+y1)/2*k; FV.cvDraw();}")
        await pg.locator('#cvWrap').screenshot(path=str(OUT/'editar_movido.png'))
        await pg.click('[data-cvmode="mover"]')
        txt=await pg.inner_text(f'[data-fitout="{sid}"]'); print('tarjeta:',txt.split('\n')[-1][:120])
        await pg.click(f'[data-cadreset="{sid}"]'); await pg.wait_for_timeout(200)
        m2=await pg.evaluate(CH); print('volver a automático: S1 fijado =',[c for c in m2['ch'] if c['sn']==1][0]['pin']); assert not [c for c in m2['ch'] if c['sn']==1][0]['pin']
        await pg.locator(f'[data-sup="{sid}"]').screenshot(path=str(OUT/'editar_tarjeta.png'))
        print('ERRS',errs); assert not errs; await b.close()
asyncio.run(main())
