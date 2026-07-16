# -*- coding: utf-8 -*-
"""
Etapa 1 — Análisis exploratorio
===============================

Antes de modelar nada hay que entender la forma de las variables: cómo se
distribuye la cobertura, qué peso tiene cada tipo de exención, si la relación
central ya se intuye en los datos crudos y cómo se reparte el fenómeno en el
territorio.

Funciones de cálculo:
    descriptivos()            tabla de estadísticos con medidas de forma
    exencion_por_tipo()       promedio y participación de cada tipo de exención
    correlaciones()           Pearson de cada variable contra la cobertura
    cobertura_por_esd()       promedio territorial por distrito de servicio
    contraste_cuartiles()     prueba t entre cuartiles extremos de exención
    distribucion_por_rangos() reparto de escuelas en bandas operativas

Funciones de figura (F01–F09): devuelven la figura, no la guardan.

Autor: Samuel Galeano
"""

from __future__ import annotations

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy import stats

from . import estilo
from .config import (
    COL_COBERTURA,
    COL_CUALQUIER_EXENCION,
    COL_MATRICULA,
    COL_MEDICA,
    COL_PERSONAL,
    COL_RELIGIOSA,
    COLS_EXENCION_PCT,
    ETIQUETAS,
    TIPOS_EXENCION,
)
from .datos import n_base_limpia
from .tablas import guardar_tabla

BANDAS_COBERTURA = ([0, 70, 80, 90, 95, 100],
                    ["<70%", "70-80%", "80-90%", "90-95%", "95-100%"])
BANDAS_EXENCION = ([0, 1, 3, 5, 10, 100],
                   ["<1%", "1-3%", "3-5%", "5-10%", "≥10%"])


# ---------------------------------------------------------------------------
# Cálculo
# ---------------------------------------------------------------------------
def descriptivos(df: pd.DataFrame) -> pd.DataFrame:
    """Estadísticos de posición, dispersión y forma de las variables del estudio.

    Se incluyen asimetría y curtosis porque son las que revelan el hecho central
    del problema: la cobertura no falla en promedio, falla en una cola.
    """
    variables = [COL_COBERTURA] + COLS_EXENCION_PCT + [COL_CUALQUIER_EXENCION, COL_MATRICULA]
    tabla = df[variables].agg(["count", "mean", "std", "min",
                               lambda s: s.quantile(0.25), "median",
                               lambda s: s.quantile(0.75), "max",
                               "skew", "kurt"]).T
    tabla.columns = ["n", "media", "sd", "min", "p25", "mediana", "p75",
                     "max", "asimetria", "curtosis"]
    tabla.index = [ETIQUETAS.get(i, i) for i in tabla.index]
    return tabla.round(4)


def exencion_por_tipo(df: pd.DataFrame) -> pd.DataFrame:
    """Promedio por escuela y participación en el total de estudiantes exentos.

    Son dos preguntas distintas que se confunden con facilidad: el promedio mide
    intensidad típica; la participación mide cuánta gente hay realmente detrás.
    """
    conteos = {tipo: df[col_n].sum() for tipo, (_, col_n) in TIPOS_EXENCION.items()}
    total = sum(conteos.values())
    return pd.DataFrame({
        "promedio_pct_por_escuela": pd.Series(
            {tipo: df[col_pct].mean() for tipo, (col_pct, _) in TIPOS_EXENCION.items()}),
        "estudiantes_exentos": pd.Series(conteos).astype(int),
        "participacion_pct": pd.Series({k: 100 * v / total for k, v in conteos.items()}),
        "asimetria": pd.Series(
            {tipo: df[col_pct].skew() for tipo, (col_pct, _) in TIPOS_EXENCION.items()}),
        "maximo_pct": pd.Series(
            {tipo: df[col_pct].max() for tipo, (col_pct, _) in TIPOS_EXENCION.items()}),
    }).round(4)


def correlaciones(df: pd.DataFrame) -> pd.DataFrame:
    """Correlación de Pearson de cada variable contra la cobertura, con p-valor."""
    filas = {}
    for c in COLS_EXENCION_PCT + [COL_MATRICULA]:
        d = df[[c, COL_COBERTURA]].dropna()
        r, p = stats.pearsonr(d[c], d[COL_COBERTURA])
        filas[ETIQUETAS[c]] = {"r_pearson": round(float(r), 4), "p_valor": float(p)}
    return pd.DataFrame(filas).T


def matriz_correlaciones(df: pd.DataFrame) -> pd.DataFrame:
    """Matriz de correlaciones entre todas las variables del estudio."""
    variables = [COL_COBERTURA] + COLS_EXENCION_PCT + [COL_MATRICULA]
    corr = df[variables].corr()
    nombres = [ETIQUETAS[v] for v in variables]
    corr.index, corr.columns = nombres, nombres
    return corr.round(4)


def cobertura_por_esd(df: pd.DataFrame) -> pd.DataFrame:
    """Cobertura promedio por Educational Service District.

    El estado se organiza en 9 ESD, así que la tabla los cubre todos: no hay
    recorte ni selección, la comparación territorial es completa.
    """
    tabla = (df.groupby("esd")
             .agg(escuelas=(COL_COBERTURA, "size"),
                  cobertura_media=(COL_COBERTURA, "mean"),
                  exencion_personal_media=(COL_PERSONAL, "mean"))
             .sort_values("cobertura_media"))
    tabla.index = [e.replace("EDUCATIONAL SERVICE DISTRICT", "ESD").title()
                   for e in tabla.index]
    return tabla.round(4)


def contraste_cuartiles(df: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    """Cobertura por cuartil de exención personal y prueba t unilateral Q4 < Q1.

    Los cuartiles son un contraste sin supuestos de forma funcional: si la
    relación existe, tiene que verse ya aquí, antes de ajustar ningún modelo.
    """
    d = df[[COL_PERSONAL, COL_COBERTURA]].dropna().copy()
    d["cuartil"] = pd.qcut(d[COL_PERSONAL], 4, labels=["Q1", "Q2", "Q3", "Q4"])

    tabla = (d.groupby("cuartil", observed=True)
             .agg(escuelas=(COL_COBERTURA, "size"),
                  exencion_personal_media=(COL_PERSONAL, "mean"),
                  cobertura_media=(COL_COBERTURA, "mean"),
                  cobertura_mediana=(COL_COBERTURA, "median"))
             .round(4))

    q1 = d.loc[d["cuartil"] == "Q1", COL_COBERTURA].values
    q4 = d.loc[d["cuartil"] == "Q4", COL_COBERTURA].values
    t, p = stats.ttest_ind(q4, q1, equal_var=False, alternative="less")
    prueba = {
        "mediana_Q1": round(float(np.median(q1)), 2),
        "mediana_Q4": round(float(np.median(q4)), 2),
        "brecha_medianas": round(float(np.median(q1) - np.median(q4)), 2),
        "t_Q4_menor_Q1": round(float(t), 4),
        "p_valor": float(p),
    }
    return tabla, prueba


def distribucion_por_rangos(serie: pd.Series, bandas: tuple) -> pd.Series:
    """Reparto porcentual de las escuelas en bandas operativas."""
    cortes, etiquetas = bandas
    clasificada = pd.cut(serie.dropna(), cortes, labels=etiquetas, include_lowest=True)
    return (clasificada.value_counts(normalize=True).sort_index() * 100).round(2)


# ---------------------------------------------------------------------------
# Figuras
# ---------------------------------------------------------------------------
def figura_distribucion_cobertura(df: pd.DataFrame) -> plt.Figure:
    """F01 — histograma de la cobertura con la media marcada."""
    cob = df[COL_COBERTURA].dropna()
    fig, ax = plt.subplots(figsize=(8, 4.6))
    ax.hist(cob, bins=30, color=estilo.AZUL, edgecolor=estilo.SURFACE, linewidth=0.8)
    ax.axvline(cob.mean(), color=estilo.INK2, linewidth=1.4, linestyle="--")
    ax.annotate(f"media = {cob.mean():.1f}%", (cob.mean(), ax.get_ylim()[1] * 0.95),
                ha="right", va="top", fontsize=9.5, color=estilo.INK2,
                xytext=(-6, 0), textcoords="offset points")
    ax.set_title("Cobertura de inmunización completa por escuela")
    ax.set_xlabel("% de estudiantes completamente inmunizados")
    ax.set_ylabel("Número de escuelas")
    return fig


def figura_exencion_promedio(df: pd.DataFrame) -> plt.Figure:
    """F02 — exención promedio por tipo."""
    proms = {tipo: df[col_pct].mean() for tipo, (col_pct, _) in TIPOS_EXENCION.items()}
    fig, ax = plt.subplots(figsize=(6.4, 4.2))
    barras = ax.bar(list(proms), list(proms.values()),
                    color=[estilo.COLOR_EXENCION[k] for k in proms],
                    width=0.62, edgecolor=estilo.SURFACE)
    estilo.etiquetar_barras(ax, barras, "{:.2f}%")
    ax.set_title("Exención promedio por tipo (nivel escuela)")
    ax.set_ylabel("% promedio de estudiantes exentos")
    return fig


def figura_participacion_exenciones(df: pd.DataFrame) -> plt.Figure:
    """F03 — barra apilada: peso de cada tipo dentro del total de exenciones."""
    conteos = {tipo: df[col_n].sum() for tipo, (_, col_n) in TIPOS_EXENCION.items()}
    total = sum(conteos.values())

    fig, ax = plt.subplots(figsize=(8, 2.6))
    izq = 0.0
    for tipo, n in conteos.items():
        frac = n / total
        ax.barh([0], [frac], left=izq, color=estilo.COLOR_EXENCION[tipo],
                edgecolor=estilo.SURFACE, linewidth=2, height=0.55)
        x_txt = izq + frac / 2
        if frac > 0.12:  # cabe dentro del segmento
            ax.text(x_txt, 0, f"{tipo}\n{frac * 100:.1f}%", ha="center", va="center",
                    fontsize=9.5, color=estilo.SURFACE, fontweight="bold")
        else:            # segmento estrecho: etiqueta fuera, sin solaparse
            ax.text(x_txt, 0.34, f"{tipo} {frac * 100:.1f}%", ha="center", va="bottom",
                    fontsize=9, color=estilo.INK2, clip_on=False)
        izq += frac
    ax.set_xlim(0, 1)
    ax.set_ylim(-0.5, 0.62)
    ax.set_title(f"Participación por tipo dentro del total de exenciones "
                 f"({int(total):,} estudiantes exentos)".replace(",", "."))
    ax.grid(False)
    ax.set_yticks([])
    ax.set_xticks([])
    for sp in ax.spines.values():
        sp.set_visible(False)
    return fig


def figura_dispersion(df: pd.DataFrame) -> plt.Figure:
    """F04 — nube de puntos exención personal vs cobertura, con recta de ajuste."""
    d = df[[COL_PERSONAL, COL_COBERTURA]].dropna()
    fig, ax = plt.subplots(figsize=(8, 5))
    ax.scatter(d[COL_PERSONAL], d[COL_COBERTURA], s=14, alpha=0.35,
               color=estilo.AZUL, edgecolors="none")
    coef = np.polyfit(d[COL_PERSONAL], d[COL_COBERTURA], 1)
    xs = np.linspace(0, d[COL_PERSONAL].max(), 100)
    ax.plot(xs, np.polyval(coef, xs), color=estilo.NARANJA, linewidth=2)
    ax.set_title("Exención personal vs cobertura de inmunización")
    ax.set_xlabel("% de exención personal")
    ax.set_ylabel("% completamente inmunizados")
    return fig


def figura_cobertura_esd(df: pd.DataFrame) -> plt.Figure:
    """F05 — cobertura promedio por ESD."""
    tabla = cobertura_por_esd(df)
    fig, ax = plt.subplots(figsize=(8, 5.6))
    ax.barh(tabla.index, tabla["cobertura_media"], color=estilo.AZUL,
            edgecolor=estilo.SURFACE, height=0.68)
    for y, v in enumerate(tabla["cobertura_media"]):
        ax.annotate(f"{v:.1f}", (v, y), xytext=(4, 0), textcoords="offset points",
                    va="center", fontsize=8.5, color=estilo.INK2)
    estilo.titulo_con_nota(
        ax, "Cobertura promedio por Educational Service District",
        f"Los {len(tabla)} ESD del estado · "
        f"{int(tabla['escuelas'].sum()):,} escuelas".replace(",", "."))
    ax.set_xlabel("% completamente inmunizados (promedio)")
    ax.set_xlim(0, 100)
    return fig


def figura_correlaciones(df: pd.DataFrame) -> plt.Figure:
    """F06 — matriz de correlaciones de Pearson."""
    corr = matriz_correlaciones(df)
    nombres = ["Cobertura", "Ex. personal", "Ex. religiosa", "Ex. médica", "Matrícula"]
    fig, ax = plt.subplots(figsize=(6.8, 5.4))
    im = ax.imshow(corr.values, cmap=estilo.CMAP_DIVERGENTE, vmin=-1, vmax=1)
    ax.set_xticks(range(len(nombres)), nombres, rotation=30, ha="right")
    ax.set_yticks(range(len(nombres)), nombres)
    for i in range(len(nombres)):
        for j in range(len(nombres)):
            v = corr.values[i, j]
            ax.text(j, i, f"{v:.2f}", ha="center", va="center", fontsize=9,
                    color=estilo.SURFACE if abs(v) > 0.55 else estilo.INK)
    ax.set_title("Correlaciones (Pearson) entre variables del estudio")
    ax.grid(False)
    fig.colorbar(im, ax=ax, shrink=0.8)
    return fig


def figura_cuartiles(df: pd.DataFrame) -> plt.Figure:
    """F07 — cajas de cobertura por cuartil de exención personal."""
    d = df[[COL_PERSONAL, COL_COBERTURA]].dropna().copy()
    d["cuartil"] = pd.qcut(d[COL_PERSONAL], 4, labels=["Q1", "Q2", "Q3", "Q4"])
    grupos = [d.loc[d["cuartil"] == q, COL_COBERTURA].values for q in ["Q1", "Q2", "Q3", "Q4"]]

    fig, ax = plt.subplots(figsize=(7.6, 5))
    cajas = ax.boxplot(grupos, tick_labels=["Q1 (baja)", "Q2", "Q3", "Q4 (alta)"],
                       patch_artist=True, widths=0.55,
                       medianprops={"color": estilo.INK, "linewidth": 1.6},
                       whiskerprops={"color": estilo.MUTED},
                       capprops={"color": estilo.MUTED},
                       flierprops={"marker": "o", "markersize": 3.5,
                                   "markerfacecolor": estilo.MUTED,
                                   "markeredgecolor": "none", "alpha": 0.5})
    for caja, color in zip(cajas["boxes"], estilo.BLUES_ORDINAL):
        caja.set_facecolor(color)
        caja.set_edgecolor(estilo.SURFACE)
    ax.set_title("Cobertura según cuartil de exención personal")
    ax.set_xlabel("Cuartil de % de exención personal")
    ax.set_ylabel("% completamente inmunizados")
    return fig


def _figura_rangos(dist: pd.Series, titulo: str, xlabel: str) -> plt.Figure:
    fig, ax = plt.subplots(figsize=(7.2, 4.4))
    barras = ax.bar(dist.index.astype(str), dist.values, color=estilo.BLUES_RANGO,
                    edgecolor=estilo.SURFACE, width=0.66)
    estilo.etiquetar_barras(ax, barras, "{:.1f}%")
    ax.set_title(titulo)
    ax.set_xlabel(xlabel)
    ax.set_ylabel("% de escuelas")
    return fig


def figura_rangos_cobertura(df: pd.DataFrame) -> plt.Figure:
    """F08 — reparto de escuelas por banda de cobertura."""
    dist = distribucion_por_rangos(df[COL_COBERTURA], BANDAS_COBERTURA)
    return _figura_rangos(dist, "Escuelas por rango de cobertura",
                          "Rango de % completamente inmunizados")


def figura_rangos_exencion(df: pd.DataFrame) -> plt.Figure:
    """F09 — reparto de escuelas por banda de exención personal."""
    dist = distribucion_por_rangos(df[COL_PERSONAL], BANDAS_EXENCION)
    return _figura_rangos(dist, "Escuelas por rango de exención personal",
                          "Rango de % de exención personal")


# ---------------------------------------------------------------------------
# Etapa completa
# ---------------------------------------------------------------------------
def analizar(df: pd.DataFrame) -> dict:
    """Ejecuta la etapa exploratoria: métricas + tablas + figuras F01–F09."""
    desc = guardar_tabla(descriptivos(df), "01_descriptivos_globales")
    tipos = guardar_tabla(exencion_por_tipo(df), "02_exencion_por_tipo")
    corr = guardar_tabla(correlaciones(df), "03_correlaciones_con_cobertura")
    esd = guardar_tabla(cobertura_por_esd(df), "04_cobertura_por_esd")
    cuart, prueba_q = contraste_cuartiles(df)
    guardar_tabla(cuart, "05_cobertura_por_cuartiles")

    rangos_cob = distribucion_por_rangos(df[COL_COBERTURA], BANDAS_COBERTURA)
    rangos_ex = distribucion_por_rangos(df[COL_PERSONAL], BANDAS_EXENCION)
    guardar_tabla(pd.DataFrame({"pct_escuelas": rangos_cob}), "06_rangos_cobertura")
    guardar_tabla(pd.DataFrame({"pct_escuelas": rangos_ex}), "07_rangos_exencion_personal")

    for fig, nombre in [
        (figura_distribucion_cobertura(df), "F01_distribucion_cobertura.png"),
        (figura_exencion_promedio(df), "F02_exenciones_promedio_por_tipo.png"),
        (figura_participacion_exenciones(df), "F03_participacion_exenciones.png"),
        (figura_dispersion(df), "F04_dispersion_personal_vs_cobertura.png"),
        (figura_cobertura_esd(df), "F05_cobertura_por_esd.png"),
        (figura_correlaciones(df), "F06_correlaciones.png"),
        (figura_cuartiles(df), "F07_cobertura_por_cuartiles.png"),
        (figura_rangos_cobertura(df), "F08_rangos_cobertura.png"),
        (figura_rangos_exencion(df), "F09_rangos_exencion_personal.png"),
    ]:
        estilo.guardar(fig, nombre)

    return {
        "n_escuelas": len(df),
        "n_escuelas_base_limpia": n_base_limpia(),
        "n_condados": int(df["county"].nunique()),
        "n_distritos": int(df["school_district"].nunique()),
        "descriptivos": desc.to_dict(orient="index"),
        "exencion_promedio_pct": tipos["promedio_pct_por_escuela"].to_dict(),
        "exencion_participacion_pct": tipos["participacion_pct"].round(2).to_dict(),
        "correlaciones_pearson": corr["r_pearson"].to_dict(),
        "cobertura_por_esd": esd["cobertura_media"].to_dict(),
        "cuartiles": prueba_q,
        "rangos_cobertura_pct": {str(k): float(v) for k, v in rangos_cob.items()},
        "rangos_exencion_personal_pct": {str(k): float(v) for k, v in rangos_ex.items()},
    }
