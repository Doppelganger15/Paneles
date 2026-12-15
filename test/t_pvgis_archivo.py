"""Un archivo de PVGIS por superficie: descuento por calor en techo inclinado,
rechazo del archivo que no coincide y aviso «No coincide» en proyectos viejos."""
import asyncio, json, copy
from pathlib import Path
from playwright.async_api import async_playwright
FX=Path('test/fixtures'); OUT=Path('test/out'); OUT.mkdir(exist_ok=True)
base=json.load(open(FX/'pvgis_pvcalc_real.json'))
def archivo(slope,aspect,nombre):
    js=copy.deepcopy(base); fx=js['inputs']['mounting_system']['fixed']
    fx['slope']['value']=slope; fx['azimuth']['value']=aspect
    js['inputs']['location'].update({'latitude':-34.5275,'longitude':-58.474})
    js['inputs']['pv_module']['technology']='crystSi2025' if 'pv_module' in js['inputs'] else None
    js['inputs'].setdefault('meteo_data',{})
    p=OUT/nombre; json.dump(js,open(p,'w')); return p
async def main():
    ne=archivo(20,-135,'pv_noreste.json')
    async with async_playwright() as p:
        b=await p.chromium.launch(); pg=await b.new_page(viewport={'width':1180,'height':1300}); errs=[]; pg.on('pageerror',lambda e:errs.append(str(e)))
        await pg.goto(Path('dist/diseno-fv-bluetti.html').resolve().as_uri()); await pg.wait_for_timeout(300)
        await pg.evaluate("""()=>{const S=FV.S; S.proyecto.coords='-34.5275, -58.4740'; S.temp.manual=-2;
          S.sup=[{id:'a',nombre:'Agua noreste',montaje:'inclinado',incl:20,orient:45,paneles:'',L:10,W:5,disp:'vertical',nStr:''},
                 {id:'b',nombre:'Agua oeste',montaje:'inclinado',incl:20,orient:270,paneles:'',L:10,W:5,disp:'vertical',nStr:''}];}""")
        await pg.click('[data-go="generacion"]'); await pg.wait_for_timeout(300)
        nb=await pg.locator('[data-pvlinkb]').count(); print('botones de montaje integrado:',nb); assert nb==0
        # archivo noreste en la tarjeta oeste: no se carga
        await pg.click('[data-pvfile="b"]'); await pg.set_input_files('#fPv',str(ne)); await pg.wait_for_timeout(300)
        t=await pg.inner_text('#toast'); print('toast:',t)
        assert await pg.evaluate("!FV.S.sup[1].pv") and 'No lo cargué' in t
        # en la tarjeta noreste sí, con el 2 % de calor
        await pg.click('[data-pvfile="a"]'); await pg.set_input_files('#fPv',str(ne)); await pg.wait_for_timeout(300)
        r=await pg.evaluate("()=>{const s=FV.S.sup[0]; const raw=s.pv.mods.free.esp.reduce((a,b)=>a+b,0), u=FV.pvEsp(s).reduce((a,b)=>a+b,0); return [raw,u,u/raw];}")
        print('libre, usado, factor:',r); assert abs(r[2]-0.98)<1e-6
        out=await pg.inner_text('[data-genout="a"]'); print(out); assert 'por calor sobre el techo' in out and '20° · Noreste' in out
        # proyecto viejo: el mismo archivo pegado en la tarjeta oeste
        await pg.evaluate("()=>{const [a,b]=FV.S.sup; b.pv=JSON.parse(JSON.stringify(a.pv)); b.pv.sig=FV.supSig(b);}")
        await pg.click('[data-go="proyecto"]'); await pg.click('[data-go="generacion"]'); await pg.wait_for_timeout(300)
        pill=await pg.inner_text('[data-genpill="b"]'); msg=await pg.inner_text('[data-genout="b"]'); g=await pg.evaluate("FV.genCalc(FV.designStrings())")
        print('pill:',pill,'|',msg.split('\n')[-1]); print('estado b:',g['per'][1]['est'],'faltan:',g['missing'])
        assert pill=='No coincide' and g['per'][1]['est']=='nocoincide'
        # techo plano: sin descuento
        await pg.evaluate("()=>{const s=FV.S.sup[0]; s.montaje='plano';}")
        f=await pg.evaluate("()=>{const s=FV.S.sup[0]; return FV.pvEsp(s).reduce((a,b)=>a+b,0)/s.pv.mods.free.esp.reduce((a,b)=>a+b,0);}")
        print('factor en plano:',f); assert abs(f-1)<1e-9
        await pg.locator('section[data-step="generacion"]').screenshot(path=str(OUT/'pvgis_archivo.png'))
        print('ERRS',errs); assert not errs; await b.close()
asyncio.run(main())
