"""Arma el manual del instalador de la herramienta de diseño fotovoltaico (HTML A4 y PDF)."""
import json, re, asyncio, sys
from pathlib import Path
from PIL import Image

M = Path(__file__).resolve().parent
R = M.parent.parent
IMG = M / 'img'
VERSION_MANUAL = '2.1'
VERSION_HERRAMIENTA = re.search(r"const VERSION='([^']+)'", (R / 'src/app.html').read_text(encoding='utf-8')).group(1)
FONTS = (R / 'assets/fonts.css').read_text(encoding='utf-8')
LOGO = (R / 'assets/bluetti_logo.b64').read_text().strip()
MK = json.load(open(IMG / 'marcadores.json'))

# JPEG para que el PDF pese poco
(IMG / 'jpg').mkdir(exist_ok=True)
def jpg(name):
    src = IMG / f'{name}.png'; dst = IMG / 'jpg' / f'{name}.jpg'
    if not dst.exists() or dst.stat().st_mtime < src.stat().st_mtime:
        Image.open(src).convert('RGB').save(dst, quality=86, optimize=False)
    return f'img/jpg/{name}.jpg'

# ---------------------------------------------------------------- componentes
def shot(name, cls='', crop=None, only=None, style=''):
    """Captura con los marcadores rojos. crop=(y0%,y1%) recorta en alto."""
    m = MK.get(name, {'m': []})['m']
    if only: m = [x for x in m if x['n'] in only]
    if crop:
        y0, y1 = crop; h = y1 - y0
        inner = f'<div class="crop" style="padding-top:{h * MK[name]["h"] / MK[name]["w"]:.3f}%"><img src="{jpg(name)}" style="top:{-y0 / h * 100:.3f}%;height:{100 / h * 100:.3f}%"></div>'
        marks = ''.join(f'<span class="mk" style="left:{x["x"]}%;top:{(x["y"] - y0) / h * 100:.2f}%">{x["n"]}</span>' for x in m if y0 <= x['y'] <= y1)
    else:
        inner = f'<img src="{jpg(name)}">'
        marks = ''.join(f'<span class="mk" style="left:{x["x"]}%;top:{x["y"]}%">{x["n"]}</span>' for x in m)
    return f'<div class="shot {cls}" style="{style}">{inner}{marks}</div>'

def items(lst, cols=1):
    h = ''.join(f'<div class="it"><span class="nb">{n}</span><div>{t}</div></div>' for n, t in lst)
    return f'<div class="its c{cols}">{h}</div>'

def co(html, kind=''):
    return f'<div class="co {kind}">{html}</div>'

def calc(title, lst, ordered=True):
    tag = 'ol' if ordered else 'ul'
    return f'<div class="calc"><h4>{title}</h4><{tag}>' + ''.join(f'<li>{x}</li>' for x in lst) + f'</{tag}></div>'

def table(head, rows, widths=None, cls=''):
    cg = ''.join(f'<col style="width:{w}">' for w in widths) if widths else ''
    th = ''.join(f'<th>{h}</th>' for h in head)
    tr = ''.join('<tr>' + ''.join(f'<td>{c}</td>' for c in r) + '</tr>' for r in rows)
    return f'<table class="tb {cls}"><colgroup>{cg}</colgroup><tr>{th}</tr>{tr}</table>'

def page(n, title, lead, body, first=False):
    head = f'''<div class="ph"><img class="lg" src="data:image/png;base64,{LOGO}" alt="BLUETTI"><div class="pgn"><small>PÁG.</small><b>{n}</b></div></div>'''
    tit = '' if first else f'<h2>{title}</h2>' + (f'<p class="lead">{lead}</p>' if lead else '')
    foot = '<div class="ft"><span>Manual del instalador · Diseño FV BLUETTI</span><span>Naval Motor · Distribuidor oficial BLUETTI</span></div>'
    return f'<section class="page">{head}<div class="bd">{tit}{body}</div>{foot}</section>'

def code(t): return f'<code>{t}</code>'

PAGES = []
TOC = [
    (2, 'La barra superior y el resumen'), (3, 'Paso 1 · Proyecto'),
    (4, 'Paso 2 · Panel y criterios'), (5, 'Paso 2 · Equipos BLUETTI'),
    (6, 'Paso 3 · Medir sobre la imagen'), (7, 'Paso 3 · Dos aguas y paneles por equipo'),
    (8, 'Paso 3 · Qué calcula cada superficie'), (9, 'Paso 3 · Cadenas: ajustes y edición'), (10, 'Paso 4 · Sombras'),
    (11, 'Paso 5 · Generación con PVGIS'), (12, 'Paso 5 · El archivo desde la web de PVGIS'),
    (13, 'Paso 6 · Strings por MPPT'), (14, 'Paso 7 · Informe y datos para el cotizador'),
    (15, 'Paso 7 · Anexo para el instalador'), (16, 'Lista de control'), (17, 'Errores comunes y consejos'),
]

# ---------------------------------------------------------------- página 1
pasos = [
    ('Abrí el archivo', f'{code("diseno-fv-bluetti.html")} en Chrome, Edge o Safari, o el enlace de navalmotor.com. Si ya lo usaste en esa computadora, recupera solo el último borrador.'),
    ('Proyecto.', 'Cliente, dirección y las coordenadas del techo copiadas de Google Maps.'),
    ('Panel y equipo.', 'La ficha del panel que va a poner el instalador, el equipo BLUETTI y cuántos en paralelo.'),
    ('Superficies.', 'Una captura de Google Earth o Google Maps, o el plano: escala, dibujo de cada techo (con la cumbrera si es a dos aguas), los obstáculos del techo, cuántos paneles entran y cuántos admite el equipo.'),
    ('Sombras.', 'Los edificios y árboles que pueden tapar el sol, sumados al relieve del terreno.'),
    ('Generación.', 'Los datos de PVGIS de cada superficie y la temperatura mínima del lugar.'),
    ('Strings e informe.', 'Revisá el armado por MPPT, completá el pie del informe, guardá el proyecto y generá el PDF.'),
]
steps_html = ''.join(f'<div class="step"><span class="sn">{i}</span><div><b>{a}</b> {b}</div></div>' for i, (a, b) in enumerate(pasos, 1))
toc_html = ''.join(f'<div class="tc"><b>{n}</b><span>{t}</span></div>' for n, t in TOC)
PAGES.append(page(1, '', '', f'''
<div class="kicker">Para el equipo de instaladores</div>
<h1>Manual del diseño FV</h1>
<p class="lead1">Cómo pasar de una imagen satelital o un plano a un diseño fotovoltaico BLUETTI: cuántos paneles entran, cuánto generan y cómo se conectan al equipo.</p>
<h3>Qué es y cómo se usa en 7 pasos</h3>
<p>La herramienta es un archivo HTML que se abre en el navegador. Las pestañas de arriba son los pasos y el resultado es un informe de dos hojas para el cliente, una hoja más con el anexo para el instalador y un archivo con los datos para el cotizador. No hay que instalar nada; hace falta internet solo para PVGIS y para abrir planos en PDF.</p>
<div class="steps">{steps_html}</div>
{co('<b>Regla de oro:</b> es un diseño preliminar, hecho desde la oficina. Todo se recalcula solo cuando cambiás un dato, y el resumen de arriba dice si el diseño tiene <b>avisos</b> (revisalos) o <b>errores</b> (no se entrega así). Antes de instalar siempre hay que relevar el sitio: medidas, inclinación real, estructura del techo y sombras.')}
<h3>En este manual</h3>
<div class="toc">{toc_html}</div>
''', first=True))

# ---------------------------------------------------------------- página 2
PAGES.append(page(2, 'La barra superior y el resumen', 'La barra oscura y las pestañas no se imprimen: sirven para manejar el archivo y moverse entre pasos.', f'''
{shot('p0_barra', 'full')}
{items([
    (1, '<b>Nuevo.</b> Empieza un proyecto vacío. Pide confirmación: lo que no guardaste en un archivo se pierde. Conserva tu logo y los textos del informe.'),
    (2, f'<b>Abrir.</b> Carga un {code(".json")} guardado para seguir trabajando o para armar una variante.'),
    (3, f'<b>Guardar.</b> Descarga {code("diseno-fv-cliente.json")} con todo: datos, imagen, dibujos y datos de PVGIS. Guardá uno por proyecto.'),
    (4, f'<b>Datos para cotizador.</b> Descarga {code("datos-cotizador-fv-cliente.json")} con equipo, paneles, kWp, generación mes a mes y strings.'),
    (5, '<b>Informe.</b> Lleva al paso 7, donde se ve el informe y se imprime.'),
    (6, '<b>Pestañas.</b> Se puede ir y volver en cualquier orden. Lo recomendable es seguirlas del 1 al 7 la primera vez.'),
    (7, '<b>Resumen.</b> Paneles, potencia, generación anual y equipo del diseño que estás armando.'),
    (8, '<b>Verificación.</b> <i>Sin observaciones</i>, <i>Con avisos</i> o <i>Con errores</i>. El detalle está en el paso 6.'),
    (9, '<b>Manual Diseño FV.</b> Abre este manual, el de la misma versión de la herramienta, en el Drive de Naval Motor. Hace falta internet y acceso a la carpeta.'),
], cols=2)}
<h3>Borrador y archivos</h3>
<p>El navegador guarda un borrador mientras trabajás. Al volver a abrir la herramienta en esa misma computadora aparece <i>Se recuperó el último borrador</i>, con el botón <i>Empezar de cero</i>. El borrador vive solo en ese navegador: para pasarle el proyecto a otra persona o abrirlo en otra computadora, usá <b>Guardar</b> y mandá el {code(".json")}.</p>
{co('<b>Dónde se abre:</b> en la computadora es más cómodo para dibujar sobre la imagen. En el celular funciona igual: las pestañas se deslizan de costado y el zoom de la imagen se hace con dos dedos.')}
{co('<b>Cálculo automático de PVGIS:</b> si en navalmotor.com está instalado el puente de PVGIS, el paso 5 muestra <i>Servicio automático activo</i> y los datos se traen con un botón. Si no, se descargan como archivo; las dos formas dan el mismo resultado.', 'gray')}
'''))

# ---------------------------------------------------------------- página 3
PAGES.append(page(3, 'Paso 1 · Proyecto', 'Los datos del cliente y la ubicación exacta del techo. Las coordenadas son el dato más importante de esta página.', f'''
{shot('p1_proyecto', 'full')}
{items([
    (1, '<b>Proyecto, cliente y dirección.</b> Aparecen en el informe y en el nombre del archivo guardado.'),
    (2, f'<b>Coordenadas.</b> Latitud y longitud del techo, como las da Google Maps: {code("-34.5275, -58.4740")}. También acepta el formato de Google Earth ({code("34°31&#39;39.0&quot;S 58°28&#39;26.4&quot;W")}).'),
    (3, '<b>Ver en Google Maps.</b> Abre el punto en vista satélite para confirmar que cae sobre el techo correcto.'),
    (4, '<b>Instalador, matrícula y fecha.</b> Van al informe, junto a la firma.'),
    (5, '<b>Notas.</b> Opcional. Lo que escribas aparece en la primera hoja del informe.'),
], cols=2)}
<h3>Cómo copiar las coordenadas de Google Maps</h3>
{items([
    (1, 'Buscá la dirección y pasá a la vista <i>Satélite</i>.'),
    (2, 'Hacé clic derecho justo sobre el techo donde van los paneles.'),
    (3, 'Hacé clic en los números que aparecen arriba del menú: quedan copiados.'),
    (4, 'Pegalos en <i>Coordenadas</i>. Abajo aparece la ubicación y el enlace para verificarla.'),
], cols=2)}
{co('<b>Por qué importan:</b> con las coordenadas se calculan la trayectoria del sol, la separación entre filas en techos planos y los datos de PVGIS. Un punto corrido unos metros no cambia mucho; uno en otro barrio, sí.')}
<h3>Antes de empezar, tené a mano</h3>
<ul class="dots">
<li>La ficha técnica del panel que va a usar el instalador (marca, modelo, tensiones, corrientes, coeficientes y medidas).</li>
<li>Una captura del techo en Google Earth o Google Maps con el norte arriba, o el plano del proyecto en PDF o imagen.</li>
<li>La inclinación real de cada faldón, si se conoce. Si no, una estimación que después se confirma en obra.</li>
<li>La altura y la distancia de los obstáculos que puedan dar sombra.</li>
</ul>
'''))

# ---------------------------------------------------------------- página 4
PAGES.append(page(4, 'Paso 2 · Panel y criterios', 'La ficha del panel define cuántos paneles van por string y cuántos entran en cada techo. Los criterios ya vienen cargados con valores razonables.', f'''
{shot('p2_panel', 'full', style='width:88%;margin-left:6%')}
{items([
    (1, '<b>Paneles guardados.</b> <i>Guardar en la lista</i> guarda el panel en este navegador para elegirlo en el próximo proyecto. Hace falta marca, modelo y la ficha completa.'),
    (2, '<b>Potencia, Voc, Vmp, Isc e Imp.</b> De la ficha del panel, en condiciones estándar (STC).'),
    (3, '<b>Coeficientes de temperatura.</b> En %/°C, con su signo: −0,27 se escribe así. Para Vmp se usa el coeficiente de Pmax si la ficha no trae el de Vmp.'),
    (4, '<b>Largo y ancho.</b> En milímetros. Con estas medidas se reparten los paneles en el techo.'),
    (5, '<b>Peso y fusible máximo en serie.</b> Opcionales. El peso va al anexo (si falta, se estima); el fusible dice si cada string lleva el suyo.'),
    (6, '<b>Panel bifacial.</b> La cara trasera suma corriente: 5 % en techo inclinado, 10 % en plano o suelo. Cuenta para verificar el equipo, no para la generación.'),
    (7, '<b>Rango por string.</b> Sale de la temperatura mínima y la de celda. Si dice <i>valores de ejemplo</i>, falta cargar el panel real.'),
], cols=2)}
{shot('p2_criterios', 'full', crop=(0, 81), style='margin-top:4px')}
{items([
    (12, '<b>Temperatura de celda en verano.</b> 70 °C por defecto. Con ella se calcula la tensión más baja del string.'),
    (13, '<b>Pérdidas del sistema.</b> 14 % por defecto: cables, suciedad, desajuste entre paneles. Se manda a PVGIS.'),
    (14, '<b>Retiro y separación.</b> 50 cm de borde libre (nunca menos de 40) y 2 cm entre paneles para las grampas.'),
    (15, '<b>Pasillos.</b> En automático, en techos inclinados con más de 3 filas, 60 cm cada 2 filas en vertical o cada 4 en horizontal. El <i>largo máximo de bloque</i> (20 m) corta las filas largas.'),
    (16, '<b>Filas en techo plano.</b> Separadas para que no se hagan sombra el 21 de junio al mediodía, o de 10 a 14 h. Ese paso entre filas ya sirve de pasillo.'),
    (17, '<b>Despeje de obstáculos.</b> 50 cm libres alrededor de lo marcado en el techo.'),
    (18, '<b>Calor sobre techo inclinado.</b> PVGIS calcula con paneles ventilados; sobre un techo se calientan más: se descuenta 2 %.'),
    (19, '<b>Vueltas en U.</b> Cuántos paneles (en %) se resignan para que cada string vaya en una sola fila. 0 = siempre el máximo.'),
], cols=2)}
'''))

# ---------------------------------------------------------------- página 5
eq_rows = [
    ['<b>EP760</b>', '3, un string cada una', '150 a 500 V', '550 V (500 recomendado)', '12,5 A (cc 15 A)', '9 kW; arreglo hasta 13,5 kWp', 'Hasta 2'],
    ['<b>EP2000</b>', '2, dos strings cada una', '160 a 850 V; plena 500 a 800 V', '1.000 V', '15 A por string (cc 20 A)', '30 kW; arreglo hasta 40 kWp', 'Hasta 3'],
    ['<b>HV6K</b>', '1, hasta 2 strings', '90 a 450 V', '500 V', '18 A', '6,5 kW', 'No'],
    ['<b>HV10K</b>', '2, hasta 2 strings cada una', '90 a 450 V', '500 V', '22 A (cc 27 A)', '7 kW por MPPT, 14 kW', 'No'],
    ['<b>ES60</b>', '2, con caja combinadora', '200 a 800 V', '850 V', '64 A', '76,8 kW', 'Hasta 6'],
    ['<b>ES125</b>', '2, con caja combinadora', '394 a 686,8 V', '900 V', '160 A (cc 500 A)', '126 kW nominal, 140 kW máx.', '8 con red, 2 aislado'],
    ['<b>ES125X</b>', '2, con 2 entradas cada uno', '250 a 530 V; plena desde 312 V', '650 V', '80 A por entrada (cc 96 A)', '110 kW; 55 kW por MPPT', 'Hasta 4'],
    ['<b>ES215</b>', 'No tiene entrada FV', '—', '—', '—', '—', '6 con red'],
]
PAGES.append(page(5, 'Paso 2 · Equipos BLUETTI', 'Cada equipo trae sus límites de la ficha técnica. La herramienta los usa para armar y verificar los strings.', f'''
{shot('p2_equipo', 'full', crop=(0, 100))}
{items([
    (8, '<b>Modelo.</b> Residencial (EP760, EP2000, HV6K, HV10K) o comercial e industrial (ES60, ES125, ES125X, ES215).'),
    (9, '<b>Equipos en paralelo.</b> Multiplica las entradas MPPT y la potencia. Solo ofrece las cantidades que admite el modelo. En el ES125 aparece además <i>Conexión</i>: con red admite 8, aislado 2.'),
    (10, '<b>Tabla del equipo.</b> Entradas, rangos de tensión, corrientes, potencia y paralelo.'),
    (11, '<b>Fuente.</b> De qué ficha o manual sale cada dato.'),
], cols=2)}
<h3>Límites cargados</h3>
{table(['Equipo', 'Entradas MPPT', 'Rango MPPT', 'Tensión máx.', 'Corriente por entrada', 'Potencia FV', 'Paralelo'], eq_rows, ['11%', '15%', '16%', '13%', '15%', '18%', '12%'], 'small')}
<ul class="dots small">
<li><b>HV6K y HV10K</b> son la versión aislada de red: no inyectan a la red ni se conectan en paralelo.</li>
<li><b>Línea C&amp;I:</b> varios strings se juntan en una caja combinadora con fusible por string antes de cada entrada; la herramienta calcula cuántos y lo avisa.</li>
<li><b>ES215:</b> no tiene entrada FV. Los paneles van con un inversor de red aparte (acople en CA): se calcula la generación, pero no los strings.</li>
<li><b>ES125X:</b> se usan los datos del manual del usuario, que BLUETTI confirmó como correctos.</li>
<li><b>A confirmar con BLUETTI:</b> el máximo de cortocircuito del HV6K y del ES60, que sus documentos no informan.</li>
</ul>
'''))

# ---------------------------------------------------------------- página 6
PAGES.append(page(6, 'Paso 3 · Medir sobre la imagen', 'Sobre una captura satelital o un plano se marca la escala, se dibuja cada superficie y la herramienta reparte los paneles.', f'''
{shot('p3_lienzo', 'full', style='width:84%;margin-left:8%')}
{items([
    (1, f'<b>Elegir imagen o plano.</b> JPG, PNG o PDF de varias hojas. Una imagen nueva borra la escala y los dibujos anteriores.'),
    (2, '<b>1 · Escala.</b> Clic en los dos extremos de una distancia conocida y escribí cuántos metros mide. Sirve la barra de escala de Google Maps, la regla de Google Earth o una cota del plano.'),
    (3, '<b>Norte.</b> 0° si la imagen tiene el norte arriba. En un plano girado, <i>Marcar norte</i>: clic en la cola y en la punta de la flecha del plano.'),
    (4, '<b>Superficie.</b> Elegí cuál vas a dibujar. Cada superficie de la lista tiene su color.'),
    (5, '<b>2 · Dibujar.</b> Clic en cada esquina. Para cerrar: clic en el primer punto, doble clic o Enter. Retroceso borra el último punto.'),
    (6, '<b>3 · Alero o borde.</b> Un agua: clic en el alero, el borde más bajo. Sin marcarlo, las filas siguen el borde que mira a la orientación cargada. En techo plano, opcional.'),
    (7, '<b>Cumbrera.</b> Techo a dos aguas: clic en los dos extremos de la cumbrera. La superficie se divide en dos, una por agua (página 7).'),
    (8, '<b>Obstáculo en el techo.</b> Tanque, equipo de aire, claraboya: clic en sus esquinas y cerrá en el primer punto. Se marcan varios seguidos; <i>Cancelar</i> termina.'),
    (9, '<b>Cumbrera y flechas.</b> Punteada en naranja, con una flecha hacia donde mira cada agua. Un alero queda en naranja lleno.'),
    (10, '<b>Paneles.</b> Se dibujan los que se van a instalar, con los retiros, los pasillos y el color de su entrada MPPT.'),
    (11, '<b>Obstáculos marcados.</b> Rayados en rojo; los paneles dejan el despeje alrededor. Clic en uno para borrarlo.'),
    (12, '<b>Leyenda.</b> Qué color es cada entrada y cuántos strings lleva.'),
    (13, '<b>Zoom.</b> Botones, rueda o dos dedos. Arrastrando la imagen se mueve; arrastrando un vértice se corrige.'),
    (14, '<b>Estado.</b> Escala, norte, superficies y obstáculos dibujados.'),
], cols=2)}
{co('<b>La captura:</b> Google Maps en vista satélite con el norte arriba (en Google Earth, la tecla N), cerca del techo y con una distancia conocida a la vista.')}
'''))

# ---------------------------------------------------------------- página 7 (nueva en 1.1)
PAGES.append(page(7, 'Paso 3 · Dos aguas y paneles por equipo', 'Cada agua de un techo mira para un lado distinto, así que va con sus propios strings. Y nunca se dibujan más paneles de los que el equipo puede conectar.', f'''
{shot('p3_dosaguas', 'full')}
{items([
    (1, '<b>Cumbrera.</b> Divide el techo en <i>agua norte</i> y <i>agua sur</i> (o este y oeste), cada una con su orientación y su retiro a cada lado de la cumbrera.'),
    (2, '<b>Lugares libres.</b> Punteados: entran en el techo, pero el equipo ya no los admite.'),
    (3, '<b>Colores por MPPT.</b> Cada entrada tiene un color; dentro de una entrada los strings alternan dos tonos.'),
], cols=3)}
<h3>Techo a dos aguas, paso a paso</h3>
{items([
    (1, 'Dibujá el techo completo, de alero a alero, como una sola figura.'),
    (2, 'Cuando pide el alero, tocá <i>Es a dos aguas: marcar la cumbrera</i> (o el botón <i>Cumbrera</i>).'),
    (3, 'Clic en los dos extremos de la cumbrera. Se acercan solos al borde del dibujo.'),
    (4, 'Quedan dos superficies con la misma inclinación y orientaciones opuestas. Revisá la inclinación de cada una.'),
], cols=2)}
{calc('Cuántos paneles se usan', [
    'En <i>Paneles a instalar</i>, <b>Automático</b> es lo que entra en el dibujo, hasta lo que admite el equipo en entradas MPPT, corriente y potencia, y siempre en strings completos.',
    'Si el equipo no alcanza para todas las superficies, las entradas y la potencia van primero a las que más generan. Con PVGIS cargado usa la generación real; si no, una estimación por orientación e inclinación. Si dos generan parecido, manda el orden de la lista (<i>Subir</i>).',
    'Filas paralelas a la cumbrera. Cada string va en <b>una sola fila</b>, aunque salte un pasillo o un obstáculo con una extensión; si la fila no alcanza, dobla en U en el extremo. Las filas se eligen lejos de los obstáculos del techo.',
    'Un string nunca mezcla dos aguas: cada superficie va a sus propias entradas MPPT. Si un MPPT tiene lugar libre, puede llevar en paralelo strings de otra agua, siempre del mismo largo y si el equipo lo admite; la herramienta lo avisa.',
    'En <i>Paneles a instalar</i> elegís lo que de verdad se va a instalar: lo automático u otra cantidad de la lista. Si en un agua elegís menos, las entradas que quedan libres pasan a la otra; si elegís más, la otra se achica. Con <i>Escribir otra cantidad</i> se carga cualquier número; si el equipo no puede conectarlo todo, es un <b>error</b>.',
])}
{co('<b>Un solo MPPT y dos aguas:</b> el HV6K tiene una sola entrada: pone en paralelo un string de cada agua, del mismo largo, y lo avisa.', 'gray')}
'''))

# ---------------------------------------------------------------- página 8
PAGES.append(page(8, 'Paso 3 · Qué calcula cada superficie', 'Cada faldón o sector con su propia inclinación y orientación es una superficie. Debajo de la imagen está su tarjeta.', f'''
{shot('p3_superficie', 'full', crop=(0, 73))}
{items([
    (15, '<b>Montaje.</b> <i>Techo inclinado</i>: paneles apoyados sobre el techo. <i>Plano, con estructura</i>: terrazas y suelo, en filas.'),
    (16, '<b>Inclinación.</b> La pendiente real del techo. En techo plano o suelo, la de la estructura; la herramienta sugiere una y ofrece <i>Usar</i>.'),
    (17, '<b>Azimut.</b> Hacia dónde miran los paneles, con el mismo número que PVGIS: sur 0°, este −90°, oeste 90°, norte 180°. Con el dibujo se carga solo.'),
    (18, '<b>Paneles a instalar.</b> <i>Automático</i> es lo máximo que el equipo conecta en esta superficie, después de las que más generan. Para otra cantidad, elegila de la lista: solo trae las que arman strings completos, y dice si las cadenas van rectas o cuántas necesitan vuelta en U. El dibujo, los strings y el informe se actualizan solos.'),
    (19, '<b>Paneles por string.</b> Vacío es automático. Escribí un número solo si el instalador quiere un armado fijo.'),
    (20, '<b>Subir.</b> Las superficies de arriba se llenan primero cuando generan parecido.'),
    (21, '<b>Avisos de la superficie.</b> Por ejemplo, que mira al sur y genera menos, o que el equipo ya está completo.'),
    (22, '<b>Resultado.</b> Paneles que entran, filas, pasillos, superficie dibujada, cuántos se usan y el peso sobre el techo.'),
    (23, '<b>Ver en la imagen.</b> Lleva al dibujo de esa superficie, o empieza a dibujarla si todavía no tiene.'),
], cols=2)}
{calc('Cómo calcula', [
    'Deja libre el <b>retiro perimetral</b> en todo el borde, la <b>separación</b> entre paneles, los <b>pasillos</b> y el <b>despeje</b> alrededor de los obstáculos marcados.',
    'En <b>techo inclinado</b>, la vista desde arriba acorta la pendiente; la herramienta la corrige con la inclinación. Un faldón de 12 m a 20° se ve de 11,3 m en la imagen.',
    'En <b>techo plano o suelo</b>, deja entre filas el espacio para que una fila no le haga sombra a la de atrás el 21 de junio, a la hora elegida en los criterios.',
    'Prueba los paneles en vertical y en horizontal, y varias posiciones de la grilla, y se queda con la que más entra.',
    'Avisa si un tramo de paneles pasa de 12 m: hay que prever una junta de dilatación en los perfiles.',
])}
{co('<b>Sin imagen ni plano:</b> si no dibujás la superficie, la tarjeta pide el largo y el ancho del sector en metros y calcula igual, como si fuera un rectángulo.')}
{co('<b>Zonas de viento fuerte:</b> si las coordenadas están en la Patagonia o la dirección nombra una provincia o ciudad patagónica, aparece un aviso arriba de las superficies. Sugiere un retiro de 1 m (botón <i>Usar retiro de 1 m</i>) y verificar la estructura y las fijaciones con el reglamento CIRSOC 102.', 'amber')}
'''))

# ---------------------------------------------------------------- página 9 (nueva en 2.1): cadenas
PAGES.append(page(9, 'Paso 3 · Cadenas: ajustes y edición', 'La herramienta arma las cadenas sola, con criterio de instalador. Si en obra conviene otra cosa, se puede bloquear un lugar, mover un string o cambiar desde dónde se arman.', f'''
{shot('p3_cadenas', 'full', crop=(11, 100), style='width:84%;margin-left:8%')}
{items([
    (1, '<b>Bloquear lugar.</b> Tocá un lugar de panel y queda libre: una canaleta, una zona débil, un paso. Tocalo de nuevo para habilitarlo.'),
    (2, '<b>Mover string.</b> Tocá un panel del string y después el lugar donde tiene que empezar. Los demás se reacomodan.'),
    (3, '<b>Lugar bloqueado.</b> En gris con una cruz.'),
    (4, '<b>String elegido.</b> Con borde amarillo. Con el modo activo se ven los números y el recorrido de todos.'),
    (5, '<b>Indicación.</b> Qué tocar; <i>Cancelar</i> sale del modo.'),
], cols=2)}
{shot('p3_cadenas_tarjeta', 'full', style='width:86%;margin-left:7%;margin-top:6px')}
{items([
    (6, '<b>Se arman desde.</b> Lejos de obstáculos (automático), desde el alero o desde la cumbrera. En techo plano: el frente o el fondo.'),
    (7, '<b>Vueltas en U del lado.</b> Punto cardinal donde doblan los strings que no entran en una fila.'),
    (8, '<b>Volver a automático.</b> Saca los strings movidos a mano de esa superficie.'),
], cols=3)}
{calc('Cómo arma las cadenas', [
    'Cada string va en una fila completa; cruza un pasillo o un obstáculo con una extensión (salto).',
    'Si el string es más largo que la fila, dobla en U en el extremo de dos filas vecinas, nunca en el medio.',
    'Elige las filas lejos de los obstáculos (más del lado de su sombra) y, a igualdad, en el centro. Con <i>desde el alero</i> o <i>desde la cumbrera</i> manda el lado elegido.',
    'Un string movido a mano empieza en el panel elegido y sigue a lo largo de la fila; ningún otro string pasa por encima.',
])}
{co('<b>La parte eléctrica no cambia:</b> la cantidad de strings, los paneles por string y las entradas los sigue calculando la herramienta. Si cambiás el dibujo, la cantidad o el equipo, revisá los strings movidos.')}
'''))

# ---------------------------------------------------------------- página 8
PAGES.append(page(10, 'Paso 4 · Sombras', 'Los obstáculos cercanos se cargan con su dirección, altura y distancia. La herramienta muestra cuándo tapan el sol y se los manda a PVGIS.', f'''
{shot('p4_obstaculo', 'full')}
{items([
    (1, '<b>Dirección.</b> Hacia dónde está el obstáculo visto desde los paneles, en grados de brújula (norte 0°, este 90°), como la regla de Google Earth.'),
    (2, '<b>Altura sobre los paneles.</b> Lo que sobresale por encima del techo, no la altura desde el suelo.'),
    (3, '<b>Distancia.</b> Horizontal, desde los paneles hasta el obstáculo.'),
    (4, '<b>Ancho.</b> El frente del obstáculo que mira a los paneles.'),
    (5, '<b>Ángulo que tapa.</b> Hasta qué altura del sol queda cubierto y en qué ancho.'),
], cols=2)}
<div class="two">
<div>{shot('p4_sol', '', crop=(0, 86))}</div>
<div>{shot('p4_horas', '', crop=(0, 100))}</div>
</div>
{items([
    (6, '<b>Mes.</b> Mové la barra para ver la trayectoria del sol de cada mes. El tramo rojo es cuando el obstáculo lo tapa.'),
    (7, '<b>Trayectoria del sol.</b> Mirando hacia el norte desde los paneles: el este queda a la derecha. Las curvas grises son el 21 de diciembre, los equinoccios y el 21 de junio.'),
    (8, '<b>Horas de sol por mes.</b> En azul el sol directo, en rojo las horas tapadas.'),
    (9, '<b>Total del año.</b> Cuántas horas de sol tapan los obstáculos.'),
], cols=2)}
{shot('p4_relieve', 'full', style='margin-top:6px')}
{items([
    (10, '<b>Descargar relieve.</b> Baja de PVGIS el perfil de cerros y montañas del lugar. Con el servicio automático se trae solo.'),
    (11, '<b>Cargar archivo.</b> El archivo bajado; también se puede arrastrar en el paso 5.'),
    (12, '<b>Resultado.</b> Altura máxima del relieve y hacia dónde está.'),
], cols=3)}
{co('<b>Cómo medir:</b> la regla de Google Earth da la distancia; la altura sale de Street View, de los pisos del edificio (unos 3 m por piso) o de la medición en obra. Con <i>Enviar los obstáculos a PVGIS</i> marcado, se suman al relieve del terreno y la pérdida de energía entra en la generación. En llanura el relieve casi no cambia nada; en la cordillera sí.')}
'''))

# ---------------------------------------------------------------- página 9
PAGES.append(page(11, 'Paso 5 · Generación con PVGIS', 'PVGIS es la base de datos de radiación del Centro Común de Investigación de la Comisión Europea. Da la generación de cada mes para un año típico.', f'''
{shot('p5_web', 'full', crop=(0, 62))}
{shot('p5_temp', 'full', style='margin-top:8px')}
{shot('p5_sup', 'full', style='margin-top:8px')}
{items([
    (1, '<b>Abrir PVGIS.</b> La página de PVGIS en la web, para revisar un dato o bajarlo a mano.'),
    (2, '<b>Modo.</b> <i>Con descarga de archivos</i> o <i>Servicio automático activo</i>.'),
    (4, '<b>Año típico.</b> Baja la temperatura horaria del lugar; de ahí sale la mínima para los strings.'),
    (5, '<b>A mano.</b> Si ya la conocés, escribila con el margen incluido.'),
    (6, '<b>Mínima de diseño.</b> La del año típico menos el margen de los criterios (5 °C), por si hay una mañana más fría que la del registro.'),
    (7, '<b>Descargar archivo de PVGIS.</b> El cálculo de la superficie con su ubicación, inclinación, orientación y sombras, en montaje libre.'),
    (8, '<b>Cargar archivo.</b> El archivo bajado; también se arrastra a la tarjeta o a la zona de arriba. Si es de otra inclinación u orientación, no se carga.'),
    (9, '<b>Cargar a mano.</b> 12 valores en kWh por kWp, de enero a diciembre.'),
    (10, '<b>Ver enlace.</b> Muestra la dirección de PVGIS para copiarla.'),
    (11, '<b>Estado.</b> <i>Sin datos</i>, <i>Con datos</i>, <i>Desactualizada</i> o <i>No coincide</i>.'),
    (12, '<b>Resultado.</b> Generación por kWp, el descuento por calor en techo inclinado, el recorte del equipo y de qué inclinación y orientación es el archivo.'),
], cols=2)}
{calc('Cómo se usa', [
    'Con descarga: hacé clic en <i>Descargar archivo de PVGIS</i> en cada superficie. Un archivo por superficie; queda en Descargas.',
    'Arrastralo desde la barra de descargas del navegador a la tarjeta de su superficie, o usá <i>Cargar archivo</i>. En techo inclinado se descuenta el 2 % de calor de los criterios.',
    'Lo mismo con <i>Descargar año típico de PVGIS</i> para la temperatura. Con el servicio automático, <i>Calcular todo con PVGIS</i> trae todo de una vez.',
    'Los enlaces y el servicio automático piden el modelo <b>silicio cristalino 2025</b> de PVGIS, calibrado con paneles actuales. Para bajarlo a mano desde la web, seguí la página siguiente.',
])}
{co('<b>Desactualizada:</b> si después de cargar el archivo cambiás la inclinación, la orientación, las pérdidas o los obstáculos, el dato ya no corresponde; tampoco si se bajó con el modelo anterior, antes de la versión 1.8. Volvé a descargarlo. Los datos se piden para 1 kWp, así que cambiar la cantidad de paneles no los desactualiza.')}
'''))

# ---------------------------------------------------------------- página 11 (nueva en 1.6): la web de PVGIS
def mk(n, x, y): return f'<span class="mk" style="left:{x}px;top:{y}px">{n}</span>'
PVW_FORM = f'''
<div class="pvw">
  <div class="pvw-hd">PVGIS · Herramientas interactivas <span>esquema de la pantalla, en español</span></div>
  <div class="pvw-bd">
    <div class="pvw-map">
      <div class="pvw-pin"></div>
      <div class="pvw-ll"><b>Lat/Lon:</b> <i>-34.52713</i> <i>-58.47064</i> <u>Ir</u></div>
      <span class="mk" style="left:-8px;bottom:9px;top:auto">1</span>
    </div>
    <div class="pvw-fm">
      <div class="pvw-hz"><b>Utilizar las sombras del terreno:</b><div><span class="pck on"></span>Horizonte calculado <u>json</u></div><div><span class="pck"></span>Cargar archivo de horizonte</div>{mk(2, -10, 18)}{mk('R', 166, 18)}</div>
      <div class="pvw-tb"><span class="on">CONECTADO A RED</span><span>FV CON SEGUIMIENTO</span><span>FV AUTÓNOMO</span><span>DATOS MENSUALES</span><span>…</span><span>TMY</span>{mk(3, -10, 2)}</div>
      <div class="pvw-rw">Base de datos de radiación solar<em class="sel">PVGIS-SARAH3</em>{mk(4, -10, 3)}</div>
      <div class="pvw-rw">Tecnología FV<em class="sel">Silicio cristalino (2025)</em>{mk(5, -10, 3)}</div>
      <div class="pvw-rw">Potencia FV pico instalada [kWp]<em>1</em>{mk(6, -10, 3)}</div>
      <div class="pvw-rw">Pérdidas sistema [%]<em>14</em>{mk(7, -10, 3)}</div>
      <div class="pvw-sb">Opciones de montaje fijo</div>
      <div class="pvw-rw">Posición de montaje<em class="sel">Montaje libre</em>{mk(8, -10, 3)}</div>
      <div class="pvw-rw">Inclinación [°]<em>15</em><span class="pvw-op"><span class="pck"></span>Optimizar inclinación</span>{mk(9, -10, 3)}</div>
      <div class="pvw-rw">Azimut [°]<em>-112</em><span class="pvw-op"><span class="pck"></span>Optimizar inclinación y azimut</span>{mk(10, -10, 3)}</div>
      <div class="pvw-rw"><span><span class="pck"></span>Precio electricidad FV</span>{mk(11, -10, 3)}</div>
    </div>
  </div>
  <div class="pvw-ft"><u class="g">Visualizar resultados</u><u>csv</u><u class="on">json</u><span class="mk" style="right:-8px;left:auto;top:9px">12</span></div>
</div>'''
PV_ROWS = [
    ['1', 'Lat/Lon', 'Las coordenadas del paso 1, con punto decimal y el signo menos: <b>-34.52713</b> y <b>-58.47064</b>. Tocá <i>Ir</i> y fijate que el marcador quede sobre la obra.'],
    ['2', 'Utilizar las sombras del terreno', '<i>Horizonte calculado</i> tildado. Si cargaste obstáculos en el paso 4, no lo bajes de la web: usá el botón de la tarjeta, que ya los manda.'],
    ['3', 'Pestaña', '<b>CONECTADO A RED</b>, la primera, también para los equipos aislados de red.'],
    ['4', 'Base de datos de radiación solar', 'La que propone PVGIS: <b>PVGIS-SARAH3</b> en casi todo el país; en la cordillera y el oeste puede proponer PVGIS-ERA5. No la cambies.'],
    ['5', 'Tecnología FV', '<b>Silicio cristalino (2025)</b>. Ojo: la que viene marcada es la original.'],
    ['6', 'Potencia FV pico instalada [kWp]', '<b>1</b>. La herramienta multiplica por los kWp de cada superficie; si pusiste la potencia total, igual lo divide bien.'],
    ['7', 'Pérdidas sistema [%]', 'El valor de los criterios del paso 2: <b>14</b>. Si no coincide, la tarjeta avisa.'],
    ['8', 'Posición de montaje', '<b>Montaje libre</b>, no <i>Sobre el tejado / integrado en el edificio</i>: la herramienta ya descuenta el 2 % de calor en techo inclinado. Si lo bajás integrado, lo toma sin ese descuento.'],
    ['9', 'Inclinación [°]', 'La de la tarjeta de la superficie. <i>Optimizar inclinación</i> sin tildar.'],
    ['10', 'Azimut [°]', 'El de la tarjeta, tal cual: la herramienta usa el mismo número que PVGIS (sur 0, este −90, oeste 90, norte 180 o −180). Sin optimizar.'],
    ['11', 'Precio electricidad FV', 'Sin tildar.'],
    ['12', 'Descarga', 'El botón <b>json</b> de abajo de todo; no hace falta <i>Visualizar resultados</i>. Arrastrá el archivo a la tarjeta de su superficie: si es de otra inclinación o azimut, no se carga, y si las pérdidas o las sombras no son las del proyecto, la tarjeta avisa.'],
]
PAGES.append(page(12, 'Paso 5 · El archivo desde la web de PVGIS', 'El botón <i>Descargar archivo de PVGIS</i> de cada tarjeta ya arma el pedido completo. Si preferís bajarlo desde la web de PVGIS, estos son los campos y qué poner en cada uno.', f'''
{PVW_FORM}
{table(['', 'Campo de PVGIS', 'Qué poner'], PV_ROWS, widths=['5%', '27%', '68%'], cls='sm')}
{co('<b>R · Relieve:</b> el botón <i>json</i> de arriba, al lado de <i>Horizonte calculado</i>, baja el relieve del terreno, no la generación. Ese archivo va en la tarjeta <i>Relieve del terreno</i> del paso 4.', 'gray')}
'''))

# ---------------------------------------------------------------- página 10
sx = json.load(open(IMG / 'strings_ejemplo.json'))
err_rows = [
    ['Voc en frío supera el límite', 'El string es muy largo para la mañana más fría', 'Error'],
    ['Vmp en calor queda bajo el mínimo MPPT', 'El string es muy corto para el verano', 'Error'],
    ['Fuera del rango de plena potencia', 'El equipo funciona, pero no entrega toda su potencia', 'Aviso'],
    ['Se recorta en las horas pico · Recorte estimado: X %', 'Más corriente o potencia de la que admite la entrada o el equipo; ya está descontado de la generación', 'Aviso'],
    ['Isc supera el máximo', 'El cortocircuito del panel o de los strings en paralelo supera lo que admite la entrada', 'Error'],
    ['Hace falta una caja combinadora', 'Varios strings en paralelo por entrada (línea C&amp;I)', 'Información'],
    ['Comparte el MPPT con…', 'Strings de dos superficies en paralelo en la misma entrada', 'Aviso'],
    ['Hacen falta N entradas MPPT', 'Hay más superficies o strings que entradas disponibles', 'Error'],
    ['Supera la potencia FV máxima', 'Hay más paneles de los que admite el equipo', 'Error'],
    ['N paneles quedan sin conectar', 'La cantidad cargada a mano no entra en el equipo o no arma strings completos', 'Error'],
    ['Queda sin paneles', 'El equipo ya se completó con las superficies que más generan', 'Aviso'],
    ['Mira al sur… genera un X % menos', 'Esa superficie rinde menos que las que miran al norte', 'Aviso'],
]
PAGES.append(page(13, 'Paso 6 · Strings por MPPT', 'La herramienta propone cuántos paneles van por string y en qué entrada, y verifica tensión, corriente y potencia contra la ficha del equipo. Un aviso se puede entregar si está explicado; un error no.', f'''
<div class="side"><div>{shot('p6_strings', 'full')}</div>
{items([
    (1, '<b>Rango por string.</b> Tensión de un panel en frío y en calor, y entre cuántos paneles puede ir cada string.'),
    (2, '<b>Avisos y errores.</b> Cada uno dice qué pasa y en qué superficie.'),
    (3, '<b>Asignación de entradas.</b> Qué superficie va a cada MPPT, con la tensión en frío, la tensión en calor y la potencia.'),
], cols=1)}</div>
{calc('Cómo calcula', [
    'Tensión en frío de un panel = Voc × (1 + coeficiente × (temperatura mínima − 25)). Con −0,27 %/°C y −5 °C, un panel de 49,6 V llega a 53,6 V.',
    'El string no puede pasar la tensión máxima del equipo en frío ni bajar del mínimo MPPT en calor: de ahí sale el rango por string.',
    'Cada superficie va a sus propias entradas. Si un MPPT queda con lugar, puede sumar en paralelo strings de otra superficie del mismo largo, y lo avisa.',
    'Strings de distinto largo solo en entradas distintas (14 en un MPPT y 13 en otro).',
    'Elige el armado que más potencia aprovecha sin pasar los límites; si cuesta menos del 3 %, el que queda en plena potencia. En la línea C&amp;I pone en paralelo lo que admite cada entrada.',
    '<b>Cadenas:</b> a igual potencia, el largo que entra en las filas sin vuelta en U; en automático resigna hasta un 5 % de paneles (paso 2).',
    'Con más paneles que potencia del equipo, descuenta el <b>recorte</b> de las horas pico (1 % con 25 % de sobredimensión, 16 % con el doble).',
])}
{table(['Si ves esto', 'Qué significa', 'Nivel'], err_rows, ['36%', '50%', '14%'], 'small')}
'''))

# ---------------------------------------------------------------- página 11
PAGES.append(page(14, 'Paso 7 · Informe y datos para el cotizador', 'El informe tiene dos hojas A4 para el cliente con la estética BLUETTI, y una tercera con el anexo para el instalador. La vista previa es lo que se imprime.', f'''
<div class="two rep">
<div>{shot('p7_pag1', 'pagecap')}</div>
<div>{shot('p7_pag2', 'pagecap')}</div>
</div>
{items([
    (1, '<b>Distribuidor oficial.</b> Clic en el texto para cambiarlo, por ejemplo por <i>Instalador autorizado</i>.'),
    (2, '<b>Logo.</b> Clic para poner el tuyo; clic derecho o <i>Logo original</i> para volver al de Naval Motor.'),
    (3, '<b>Distribución de paneles.</b> La imagen con los dibujos, el norte y la escala.'),
    (4, '<b>Pie de página.</b> Empresa y web. Lo que cambies en una hoja se copia a la otra.'),
    (5, '<b>Asesor.</b> Nombre, teléfono y email. Lo que está entre corchetes falta completar.'),
], cols=2)}
<p>La hoja 1 resume el proyecto, la potencia, la generación anual, cada superficie y la generación mes a mes. La hoja 2 trae sol y sombras, la conexión eléctrica, la verificación, la nota de diseño preliminar y el lugar para la firma y la matrícula del instalador. La hoja 3 es el anexo para el instalador (página 15); se saca destildando <i>Incluir anexo para el instalador</i>. El texto del distribuidor, el logo y el pie quedan guardados en el navegador para los proyectos siguientes.</p>
{calc('Para imprimir o guardar en PDF', [
    '<i>Imprimir o guardar PDF</i>, y en el diálogo elegí <i>Guardar como PDF</i>.',
    'Tamaño A4, márgenes <i>Ninguno</i> y <i>Gráficos de fondo</i> activado. Sin los gráficos de fondo se pierden los colores.',
    f'<i>Descargar datos para cotizador</i> baja el {code(".json")} con equipo, paneles, kWp, generación mensual, superficies y strings.',
])}
{co('<b>Cómo lo ve el cliente:</b> dos hojas con su techo, los paneles dibujados, cuánto va a generar cada mes y la verificación técnica. Si quedó algún error, la herramienta lo avisa arriba de la vista previa: no lo entregues así.', 'amber')}
'''))

# ---------------------------------------------------------------- página 13 (nueva en 1.4)
PAGES.append(page(15, 'Paso 7 · Anexo para el instalador', 'Una hoja más para quien arma la obra: qué string va a cada entrada, cómo se protege y cuánto pesa.', f'''
<div class="side an"><div>{shot('p7_pag3', 'pagecap')}</div>
{items([
    (1, '<b>Plano de strings.</b> Cada string con su número y su recorrido: punto blanco donde empieza, oscuro donde termina; en rojo punteado, las extensiones (saltos y vueltas en U).'),
    (2, '<b>Unifilar simplificado.</b> Strings, caja con fusibles si hace falta, seccionador DC, descargador DC, entradas MPPT de cada equipo y protección CA.'),
    (3, '<b>Protecciones de referencia.</b> Fusible por string, seccionador y descargador DC de cada entrada. Las entradas con el mismo armado van en una fila.'),
    (4, '<b>Peso sobre el techo.</b> Por superficie: paneles y paneles con estructura, en kg por m².'),
], cols=1)}</div>
{calc('Cómo calcula las protecciones', [
    '<b>Fusible por string</b> (gPV, en positivo y negativo): hace falta con 3 o más strings en paralelo en una entrada, salvo que el fusible máximo en serie del panel aguante la corriente de los demás. Se elige el tamaño normal que sigue a 1,5 veces la Isc.',
    '<b>Seccionador DC:</b> tensión mayor que la Voc en frío del string más largo y corriente de 1,25 veces la Isc de la entrada.',
    '<b>Descargador DC:</b> tipo 2, con tensión de trabajo mayor que la Voc en frío.',
    '<b>Extensiones:</b> cada salto o vuelta en U suma su largo más 1 m de cable. La caída de tensión se calcula con 4 mm² y tiene que quedar debajo del 1 %. En una vuelta en U, el cable del otro polo va por el mismo camino para no formar un lazo.',
    '<b>Peso:</b> el de la ficha del panel o 12,5 kg por m² si no se cargó. La estructura suma unos 3 kg por m² en techo inclinado; en techo plano con lastre, 25 a 40 kg por m².',
])}
{co('<b>Son referencias, no un proyecto eléctrico.</b> El instalador calcula cables, protecciones y puesta a tierra según la reglamentación AEA 90364-7-712, y la estructura y su fijación las verifica un calculista.', 'amber')}
'''))

# ---------------------------------------------------------------- página 12
chk = [
    'Coordenadas verificadas con <i>ver en Google Maps</i>.', 'Ficha real del panel cargada (sin el aviso de valores de ejemplo).',
    'Equipo, cantidad en paralelo y conexión elegidos.', 'Escala marcada y comprobada con una segunda medida conocida.',
    'Norte correcto: imagen enderezada o flecha del plano marcada.', 'Cada superficie dibujada, con el alero o la cumbrera marcados en techos inclinados.',
    'Inclinación real de cada techo (o anotado que se confirma en obra).', '<i>Paneles a instalar</i> con la cantidad que se va a instalar, sin paneles sin conectar.',
    'Obstáculos del techo marcados (tanques, equipos de aire, claraboyas) y obstáculos cercanos con la altura sobre los paneles.', 'PVGIS cargado en todas las superficies y ninguna <i>Desactualizada</i>.',
    'Temperatura mínima del lugar cargada, no la provisoria de −5 °C.', 'Strings sin errores; avisos revisados y explicables al cliente.',
    'En zonas de viento fuerte, retiro de 1 m o más y fijación a verificar.', 'Encabezado y pie del informe completos, nada entre corchetes.', f'Proyecto guardado en {code(".json")} y datos para el cotizador descargados.',
    'Informe generado en PDF, A4 y con gráficos de fondo.', 'Cliente avisado de que el diseño se confirma con el relevamiento en obra.',
]
chk_html = ''.join(f'<div class="ck"><span class="bx"></span><div>{c}</div></div>' for c in chk)
PAGES.append(page(16, 'Lista de control', 'Lo que hay que revisar antes de mandarle el informe al cliente o pasar los datos al cotizador.', f'''
<h3>Antes de entregar</h3>
<div class="cks">{chk_html}</div>
<h3>Del diseño a la obra</h3>
{table(['Dato del diseño', 'Qué se confirma en el relevamiento'], [
    ['Medidas de cada superficie', 'Que la escala de la imagen haya sido correcta y que no haya claraboyas, chimeneas, tanques o bordes que achiquen el área útil.'],
    ['Inclinación y orientación', 'La pendiente real con inclinómetro y la orientación con brújula o el plano de mensura.'],
    ['Estructura', 'Que el techo soporte el peso de la tabla del anexo, y el tipo de fijación según la chapa, la losa o la teja.'],
    ['Sombras', 'Árboles que crecieron, edificios nuevos o en construcción y antenas que no se ven en la imagen.'],
    ['Strings y equipo', 'El panel que se compra al final: si cambia de modelo, hay que cargar su ficha y revisar el armado.'],
], ['30%', '70%'])}
{co('<b>Los números son estimaciones.</b> PVGIS da un año típico: un año puede generar algo más o algo menos según el clima. Cuanto mejores sean los datos (coordenadas exactas, inclinación medida, obstáculos reales), más confiable es el diseño.')}
{co('<b>Responsabilidad:</b> el instalador es responsable del diseño final y de que la instalación cumpla la reglamentación vigente. La herramienta no reemplaza el cálculo de cables, protecciones ni la puesta a tierra.', 'amber')}
'''))

# ---------------------------------------------------------------- página 13
faq = [
    ['«No entiendo esas coordenadas»', 'El formato no se reconoce', f'Pegalas como las da Google Maps: {code("-34.5275, -58.4740")}'],
    ['«Marcá la escala de la imagen para poder medir»', 'Falta la escala', '<i>1 · Escala</i> y una distancia conocida'],
    ['«El dibujo se cruza a sí mismo»', 'Dos lados del dibujo se cruzan', 'Arrastrá los vértices o <i>Borrar dibujo</i> y dibujá de nuevo'],
    ['La superficie dice <i>No coincide</i>', 'Tiene cargado el archivo de otra superficie (otra inclinación u orientación)', 'Bajá el archivo con el botón de esa superficie y cargalo en su tarjeta'],
    ['Las filas no siguen el techo', 'Techo inclinado dibujado sin cumbrera y con la orientación mal cargada', 'Marcá el alero o la cumbrera, o usá <i>Usar la orientación del dibujo</i>'],
    ['La superficie dice <i>Desactualizada</i>', 'Cambiaste inclinación, orientación, pérdidas u obstáculos después de cargar PVGIS, o el dato es del modelo anterior', 'Descargá de nuevo y cargá el archivo nuevo'],
    ['«… no coinciden con ninguna superficie»', 'El archivo es de otra inclinación u orientación', 'Arrastralo sobre la tarjeta de su superficie o descargalo de nuevo'],
    ['«Ojo: … es de otra ubicación»', 'El archivo se bajó con otras coordenadas', 'Descargalo de nuevo desde el botón de la superficie'],
    ['«Temperatura mínima provisoria de −5 °C»', 'Falta la temperatura del lugar', 'Descargá el año típico o cargala a mano; en la Patagonia o en altura puede ser mucho menor'],
    ['«N paneles quedan sin conectar»', 'La cantidad escrita a mano no entra en el equipo', 'Elegí una cantidad de la lista, <i>Volver al máximo</i> o un equipo más en paralelo'],
    ['«Queda sin paneles»', 'El equipo se completó con las superficies que más generan', 'Sumá un equipo en paralelo o subí esa superficie en la lista'],
    ['«Hacen falta N entradas MPPT»', 'Más superficies o strings que entradas', 'Sumá un equipo en paralelo o juntá superficies con la misma orientación'],
    ['La lista dice «N con vuelta en U»', 'Los strings son más largos que las filas', 'Elegí una cantidad con «cadenas rectas» o subí el % de vueltas en U del paso 2'],
    ['«Zona de vientos fuertes…»', 'El proyecto está en la Patagonia', '<i>Usar retiro de 1 m</i> y pedir la verificación de la fijación'],
    ['«El proyecto es muy pesado para guardarlo como borrador»', 'La imagen ocupa más de lo que guarda el navegador', f'Usá <i>Guardar</i>: el {code(".json")} no tiene ese límite'],
    ['«No se pudo cargar el lector de PDF»', 'Sin conexión a internet', 'Conectate o exportá el plano como imagen'],
    ['El archivo de PVGIS no aparece', 'Quedó en Descargas o en la barra del navegador', 'Arrastralo desde la barra de descargas o buscalo en Descargas'],
    ['«El ES215 no tiene entrada fotovoltaica»', 'El equipo es de acople en CA', 'Los paneles van con un inversor de red aparte'],
]
PAGES.append(page(17, 'Errores comunes y consejos', 'Qué significa cada aviso de la herramienta y cómo resolverlo.', f'''
{table(['Si ves esto', 'Qué significa', 'Qué hacer'], faq, ['34%', '33%', '33%'], 'small faq')}
<div class="two">
{co('<b>Una superficie por orientación:</b> en un techo a dos aguas usá <i>Cumbrera</i>; en uno de cuatro aguas, dibujá cada faldón aparte. Cada superficie va a sus propias entradas MPPT, salvo que comparta una con lugar libre.')}
{co('<b>Probá variantes:</b> guardá el proyecto, cambiá el equipo o la cantidad en paralelo y compará. Con <i>Abrir</i> volvés a la versión anterior.')}
</div>
'''))

CSS = '''
''' + FONTS + '''
:root{--acc:#0e95cc;--ink:#1d2a33;--mut:#55616b;--line:#c3ced6;--soft:#eaf6fb;--red:#e5322d;--amber:#9a6a00;--amber-s:#fff4d6}
*{box-sizing:border-box}
html,body{margin:0;background:#d9e1e7}
body{font:400 12.6px/1.5 'Barlow',sans-serif;color:var(--ink)}
.page{width:794px;height:1123px;background:#fff;position:relative;overflow:hidden;margin:0 auto 20px;page-break-after:always;break-after:page}
.ph{height:74px;border-bottom:4px solid var(--acc);display:flex;align-items:center;padding:0 38px}
.ph .lg{height:24px;width:auto}
.pgn{position:absolute;right:38px;top:0;width:66px;height:74px;background:var(--acc);display:flex;flex-direction:column;align-items:center;justify-content:center;color:var(--ink)}
.pgn small{font:700 9.5px 'Barlow',sans-serif;letter-spacing:2px}
.pgn b{font:800 30px/1 'Saira Semi Condensed',sans-serif}
.bd{padding:22px 38px 0}
.ft{position:absolute;left:38px;right:38px;bottom:0;height:40px;border-top:2px solid var(--acc);display:flex;align-items:center;justify-content:space-between;font:600 10.5px 'Barlow',sans-serif}
.kicker{font:700 10.5px 'Barlow',sans-serif;letter-spacing:3px;text-transform:uppercase;color:var(--acc);margin-top:6px}
h1{font:800 46px/1.05 'Saira Semi Condensed',sans-serif;text-transform:uppercase;margin:10px 0 10px;letter-spacing:.3px}
.lead1{font-size:15.5px;color:var(--mut);margin:0 0 14px}
h2{font:800 25px/1.1 'Saira Semi Condensed',sans-serif;text-transform:uppercase;margin:2px 0 6px;letter-spacing:.3px}
.lead{font-style:italic;color:var(--mut);font-size:13.5px;margin:0 0 12px}
h3{font:700 16px 'Barlow',sans-serif;color:var(--acc);margin:14px 0 6px}
p{margin:0 0 8px}
code{font:700 11.5px 'DejaVu Sans Mono',ui-monospace,monospace;background:#eef3f7;border-radius:3px;padding:1px 5px}
.steps{display:flex;flex-direction:column;gap:6px;margin:8px 0 12px}
.step{display:flex;gap:12px;align-items:flex-start;border:1px solid var(--line);border-radius:7px;padding:7px 12px}
.sn{flex:0 0 22px;height:22px;border-radius:50%;background:var(--acc);color:var(--ink);font:700 12px 'Barlow';display:flex;align-items:center;justify-content:center;margin-top:1px}
.co{background:var(--soft);border-left:4px solid var(--acc);border-radius:0 6px 6px 0;padding:9px 14px;margin:10px 0}
.co.gray{background:#f1f5f8;border-left-color:#8a98a3}
.co.amber{background:var(--amber-s);border-left-color:var(--amber)}
.toc{display:grid;grid-template-columns:1fr 1fr;column-gap:24px}
.tc{display:flex;gap:14px;border-bottom:1px solid var(--line);padding:6px 0}
.tc b{color:var(--acc);width:18px}
.shot{position:relative;margin:4px 0 10px 10px;border:1px solid var(--line);border-radius:6px;background:#fff}
.shot img{display:block;width:100%;border-radius:6px}
.shot.full{margin-right:0}
.crop{position:relative;overflow:hidden;width:100%;border-radius:6px}
.crop img{position:absolute;left:0;width:100%}
.mk{position:absolute;transform:translate(-50%,-50%);width:19px;height:19px;border-radius:50%;background:var(--red);color:#fff;font:700 11px/19px 'Barlow',sans-serif;text-align:center;box-shadow:0 0 0 2px #fff;z-index:2}
.its{display:grid;gap:5px 18px;margin:4px 0 8px}
.its.c2{grid-template-columns:1fr 1fr}
.its.c3{grid-template-columns:1fr 1fr 1fr}
.it{display:flex;gap:8px;align-items:flex-start}
.nb{flex:0 0 19px;height:19px;border-radius:50%;background:var(--red);color:#fff;font:700 11px/19px 'Barlow',sans-serif;text-align:center;margin-top:1px}
.calc{border:1px solid var(--line);border-radius:8px;padding:8px 16px 6px;margin:10px 0}
.calc h4{margin:0 0 4px;font:700 14px 'Barlow',sans-serif;color:var(--acc)}
.calc ol,.calc ul{margin:0;padding-left:18px}
.calc li{margin:0 0 3px}
.tb{width:100%;border-collapse:collapse;margin:6px 0 8px;table-layout:fixed}
.tb th{background:var(--acc);color:#fff;font:700 9.5px 'Barlow',sans-serif;letter-spacing:1px;text-transform:uppercase;text-align:left;padding:6px 7px}
.tb td{border-bottom:1px solid var(--line);padding:5px 7px;vertical-align:top}
.tb.small{font-size:11.2px;line-height:1.35}
.tb.faq td{padding:4.5px 7px}
.dots{margin:4px 0 8px;padding-left:18px}
.dots li{margin:0 0 4px}
.dots.small{font-size:11.6px}
.two{display:grid;grid-template-columns:1fr 1fr;gap:14px;align-items:start}
.two .co{margin:6px 0}
.side{display:grid;grid-template-columns:56% 1fr;gap:14px;align-items:center}
.pvw{position:relative;border:1px solid #c9d3da;border-radius:6px;font:11px/1.3 'Barlow',sans-serif;color:#22313b;margin:4px 0 10px;background:#fff}
.pvw .mk{transform:none}
.pvw-hd{background:#0f4c92;color:#fff;font-weight:700;padding:5px 10px;border-radius:5px 5px 0 0}
.pvw-hd span{font-weight:400;opacity:.8;margin-left:8px;font-size:10px}
.pvw-bd{display:grid;grid-template-columns:32% 1fr;gap:16px;padding:10px 12px}
.pvw-map{position:relative;border-radius:4px;background:linear-gradient(135deg,#dfe9d6 0%,#cfe0e9 55%,#b9d3e3 100%);min-height:205px}
.pvw-pin{position:absolute;left:44%;top:38%;width:16px;height:16px;border-radius:50% 50% 50% 0;transform:rotate(-45deg);background:#1f73c8;box-shadow:0 0 0 2px #fff}
.pvw-ll{position:absolute;left:6px;right:6px;bottom:6px;background:#fff;border-radius:3px;padding:4px 6px;display:flex;gap:5px;align-items:center;font-size:10px}
.pvw-ll i{font-style:normal;border:1px solid #c9d3da;padding:1px 4px;border-radius:2px}
.pvw u{text-decoration:none;background:#1f73c8;color:#fff;padding:2px 7px;border-radius:3px;font-size:10px;font-weight:600}
.pvw u.on{background:#0aa3d8;box-shadow:0 0 0 2px #e74c3c}
.pvw-fm>div{position:relative}
.pvw-hz{border-bottom:1px solid #e3e9ed;padding:0 0 6px 14px;margin-bottom:6px}
.pvw-hz div{display:flex;align-items:center;gap:5px;margin-top:3px}
.pvw .pck{display:inline-block;width:10px;height:10px;border:1px solid #8a99a5;border-radius:2px;vertical-align:-1px;margin-right:4px;background:#fff}
.pvw .pck.on{background:#1f73c8;border-color:#1f73c8;box-shadow:inset 0 0 0 2px #fff}
.pvw-tb{display:flex;flex-wrap:wrap;gap:4px;padding:0 0 6px 14px;margin-bottom:4px}
.pvw-tb span:not(.mk){font-size:9px;font-weight:700;color:#1f73c8;border:1px solid #d6e2ea;border-radius:3px;padding:2px 5px}
.pvw-tb span.on:not(.mk){background:#e8731a;color:#fff;border-color:#e8731a}
.pvw-tb .mk,.pvw-rw .mk,.pvw-hz .mk{position:absolute}
.pvw-rw{display:flex;align-items:center;gap:8px;padding:3px 0 3px 14px;border-bottom:1px dotted #e3e9ed}
.pvw-rw em{font-style:normal;margin-left:auto;min-width:128px;border:1px solid #c9d3da;border-radius:3px;padding:2px 6px;text-align:right;background:#fbfcfd}
.pvw-rw em.sel{text-align:left}.pvw-rw em.sel:after{content:' ▾';color:#8a99a5;float:right}
.pvw-op{font-size:10px;color:#55616b;min-width:160px;display:flex;align-items:center}
.pvw-rw>span:not(.mk){display:flex;align-items:center}
.pvw-sb{font-weight:700;padding:5px 0 2px 14px}
.pvw-ft{position:relative;display:flex;gap:8px;justify-content:flex-end;padding:8px 22px 8px 10px;border-top:1px solid #e3e9ed}
.pvw-ft u:first-child{margin-right:auto;margin-left:36%}
.tb.sm td,.tb.sm th{padding:3px 6px;font-size:10.5px;line-height:1.3}
.side.an{grid-template-columns:48% 1fr;align-items:start}
.rep .shot{margin:0 0 8px 10px}
.cks{display:grid;grid-template-columns:1fr 1fr;gap:6px 22px;margin:4px 0 10px}
.ck{display:flex;gap:9px;align-items:flex-start}
.bx{flex:0 0 13px;height:13px;border:1.5px solid var(--ink);border-radius:2px;margin-top:3px}
@page{size:A4;margin:0}
@media print{html,body{background:#fff}.page{margin:0;box-shadow:none}*{-webkit-print-color-adjust:exact;print-color-adjust:exact}}
'''

html = f'''<!DOCTYPE html><html lang="es"><head><meta charset="utf-8"><title>Manual del diseño FV BLUETTI {VERSION_MANUAL}</title><style>{CSS}</style></head><body>{''.join(PAGES)}</body></html>'''
out_html = M / 'manual.html'
out_html.write_text(html, encoding='utf-8')
pdf_name = f'Manual del Diseño FV Bluetti {VERSION_MANUAL}.pdf'

async def to_pdf():
    from playwright.async_api import async_playwright
    async with async_playwright() as p:
        b = await p.chromium.launch(); pg = await b.new_page(viewport={'width': 900, 'height': 1200})
        await pg.goto(out_html.as_uri()); await pg.wait_for_timeout(600)
        over = await pg.evaluate("""[...document.querySelectorAll('.page')].map((p,i)=>{const bd=p.querySelector('.bd'),ft=p.querySelector('.ft');let mx=0;bd.querySelectorAll('*').forEach(e=>{const r=e.getBoundingClientRect();if(r.height)mx=Math.max(mx,r.bottom)});return [i+1,Math.round(ft.getBoundingClientRect().top-mx)]})""")
        print('espacio libre por página (px):', over)
        await pg.emulate_media(media='print')
        await pg.pdf(path=str(M / pdf_name), format='A4', print_background=True, margin={'top': '0', 'bottom': '0', 'left': '0', 'right': '0'})
        await b.close()
    return over
over = asyncio.run(to_pdf())
print(M / pdf_name, 'herramienta', VERSION_HERRAMIENTA)
bad = [o for o in over if o[1] < 6]
if bad: print('PÁGINAS QUE NO ENTRAN:', bad); sys.exit(1)
