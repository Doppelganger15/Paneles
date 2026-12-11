"""Arma la herramienta en un solo archivo HTML: dist/diseno-fv-bluetti.html"""
from pathlib import Path
import shutil
R = Path(__file__).resolve().parent
src = (R/'src/app.html').read_text(encoding='utf-8')
plano = (R/'src/plano.js').read_text(encoding='utf-8')
fonts = (R/'assets/fonts.css').read_text(encoding='utf-8')
logo = (R/'assets/bluetti_logo.b64').read_text().strip()
naval = (R/'assets/naval_logo.b64').read_text().strip()
for ph in ('/*FONTS*/', '/*LOGO*/', '/*NAVAL*/', '/*PLANO*/'):
    assert src.count(ph) == 1, ph
out = src.replace('/*FONTS*/', fonts).replace('/*PLANO*/', plano).replace('/*LOGO*/', logo).replace('/*NAVAL*/', naval)
(R/'dist').mkdir(exist_ok=True)
p = R/'dist/diseno-fv-bluetti.html'
p.write_text(out, encoding='utf-8')
print(p, len(out))
