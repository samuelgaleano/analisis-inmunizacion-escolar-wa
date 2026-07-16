# -*- coding: utf-8 -*-
"""
Punto de entrada: informe en HTML
=================================

Convierte reports/informe_final.md en reports/informe_final.html.

El resultado es un **archivo único y autocontenido**: las figuras van embebidas
en base64 dentro del propio HTML, así que se abre con doble clic en cualquier
navegador, sin servidor, sin internet y sin dependencias. Se puede enviar por
correo o guardar en PDF desde el propio navegador (Ctrl+P), que es lo que hace
falta cuando el destinatario no programa.

El markdown es la única fuente del texto: este script no reescribe nada, solo
maqueta. Si el informe cambia, se vuelve a ejecutar.

Uso:
    python src/construir_informe.py

Autor: Samuel Galeano
"""

from __future__ import annotations

import base64
import re
import sys
from datetime import date
from pathlib import Path

import markdown
from markdown.extensions.toc import slugify_unicode

sys.path.insert(0, str(Path(__file__).resolve().parent))

from inmunizacion.config import FIG_DIR, INFORME_HTML, INFORME_MD  # noqa: E402

TITULO = "Exenciones de vacunación y cobertura de inmunización escolar"
SUBTITULO = "Estado de Washington · curso académico 2014-2015"
AUTOR = "Samuel Galeano"

# ---------------------------------------------------------------------------
# Hoja de estilo
#
# Misma paleta que las figuras, para que el documento y los gráficos se lean
# como una sola pieza. Incluye reglas de impresión: al guardar como PDF, la
# barra lateral desaparece y las figuras no se parten entre páginas.
# ---------------------------------------------------------------------------
CSS = """
:root {
  --surface: #fcfcfb;
  --surface-alt: #f4f3ef;
  --ink: #0b0b0b;
  --ink-2: #52514e;
  --muted: #898781;
  --line: #e1e0d9;
  --azul: #2a78d6;
  --azul-oscuro: #1c5cab;
  --rojo: #e34948;
  --ancho: 780px;
}

* { box-sizing: border-box; }

body {
  margin: 0;
  background: var(--surface);
  color: var(--ink);
  font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif;
  font-size: 17px;
  line-height: 1.65;
  -webkit-font-smoothing: antialiased;
}

.layout { display: flex; align-items: flex-start; }

/* --- Barra lateral de navegación --- */
.toc {
  position: sticky;
  top: 0;
  width: 260px;
  flex: 0 0 260px;
  height: 100vh;
  overflow-y: auto;
  padding: 2.4rem 1.2rem 2.4rem 1.8rem;
  border-right: 1px solid var(--line);
  background: var(--surface-alt);
  font-size: 13.5px;
  line-height: 1.45;
}
.toc-titulo {
  font-size: 11px;
  letter-spacing: .09em;
  text-transform: uppercase;
  color: var(--muted);
  font-weight: 700;
  margin-bottom: .9rem;
}
.toc ul { list-style: none; margin: 0; padding: 0; }
.toc li { margin: .12rem 0; }
.toc a {
  color: var(--ink-2);
  text-decoration: none;
  display: block;
  padding: .3rem .5rem;
  border-radius: 5px;
  border-left: 2px solid transparent;
}
.toc a:hover { background: #e9e8e2; color: var(--azul-oscuro); }
.toc .toc-h3 { padding-left: 1.15rem; font-size: 12.5px; color: var(--muted); }

/* --- Cuerpo --- */
main {
  flex: 1;
  min-width: 0;
  max-width: var(--ancho);
  margin: 0 auto;
  padding: 3.2rem 2.2rem 6rem;
}

/* --- Portada --- */
.portada {
  border-bottom: 3px solid var(--ink);
  padding-bottom: 1.6rem;
  margin-bottom: 2.6rem;
}
.portada .etiqueta {
  font-size: 11.5px;
  letter-spacing: .1em;
  text-transform: uppercase;
  color: var(--azul);
  font-weight: 700;
}
.portada h1 {
  font-size: 2.35rem;
  line-height: 1.15;
  margin: .5rem 0 .6rem;
  letter-spacing: -.02em;
  border: 0;
  padding: 0;
}
.portada .subtitulo { font-size: 1.1rem; color: var(--ink-2); margin: 0 0 1.1rem; }
.portada .meta { font-size: 14px; color: var(--muted); }
.portada .meta strong { color: var(--ink-2); }

/* --- Jerarquía --- */
h1, h2, h3, h4 { line-height: 1.25; letter-spacing: -.01em; }
h2 {
  font-size: 1.6rem;
  margin: 3.2rem 0 1rem;
  padding-bottom: .4rem;
  border-bottom: 1px solid var(--line);
}
h3 { font-size: 1.2rem; margin: 2.2rem 0 .7rem; color: var(--ink); }
p { margin: 0 0 1.05rem; }
strong { font-weight: 650; }
a { color: var(--azul-oscuro); text-decoration: none; border-bottom: 1px solid #c9d9f0; }
a:hover { border-bottom-color: var(--azul); }
hr { border: 0; border-top: 1px solid var(--line); margin: 2.6rem 0; }

/* --- Tablas --- */
.tabla-scroll { overflow-x: auto; margin: 1.3rem 0 1.6rem; }
table { border-collapse: collapse; width: 100%; font-size: 14.5px; }
thead th {
  background: var(--surface-alt);
  text-align: left;
  font-weight: 650;
  font-size: 12.5px;
  letter-spacing: .02em;
  text-transform: uppercase;
  color: var(--ink-2);
  padding: .6rem .7rem;
  border-bottom: 2px solid var(--line);
  white-space: nowrap;
}
tbody td { padding: .55rem .7rem; border-bottom: 1px solid var(--line); vertical-align: top; }
tbody tr:last-child td { border-bottom: 0; }
tbody tr:hover { background: #f7f6f2; }

/* --- Figuras --- */
img { max-width: 100%; height: auto; display: block; margin: 1.6rem auto .5rem; }
.pie {
  font-size: 13.5px;
  color: var(--muted);
  text-align: center;
  margin: 0 auto 2rem;
  max-width: 92%;
  line-height: 1.5;
}
.pie strong { color: var(--ink-2); }

/* --- Citas y notas --- */
blockquote {
  margin: 1.5rem 0;
  padding: .9rem 1.2rem;
  background: var(--surface-alt);
  border-left: 3px solid var(--azul);
  color: var(--ink-2);
  border-radius: 0 5px 5px 0;
}
blockquote p:last-child { margin-bottom: 0; }

/* --- Código --- */
code {
  font-family: "SF Mono", "Cascadia Code", Consolas, monospace;
  font-size: .875em;
  background: var(--surface-alt);
  padding: .1rem .32rem;
  border-radius: 3px;
  color: var(--azul-oscuro);
}
pre {
  background: var(--surface-alt);
  border: 1px solid var(--line);
  border-radius: 6px;
  padding: .9rem 1.1rem;
  overflow-x: auto;
  font-size: 13.5px;
  line-height: 1.5;
}
pre code { background: none; padding: 0; color: var(--ink); }

ul, ol { padding-left: 1.4rem; margin: 0 0 1.05rem; }
li { margin: .35rem 0; }

.pie-pagina {
  margin-top: 4rem;
  padding-top: 1.2rem;
  border-top: 1px solid var(--line);
  font-size: 13px;
  color: var(--muted);
}

/* --- Modo oscuro (si el sistema del lector lo pide) --- */
@media (prefers-color-scheme: dark) {
  :root {
    --surface: #16161a;
    --surface-alt: #1e1e24;
    --ink: #f0efec;
    --ink-2: #c2c0ba;
    --muted: #8b8984;
    --line: #32323a;
    --azul: #6ba4e8;
    --azul-oscuro: #8fbcf0;
  }
  img { border-radius: 6px; }
  .toc a:hover { background: #2a2a32; }
  tbody tr:hover { background: #1e1e24; }
}

/* --- Impresión / PDF --- */
@media print {
  .toc { display: none; }
  body { font-size: 11pt; background: #fff; }
  main { max-width: 100%; padding: 0; }
  h2 { page-break-after: avoid; }
  img, table, blockquote { page-break-inside: avoid; }
  .pie { page-break-before: avoid; }
  a { color: inherit; border: 0; }
}

@media (max-width: 900px) {
  .toc { display: none; }
  main { padding: 2rem 1.2rem 4rem; }
  body { font-size: 16px; }
}
"""


def _embeber_figuras(html: str) -> tuple[str, int]:
    """Sustituye <img src="figures/X.png"> por la imagen en base64.

    Es lo que hace el archivo autocontenido: sin esto, mover el HTML de carpeta
    rompería todas las figuras.
    """
    n = 0

    def reemplazar(match: re.Match) -> str:
        nonlocal n
        ruta = FIG_DIR / Path(match.group(1)).name
        if not ruta.exists():
            print(f"  aviso: falta la figura {ruta.name}")
            return match.group(0)
        datos = base64.b64encode(ruta.read_bytes()).decode("ascii")
        n += 1
        return f'src="data:image/png;base64,{datos}"'

    return re.sub(r'src="(figures/[^"]+)"', reemplazar, html), n


def _pies_de_figura(html: str) -> str:
    """Convierte los párrafos que empiezan por '<strong>Figura N</strong>' en pies."""
    return re.sub(r"<p>(<strong>Figura \d+</strong>.*?)</p>",
                  r'<p class="pie">\1</p>', html, flags=re.DOTALL)


def _tablas_desplazables(html: str) -> str:
    """Envuelve cada tabla para que desborde dentro de su caja, no en la página."""
    return html.replace("<table>", '<div class="tabla-scroll"><table>') \
               .replace("</table>", "</table></div>")


def _quitar_cabeceras_vacias(html: str) -> str:
    """Elimina el <thead> de las tablas sin encabezado real.

    Markdown obliga a declarar una fila de cabecera aunque la tabla no la
    necesite (las de ficha, con dos columnas etiqueta/valor). Escrita como
    '| | |', genera un <thead> de celdas vacías que se ve como una banda gris
    sin sentido. Si todas las celdas del thead están vacías, sobra.
    """
    def reemplazar(match: re.Match) -> str:
        thead = match.group(0)
        # \b tras 'th' es imprescindible: sin él, '<th[^>]*>' casa también con
        # '<thead>' y la cabecera nunca se detecta como vacía.
        celdas = re.findall(r"<th\b[^>]*>(.*?)</th>", thead, flags=re.DOTALL)
        return "" if celdas and all(not c.strip() for c in celdas) else thead

    return re.sub(r"<thead>.*?</thead>", reemplazar, html, flags=re.DOTALL)


def _quitar_portada_md(md_texto: str) -> str:
    """Retira el encabezado del markdown: en HTML lo sustituye la portada maquetada."""
    lineas = md_texto.split("\n")
    for i, linea in enumerate(lineas):
        if linea.strip() == "---" and i > 0:
            return "\n".join(lineas[i + 1:])
    return md_texto


def _barra_navegacion(html: str) -> str:
    """Construye la barra lateral a partir de los h2/h3 que generó el conversor."""
    entradas = re.findall(r'<h([23]) id="([^"]+)">(.*?)</h[23]>', html, flags=re.DOTALL)
    items = []
    for nivel, ancla, texto in entradas:
        limpio = re.sub(r"<[^>]+>", "", texto).strip()
        if limpio.lower() == "índice":  # el markdown ya trae su propio índice
            continue
        clase = ' class="toc-h3"' if nivel == "3" else ""
        items.append(f'<li><a href="#{ancla}"{clase}>{limpio}</a></li>')
    return ('<nav class="toc"><div class="toc-titulo">Contenido</div><ul>'
            + "".join(items) + "</ul></nav>")


def construir() -> Path:
    if not INFORME_MD.exists():
        raise FileNotFoundError(f"No existe {INFORME_MD}")

    md_texto = _quitar_portada_md(INFORME_MD.read_text(encoding="utf-8"))

    cuerpo = markdown.markdown(
        md_texto,
        extensions=["tables", "fenced_code", "attr_list", "toc", "sane_lists", "md_in_html"],
        # slugify_unicode conserva los acentos en los id, igual que hace GitHub.
        # Con el slugify por defecto, '9. Discusión' genera id='9-discusion' y los
        # enlaces del índice —escritos para GitHub, con acento— quedan rotos aquí.
        extension_configs={"toc": {"permalink": False, "slugify": slugify_unicode}},
    )

    cuerpo = _pies_de_figura(cuerpo)
    cuerpo = _quitar_cabeceras_vacias(cuerpo)
    cuerpo, n_figuras = _embeber_figuras(cuerpo)
    cuerpo = _tablas_desplazables(cuerpo)
    navegacion = _barra_navegacion(cuerpo)

    # Los enlaces a archivos del repo no funcionan desde un HTML suelto:
    # se dejan como texto para no ofrecer un enlace roto.
    cuerpo = re.sub(r'<a href="(?!http|#)[^"]*">(.*?)</a>', r"\1", cuerpo)

    portada = f"""
<header class="portada">
  <div class="etiqueta">Informe de análisis de datos</div>
  <h1>{TITULO}</h1>
  <p class="subtitulo">{SUBTITULO}</p>
  <p class="meta">Autor: <strong>{AUTOR}</strong><br>
  Fuente: Washington State Department of Health · dataset <code>i89p-imif</code><br>
  Alcance: 2.441 escuelas · 280 distritos · 39 condados</p>
</header>
"""

    pie = f"""
<footer class="pie-pagina">
  <p><strong>{TITULO}</strong> · {AUTOR}<br>
  Documento generado automáticamente desde <code>reports/informe_final.md</code>.
  Todas las cifras proceden de <code>reports/resultados.json</code>, producido por
  <code>python src/ejecutar_analisis.py</code> con semilla fija.<br>
  Última generación: {date.today().isoformat()}</p>
</footer>
"""

    html = f"""<!DOCTYPE html>
<html lang="es">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{TITULO} · {AUTOR}</title>
<meta name="author" content="{AUTOR}">
<meta name="description" content="Análisis estadístico del efecto de las exenciones de vacunación sobre la cobertura de inmunización en 2.441 escuelas del Estado de Washington (2014-2015).">
<style>{CSS}</style>
</head>
<body>
<div class="layout">
{navegacion}
<main>
{portada}
{cuerpo}
{pie}
</main>
</div>
</body>
</html>
"""

    INFORME_HTML.write_text(html, encoding="utf-8")
    tam = INFORME_HTML.stat().st_size / 1_048_576
    print(f"Informe HTML generado: {INFORME_HTML}")
    print(f"  {n_figuras} figuras embebidas · {tam:.1f} MB · archivo autocontenido")
    print("  Se abre con doble clic; para PDF, Ctrl+P -> Guardar como PDF.")
    return INFORME_HTML


if __name__ == "__main__":
    construir()
