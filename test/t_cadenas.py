"""Cadenas continuas: cada string en una sola fila (con saltos sobre obstáculos), vueltas en U solo si no queda otra.
Uso: python3 test/t_cadenas.py [ruta del html] [equipo] [cantidad] [con_obstaculo 0/1]"""
import asyncio, json, sys
from pathlib import Path
from playwright.async_api import async_playwright
T=Path(__file__).resolve().parent; FX=T/'fixtures'
fx=json.load(open(FX/'galpon_dos_aguas.json'))
HTML=Path(sys.argv[1]) if len(sys.argv)>1 and sys.argv[1] else T.parent/'dist/diseno-fv-bluetti.html'
EQ=sys.argv[2] if len(sys.argv)>2 else 'ES60'; CANT=int(sys.argv[3]) if len(sys.argv)>3 else 2; OBS=(sys.argv[4]=='1') if len(sys.argv)>4 else True
PANEL=dict(marca='Trina',modelo='Vertex 650',pmax=650,voc=45.5,vmp=37.9,isc=18.39,imp=17.15,bvoc=-0.25,bvmp=-0.34,largo=2384,ancho=1303,ejemplo=False)
STATS="""()=>{const st=FV.designStrings(), pp=FV.panelPaint(st), out=[];
  for(const [id,p] of pp){const lay=p.lay; const rowsOf=ix=>new Set(ix.map(i=>lay.row[i])).size;
    if(p.chains)for(const c of p.chains)out.push({sup:FV.S.sup.find(s=>s.id===id).nombre,sn:c.sn,n:c.n,filas:rowsOf(c.ix),saltos:c.saltos?c.saltos.map(x=>+x.toFixed(2)):null,us:c.us?c.us.length:null});
    else{ // versión vieja: reconstruir los strings por número
      const g=new Map(); p.col.forEach((k,t)=>{if(!k||!k.sn)return; if(!g.has(k.sn))g.set(k.sn,[]); g.get(k.sn).push(p.idx[t]);});
      for(const [sn,ix] of g)out.push({sup:FV.S.sup.find(s=>s.id===id).nombre,sn,n:ix.length,filas:rowsOf(ix)});}}
  const caps=FV.S.sup.map(s=>{const l=FV.layoutPoly(s); if(!l||!l.px)return null; const m=new Map(); l.row.forEach((r,i)=>{const k=l.blk[i]+'|'+r; m.set(k,(m.get(k)||0)+1);}); return [s.nombre,l.disp,[...m.values()]];});
  const w=st.w||{}; return {plan:st.sups.map(r=>[r.nombre,r.P,r.txt||(r.s+'x'+r.n)]),cad:out,caps,ventana:[w.nMin,w.nMax,w.nFmin,w.nFmax]};}"""
async def main():
    async with async_playwright() as p:
        b=await p.chromium.launch(); pg=await b.new_page(viewport={'width':1180,'height':1300}); errs=[]; pg.on('pageerror',lambda e:errs.append(str(e)))
        await pg.goto(HTML.resolve().as_uri()); await pg.wait_for_timeout(300)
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
        await pg.click('#cvMsg [data-cvmode="cumbrera"]')
        r=fx['ridge']; await click_img([r[0][0]+3,r[0][1]+2]); await click_img([r[1][0]-3,r[1][1]-2]); await pg.wait_for_timeout(300)
        if OBS:
            # un tanque en el agua norte, a un tercio del largo
            R=fx['roof']; xs=[q[0] for q in R]; ys=[q[1] for q in R]; x0=min(xs)+(max(xs)-min(xs))*0.33; y0=min(ys)+(max(ys)-min(ys))*0.18
            await pg.evaluate("(Z)=>{FV.S.plano.zonas=[{id:'z1',poly:Z}];}",[[x0,y0],[x0+40,y0],[x0+40,y0+40],[x0,y0+40]])
            await pg.click('[data-go="proyecto"]'); await pg.click('[data-go="superficies"]'); await pg.wait_for_timeout(300)
        res=await pg.evaluate(STATS)
        print(json.dumps(res['plan'],ensure_ascii=False)); print('filas:',json.dumps(res['caps'],ensure_ascii=False),'ventana n:',res['ventana'])
        cad=res['cad']; us=sum(1 for c in cad if c['filas']>1); print(f"strings: {len(cad)} · en más de una fila: {us}")
        for c in cad: print(' ',c)
        await pg.locator('#cvWrap').screenshot(path=str(T/f'out/cadenas_{EQ}_{CANT}_{int(OBS)}.png'))
        # zoom al agua norte para ver el recorrido de las cadenas
        await pg.evaluate("()=>{const s=FV.S.sup[0], xs=s.poly.map(p=>p[0]), ys=s.poly.map(p=>p[1]), c=FV.cv, x0=Math.min(...xs),x1=Math.max(...xs),y0=Math.min(...ys),y1=Math.max(...ys), k=Math.min(c.W/(x1-x0),c.H/(y1-y0))*0.95; c.k=k; c.x=c.W/2-(x0+x1)/2*k; c.y=c.H/2-(y0+y1)/2*k; FV.cvDraw();}")
        await pg.locator('#cvWrap').screenshot(path=str(T/f'out/cadenas_{EQ}_{CANT}_{int(OBS)}_zoom.png'))
        # lista de «Paneles a instalar» y efecto del criterio de vueltas en U
        await pg.click('[data-go="superficies"]'); await pg.wait_for_timeout(200)
        ops=await pg.evaluate("()=>[...document.querySelectorAll('#supList [data-panfield] option')].slice(0,40).map(o=>o.textContent)")
        print('lista:',ops)
        for tol in [0,20]:
            r=await pg.evaluate("(t)=>{FV.S.crit.tolU=t; const st=FV.designStrings(); return st.sups.map(x=>[x.nombre,x.used,x.txt]);}",tol)
            print('tolU',tol,'→',r)
        await pg.evaluate("()=>{FV.S.crit.tolU=5;}")
        print('ERRS',errs); await b.close()
asyncio.run(main())
