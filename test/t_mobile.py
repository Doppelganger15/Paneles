import asyncio
from pathlib import Path
from playwright.async_api import async_playwright
T=Path(__file__).resolve().parent
async def main():
    async with async_playwright() as p:
        b=await p.chromium.launch(); ctx=await b.new_context(viewport={'width':390,'height':844},device_scale_factor=2,has_touch=True)
        pg=await ctx.new_page(); errs=[]; pg.on('pageerror',lambda e:errs.append(str(e)))
        await pg.goto((T.parent/'dist/diseno-fv-bluetti.html').as_uri()); await pg.wait_for_timeout(300)
        await pg.click('[data-go="superficies"]')
        await pg.set_input_files('#fPlano',str(T/'fixtures/satelite_prueba.png')); await pg.wait_for_timeout(600)
        await pg.locator('#planoCard').scroll_into_view_if_needed()
        await pg.screenshot(path=str(T/'out/v2_m3.png'))
        print('ERRS',errs); await b.close()
asyncio.run(main())
