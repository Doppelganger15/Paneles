import asyncio, json, subprocess, os, time, shutil, urllib.request
from pathlib import Path
from playwright.async_api import async_playwright
T=Path(__file__).resolve().parent; R=T.parent; O=T/'out'
site=Path('/tmp/fvsite'); shutil.rmtree(site,ignore_errors=True); site.mkdir()
shutil.copy(R/'dist/diseno-fv-bluetti.html',site); shutil.copy(R/'server/pvgis.php',site)
log='/tmp/mock_pvgis.log'; open(log,'w').close()
env=dict(os.environ,PVGIS_UPSTREAM='http://127.0.0.1:8001/',NO_PROXY='127.0.0.1,localhost',no_proxy='127.0.0.1,localhost',http_proxy='',HTTP_PROXY='',https_proxy='',HTTPS_PROXY='',TMPDIR='/tmp/fvphp')
os.makedirs('/tmp/fvphp',exist_ok=True); shutil.rmtree('/tmp/fvphp/pvgis_navalmotor',ignore_errors=True)
up=subprocess.Popen(['python3',str(T/'mock_pvgis.py'),'8001',log])
php=subprocess.Popen(['php','-S','127.0.0.1:8090','-t',str(site)],env=env,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
time.sleep(1.2)
op=urllib.request.build_opener(urllib.request.ProxyHandler({}))
def get(path):
    try:
        r=op.open('http://127.0.0.1:8090/'+path,timeout=20); return r.status,r.read().decode()[:160]
    except urllib.error.HTTPError as e: return e.code,e.read().decode()[:160]
try:
    print('ping',get('pvgis.php?ping=1'))
    print('evil',get('pvgis.php?tool=../etc'))
    print('badlat',get('pvgis.php?tool=PVcalc&lat=abc&lon=1'))
    print('badhz',get('pvgis.php?tool=PVcalc&lat=1&lon=1&userhorizon=1;rm'))
    print('nolat',get('pvgis.php?tool=tmy'))
    async def main():
        async with async_playwright() as p:
            b=await p.chromium.launch(); pg=await b.new_page(viewport={'width':1280,'height':1500})
            errs=[]; pg.on('pageerror',lambda e:errs.append(str(e)))
            await pg.goto('http://127.0.0.1:8090/diseno-fv-bluetti.html'); await pg.wait_for_timeout(800)
            await pg.fill('[data-k="proyecto.coords"]','-34.5275, -58.4740')
            await pg.click('[data-go="superficies"]')
            await pg.fill('[data-k="sup.0.paneles"]','18')
            await pg.click('#bSupAdd'); await pg.select_option('[data-k="sup.1.montaje"]','plano'); await pg.fill('[data-k="sup.1.paneles"]','9'); await pg.fill('[data-k="sup.1.orient"]','350')
            await pg.click('[data-go="generacion"]'); await pg.wait_for_timeout(300)
            print('mode:',await pg.inner_text('#pvMode'))
            print('lead:',(await pg.inner_text('#genLead'))[:80])
            await pg.click('#bPvAll'); await pg.wait_for_timeout(2500)
            print('pv:',await pg.evaluate("FV.S.sup.map(s=>s.pv&&[Math.round(s.pv.anual),s.pv.archivo,s.pv.db])"))
            print('tmin:',await pg.evaluate("FV.S.temp.tmin"))
            print('sum:',(await pg.inner_text('#sum')).replace('\n',' '))
            # ángulo óptimo en la superficie plana
            await pg.click('[data-pvautoopt]'); await pg.wait_for_timeout(1500)
            print('opt:',await pg.evaluate("[FV.S.sup[1].incl,FV.S.sup[1].orient]"))
            await pg.screenshot(path=str(O/'v2_proxy.png'),full_page=True)
            await pg.click('[data-go="informe"]'); await pg.wait_for_timeout(600)
            print('overflow:',await pg.evaluate("[...document.querySelectorAll('#report .page')].map(p=>Math.round(p.querySelector('.foot').getBoundingClientRect().top-p.querySelector('.bd').getBoundingClientRect().bottom))"))
            await pg.screenshot(path=str(O/'v2_proxy_rep.png'),full_page=True)
            print('ERRS',errs); await b.close()
    asyncio.run(main())
    n1=len(open(log).read().splitlines())
    reqs=[json.loads(l) for l in open(log)]
    for r in reqs: print('upstream',r['path'],sorted(r['q'].items()))
    # caché: repetir una consulta no llega a PVGIS
    q=reqs[0]['q']; from urllib.parse import urlencode
    print('cache',get('pvgis.php?'+urlencode(dict(tool='PVcalc',**{k:v for k,v in q.items() if k!='outputformat'})))[0], 'upstream antes/después:',n1,len(open(log).read().splitlines()))
finally:
    php.terminate(); up.terminate()
