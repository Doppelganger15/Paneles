"""Verifica el armado de strings de cada equipo con el panel de ejemplo (550 W, Voc 49,6, Vmp 41,6, Isc 14, Imp 13,2)."""
import asyncio, json
from pathlib import Path
from playwright.async_api import async_playwright
T=Path(__file__).resolve().parent
CASOS=[('EP760',1,'red',24),('EP2000',1,'red',68),('HV6K',1,'red',11),('HV6K',1,'red',12),('HV10K',1,'red',24),('HV10K',1,'red',26),
       ('ES60',1,'red',120),('ES60',2,'red',220),('ES125',1,'red',240),('ES125',3,'isla',500),('ES125X',1,'red',190),('ES215',1,'red',100)]
JS="""([m,c,modo,n])=>{const S=FV.S; S.equipo.modelo=m; S.equipo.cant=c; S.equipo.modo=modo; S.sup[0].paneles=n; S.temp.manual=-5;
 const r=FV.designStrings(); const g={};
 for(const x of r.mppts){const k=(x.unit>1||r.cant>1?'E'+x.unit+' ':'')+x.strs+'x'+x.n; g[k]=(g[k]||0)+1;}
 return {cant:r.cant,pmx:FV.parMax(FV.EQ[m]),w:r.w?[r.w.nMin,r.w.nMax]:null,used:r.used,kWp:Math.round(r.dcW/100)/10,mppt:g,level:r.level,msgs:r.msgs.concat(...r.sups.map(s=>s.msgs)).map(x=>x[0]+': '+x[1])};}"""
async def main():
    async with async_playwright() as p:
        b=await p.chromium.launch(); pg=await b.new_page(); errs=[]; pg.on('pageerror',lambda e:errs.append(str(e)))
        await pg.goto((T.parent/'dist/diseno-fv-bluetti.html').as_uri()); await pg.wait_for_timeout(300)
        for c in CASOS:
            r=await pg.evaluate(JS,list(c))
            print(f"\n## {c[0]} ×{c[1]} {c[2]} · {c[3]} paneles → por string {r['w']} · usados {r['used']} · {r['kWp']} kWp · MPPT {r['mppt']} · {r['level']} (máx. paralelo {r['pmx']})")
            for m in r['msgs']: print('   ',m)
        # pantallas
        for m in ['HV10K','ES125']:
            await pg.evaluate("m=>{FV.S.equipo.modelo=m;FV.S.equipo.cant=1;}",m)
            await pg.click('[data-go="equipo"]'); await pg.wait_for_timeout(200)
            await pg.locator('#eqSpec').screenshot(path=str(T/f'out/eq_{m}.png'))
        print('\nERRS',errs); await b.close()
asyncio.run(main())
