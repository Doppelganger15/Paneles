"""HV6K con un techo a dos aguas: un string de cada agua en paralelo en el único MPPT."""
import asyncio, json
from pathlib import Path
from playwright.async_api import async_playwright
async def main():
    async with async_playwright() as p:
        b=await p.chromium.launch(); pg=await b.new_page(); errs=[]; pg.on('pageerror',lambda e:errs.append(str(e)))
        await pg.goto(Path('dist/diseno-fv-bluetti.html').resolve().as_uri()); await pg.wait_for_timeout(300)
        r=await pg.evaluate("""()=>{const S=FV.S; S.proyecto.coords='-34.5275, -58.4740'; S.temp.manual=-2;
          S.panel=Object.assign(S.panel,{pmax:400,voc:37.5,vmp:31.2,isc:13.6,imp:12.8,bvoc:-0.27,bvmp:-0.35,largo:1722,ancho:1134,ejemplo:false});
          S.equipo.modelo='HV6K';
          S.sup=[{id:'a',nombre:'Agua norte',montaje:'inclinado',incl:20,orient:0,paneles:'',L:6,W:3.5,disp:'vertical',nStr:''},
                 {id:'b',nombre:'Agua sur',montaje:'inclinado',incl:20,orient:180,paneles:'',L:6,W:3.5,disp:'vertical',nStr:''}];
          const st=FV.designStrings(); return {sups:st.sups.map(r=>[r.nombre,r.fit,r.P,r.txt,r.msgs.map(m=>m[0]+': '+m[1])]),mppts:st.mppts.map(m=>[m.inp,m.sup,m.strs,m.n,m.parts.map(q=>q.id+':'+q.strs)]),msgs:st.msgs}}""")
        print(json.dumps(r,ensure_ascii=False,indent=1)); print('ERRS',errs); await b.close()
        assert len(r['mppts'])==1 and len(r['mppts'][0][4])==2, 'las dos aguas no comparten el MPPT'
        assert any('Comparte el MPPT' in m for s in r['sups'] for m in s[4]), 'falta el aviso'
        assert not errs
asyncio.run(main())
