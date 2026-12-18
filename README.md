# Diseño fotovoltaico BLUETTI

Herramienta de Naval Motor para hacer un diseño fotovoltaico preliminar con equipos BLUETTI: EP760, EP2000, HV6K y HV10K para residencial, y ES60, ES125, ES125X y ES215 para comercios e industrias. Es un solo archivo HTML que funciona en el navegador, sin servidor.

## Qué hace

1. **Proyecto:** cliente, dirección y coordenadas copiadas de Google Maps.
2. **Panel y equipo:** ficha del panel, equipo BLUETTI, cantidad de equipos en paralelo y criterios de diseño. Cada equipo tiene sus límites de MPPT, tensión, corriente, potencia y paralelo tomados de su ficha, con la fuente a la vista.
3. **Superficies:** cuántos paneles entran en cada techo o terreno y cuántos admite el equipo. Se puede medir sobre una captura de Google Earth o Google Maps, o sobre el plano del proyecto en imagen o PDF: se marca la escala y el norte, se dibuja la superficie y se marca el alero, o la cumbrera si el techo es a dos aguas (queda una superficie por agua, cada una con sus strings). En techo inclinado las filas van paralelas a la cumbrera o, sin cumbrera ni alero, al borde del techo que mira hacia la orientación cargada. Cada string se arma en una fila completa (cadena continua), aunque tenga que saltar un pasillo o un obstáculo con una extensión; la vuelta en U a la fila de al lado se usa solo si el string es más largo que la fila, y en automático se resigna hasta un 5 % de paneles (criterio editable) para evitarla. Las filas se eligen lejos de los obstáculos del techo, sobre todo del lado de su sombra. Cada superficie con strings permite elegir desde dónde se arman (lejos de obstáculos, alero o cumbrera; frente o fondo en techo plano) y de qué lado van las vueltas en U; en la imagen, «Bloquear lugar» deja libre un lugar de panel y «Mover string» fija dónde empieza un string (los demás se reacomodan; «Volver a automático» lo deshace). La parte eléctrica no cambia. Respeta retiros, separación entre paneles, pasillos de mantenimiento, bloques a lo largo de la fila y un despeje alrededor de los obstáculos marcados en el techo (tanques, equipos de aire, claraboyas). Muestra el peso sobre el techo y, en la Patagonia, avisa por vientos fuertes y sugiere un retiro de 1 m. En «Paneles a instalar» se elige lo que se va a instalar: el máximo que admite el equipo (automático, repartido entre las superficies que más generan) o una cantidad menor de una lista que solo trae las que arman strings completos; el dibujo, los strings y el informe siguen esa cantidad. El dibujo muestra cada panel con el color de su MPPT. Sin imagen, también se pueden cargar las medidas a mano.
4. **Sombras:** obstáculos, trayectoria del sol y horas de sol tapadas por mes. El relieve del terreno se baja de PVGIS y se suma a los obstáculos.
5. **Generación:** datos de PVGIS 5.3 para 1 kWp, por superficie, y temperatura mínima del año típico. Un archivo por superficie, en montaje libre; en techo inclinado descuenta un 2 % (editable) por el calor de los paneles sobre el techo, y el recorte del equipo cuando hay más paneles que potencia. Un archivo de otra inclinación u orientación no se carga, y si ya estaba cargado se marca «No coincide».
6. **Strings:** paneles por string y asignación de MPPT, con verificación de tensión, corriente y potencia. Admite largos distintos en MPPT distintos, strings de dos superficies en paralelo en un MPPT con lugar y paneles bifaciales.
7. **Informe:** dos hojas A4 para el cliente y un anexo para el instalador (plano de strings numerados, unifilar simplificado, protecciones de referencia y peso), para imprimir o guardar en PDF, con el texto de distribuidor, el logo y los pies de página editables.

El proyecto se guarda en un archivo `.json` y se puede volver a abrir. El botón «Datos para cotizador» baja otro `.json` con lo que necesita el cotizador.

## Archivos

| Carpeta | Contenido |
|---|---|
| `dist/diseno-fv-bluetti.html` | La herramienta lista para usar o subir al sitio. |
| `server/pvgis.php` | Puente opcional con PVGIS para que el cálculo sea automático. |
| `src/` | Código fuente: `app.html` y `plano.js` (medición sobre imagen o plano). |
| `assets/` | Tipografías Barlow y Saira Semi Condensed, logo BLUETTI y logo Naval Motor. |
| `build.py` | Arma `dist/` a partir de `src/` y `assets/`. |
| `test/` | Pruebas con Playwright y datos de ejemplo. |

## Manual del instalador

`docs/manual/Manual del Diseño FV Bluetti 1.4.pdf` explica cada paso para los instaladores, con la misma estética que el manual del cotizador. Para regenerarlo después de cambiar la herramienta:

```
python3 docs/manual/capturas.py       # capturas de la herramienta con un proyecto de ejemplo
python3 docs/manual/build_manual.py   # arma manual.html y el PDF; avisa si alguna página no entra en A4
```

La imagen aérea del ejemplo es sintética (`docs/manual/ejemplo_imagen.py`) y los valores de generación de las capturas son de ejemplo.

## Publicar en navalmotor.com

Subir `dist/diseno-fv-bluetti.html` a una carpeta del sitio.

Para que PVGIS se calcule solo, subir también `server/pvgis.php` **a la misma carpeta**. La herramienta lo detecta y muestra «Calcular con PVGIS». Si no está, sigue funcionando con la descarga de archivos de PVGIS.

Requisitos del puente: PHP 7.4 o superior con salida a internet por HTTPS (cURL o `allow_url_fopen`). Solo acepta las dos consultas que usa la herramienta, guarda las respuestas 30 días y limita a 300 consultas nuevas por día y por IP.

Hace falta el puente porque PVGIS no acepta consultas hechas desde una página web; sí las acepta desde un servidor.

## Cómo se publica cada versión

Cada cambio de la herramienta sale junto con su manual, con los dos números de versión subidos 0,1:

1. Subir `VERSION` en `src/app.html` y `VERSION_MANUAL` en `docs/manual/build_manual.py`.
2. `python3 build.py`, `python3 docs/manual/capturas.py` y `python3 docs/manual/build_manual.py`.
3. Botón «Manual Diseño FV» de la barra: abre el PDF del manual en Drive con el enlace de `manual_url.txt` (Pablo lo pasó el 17/12/2026). Si se sube un manual nuevo, hay que actualizar ese enlace antes de armar la herramienta.
4. Subir los dos archivos a Drive, en `Distribuidores Bluetti / Cotizador + Diseño FV / Diseño FV` (id de la carpeta `1N5XE-NOCu0EASa1AzZw1RwZ00087atq_`): `Diseño FV Bluetti X.Y.html` y `Manual del Diseño FV Bluetti X.Y.pdf`. Después, mandar a la papelera las versiones anteriores de los dos, para que en la carpeta queden solo las últimas (regla de Pablo, 16/12/2026).
5. Commit y push a este repositorio.

Numeración (regla de Pablo, 15/12/2026, para todos los documentos): después de x.9 sigue (x+1).0, nunca x.10. Versiones publicadas: herramienta 2.5 y manual 2.1. Antes: 2.4 y 2.0; 2.3 y 1.9; 2.2 y 1.8; 2.1 y 1.7; 2.0 y 1.6; 1.10 (que con esta regla hubiera sido la 2.0) y 1.5; 1.9 y 1.4; 1.8 y 1.3; 1.7 y 1.2; 1.6 y 1.1; 1.5, que en el código figuraba como 0.5, y 1.0. La que se publicó como 1.11 se renumeró como 2.0. La próxima es herramienta 2.6 y manual 2.2.

## Pendientes

Críticas de instalador del 11/12/2026, respondidas por Pablo el 14/12/2026 (preguntas D1 a D16 en el doc «Pendientes y preguntas»):

- Hechas en la 1.9: obstáculos en el techo con despeje (1), bifaciales (2), largos distintos y MPPT compartido (3), protecciones de referencia en el anexo (4), peso (6), aviso de viento (7), recorte del equipo (9), strings numerados y unifilar (12), ES125X con el dato del manual (14), promedio de montajes en PVGIS (15) y relieve sumado a los obstáculos (16).
- Explicadas, a decidir: cables, sección y caída de tensión (5); sombras por fila (13).
- Quedan como están: mesas en techo plano (8), pendiente baja (10), catálogo de paneles compartido (11).
- BLUETTI: falta el cortocircuito máximo del ES60 y del HV6K. Actualizar la ficha del ES125X con los datos del manual.

Consultas del 15/12/2026: en la 1.10 se hicieron las filas alineadas al techo (A), un solo archivo de PVGIS con descuento por calor (B) y el rechazo de archivos que no coinciden (C); el pie del informe ya no muestra el recuadro amarillo del asesor. Los «Datos para cotizador» quedan: se van a usar cuando se integren las dos herramientas.

En la 2.0 (publicada primero como 1.11) la orientación de las superficies se carga y se muestra como el azimut de PVGIS (0 = sur, −90 = este, 90 = oeste, ±180 = norte); los proyectos guardan el rumbo como antes, así que los viejos abren igual. El manual 1.6 suma una página con los campos de la web de PVGIS y qué poner en cada uno. La tarjeta de cada superficie avisa si el archivo usa otras pérdidas o no incluye los obstáculos. La dirección de los obstáculos sigue en grados de brújula.

## Modificar

Editar `src/app.html` o `src/plano.js` y volver a armar:

```
python3 build.py
```

## Probar

```
pip install playwright && playwright install chromium
npm pack pdfjs-dist@4.10.38 && tar xzf pdfjs-dist-4.10.38.tgz   # lector de PDF para la prueba sin internet
PDFJS_DIR=package/build python3 test/t_v02.py   # flujo completo: imagen, plano PDF, informe
python3 test/t_proxy.py                          # puente PHP con un PVGIS simulado (necesita php)
python3 test/t_mobile.py                         # vista en celular
python3 test/t_equipos.py                        # armado de strings de cada equipo
python3 test/t_dos_aguas.py ES60 2               # galpón a dos aguas: cumbrera, tope del equipo y reparto entre aguas
python3 test/t_galpon.py                         # galpón de un agua: pasillos, bloques y paneles limitados al equipo
python3 test/t_cantidad.py 60 51 85 ""          # paneles a instalar elegidos de la lista
python3 test/t_zona.py                           # obstáculos en el techo: despeje y borrar
python3 test/t_compartir.py                      # HV6K a dos aguas: un MPPT compartido
python3 test/t_alinear.py                        # filas alineadas a la cumbrera o al borde del techo
python3 test/t_pvgis_archivo.py                  # un archivo de PVGIS, calor sobre el techo y «No coincide»
python3 test/t_cadenas.py "" ES60 2 1            # cadenas continuas: strings por fila, saltos y vueltas en U
python3 test/t_editar_cadenas.py                 # desde dónde, lado de la U, bloquear lugar, mover string y volver a automático
```

`test/fixtures/pvgis_pvcalc_real.json` y `pvgis_tmy_real_trimmed.json` son respuestas reales de PVGIS 5.3 (Centro Común de Investigación de la Comisión Europea), usadas para verificar el lector. La imagen satelital y el plano de prueba son sintéticos.

## Fuentes de datos

- Radiación y generación: PVGIS 5.3, Centro Común de Investigación de la Comisión Europea, con el modelo de silicio cristalino 2025 (`pvtechchoice=crystSi2025`). Los datos cargados antes de la 1.8 quedan como «Desactualizada».
- Especificaciones de los equipos: fichas técnicas BLUETTI de cada modelo, folleto Soluciones C&I V3.0 (ES125), manuales del usuario HV6K, HV10K y ES125X, e informe de ensayo Intertek del ES125 (cortocircuito).
- ES125X: BLUETTI confirmó que el dato correcto es el del manual del usuario (la ficha V1.2 está desactualizada).
- Pendiente de confirmar con BLUETTI: el máximo de cortocircuito de HV6K y ES60, que sus documentos no informan.
- HV6K y HV10K: versión aislada de red (sin paralelo). La versión híbrida con HB500E tiene otros límites y no está cargada.
- Lector de PDF: pdf.js 4.10.38, cargado desde jsDelivr solo cuando se abre un plano en PDF.
