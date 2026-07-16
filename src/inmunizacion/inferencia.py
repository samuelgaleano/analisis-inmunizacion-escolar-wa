# -*- coding: utf-8 -*-
"""
Etapa 5 — Inferencia estadística
================================

Hasta aquí las cifras describen las 2.441 escuelas observadas. Esta etapa las
convierte en afirmaciones sobre la población, con su margen de error explícito:

    ic_media()          intervalo de confianza para la cobertura media (t de Student)
    prueba_t_welch()    ¿difieren de verdad las escuelas de alta y baja exención?
    ic_diferencia()     ¿de cuánto es esa diferencia, con margen de error?
    ic_proporcion()     ¿qué parte del sistema está bajo el umbral?

Se usa Welch y no la t clásica porque los dos grupos tienen tamaños y varianzas
muy distintos, y Welch no exige que sean iguales.

Funciones de figura (F18–F19): devuelven la figura, no la guardan.

Autor: Samuel Galeano
"""

from __future__ import annotations

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy import stats

from . import estilo
from .config import (
    ALPHA,
    COL_COBERTURA,
    COL_PERSONAL,
    UMBRAL_ALTA_EXENCION,
    UMBRAL_COBERTURA_OK,
)
from .tablas import guardar_tabla


# ---------------------------------------------------------------------------
# Cálculo
# ---------------------------------------------------------------------------
def separar_grupos(df: pd.DataFrame) -> tuple[pd.Series, pd.Series]:
    """Divide las escuelas en (alta exención personal, baja exención personal)."""
    d = df[[COL_PERSONAL, COL_COBERTURA]].dropna()
    alta = d.loc[d[COL_PERSONAL] >= UMBRAL_ALTA_EXENCION, COL_COBERTURA]
    baja = d.loc[d[COL_PERSONAL] < UMBRAL_ALTA_EXENCION, COL_COBERTURA]
    return alta, baja


def ic_media(df: pd.DataFrame, alpha: float = ALPHA) -> dict:
    """IC para la cobertura media, con la t de Student."""
    y = df[COL_COBERTURA].dropna()
    n = len(y)
    media, sd = float(y.mean()), float(y.std())
    margen = float(stats.t.ppf(1 - alpha / 2, df=n - 1) * sd / np.sqrt(n))
    return {
        "n": n,
        "media": round(media, 4),
        "sd": round(sd, 4),
        "margen_error": round(margen, 4),
        "ic_95": [round(media - margen, 4), round(media + margen, 4)],
    }


def prueba_t_welch(df: pd.DataFrame) -> dict:
    """Prueba t de Welch: cobertura de alta exención vs baja exención.

    H₀: las dos medias son iguales.  H₁: difieren (bilateral).
    """
    alta, baja = separar_grupos(df)
    t, p = stats.ttest_ind(alta, baja, equal_var=False)
    return {
        "n_alta": len(alta),
        "n_baja": len(baja),
        "media_alta": round(float(alta.mean()), 4),
        "media_baja": round(float(baja.mean()), 4),
        "t": round(float(t), 4),
        "p_valor": float(p),
    }


def ic_diferencia(df: pd.DataFrame, alpha: float = ALPHA) -> dict:
    """IC para la diferencia de medias (alta − baja), con grados de libertad de Welch.

    Más informativo que el p-valor: no solo dice que hay diferencia, sino cuánta.
    """
    alta, baja = separar_grupos(df)
    va, vb = alta.var() / len(alta), baja.var() / len(baja)
    gl = (va + vb) ** 2 / (va ** 2 / (len(alta) - 1) + vb ** 2 / (len(baja) - 1))
    margen = float(stats.t.ppf(1 - alpha / 2, df=gl) * np.sqrt(va + vb))
    dif = float(alta.mean() - baja.mean())
    return {
        "diferencia": round(dif, 4),
        "gl_welch": round(float(gl), 1),
        "ic_95": [round(dif - margen, 4), round(dif + margen, 4)],
    }


def ic_proporcion(df: pd.DataFrame, alpha: float = ALPHA) -> dict:
    """IC para la proporción de escuelas que alcanzan el umbral de inmunidad de grupo."""
    y = df[COL_COBERTURA].dropna()
    n = len(y)
    p = float((y >= UMBRAL_COBERTURA_OK).mean())
    margen = float(stats.norm.ppf(1 - alpha / 2) * np.sqrt(p * (1 - p) / n))
    return {
        "umbral": UMBRAL_COBERTURA_OK,
        "proporcion": round(p, 4),
        "ic_95": [round(p - margen, 4), round(p + margen, 4)],
        "proporcion_bajo_umbral": round(1 - p, 4),
        "ic_95_bajo_umbral": [round(1 - p - margen, 4), round(1 - p + margen, 4)],
    }


def tabla_resumen(df: pd.DataFrame) -> pd.DataFrame:
    """Las cuatro estimaciones de la etapa en una sola tabla legible."""
    media, welch, dif, prop = (ic_media(df), prueba_t_welch(df),
                               ic_diferencia(df), ic_proporcion(df))
    return pd.DataFrame([
        {"estimacion": "Cobertura media (%)", "valor": media["media"],
         "ic_95_inferior": media["ic_95"][0], "ic_95_superior": media["ic_95"][1],
         "n": media["n"]},
        {"estimacion": "Cobertura media · baja exención (%)", "valor": welch["media_baja"],
         "ic_95_inferior": None, "ic_95_superior": None, "n": welch["n_baja"]},
        {"estimacion": "Cobertura media · alta exención (%)", "valor": welch["media_alta"],
         "ic_95_inferior": None, "ic_95_superior": None, "n": welch["n_alta"]},
        {"estimacion": "Diferencia alta − baja (pp)", "valor": dif["diferencia"],
         "ic_95_inferior": dif["ic_95"][0], "ic_95_superior": dif["ic_95"][1],
         "n": welch["n_alta"] + welch["n_baja"]},
        {"estimacion": "Proporción con cobertura ≥ 90 %", "valor": prop["proporcion"],
         "ic_95_inferior": prop["ic_95"][0], "ic_95_superior": prop["ic_95"][1],
         "n": media["n"]},
        {"estimacion": "Proporción bajo el umbral", "valor": prop["proporcion_bajo_umbral"],
         "ic_95_inferior": prop["ic_95_bajo_umbral"][0],
         "ic_95_superior": prop["ic_95_bajo_umbral"][1], "n": media["n"]},
    ]).set_index("estimacion")


# ---------------------------------------------------------------------------
# Figuras
# ---------------------------------------------------------------------------
def figura_comparacion_grupos(df: pd.DataFrame) -> plt.Figure:
    """F18 — cajas de cobertura por nivel de exención, con la media anotada."""
    alta, baja = separar_grupos(df)
    fig, ax = plt.subplots(figsize=(7.2, 5))
    cajas = ax.boxplot(
        [baja, alta],
        tick_labels=[f"Baja exención (<{UMBRAL_ALTA_EXENCION}%)\nn={len(baja)}",
                     f"Alta exención (≥{UMBRAL_ALTA_EXENCION}%)\nn={len(alta)}"],
        patch_artist=True, widths=0.5,
        medianprops={"color": estilo.INK, "linewidth": 1.6},
        whiskerprops={"color": estilo.MUTED}, capprops={"color": estilo.MUTED},
        flierprops={"marker": "o", "markersize": 3.5, "markerfacecolor": estilo.MUTED,
                    "markeredgecolor": "none", "alpha": 0.5})
    for caja, color in zip(cajas["boxes"], [estilo.AZUL, estilo.ROJO]):
        caja.set_facecolor(color)
        caja.set_edgecolor(estilo.SURFACE)
    for i, grupo in enumerate([baja, alta], start=1):
        ax.annotate(f"media = {grupo.mean():.1f}%", (i, grupo.mean()),
                    xytext=(38, 0), textcoords="offset points",
                    va="center", fontsize=9, color=estilo.INK2)
    ax.set_title("Cobertura según nivel de exención personal")
    ax.set_ylabel("% completamente inmunizados")
    return fig


def figura_ic_diferencia(df: pd.DataFrame) -> plt.Figure:
    """F19 — la diferencia de medias con su IC, contra la referencia cero."""
    d = ic_diferencia(df)
    dif, (lo, hi) = d["diferencia"], d["ic_95"]

    fig, ax = plt.subplots(figsize=(7.6, 2.8))
    ax.errorbar([dif], [0], xerr=[[dif - lo], [hi - dif]], fmt="o",
                color=estilo.ROJO, capsize=6, markersize=9, linewidth=2)
    ax.axvline(0, color=estilo.BASELINE, linewidth=1.2)
    ax.annotate(f"{dif:.2f} pp  (IC 95%: {lo:.2f} a {hi:.2f})", (dif, 0),
                xytext=(0, 14), textcoords="offset points", ha="center",
                fontsize=9.5, color=estilo.INK2)
    ax.set_yticks([])
    ax.set_xlabel("Diferencia en cobertura: escuelas con alta − baja exención "
                  "(puntos porcentuales)")
    ax.set_title("La brecha entre grupos es negativa incluso en el peor caso del IC")
    return fig


# ---------------------------------------------------------------------------
# Etapa completa
# ---------------------------------------------------------------------------
def analizar(df: pd.DataFrame) -> dict:
    """Ejecuta la etapa de inferencia: métricas + tabla + figuras F18–F19."""
    guardar_tabla(tabla_resumen(df), "13_inferencia_resumen")

    for fig, nombre in [
        (figura_comparacion_grupos(df), "F18_comparacion_grupos.png"),
        (figura_ic_diferencia(df), "F19_ic_diferencia_medias.png"),
    ]:
        estilo.guardar(fig, nombre)

    return {
        "ic_media": ic_media(df),
        "prueba_t_welch": prueba_t_welch(df),
        "ic_diferencia": ic_diferencia(df),
        "ic_proporcion_90": ic_proporcion(df),
    }
