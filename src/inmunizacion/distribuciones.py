# -*- coding: utf-8 -*-
"""
Etapa 3 — Variables aleatorias y distribuciones
===============================================

Se modelan tres cantidades del sistema con la distribución que les corresponde
por su naturaleza, y se contrasta cada modelo teórico contra una simulación:

    X ~ Binomial   ¿cuántas escuelas con alta exención salen en una muestra de 30?
                   (conteo de éxitos en n ensayos independientes)
    Y ~ Normal     ¿qué cobertura tiene una escuela al azar?
                   (variable continua; se comprueba dónde falla el supuesto)
    Z ~ Poisson    ¿cuántos estudiantes sin esquema completo hay por escuela?
                   (conteo de eventos poco frecuentes por unidad)

Funciones de figura (F13–F15): devuelven la figura, no la guardan.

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
    COL_MATRICULA,
    COL_PERSONAL,
    N_SIMULACIONES,
    SEED,
    UMBRAL_ALTA_EXENCION,
)
from .tablas import guardar_tabla

N_MUESTRA_BINOMIAL = 30  # tamaño de una inspección rutinaria de escuelas


# ---------------------------------------------------------------------------
# Cálculo
# ---------------------------------------------------------------------------
def binomial(df: pd.DataFrame, n: int = N_MUESTRA_BINOMIAL) -> dict:
    """X ~ Binomial(n, p): escuelas con alta exención personal en una muestra de n."""
    p = float((df[COL_PERSONAL] >= UMBRAL_ALTA_EXENCION).mean())
    sim = stats.binom.rvs(n=n, p=p, size=N_SIMULACIONES, random_state=SEED)
    return {
        "n": n,
        "p": round(p, 4),
        "media_teorica": round(n * p, 4),
        "varianza_teorica": round(n * p * (1 - p), 4),
        "P(X=10)": round(float(stats.binom.pmf(10, n, p)), 4),
        "P(X>=12)": round(float(1 - stats.binom.cdf(11, n, p)), 4),
        "media_simulada": round(float(sim.mean()), 4),
        "varianza_simulada": round(float(sim.var()), 4),
    }


def normal(df: pd.DataFrame) -> dict:
    """Y ~ Normal(μ, σ): cobertura de una escuela elegida al azar."""
    y = df[COL_COBERTURA].dropna()
    mu, sigma = float(y.mean()), float(y.std())
    return {
        "media": round(mu, 4),
        "sd": round(sigma, 4),
        "P(Y>95)": round(float(1 - stats.norm.cdf(95, mu, sigma)), 4),
        "P(85<=Y<=92)": round(float(stats.norm.cdf(92, mu, sigma)
                                   - stats.norm.cdf(85, mu, sigma)), 4),
    }


def estudiantes_sin_esquema(df: pd.DataFrame) -> pd.Series:
    """Z = matrícula × (1 − cobertura/100): estudiantes no inmunizados por escuela."""
    return (df[COL_MATRICULA] * (1 - df[COL_COBERTURA] / 100)).dropna()


def poisson(df: pd.DataFrame) -> dict:
    """Z ~ Poisson(λ): estudiantes sin esquema completo por escuela.

    La propiedad Var(Z) = λ es la firma de la Poisson: se comprueba contra la
    simulación para verificar que el modelo se comporta como debe.
    """
    z = estudiantes_sin_esquema(df)
    lam = float(z.mean())
    sim = stats.poisson.rvs(mu=lam, size=N_SIMULACIONES, random_state=SEED)
    return {
        "lambda": round(lam, 4),
        "total_estudiantes_sin_esquema": int(round(z.sum())),
        "P(Z=5)": float(stats.poisson.pmf(5, lam)),
        "P(Z>=20)": round(float(1 - stats.poisson.cdf(19, lam)), 6),
        "media_simulada": round(float(sim.mean()), 4),
        "varianza_simulada": round(float(sim.var()), 4),
    }


# ---------------------------------------------------------------------------
# Figuras
# ---------------------------------------------------------------------------
def figura_binomial(df: pd.DataFrame, n: int = N_MUESTRA_BINOMIAL) -> plt.Figure:
    """F13 — PMF teórica contra frecuencias simuladas."""
    p = float((df[COL_PERSONAL] >= UMBRAL_ALTA_EXENCION).mean())
    sim = stats.binom.rvs(n=n, p=p, size=N_SIMULACIONES, random_state=SEED)
    ks = np.arange(0, n + 1)

    fig, ax = plt.subplots(figsize=(8, 4.6))
    ax.bar(ks, stats.binom.pmf(ks, n, p), color=estilo.AZUL,
           edgecolor=estilo.SURFACE, width=0.8, label="PMF teórica")
    frec = np.bincount(sim, minlength=n + 1) / len(sim)
    ax.plot(ks, frec[: n + 1], "o", color=estilo.NARANJA, markersize=5,
            label=f"Frecuencia simulada (n={N_SIMULACIONES:,})".replace(",", "."))
    ax.set_title(f"X ~ Binomial(n={n}, p={p:.3f}) — escuelas con alta exención en una muestra")
    ax.set_xlabel(f"k (escuelas con exención personal ≥ {UMBRAL_ALTA_EXENCION}%)")
    ax.set_ylabel("Probabilidad")
    ax.legend()
    return fig


def figura_normal(df: pd.DataFrame) -> plt.Figure:
    """F14 — datos observados contra la normal ajustada.

    La figura documenta el desajuste en la cola izquierda: la normal es útil para
    situar el grueso de la distribución, no para estimar el riesgo extremo.
    """
    y = df[COL_COBERTURA].dropna()
    mu, sigma = float(y.mean()), float(y.std())

    fig, ax = plt.subplots(figsize=(8, 4.6))
    ax.hist(y, bins=30, density=True, color=estilo.AZUL, alpha=0.85,
            edgecolor=estilo.SURFACE, label="Datos observados")
    xs = np.linspace(y.min(), y.max(), 300)
    ax.plot(xs, stats.norm.pdf(xs, mu, sigma), color=estilo.NARANJA, linewidth=2,
            label=f"Normal(μ={mu:.1f}, σ={sigma:.1f})")
    ax.set_title("Y — cobertura de inmunización y su aproximación normal")
    ax.set_xlabel("% completamente inmunizados")
    ax.set_ylabel("Densidad")
    ax.legend(loc="upper left")
    return fig


def figura_poisson(df: pd.DataFrame) -> plt.Figure:
    """F15 — PMF de Poisson contra frecuencias simuladas."""
    lam = float(estudiantes_sin_esquema(df).mean())
    sim = stats.poisson.rvs(mu=lam, size=N_SIMULACIONES, random_state=SEED)
    ks = np.arange(int(lam * 0.4), int(lam * 1.7))

    fig, ax = plt.subplots(figsize=(8, 4.6))
    ax.bar(ks, stats.poisson.pmf(ks, lam), color=estilo.AZUL,
           edgecolor=estilo.SURFACE, width=0.8, label="PMF teórica")
    frec = np.bincount(sim, minlength=ks.max() + 1) / len(sim)
    ax.plot(ks, frec[ks], "o", color=estilo.NARANJA, markersize=4,
            label=f"Frecuencia simulada (n={N_SIMULACIONES:,})".replace(",", "."))
    ax.set_title(f"Z ~ Poisson(λ={lam:.1f}) — estudiantes sin esquema completo por escuela")
    ax.set_xlabel("k (estudiantes no inmunizados)")
    ax.set_ylabel("Probabilidad")
    ax.legend()
    return fig


# ---------------------------------------------------------------------------
# Etapa completa
# ---------------------------------------------------------------------------
def analizar(df: pd.DataFrame) -> dict:
    """Ejecuta la etapa de distribuciones: métricas + tabla + figuras F13–F15."""
    b, nrm, poi = binomial(df), normal(df), poisson(df)

    guardar_tabla(pd.DataFrame({
        "X ~ Binomial": pd.Series(b),
        "Y ~ Normal": pd.Series(nrm),
        "Z ~ Poisson": pd.Series(poi),
    }), "11_distribuciones")

    for fig, nombre in [
        (figura_binomial(df), "F13_binomial.png"),
        (figura_normal(df), "F14_normal.png"),
        (figura_poisson(df), "F15_poisson.png"),
    ]:
        estilo.guardar(fig, nombre)

    return {"binomial_X": b, "normal_Y": nrm, "poisson_Z": poi}
