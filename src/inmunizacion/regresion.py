# -*- coding: utf-8 -*-
"""
Etapa 6 — Regresión y modelos predictivos
=========================================

La inferencia confirma que hay diferencia entre grupos. Los modelos cuantifican
el efecto por unidad y permiten predecir sobre una escuela concreta:

    ajustar_ols_simple()    cobertura ~ exención personal
    ajustar_ols_multiple()  cobertura ~ las tres exenciones + matrícula
    ajustar_logit()         P(cobertura ≥ 90 %) ~ las mismas variables
    escenarios()            dos escuelas hipotéticas comparadas

Las funciones ``ajustar_*`` devuelven el objeto ajustado de statsmodels, no un
diccionario: así el notebook puede llamar a ``.summary()`` y mostrar la tabla
completa del modelo, y el pipeline extrae de ahí las métricas que necesita.

Nota sobre el modelo lineal: la cobertura no es normal (ver comprobar_normalidad),
de modo que los coeficientes se interpretan como asociación media y los intervalos
de predicción individuales, con cautela. Con n = 2.441 el teorema central del
límite protege la inferencia sobre los coeficientes.

Funciones de figura (F20–F24): devuelven la figura, no la guardan.

Autor: Samuel Galeano
"""

from __future__ import annotations

import matplotlib
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import statsmodels.api as sm
import statsmodels.formula.api as smf
from scipy import stats

from . import estilo
from .config import (
    ETIQUETA_MODELO,
    RENOMBRE_MODELO,
    SEED,
    UMBRAL_COBERTURA_OK,
)
from .tablas import guardar_tabla

PREDICTORAS = ["ex_personal", "ex_religiosa", "ex_medica", "matricula"]
N_SHAPIRO = 500  # Shapiro-Wilk pierde sentido con n muy grande: rechaza siempre

# Dos escuelas hipotéticas del mismo tamaño que solo difieren en su perfil de exención
ESCENARIOS = pd.DataFrame({
    "ex_personal": [2.0, 8.0],
    "ex_religiosa": [1.0, 2.0],
    "ex_medica": [0.2, 0.2],
    "matricula": [500.0, 500.0],
}, index=["baja_exencion", "alta_exencion"])


# ---------------------------------------------------------------------------
# Preparación para modelar
# ---------------------------------------------------------------------------
def datos_modelo(df: pd.DataFrame) -> pd.DataFrame:
    """Subconjunto con nombres cortos, sin nulos y con la variable binaria objetivo."""
    datos = (df.rename(columns=RENOMBRE_MODELO)[list(RENOMBRE_MODELO.values())]
             .dropna()
             .copy())
    datos["alta_cobertura"] = (datos["cobertura"] >= UMBRAL_COBERTURA_OK).astype(int)
    return datos


def comprobar_normalidad(datos: pd.DataFrame, n: int = N_SHAPIRO) -> dict:
    """Shapiro-Wilk sobre una submuestra, para cobertura y exención personal."""
    sub = datos.sample(n=n, random_state=SEED)
    resultado = {}
    for var in ["cobertura", "ex_personal"]:
        prueba = stats.shapiro(sub[var])
        resultado[var] = {"W": round(float(prueba.statistic), 4),
                          "p_valor": float(prueba.pvalue)}
    return resultado


# ---------------------------------------------------------------------------
# Modelos
# ---------------------------------------------------------------------------
def ajustar_ols_simple(datos: pd.DataFrame):
    """OLS: cobertura ~ exención personal. Devuelve el modelo ajustado."""
    return smf.ols("cobertura ~ ex_personal", data=datos).fit()


def ajustar_ols_multiple(datos: pd.DataFrame):
    """OLS: cobertura ~ las tres exenciones + matrícula. Devuelve el modelo ajustado."""
    return smf.ols("cobertura ~ ex_personal + ex_religiosa + ex_medica + matricula",
                   data=datos).fit()


def ajustar_logit(datos: pd.DataFrame):
    """Logística: P(cobertura ≥ 90 %) ~ las mismas variables. Devuelve el ajustado."""
    X = sm.add_constant(datos[PREDICTORAS])
    return sm.Logit(datos["alta_cobertura"], X).fit(disp=False)


# ---------------------------------------------------------------------------
# Lectura de los modelos
# ---------------------------------------------------------------------------
def tabla_ols(modelo) -> pd.DataFrame:
    """Coeficientes, error estándar, t, p e IC de un modelo OLS."""
    ic = modelo.conf_int()
    tabla = pd.DataFrame({
        "coeficiente": modelo.params.round(4),
        "error_estandar": modelo.bse.round(4),
        "t": modelo.tvalues.round(3),
        "p_valor": modelo.pvalues,
        "ic_95_inferior": ic[0].round(4),
        "ic_95_superior": ic[1].round(4),
    })
    tabla.index = [ETIQUETA_MODELO.get(i, i) for i in tabla.index]
    return tabla


def tabla_odds_ratios(logit) -> pd.DataFrame:
    """Odds ratios con IC 95 %.

    El OR es exp(coeficiente): dice por cuánto se multiplican las odds de
    alcanzar el umbral con cada punto porcentual adicional de la variable.
    Por debajo de 1 el efecto es negativo; si el IC no cruza el 1, es concluyente.
    """
    ic = np.exp(logit.conf_int())
    tabla = pd.DataFrame({
        "coeficiente": logit.params.round(4),
        "odds_ratio": np.exp(logit.params).round(4),
        "or_ic_95_inferior": ic[0].round(4),
        "or_ic_95_superior": ic[1].round(4),
        "p_valor": logit.pvalues,
    })
    tabla.index = [ETIQUETA_MODELO.get(i, i) for i in tabla.index]
    return tabla


def escenarios(ols_multiple, logit) -> pd.DataFrame:
    """Predicción para las dos escuelas hipotéticas de ESCENARIOS."""
    cobertura = ols_multiple.predict(ESCENARIOS)
    probabilidad = logit.predict(sm.add_constant(ESCENARIOS[PREDICTORAS], has_constant="add"))
    tabla = ESCENARIOS.copy()
    tabla["cobertura_esperada_pct"] = cobertura.round(2)
    tabla[f"prob_cobertura_{UMBRAL_COBERTURA_OK}"] = probabilidad.round(4)
    tabla.index = ["Escuela A (baja exención)", "Escuela B (alta exención)"]
    return tabla


# ---------------------------------------------------------------------------
# Figuras
# ---------------------------------------------------------------------------
def figura_regresion_simple(datos: pd.DataFrame, ols_simple) -> plt.Figure:
    """F20 — nube de puntos con la recta ajustada y su ecuación."""
    fig, ax = plt.subplots(figsize=(8, 5))
    ax.scatter(datos["ex_personal"], datos["cobertura"], s=14, alpha=0.35,
               color=estilo.AZUL, edgecolors="none")
    xs = np.linspace(0, datos["ex_personal"].max(), 100)
    b0, b1 = ols_simple.params["Intercept"], ols_simple.params["ex_personal"]
    ax.plot(xs, b0 + b1 * xs, color=estilo.NARANJA, linewidth=2.2)
    ax.annotate(f"cobertura = {b0:.1f} {b1:+.2f} · exención personal\n"
                f"R² = {ols_simple.rsquared:.3f}",
                (0.97, 0.06), xycoords="axes fraction", ha="right",
                fontsize=9.5, color=estilo.INK2)
    ax.set_title("Regresión lineal simple: cobertura ~ exención personal")
    ax.set_xlabel("% de exención personal")
    ax.set_ylabel("% completamente inmunizados")
    return fig


def figura_diagnostico(ols_simple, ols_multiple) -> plt.Figure:
    """F21 — residuos y QQ-plot de los dos modelos lineales.

    Es la figura que muestra dónde el modelo no cumple: la desviación en las
    colas del QQ-plot es la misma asimetría del fenómeno, vista desde el residuo.
    """
    fig, axs = plt.subplots(2, 2, figsize=(9.6, 7.6))
    for fila, (modelo, nombre) in enumerate([(ols_simple, "modelo simple"),
                                             (ols_multiple, "modelo múltiple")]):
        ax_r = axs[fila, 0]
        ax_r.scatter(modelo.fittedvalues, modelo.resid, s=10, alpha=0.35,
                     color=estilo.AZUL, edgecolors="none")
        ax_r.axhline(0, color=estilo.ROJO, linewidth=1.2, linestyle="--")
        ax_r.set_title(f"Residuos vs ajustados — {nombre}", fontsize=10.5)
        ax_r.set_xlabel("Valores ajustados")
        ax_r.set_ylabel("Residuos")

        ax_q = axs[fila, 1]
        sm.qqplot(modelo.resid, line="45", fit=True, ax=ax_q,
                  markerfacecolor=estilo.AZUL, markeredgecolor="none",
                  markersize=3.5, alpha=0.4)
        ax_q.get_lines()[1].set_color(estilo.ROJO)
        ax_q.set_title(f"QQ-plot de residuos — {nombre}", fontsize=10.5)
    return fig


def figura_curva_logistica(datos: pd.DataFrame, logit) -> plt.Figure:
    """F22 — curva de probabilidad, con las demás variables en su mediana."""
    xs = np.linspace(0, float(datos["ex_personal"].quantile(0.99)), 200)
    grid = pd.DataFrame({
        "const": 1.0,
        "ex_personal": xs,
        "ex_religiosa": float(datos["ex_religiosa"].median()),
        "ex_medica": float(datos["ex_medica"].median()),
        "matricula": float(datos["matricula"].median()),
    })
    probs = logit.predict(grid)
    pred = logit.predict(sm.add_constant(ESCENARIOS[PREDICTORAS], has_constant="add"))

    fig, ax = plt.subplots(figsize=(8, 5))
    rng = np.random.default_rng(SEED)
    jitter = rng.uniform(-0.03, 0.03, len(datos))  # separa los puntos apilados en 0 y 1
    ax.scatter(datos["ex_personal"], datos["alta_cobertura"] + jitter, s=8, alpha=0.18,
               color=estilo.MUTED, edgecolors="none",
               label=f"Escuelas (1 = cobertura ≥ {UMBRAL_COBERTURA_OK}%)")
    ax.plot(xs, probs, color=estilo.AZUL, linewidth=2.4, label="Probabilidad predicha")
    for nombre, color in [("baja_exencion", estilo.VERDE), ("alta_exencion", estilo.ROJO)]:
        px, py = ESCENARIOS.loc[nombre, "ex_personal"], pred[nombre]
        ax.plot([px], [py], "o", color=color, markersize=9)
        ax.annotate(f"{py:.2f}", (px, py), xytext=(10, 6), textcoords="offset points",
                    fontsize=9.5, color=estilo.INK2)
    ax.set_xlim(0, xs.max())
    ax.set_title(f"Probabilidad de alcanzar cobertura ≥ {UMBRAL_COBERTURA_OK}% "
                 f"según exención personal")
    ax.set_xlabel("% de exención personal")
    ax.set_ylabel("Probabilidad")
    ax.legend(loc="center right")
    return fig


def figura_odds_ratios(logit) -> plt.Figure:
    """F23 — odds ratios con IC 95 %, en escala logarítmica."""
    ic = np.exp(logit.conf_int())
    orat = np.exp(logit.params)
    nombres = [ETIQUETA_MODELO[v] for v in PREDICTORAS]

    fig, ax = plt.subplots(figsize=(8.4, 4.2))
    for i, v in enumerate(PREDICTORAS):
        ax.plot([ic.loc[v, 0], ic.loc[v, 1]], [i, i], color=estilo.AZUL, linewidth=2)
        ax.plot([orat[v]], [i], "o", color=estilo.AZUL, markersize=8)
        ax.annotate(f"{orat[v]:.3f}", (orat[v], i), xytext=(0, 10),
                    textcoords="offset points", ha="center", fontsize=9, color=estilo.INK2)
    ax.axvline(1, color=estilo.BASELINE, linewidth=1.2)
    ax.annotate("OR = 1 · sin efecto", (1, -0.5), ha="right", va="center",
                xytext=(-6, 0), textcoords="offset points",
                fontsize=8.5, color=estilo.MUTED)
    ax.set_yticks(range(len(nombres)), nombres)
    ax.set_ylim(len(nombres) - 0.5, -0.7)  # invertido, con aire para las etiquetas
    ax.set_xscale("log")
    ax.set_xticks([0.6, 0.7, 0.8, 0.9, 1.0])
    ax.xaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda v, _: f"{v:g}"))
    ax.xaxis.set_minor_formatter(matplotlib.ticker.NullFormatter())
    ax.set_xlabel(f"Odds ratio (IC 95%, escala log) — por debajo de 1 reduce la "
                  f"probabilidad de cobertura ≥ {UMBRAL_COBERTURA_OK}%", fontsize=9.5)
    ax.set_title("Efecto de cada variable sobre las odds de alta cobertura")
    return fig


def figura_escenarios(ols_multiple, logit) -> plt.Figure:
    """F24 — las dos escuelas hipotéticas, en cobertura esperada y en probabilidad."""
    tabla = escenarios(ols_multiple, logit)
    etiquetas = ["Baja exención\n(personal 2%)", "Alta exención\n(personal 8%)"]
    colores = [estilo.AZUL, estilo.ROJO]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(9.6, 4.2))
    b1 = ax1.bar(etiquetas, tabla["cobertura_esperada_pct"].values, color=colores,
                 edgecolor=estilo.SURFACE, width=0.55)
    estilo.etiquetar_barras(ax1, b1, "{:.1f}%")
    ax1.axhline(UMBRAL_COBERTURA_OK, color=estilo.INK2, linewidth=1.1, linestyle="--")
    ax1.annotate(f"umbral {UMBRAL_COBERTURA_OK}%", (0.98, UMBRAL_COBERTURA_OK),
                 xycoords=("axes fraction", "data"), ha="right", va="bottom",
                 fontsize=8.5, color=estilo.MUTED)
    ax1.set_title("Cobertura esperada (modelo lineal)")
    ax1.set_ylabel("% completamente inmunizados")
    ax1.set_ylim(0, 100)

    b2 = ax2.bar(etiquetas, tabla[f"prob_cobertura_{UMBRAL_COBERTURA_OK}"].values,
                 color=colores, edgecolor=estilo.SURFACE, width=0.55)
    estilo.etiquetar_barras(ax2, b2, "{:.2f}")
    ax2.set_title(f"Probabilidad de cobertura ≥ {UMBRAL_COBERTURA_OK}% (modelo logístico)")
    ax2.set_ylabel("Probabilidad")
    ax2.set_ylim(0, 1)
    return fig


# ---------------------------------------------------------------------------
# Etapa completa
# ---------------------------------------------------------------------------
def analizar(df: pd.DataFrame) -> dict:
    """Ejecuta la etapa de regresión: modelos + tablas + figuras F20–F24."""
    datos = datos_modelo(df)
    m1 = ajustar_ols_simple(datos)
    m2 = ajustar_ols_multiple(datos)
    logit = ajustar_logit(datos)

    guardar_tabla(tabla_ols(m1), "14_ols_simple")
    guardar_tabla(tabla_ols(m2), "15_ols_multiple")
    guardar_tabla(tabla_odds_ratios(logit), "16_logit_odds_ratios")
    guardar_tabla(escenarios(m2, logit), "17_escenarios")

    for fig, nombre in [
        (figura_regresion_simple(datos, m1), "F20_regresion_simple.png"),
        (figura_diagnostico(m1, m2), "F21_diagnostico_residuos.png"),
        (figura_curva_logistica(datos, logit), "F22_curva_logistica.png"),
        (figura_odds_ratios(logit), "F23_odds_ratios.png"),
        (figura_escenarios(m2, logit), "F24_escenarios.png"),
    ]:
        estilo.guardar(fig, nombre)

    pred = escenarios(m2, logit)
    return {
        "n_modelos": len(datos),
        "shapiro_wilk_n500": comprobar_normalidad(datos),
        "ols_simple": {
            "intercepto": round(float(m1.params["Intercept"]), 4),
            "beta_ex_personal": round(float(m1.params["ex_personal"]), 4),
            "r2": round(float(m1.rsquared), 4),
            "p_valor_beta": float(m1.pvalues["ex_personal"]),
        },
        "ols_multiple": {
            "coeficientes": {k: round(float(v), 4) for k, v in m2.params.items()},
            "p_valores": {k: float(v) for k, v in m2.pvalues.items()},
            "r2": round(float(m2.rsquared), 4),
            "r2_ajustado": round(float(m2.rsquared_adj), 4),
        },
        "logit": {
            "coeficientes": {k: round(float(v), 4) for k, v in logit.params.items()},
            "odds_ratios": {k: round(float(v), 4) for k, v in np.exp(logit.params).items()},
            "or_ic_95": {k: [round(float(np.exp(logit.conf_int()).loc[k, 0]), 4),
                             round(float(np.exp(logit.conf_int()).loc[k, 1]), 4)]
                         for k in logit.params.index},
            "pseudo_r2": round(float(logit.prsquared), 4),
            "p_valor_lr": float(logit.llr_pvalue),
        },
        "escenarios": {
            "definicion": {
                "baja_exencion": "personal 2%, religiosa 1%, médica 0.2%, matrícula 500",
                "alta_exencion": "personal 8%, religiosa 2%, médica 0.2%, matrícula 500",
            },
            "cobertura_esperada_ols": dict(zip(
                ["baja_exencion", "alta_exencion"],
                pred["cobertura_esperada_pct"].tolist())),
            "prob_cobertura_90_logit": dict(zip(
                ["baja_exencion", "alta_exencion"],
                pred[f"prob_cobertura_{UMBRAL_COBERTURA_OK}"].tolist())),
        },
    }
