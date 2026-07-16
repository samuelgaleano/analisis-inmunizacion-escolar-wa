# -*- coding: utf-8 -*-
"""
Etapa 4 — Diseño muestral
=========================

Ejercicio sobre la misma variable (cobertura) con los tres diseños clásicos, para
ver cómo la estructura territorial de los datos afecta a la estimación:

    aleatorio_simple()  cada escuela con la misma probabilidad
    estratificado()     reparto proporcional por condado (garantiza los 39)
    conglomerados()     se sortean distritos completos, no escuelas

El interés no está en cuál acierta más la media —las tres se acercan— sino en la
varianza: los conglomerados son baratos de ejecutar en campo y caros en
precisión, porque las escuelas de un mismo distrito se parecen entre sí.

Funciones de figura (F16–F17): devuelven la figura, no la guardan.

Autor: Samuel Galeano
"""

from __future__ import annotations

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from . import estilo
from .config import COL_COBERTURA, SEED
from .tablas import guardar_tabla

N_MAS = 100          # tamaño del muestreo aleatorio simple
N_ESTRATIFICADO = 200  # tamaño objetivo del estratificado (el real varía al redondear)
K_CONGLOMERADOS = 10   # distritos escolares sorteados


# ---------------------------------------------------------------------------
# Cálculo
# ---------------------------------------------------------------------------
def aleatorio_simple(df: pd.DataFrame, n: int = N_MAS) -> pd.DataFrame:
    """Muestreo aleatorio simple sin reemplazo."""
    return df.sample(n=n, random_state=SEED)


def estratificado(df: pd.DataFrame, n_objetivo: int = N_ESTRATIFICADO) -> pd.DataFrame:
    """Muestreo estratificado proporcional por condado.

    El tamaño final rara vez es exactamente n_objetivo: al repartir la muestra
    entre 39 condados y redondear cada cuota, los redondeos se acumulan.
    """
    cuotas = (df.groupby("county").size() / len(df) * n_objetivo).round().astype(int)
    partes = [df[df["county"] == condado].sample(n=k, random_state=SEED)
              for condado, k in cuotas.items() if k > 0]
    return pd.concat(partes)


def conglomerados(df: pd.DataFrame, k: int = K_CONGLOMERADOS) -> tuple[pd.DataFrame, list[str]]:
    """Muestreo por conglomerados: se sortean k distritos y entran completos."""
    rng = np.random.default_rng(SEED)
    distritos = rng.choice(df["school_district"].unique(), size=k, replace=False)
    return df[df["school_district"].isin(distritos)], sorted(distritos.tolist())


def _resumen(serie: pd.Series) -> dict:
    return {"n": int(serie.notna().sum()),
            "media": round(float(serie.mean()), 4),
            "sd": round(float(serie.std()), 4)}


def comparar_metodos(df: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    """Tabla comparativa de la población y las tres muestras."""
    mas = aleatorio_simple(df)
    estr = estratificado(df)
    cong, distritos = conglomerados(df)

    detalle = {
        "poblacion": {**_resumen(df[COL_COBERTURA])},
        "mas": {**_resumen(mas[COL_COBERTURA])},
        "estratificado": {**_resumen(estr[COL_COBERTURA]),
                          "n_estratos": int(df["county"].nunique())},
        "conglomerados": {**_resumen(cong[COL_COBERTURA]),
                          "k_distritos": K_CONGLOMERADOS,
                          "distritos": distritos},
    }
    tabla = pd.DataFrame({
        "Población": _resumen(df[COL_COBERTURA]),
        "Aleatorio simple": _resumen(mas[COL_COBERTURA]),
        "Estratificado por condado": _resumen(estr[COL_COBERTURA]),
        f"Conglomerados ({K_CONGLOMERADOS} distritos)": _resumen(cong[COL_COBERTURA]),
    }).T
    tabla["sd_vs_poblacion"] = (tabla["sd"] / tabla.loc["Población", "sd"]).round(3)
    return tabla, detalle


# ---------------------------------------------------------------------------
# Figuras
# ---------------------------------------------------------------------------
def _series_muestreo(df: pd.DataFrame) -> list[tuple[str, pd.Series, str]]:
    mas = aleatorio_simple(df)
    estr = estratificado(df)
    cong, _ = conglomerados(df)
    return [
        (f"Población (n={len(df):,})".replace(",", "."), df[COL_COBERTURA], estilo.MUTED),
        (f"Aleatorio simple (n={len(mas)})", mas[COL_COBERTURA], estilo.AZUL),
        (f"Estratificado por condado (n={len(estr)})", estr[COL_COBERTURA], estilo.VERDE),
        (f"Conglomerados: {K_CONGLOMERADOS} distritos (n={len(cong)})",
         cong[COL_COBERTURA], estilo.MAGENTA),
    ]


def figura_distribuciones_muestreo(df: pd.DataFrame) -> plt.Figure:
    """F16 — pequeños múltiplos: la misma escala para los cuatro histogramas."""
    series = _series_muestreo(df)
    fig, axs = plt.subplots(2, 2, figsize=(9.6, 6.4), sharex=True)
    bins = np.linspace(0, 100, 26)
    for ax, (titulo, serie, color) in zip(axs.flat, series):
        ax.hist(serie.dropna(), bins=bins, color=color, edgecolor=estilo.SURFACE)
        ax.axvline(serie.mean(), color=estilo.INK2, linewidth=1.3, linestyle="--")
        ax.set_title(titulo, fontsize=10.5)
        ax.annotate(f"media = {serie.mean():.1f}", (0.03, 0.88), xycoords="axes fraction",
                    fontsize=9, color=estilo.INK2)
    fig.suptitle("Distribución de la cobertura según método de muestreo",
                 x=0.02, ha="left", fontweight="bold", color=estilo.INK)
    fig.supxlabel("% completamente inmunizados", color=estilo.INK2, fontsize=10.5)
    return fig


def figura_comparacion_muestreo(df: pd.DataFrame) -> plt.Figure:
    """F17 — medias y desviaciones estándar por método, contra la población."""
    tabla, _ = comparar_metodos(df)
    metodos = ["Población", "Aleatorio\nsimple", "Estratificado", "Conglomerados"]
    colores = [estilo.MUTED, estilo.AZUL, estilo.VERDE, estilo.MAGENTA]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(9.6, 4.2))
    for ax, columna, titulo, limite in [
        (ax1, "media", "Media estimada de cobertura (%)", (0, 100)),
        (ax2, "sd", "Desviación estándar (%)", None),
    ]:
        barras = ax.bar(metodos, tabla[columna].values, color=colores,
                        edgecolor=estilo.SURFACE, width=0.62)
        estilo.etiquetar_barras(ax, barras, "{:.1f}")
        ax.axhline(tabla[columna].iloc[0], color=estilo.INK2, linewidth=1.1, linestyle="--")
        ax.set_title(titulo)
        if limite:
            ax.set_ylim(*limite)
    return fig


# ---------------------------------------------------------------------------
# Etapa completa
# ---------------------------------------------------------------------------
def analizar(df: pd.DataFrame) -> dict:
    """Ejecuta la etapa de muestreo: métricas + tabla + figuras F16–F17."""
    tabla, detalle = comparar_metodos(df)
    guardar_tabla(tabla, "12_muestreo_comparacion")

    for fig, nombre in [
        (figura_distribuciones_muestreo(df), "F16_muestreo_distribuciones.png"),
        (figura_comparacion_muestreo(df), "F17_muestreo_comparacion.png"),
    ]:
        estilo.guardar(fig, nombre)

    return detalle
