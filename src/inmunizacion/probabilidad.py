# -*- coding: utf-8 -*-
"""
Etapa 2 — Probabilidad
======================

El análisis exploratorio dice que hay relación. Esta etapa la traduce a riesgo:
si elijo una escuela al azar, ¿qué probabilidad tiene de estar por debajo del
umbral de inmunidad de grupo, y cuánto cambia esa probabilidad al saber su nivel
de exención personal?

Eventos definidos sobre una escuela elegida al azar:
    A — cobertura alta:        ≥ 95 %
    B — exención personal alta: ≥ 5 %
    D — baja cobertura:        < 90 %  (bajo el umbral de inmunidad de grupo)

Funciones de cálculo:
    eventos()            probabilidades básicas y condicionales sobre A y B
    riesgo_condicional() probabilidad total y teorema de Bayes sobre D
    simulacion()         validación por Monte Carlo

Funciones de figura (F10–F12): devuelven la figura, no la guardan.

Autor: Samuel Galeano
"""

from __future__ import annotations

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from . import estilo
from .config import (
    COL_COBERTURA,
    COL_PERSONAL,
    N_SIMULACIONES,
    SEED,
    UMBRAL_ALTA_COBERTURA,
    UMBRAL_ALTA_EXENCION,
    UMBRAL_COBERTURA_OK,
)
from .tablas import guardar_tabla


# ---------------------------------------------------------------------------
# Cálculo
# ---------------------------------------------------------------------------
def _indicadores(df: pd.DataFrame) -> tuple[pd.Series, pd.Series, pd.Series]:
    """Series booleanas de los tres eventos del estudio."""
    A = df[COL_COBERTURA] >= UMBRAL_ALTA_COBERTURA
    B = df[COL_PERSONAL] >= UMBRAL_ALTA_EXENCION
    D = df[COL_COBERTURA] < UMBRAL_COBERTURA_OK
    return A, B, D


def eventos(df: pd.DataFrame) -> dict:
    """Probabilidades de A (cobertura ≥95 %) y B (exención personal ≥5 %).

    Incluye la verificación de la ley de la multiplicación, P(B)·P(A|B) = P(A∩B),
    como control de que el cálculo es internamente consistente.
    """
    A, B, _ = _indicadores(df)
    p_a, p_b = float(A.mean()), float(B.mean())
    p_ab = float((A & B).mean())
    return {
        "P(A)": round(p_a, 4),
        "P(B)": round(p_b, 4),
        "P(A∩B)": round(p_ab, 4),
        "P(A∪B)": round(p_a + p_b - p_ab, 4),
        "P(A|B)": round(p_ab / p_b, 4),
        "P(B|A)": round(p_ab / p_a, 4),
        "verificacion_multiplicacion": round(p_b * (p_ab / p_b), 4),
    }


def riesgo_condicional(df: pd.DataFrame) -> dict:
    """Riesgo de baja cobertura (D) según el nivel de exención personal.

    Particiona la población en B y Bᶜ, aplica la ley de la probabilidad total y
    da la vuelta al condicionamiento con el teorema de Bayes. P(B|D) es la cifra
    que importa para decidir: qué parte del problema vive en el grupo de riesgo.
    """
    _, B, D = _indicadores(df)
    p_b, p_d = float(B.mean()), float(D.mean())
    p_d_dado_b = float((D & B).mean()) / p_b
    p_d_dado_nb = float((D & ~B).mean()) / float((~B).mean())
    return {
        "P(D)": round(p_d, 4),
        "P(D|B)": round(p_d_dado_b, 4),
        "P(D|B^c)": round(p_d_dado_nb, 4),
        "P(D)_prob_total": round(p_d_dado_b * p_b + p_d_dado_nb * (1 - p_b), 4),
        "P(B|D)_bayes": round(p_d_dado_b * p_b / p_d, 4),
        "razon_de_riesgo": round(p_d_dado_b / p_d_dado_nb, 2),
    }


def simulacion(df: pd.DataFrame, n_sim: int = N_SIMULACIONES) -> dict:
    """Monte Carlo: n_sim selecciones al azar con reemplazo.

    No aporta información nueva —las probabilidades ya se conocen exactamente—,
    pero sí una comprobación independiente: si la simulación converge a los
    valores analíticos, las cifras no son un artefacto del cálculo.
    """
    rng = np.random.default_rng(SEED)
    muestra = df.iloc[rng.integers(0, len(df), n_sim)]
    E_sim = muestra[COL_PERSONAL] >= UMBRAL_ALTA_EXENCION
    D_sim = muestra[COL_COBERTURA] < UMBRAL_COBERTURA_OK

    _, B, D = _indicadores(df)
    return {
        "n_simulaciones": n_sim,
        "simulado": {
            "P(E)": round(float(E_sim.mean()), 4),
            "P(D)": round(float(D_sim.mean()), 4),
            "P(D∩E)": round(float((D_sim & E_sim).mean()), 4),
            "P(D|E)": round(float((D_sim & E_sim).mean() / E_sim.mean()), 4),
        },
        "analitico": {
            "P(E)": round(float(B.mean()), 4),
            "P(D)": round(float(D.mean()), 4),
            "P(D∩E)": round(float((D & B).mean()), 4),
            "P(D|E)": round(float((D & B).mean() / B.mean()), 4),
        },
    }


# ---------------------------------------------------------------------------
# Figuras
# ---------------------------------------------------------------------------
def figura_eventos(df: pd.DataFrame) -> plt.Figure:
    """F10 — probabilidades de los eventos básicos."""
    p = eventos(df)
    claves = ["P(A)", "P(B)", "P(A∩B)", "P(A∪B)"]
    valores = [p[k] for k in claves]

    fig, ax = plt.subplots(figsize=(6.8, 4.2))
    barras = ax.bar(claves, valores, color=estilo.AZUL, edgecolor=estilo.SURFACE, width=0.6)
    estilo.etiquetar_barras(ax, barras, "{:.3f}")
    estilo.titulo_con_nota(
        ax, "Probabilidades del experimento A",
        f"A: cobertura ≥ {UMBRAL_ALTA_COBERTURA}%   ·   "
        f"B: exención personal ≥ {UMBRAL_ALTA_EXENCION}%")
    ax.set_ylabel("Probabilidad")
    ax.set_ylim(0, max(valores) * 1.18)
    return fig


def figura_riesgo(df: pd.DataFrame) -> plt.Figure:
    """F11 — riesgo de baja cobertura global y condicionado al nivel de exención."""
    r = riesgo_condicional(df)
    claves = ["P(D)\nglobal", "P(D | B)\nalta exención", "P(D | Bᶜ)\nbaja exención"]
    valores = [r["P(D)"], r["P(D|B)"], r["P(D|B^c)"]]

    fig, ax = plt.subplots(figsize=(6.8, 4.2))
    barras = ax.bar(claves, valores, color=[estilo.MUTED, estilo.ROJO, estilo.AZUL],
                    edgecolor=estilo.SURFACE, width=0.55)
    estilo.etiquetar_barras(ax, barras, "{:.3f}")
    ax.set_title(f"Riesgo de baja cobertura (D: cobertura < {UMBRAL_COBERTURA_OK}%)")
    ax.set_ylabel("Probabilidad")
    ax.set_ylim(0, 1)
    return fig


def figura_montecarlo(df: pd.DataFrame) -> plt.Figure:
    """F12 — convergencia de la simulación a los valores analíticos."""
    s = simulacion(df)
    claves = list(s["simulado"])
    x = np.arange(len(claves))
    w = 0.38

    fig, ax = plt.subplots(figsize=(7.6, 4.4))
    b1 = ax.bar(x - w / 2, [s["analitico"][k] for k in claves], w,
                label="Analítico", color=estilo.AZUL, edgecolor=estilo.SURFACE)
    b2 = ax.bar(x + w / 2, [s["simulado"][k] for k in claves], w,
                label=f"Simulación (n={s['n_simulaciones']:,})".replace(",", "."),
                color=estilo.VERDE, edgecolor=estilo.SURFACE)
    estilo.etiquetar_barras(ax, b1, "{:.3f}")
    estilo.etiquetar_barras(ax, b2, "{:.3f}")
    ax.set_xticks(x, claves)
    ax.set_title("Monte Carlo vs cálculo analítico")
    ax.set_ylabel("Probabilidad")
    ax.set_ylim(0, 1)
    ax.legend()
    return fig


# ---------------------------------------------------------------------------
# Etapa completa
# ---------------------------------------------------------------------------
def analizar(df: pd.DataFrame) -> dict:
    """Ejecuta la etapa de probabilidad: métricas + tablas + figuras F10–F12."""
    ev = eventos(df)
    riesgo = riesgo_condicional(df)
    sim = simulacion(df)

    guardar_tabla(pd.DataFrame({"probabilidad": pd.Series(ev)}), "08_probabilidad_eventos")
    guardar_tabla(pd.DataFrame({"probabilidad": pd.Series(riesgo)}), "09_probabilidad_riesgo")
    guardar_tabla(pd.DataFrame({"analitico": pd.Series(sim["analitico"]),
                                "simulado": pd.Series(sim["simulado"])}),
                  "10_montecarlo_vs_analitico")

    for fig, nombre in [
        (figura_eventos(df), "F10_probabilidades_eventos.png"),
        (figura_riesgo(df), "F11_probabilidad_condicional_riesgo.png"),
        (figura_montecarlo(df), "F12_simulacion_montecarlo.png"),
    ]:
        estilo.guardar(fig, nombre)

    return {"experimento_A": ev, "experimento_B": riesgo, "experimento_C_simulacion": sim}
