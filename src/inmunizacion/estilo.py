# -*- coding: utf-8 -*-
"""
Estilo visual y utilidades de figura
====================================

Paleta y ajustes de matplotlib compartidos por todas las figuras del proyecto,
más tres ayudantes que se repiten en cada gráfico (guardar, etiquetar barras,
anotar una línea de referencia).

Criterios de la paleta:
    - Colores distinguibles con daltonismo (deuteranopía y protanopía).
    - Toda serie lleva etiqueta directa: la identidad nunca depende solo del color.
    - Las etiquetas de valor van en tinta secundaria, no en el color de la serie,
      para que se lean sobre cualquier fondo.

Autor: Samuel Galeano
"""

from __future__ import annotations

import sys

import matplotlib

if "ipykernel" not in sys.modules:  # backend sin ventana al ejecutar como script
    matplotlib.use("Agg")

import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap

from .config import FIG_DIR

# ---------------------------------------------------------------------------
# Paleta
# ---------------------------------------------------------------------------
SURFACE = "#fcfcfb"   # fondo
INK = "#0b0b0b"       # tinta principal (títulos)
INK2 = "#52514e"      # tinta secundaria (etiquetas de valor, ejes)
MUTED = "#898781"     # tinta terciaria (ticks, notas)
GRID = "#e1e0d9"
BASELINE = "#c3c2b7"  # líneas de referencia (cero, OR = 1)

AZUL = "#2a78d6"      # serie principal / grupo de referencia
VERDE = "#008300"     # serie 2
MAGENTA = "#e87ba4"   # serie 3 (siempre con etiqueta directa)
AMARILLO = "#eda100"  # serie 4 (siempre con etiqueta directa)
NARANJA = "#eb6834"   # curvas y ajustes superpuestos
ROJO = "#e34948"      # polo de riesgo (alta exención)

COLOR_EXENCION = {"Personal": AZUL, "Religiosa": VERDE, "Médica": MAGENTA}

# Azules ordinales para variables con orden natural (cuartiles, rangos)
BLUES_ORDINAL = ["#86b6ef", "#3987e5", "#1c5cab", "#0d366b"]
BLUES_RANGO = ["#86b6ef", "#5598e7", "#3987e5", "#1c5cab", "#0d366b"]

# Divergente para la matriz de correlaciones (negativo -> azul, positivo -> rojo)
CMAP_DIVERGENTE = LinearSegmentedColormap.from_list(
    "azul_rojo", ["#104281", "#2a78d6", "#f0efec", "#e34948", "#8f2322"]
)


def configurar_estilo() -> None:
    """Aplica el estilo del proyecto a matplotlib. Llamar una vez al inicio."""
    plt.rcParams.update({
        "figure.facecolor": SURFACE,
        "savefig.facecolor": SURFACE,
        "savefig.dpi": 150,
        "figure.dpi": 100,
        "axes.facecolor": SURFACE,
        "axes.edgecolor": BASELINE,
        "axes.labelcolor": INK2,
        "axes.titlecolor": INK,
        "axes.titleweight": "bold",
        "axes.titlelocation": "left",
        "axes.titlesize": 12,
        "axes.labelsize": 10.5,
        "axes.grid": True,
        "axes.axisbelow": True,
        "axes.spines.top": False,
        "axes.spines.right": False,
        "grid.color": GRID,
        "grid.linewidth": 0.8,
        "xtick.color": MUTED,
        "ytick.color": MUTED,
        "xtick.labelsize": 9.5,
        "ytick.labelsize": 9.5,
        "text.color": INK,
        "font.size": 10.5,
        "legend.frameon": False,
        "legend.fontsize": 9.5,
    })


def guardar(fig: plt.Figure, nombre: str) -> None:
    """Guarda la figura en reports/figures/ y la cierra.

    Las funciones ``figura_*`` del paquete devuelven la figura sin guardarla, de
    forma que el notebook puede mostrarlas en vivo; es el pipeline quien decide
    persistirlas llamando a esta función.
    """
    FIG_DIR.mkdir(parents=True, exist_ok=True)
    fig.tight_layout()
    fig.savefig(FIG_DIR / nombre, bbox_inches="tight")
    plt.close(fig)


def etiquetar_barras(ax: plt.Axes, barras, fmt: str = "{:.2f}", dy: float = 0.0) -> None:
    """Escribe el valor encima de cada barra vertical, en tinta secundaria."""
    for b in barras:
        ax.annotate(
            fmt.format(b.get_height()),
            (b.get_x() + b.get_width() / 2, b.get_height() + dy),
            ha="center", va="bottom", fontsize=9, color=INK2,
        )


def titulo_con_nota(ax: plt.Axes, titulo: str, texto: str) -> None:
    """Título con una línea de aclaración debajo, en tinta terciaria.

    El `pad` no es cosmético: sin él, matplotlib coloca el título pegado al eje
    y la nota se imprime justo encima, ilegible. El título se sube para dejar
    sitio a la nota entre ambos.
    """
    ax.set_title(titulo, pad=26)
    ax.annotate(texto, (0.0, 1.015), xycoords="axes fraction",
                va="bottom", fontsize=9, color=MUTED)
