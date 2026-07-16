# -*- coding: utf-8 -*-
"""
Análisis estadístico de la inmunización escolar en el Estado de Washington (2014-2015)
=======================================================================================

Pipeline unificado del proyecto: integra el análisis exploratorio (originalmente
desarrollado en R, ver src/preparacion_datos.R) con el análisis probabilístico,
inferencial y de regresión, sobre la base analítica de 2.441 escuelas.

Etapas:
    1. eda()            Análisis exploratorio: descriptivos, distribuciones,
                        exenciones por tipo, territorio, cuartiles.
    2. probabilidad()   Eventos de riesgo, probabilidad total, teorema de Bayes
                        y simulación Monte Carlo.
    3. distribuciones() Modelado con variables aleatorias: Binomial, Normal y Poisson.
    4. muestreo()       Muestreo aleatorio simple, estratificado y por conglomerados.
    5. inferencia()     Intervalos de confianza y pruebas de hipótesis (Welch).
    6. regresion()      Correlaciones, regresión lineal simple/múltiple y logística.

Uso:
    python src/analisis_inmunizacion.py

Salidas:
    reports/figures/*.png            figuras del informe
    reports/tables/*.csv             tablas de apoyo
    reports/resultados.json          todas las métricas calculadas

Autor: Samuel Galeano
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import matplotlib

if "ipykernel" not in sys.modules:  # backend sin ventana al ejecutar como script
    matplotlib.use("Agg")

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import statsmodels.api as sm
import statsmodels.formula.api as smf
from matplotlib.colors import LinearSegmentedColormap
from scipy import stats

# ---------------------------------------------------------------------------
# Rutas y constantes
# ---------------------------------------------------------------------------
BASE_DIR = Path(__file__).resolve().parents[1]
DATA_ANALITICA = BASE_DIR / "data" / "BaseWH_analitica.csv"
DATA_LIMPIA = BASE_DIR / "data" / "BaseWH_limpia.csv"
FIG_DIR = BASE_DIR / "reports" / "figures"
TAB_DIR = BASE_DIR / "reports" / "tables"
RESULTS_JSON = BASE_DIR / "reports" / "resultados.json"

SEED = 42

COL_COBERTURA = "percent_complete_for_all_immunizations"
COL_PERSONAL = "percent_with_personal_exemption"
COL_RELIGIOSA = "percent_with_religious_exemption"
COL_MEDICA = "percent_with_medical_exemption"
COL_MATRICULA = "k_12_enrollment"

UMBRAL_ALTA_COBERTURA = 95   # evento A: cobertura sobresaliente
UMBRAL_COBERTURA_OK = 90     # umbral de referencia epidemiológica (inmunidad de grupo)
UMBRAL_ALTA_EXENCION = 5     # evento B: exención personal alta

# ---------------------------------------------------------------------------
# Estilo visual (paleta validada para accesibilidad, superficie clara)
# ---------------------------------------------------------------------------
SURFACE = "#fcfcfb"
INK = "#0b0b0b"
INK2 = "#52514e"
MUTED = "#898781"
GRID = "#e1e0d9"
BASELINE = "#c3c2b7"

AZUL = "#2a78d6"      # serie principal / grupo de referencia
VERDE = "#008300"     # serie 2
MAGENTA = "#e87ba4"   # serie 3 (siempre con etiqueta directa)
AMARILLO = "#eda100"  # serie 4 (siempre con etiqueta directa)
NARANJA = "#eb6834"   # curvas/ajustes superpuestos
ROJO = "#e34948"      # polo de riesgo (alta exención)

COLOR_EXENCION = {"Personal": AZUL, "Religiosa": VERDE, "Médica": MAGENTA}
BLUES_ORDINAL = ["#86b6ef", "#3987e5", "#1c5cab", "#0d366b"]  # cuartiles Q1..Q4
CMAP_DIVERGENTE = LinearSegmentedColormap.from_list(
    "azul_rojo", ["#104281", "#2a78d6", "#f0efec", "#e34948", "#8f2322"]
)


def configurar_estilo() -> None:
    """Estilo homogéneo para todas las figuras del proyecto."""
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


def _guardar(fig: plt.Figure, nombre: str) -> None:
    FIG_DIR.mkdir(parents=True, exist_ok=True)
    fig.tight_layout()
    fig.savefig(FIG_DIR / nombre, bbox_inches="tight")
    plt.close(fig)


def _etiquetar_barras(ax: plt.Axes, barras, fmt: str = "{:.2f}", dy: float = 0.0) -> None:
    """Etiqueta directa sobre cada barra, en tinta secundaria (nunca el color de la serie)."""
    for b in barras:
        ax.annotate(
            fmt.format(b.get_height()),
            (b.get_x() + b.get_width() / 2, b.get_height() + dy),
            ha="center", va="bottom", fontsize=9, color=INK2,
        )


# ---------------------------------------------------------------------------
# 0. Carga y validación
# ---------------------------------------------------------------------------
def cargar_datos() -> pd.DataFrame:
    """Carga la base analítica (2.441 escuelas) y valida su estructura."""
    df = pd.read_csv(DATA_ANALITICA)
    df = df.drop(columns=[c for c in df.columns if c.startswith("_row")], errors="ignore")

    requeridas = [COL_COBERTURA, COL_PERSONAL, COL_RELIGIOSA, COL_MEDICA,
                  COL_MATRICULA, "county", "school_district", "esd"]
    faltantes = [c for c in requeridas if c not in df.columns]
    if faltantes:
        raise ValueError(f"Faltan columnas requeridas en la base analítica: {faltantes}")

    fuera_rango = int(((df[COL_COBERTURA] < 0) | (df[COL_COBERTURA] > 100)).sum())
    if fuera_rango:
        raise ValueError(f"{fuera_rango} registros con cobertura fuera de [0, 100]")

    return df


# ---------------------------------------------------------------------------
# 1. Análisis exploratorio (EDA)
# ---------------------------------------------------------------------------
def eda(df: pd.DataFrame) -> dict:
    res: dict = {}
    n_limpia = len(pd.read_csv(DATA_LIMPIA)) if DATA_LIMPIA.exists() else None
    res["n_escuelas"] = len(df)
    res["n_escuelas_base_limpia"] = n_limpia
    res["n_condados"] = int(df["county"].nunique())
    res["n_distritos"] = int(df["school_district"].nunique())

    # --- Descriptivos globales -------------------------------------------
    vars_desc = [COL_COBERTURA, COL_PERSONAL, COL_RELIGIOSA, COL_MEDICA,
                 "percent_with_any_exemption", COL_MATRICULA]
    tabla = df[vars_desc].agg(["count", "mean", "std", "min",
                               lambda s: s.quantile(0.25), "median",
                               lambda s: s.quantile(0.75), "max",
                               "skew", "kurt"]).T
    tabla.columns = ["n", "media", "sd", "min", "p25", "mediana", "p75",
                     "max", "asimetria", "curtosis"]
    TAB_DIR.mkdir(parents=True, exist_ok=True)
    tabla.round(4).to_csv(TAB_DIR / "descriptivos_globales.csv", encoding="utf-8")
    res["descriptivos"] = tabla.round(4).to_dict(orient="index")

    cob = df[COL_COBERTURA].dropna()

    # F01 — distribución de la cobertura
    fig, ax = plt.subplots(figsize=(8, 4.6))
    ax.hist(cob, bins=30, color=AZUL, edgecolor=SURFACE, linewidth=0.8)
    ax.axvline(cob.mean(), color=INK2, linewidth=1.4, linestyle="--")
    ax.annotate(f"media = {cob.mean():.1f}%", (cob.mean(), ax.get_ylim()[1] * 0.95),
                ha="right", va="top", fontsize=9.5, color=INK2, xytext=(-6, 0),
                textcoords="offset points")
    ax.set_title("Cobertura de inmunización completa por escuela")
    ax.set_xlabel("% de estudiantes completamente inmunizados")
    ax.set_ylabel("Número de escuelas")
    _guardar(fig, "F01_distribucion_cobertura.png")

    # F02 — promedio de exención por tipo
    proms = {
        "Personal": df[COL_PERSONAL].mean(),
        "Religiosa": df[COL_RELIGIOSA].mean(),
        "Médica": df[COL_MEDICA].mean(),
    }
    res["exencion_promedio_pct"] = {k: round(float(v), 4) for k, v in proms.items()}
    fig, ax = plt.subplots(figsize=(6.4, 4.2))
    barras = ax.bar(list(proms), list(proms.values()),
                    color=[COLOR_EXENCION[k] for k in proms],
                    width=0.62, edgecolor=SURFACE)
    _etiquetar_barras(ax, barras, "{:.2f}%")
    ax.set_title("Exención promedio por tipo (nivel escuela)")
    ax.set_ylabel("% promedio de estudiantes exentos")
    _guardar(fig, "F02_exenciones_promedio_por_tipo.png")

    # F03 — participación de cada tipo dentro del total de exenciones (conteos)
    tot = {
        "Personal": df["number_with_personal_exemption"].sum(),
        "Religiosa": df["number_with_religious_exemption"].sum(),
        "Médica": df["number_with_medical_exemption"].sum(),
    }
    total = sum(tot.values())
    res["exencion_participacion_pct"] = {k: round(100 * float(v) / total, 2) for k, v in tot.items()}
    fig, ax = plt.subplots(figsize=(8, 2.6))
    izq = 0.0
    for tipo, n in tot.items():
        frac = n / total
        ax.barh([0], [frac], left=izq, color=COLOR_EXENCION[tipo],
                edgecolor=SURFACE, linewidth=2, height=0.55)
        x_txt = izq + frac / 2
        if frac > 0.12:
            ax.text(x_txt, 0, f"{tipo}\n{frac * 100:.1f}%", ha="center",
                    va="center", fontsize=9.5, color=SURFACE, fontweight="bold")
        else:
            ax.text(x_txt, 0.34, f"{tipo} {frac * 100:.1f}%", ha="center",
                    va="bottom", fontsize=9, color=INK2, clip_on=False)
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
    _guardar(fig, "F03_participacion_exenciones.png")

    # F04 — dispersión exención personal vs cobertura
    fig, ax = plt.subplots(figsize=(8, 5))
    d = df[[COL_PERSONAL, COL_COBERTURA]].dropna()
    ax.scatter(d[COL_PERSONAL], d[COL_COBERTURA], s=14, alpha=0.35,
               color=AZUL, edgecolors="none")
    coef = np.polyfit(d[COL_PERSONAL], d[COL_COBERTURA], 1)
    xs = np.linspace(0, d[COL_PERSONAL].max(), 100)
    ax.plot(xs, np.polyval(coef, xs), color=NARANJA, linewidth=2)
    ax.set_title("Exención personal vs cobertura de inmunización")
    ax.set_xlabel("% de exención personal")
    ax.set_ylabel("% completamente inmunizados")
    _guardar(fig, "F04_dispersion_personal_vs_cobertura.png")

    # F05 — cobertura promedio por ESD (top 15 por número de escuelas)
    top_esd = df["esd"].value_counts().head(15).index
    esd_prom = (df[df["esd"].isin(top_esd)]
                .groupby("esd")[COL_COBERTURA].mean()
                .sort_values())
    etiquetas = [e.replace("EDUCATIONAL SERVICE DISTRICT", "ESD").title() for e in esd_prom.index]
    res["cobertura_por_esd"] = {e: round(float(v), 2) for e, v in esd_prom.items()}
    fig, ax = plt.subplots(figsize=(8, 5.6))
    ax.barh(etiquetas, esd_prom.values, color=AZUL, edgecolor=SURFACE, height=0.68)
    for y, v in enumerate(esd_prom.values):
        ax.annotate(f"{v:.1f}", (v, y), xytext=(4, 0), textcoords="offset points",
                    va="center", fontsize=8.5, color=INK2)
    ax.set_title("Cobertura promedio por ESD (15 con más escuelas)")
    ax.set_xlabel("% completamente inmunizados (promedio)")
    ax.set_xlim(0, 100)
    _guardar(fig, "F05_cobertura_por_esd.png")

    # F06 — matriz de correlaciones (Pearson)
    vars_cor = [COL_COBERTURA, COL_PERSONAL, COL_RELIGIOSA, COL_MEDICA, COL_MATRICULA]
    nombres = ["Cobertura", "Ex. personal", "Ex. religiosa", "Ex. médica", "Matrícula"]
    corr = df[vars_cor].corr()
    res["correlaciones_pearson"] = {
        nombres[i]: round(float(corr.iloc[0, i]), 4) for i in range(1, len(nombres))
    }
    fig, ax = plt.subplots(figsize=(6.8, 5.4))
    im = ax.imshow(corr.values, cmap=CMAP_DIVERGENTE, vmin=-1, vmax=1)
    ax.set_xticks(range(len(nombres)), nombres, rotation=30, ha="right")
    ax.set_yticks(range(len(nombres)), nombres)
    for i in range(len(nombres)):
        for j in range(len(nombres)):
            v = corr.values[i, j]
            ax.text(j, i, f"{v:.2f}", ha="center", va="center", fontsize=9,
                    color=SURFACE if abs(v) > 0.55 else INK)
    ax.set_title("Correlaciones (Pearson) entre variables del estudio")
    ax.grid(False)
    fig.colorbar(im, ax=ax, shrink=0.8)
    _guardar(fig, "F06_correlaciones.png")

    # F07 — cobertura por cuartiles de exención personal + prueba t (Q4 < Q1)
    df_q = df[[COL_PERSONAL, COL_COBERTURA]].dropna().copy()
    df_q["cuartil"] = pd.qcut(df_q[COL_PERSONAL], 4, labels=["Q1", "Q2", "Q3", "Q4"])
    grupos = [df_q.loc[df_q["cuartil"] == q, COL_COBERTURA].values
              for q in ["Q1", "Q2", "Q3", "Q4"]]
    fig, ax = plt.subplots(figsize=(7.6, 5))
    cajas = ax.boxplot(grupos, tick_labels=["Q1 (baja)", "Q2", "Q3", "Q4 (alta)"],
                       patch_artist=True, widths=0.55,
                       medianprops={"color": INK, "linewidth": 1.6},
                       whiskerprops={"color": MUTED}, capprops={"color": MUTED},
                       flierprops={"marker": "o", "markersize": 3.5,
                                   "markerfacecolor": MUTED, "markeredgecolor": "none",
                                   "alpha": 0.5})
    for caja, color in zip(cajas["boxes"], BLUES_ORDINAL):
        caja.set_facecolor(color)
        caja.set_edgecolor(SURFACE)
    ax.set_title("Cobertura según cuartil de exención personal")
    ax.set_xlabel("Cuartil de % de exención personal")
    ax.set_ylabel("% completamente inmunizados")
    _guardar(fig, "F07_cobertura_por_cuartiles.png")

    t_q, p_q = stats.ttest_ind(grupos[3], grupos[0], equal_var=False, alternative="less")
    res["cuartiles"] = {
        "mediana_Q1": round(float(np.median(grupos[0])), 2),
        "mediana_Q4": round(float(np.median(grupos[3])), 2),
        "t_Q4_menor_Q1": round(float(t_q), 4),
        "p_valor": float(p_q),
    }

    # F08/F09 — distribución por rangos operativos
    bandas_cob = pd.cut(cob, [0, 70, 80, 90, 95, 100],
                        labels=["<70%", "70-80%", "80-90%", "90-95%", "95-100%"],
                        include_lowest=True)
    dist_cob = bandas_cob.value_counts(normalize=True).sort_index() * 100
    res["rangos_cobertura_pct"] = {str(k): round(float(v), 2) for k, v in dist_cob.items()}
    fig, ax = plt.subplots(figsize=(7.2, 4.4))
    barras = ax.bar(dist_cob.index.astype(str), dist_cob.values,
                    color=["#86b6ef", "#5598e7", "#3987e5", "#1c5cab", "#0d366b"],
                    edgecolor=SURFACE, width=0.66)
    _etiquetar_barras(ax, barras, "{:.1f}%")
    ax.set_title("Escuelas por rango de cobertura")
    ax.set_xlabel("Rango de % completamente inmunizados")
    ax.set_ylabel("% de escuelas")
    _guardar(fig, "F08_rangos_cobertura.png")

    pers = df[COL_PERSONAL].dropna()
    bandas_ex = pd.cut(pers, [0, 1, 3, 5, 10, 100],
                       labels=["<1%", "1-3%", "3-5%", "5-10%", "≥10%"],
                       include_lowest=True)
    dist_ex = bandas_ex.value_counts(normalize=True).sort_index() * 100
    res["rangos_exencion_personal_pct"] = {str(k): round(float(v), 2) for k, v in dist_ex.items()}
    fig, ax = plt.subplots(figsize=(7.2, 4.4))
    barras = ax.bar(dist_ex.index.astype(str), dist_ex.values,
                    color=["#86b6ef", "#5598e7", "#3987e5", "#1c5cab", "#0d366b"],
                    edgecolor=SURFACE, width=0.66)
    _etiquetar_barras(ax, barras, "{:.1f}%")
    ax.set_title("Escuelas por rango de exención personal")
    ax.set_xlabel("Rango de % de exención personal")
    ax.set_ylabel("% de escuelas")
    _guardar(fig, "F09_rangos_exencion_personal.png")

    return res


# ---------------------------------------------------------------------------
# 2. Probabilidad
# ---------------------------------------------------------------------------
def probabilidad(df: pd.DataFrame) -> dict:
    res: dict = {}
    cob = df[COL_COBERTURA]
    pers = df[COL_PERSONAL]

    # Experimento A: eventos A (cobertura >= 95) y B (exención personal >= 5)
    A = cob >= UMBRAL_ALTA_COBERTURA
    B = pers >= UMBRAL_ALTA_EXENCION
    p_a, p_b = A.mean(), B.mean()
    p_ab = (A & B).mean()
    p_aub = p_a + p_b - p_ab
    p_a_dado_b = p_ab / p_b
    p_b_dado_a = p_ab / p_a
    res["experimento_A"] = {
        "P(A)": round(float(p_a), 4), "P(B)": round(float(p_b), 4),
        "P(A∩B)": round(float(p_ab), 4), "P(A∪B)": round(float(p_aub), 4),
        "P(A|B)": round(float(p_a_dado_b), 4), "P(B|A)": round(float(p_b_dado_a), 4),
        "verificacion_multiplicacion": round(float(p_b * p_a_dado_b), 4),
    }

    fig, ax = plt.subplots(figsize=(6.8, 4.2))
    etiquetas = ["P(A)", "P(B)", "P(A∩B)", "P(A∪B)"]
    valores = [p_a, p_b, p_ab, p_aub]
    barras = ax.bar(etiquetas, valores, color=AZUL, edgecolor=SURFACE, width=0.6)
    _etiquetar_barras(ax, barras, "{:.3f}")
    ax.set_title("Probabilidades del experimento A")
    ax.set_ylabel("Probabilidad")
    ax.set_ylim(0, max(valores) * 1.18)
    txt = ("A: cobertura ≥ 95%   ·   B: exención personal ≥ 5%")
    ax.annotate(txt, (0.0, 1.02), xycoords="axes fraction", fontsize=9, color=MUTED)
    _guardar(fig, "F10_probabilidades_eventos.png")

    # Experimento B: probabilidad total y Bayes con D (cobertura < 90)
    D = cob < UMBRAL_COBERTURA_OK
    p_d = D.mean()
    p_d_dado_b = (D & B).mean() / p_b
    p_d_dado_nb = (D & ~B).mean() / (~B).mean()
    p_d_total = p_d_dado_b * p_b + p_d_dado_nb * (1 - p_b)
    p_b_dado_d = p_d_dado_b * p_b / p_d
    res["experimento_B"] = {
        "P(D)": round(float(p_d), 4),
        "P(D|B)": round(float(p_d_dado_b), 4),
        "P(D|B^c)": round(float(p_d_dado_nb), 4),
        "P(D)_prob_total": round(float(p_d_total), 4),
        "P(B|D)_bayes": round(float(p_b_dado_d), 4),
    }

    fig, ax = plt.subplots(figsize=(6.8, 4.2))
    etiquetas = ["P(D)\nglobal", "P(D | B)\nalta exención", "P(D | Bᶜ)\nbaja exención"]
    valores = [p_d, p_d_dado_b, p_d_dado_nb]
    colores = [MUTED, ROJO, AZUL]
    barras = ax.bar(etiquetas, valores, color=colores, edgecolor=SURFACE, width=0.55)
    _etiquetar_barras(ax, barras, "{:.3f}")
    ax.set_title("Riesgo de baja cobertura (D: cobertura < 90%)")
    ax.set_ylabel("Probabilidad")
    ax.set_ylim(0, 1)
    _guardar(fig, "F11_probabilidad_condicional_riesgo.png")

    # Experimento C: simulación Monte Carlo (10.000 selecciones aleatorias)
    rng = np.random.default_rng(SEED)
    n_sim = 10_000
    idx = rng.integers(0, len(df), n_sim)
    muestra = df.iloc[idx]
    E_sim = muestra[COL_PERSONAL] >= UMBRAL_ALTA_EXENCION
    D_sim = muestra[COL_COBERTURA] < UMBRAL_COBERTURA_OK
    sim = {
        "P(E)": float(E_sim.mean()),
        "P(D)": float(D_sim.mean()),
        "P(D∩E)": float((D_sim & E_sim).mean()),
        "P(D|E)": float((D_sim & E_sim).mean() / E_sim.mean()),
    }
    analitico = {
        "P(E)": float(p_b),
        "P(D)": float(p_d),
        "P(D∩E)": float((D & B).mean()),
        "P(D|E)": float(p_d_dado_b),
    }
    res["experimento_C_simulacion"] = {
        "n_simulaciones": n_sim,
        "simulado": {k: round(v, 4) for k, v in sim.items()},
        "analitico": {k: round(v, 4) for k, v in analitico.items()},
    }

    fig, ax = plt.subplots(figsize=(7.6, 4.4))
    x = np.arange(len(sim))
    w = 0.38
    b1 = ax.bar(x - w / 2, list(analitico.values()), w, label="Analítico",
                color=AZUL, edgecolor=SURFACE)
    b2 = ax.bar(x + w / 2, list(sim.values()), w, label="Simulación (n=10.000)",
                color=VERDE, edgecolor=SURFACE)
    _etiquetar_barras(ax, b1, "{:.3f}")
    _etiquetar_barras(ax, b2, "{:.3f}")
    ax.set_xticks(x, list(sim.keys()))
    ax.set_title("Monte Carlo vs cálculo analítico")
    ax.set_ylabel("Probabilidad")
    ax.set_ylim(0, 1)
    ax.legend()
    _guardar(fig, "F12_simulacion_montecarlo.png")

    return res


# ---------------------------------------------------------------------------
# 3. Variables aleatorias y distribuciones
# ---------------------------------------------------------------------------
def distribuciones(df: pd.DataFrame) -> dict:
    res: dict = {}
    rng = np.random.default_rng(SEED)

    # X ~ Binomial(n=30, p): escuelas con alta exención personal en una muestra
    p = float((df[COL_PERSONAL] >= UMBRAL_ALTA_EXENCION).mean())
    n = 30
    sim_x = stats.binom.rvs(n=n, p=p, size=10_000, random_state=SEED)
    res["binomial_X"] = {
        "n": n, "p": round(p, 4),
        "media_teorica": round(n * p, 4),
        "varianza_teorica": round(n * p * (1 - p), 4),
        "P(X=10)": round(float(stats.binom.pmf(10, n, p)), 4),
        "P(X>=12)": round(float(1 - stats.binom.cdf(11, n, p)), 4),
        "media_simulada": round(float(sim_x.mean()), 4),
        "varianza_simulada": round(float(sim_x.var()), 4),
    }

    fig, ax = plt.subplots(figsize=(8, 4.6))
    ks = np.arange(0, n + 1)
    pmf = stats.binom.pmf(ks, n, p)
    ax.bar(ks, pmf, color=AZUL, edgecolor=SURFACE, width=0.8, label="PMF teórica")
    frec = np.bincount(sim_x, minlength=n + 1) / len(sim_x)
    ax.plot(ks, frec[: n + 1], "o", color=NARANJA, markersize=5,
            label="Frecuencia simulada (n=10.000)")
    ax.set_title(f"X ~ Binomial(n=30, p={p:.3f}) — escuelas con alta exención en una muestra")
    ax.set_xlabel("k (escuelas con exención personal ≥ 5%)")
    ax.set_ylabel("Probabilidad")
    ax.legend()
    _guardar(fig, "F13_binomial.png")

    # Y ~ Normal(mu, sigma): porcentaje de cobertura
    y = df[COL_COBERTURA].dropna()
    mu, sigma = float(y.mean()), float(y.std())
    res["normal_Y"] = {
        "media": round(mu, 4), "sd": round(sigma, 4),
        "P(Y>95)": round(float(1 - stats.norm.cdf(95, mu, sigma)), 4),
        "P(85<=Y<=92)": round(float(stats.norm.cdf(92, mu, sigma) - stats.norm.cdf(85, mu, sigma)), 4),
    }

    fig, ax = plt.subplots(figsize=(8, 4.6))
    ax.hist(y, bins=30, density=True, color=AZUL, alpha=0.85,
            edgecolor=SURFACE, label="Datos observados")
    xs = np.linspace(y.min(), y.max(), 300)
    ax.plot(xs, stats.norm.pdf(xs, mu, sigma), color=NARANJA, linewidth=2,
            label=f"Normal(μ={mu:.1f}, σ={sigma:.1f})")
    ax.set_title("Y — cobertura de inmunización y su aproximación normal")
    ax.set_xlabel("% completamente inmunizados")
    ax.set_ylabel("Densidad")
    ax.legend(loc="upper left")
    _guardar(fig, "F14_normal.png")

    # Z ~ Poisson(lambda): estudiantes sin esquema completo por escuela
    no_vac = (df[COL_MATRICULA] * (1 - df[COL_COBERTURA] / 100)).dropna()
    lam = float(no_vac.mean())
    sim_z = stats.poisson.rvs(mu=lam, size=10_000, random_state=SEED)
    res["poisson_Z"] = {
        "lambda": round(lam, 4),
        "P(Z=5)": float(stats.poisson.pmf(5, lam)),
        "P(Z>=20)": round(float(1 - stats.poisson.cdf(19, lam)), 6),
        "media_simulada": round(float(sim_z.mean()), 4),
        "varianza_simulada": round(float(sim_z.var()), 4),
    }

    fig, ax = plt.subplots(figsize=(8, 4.6))
    ks = np.arange(int(lam * 0.4), int(lam * 1.7))
    ax.bar(ks, stats.poisson.pmf(ks, lam), color=AZUL, edgecolor=SURFACE,
           width=0.8, label="PMF teórica")
    frec_z = np.bincount(sim_z, minlength=ks.max() + 1) / len(sim_z)
    ax.plot(ks, frec_z[ks], "o", color=NARANJA, markersize=4,
            label="Frecuencia simulada (n=10.000)")
    ax.set_title(f"Z ~ Poisson(λ={lam:.1f}) — estudiantes sin esquema completo por escuela")
    ax.set_xlabel("k (estudiantes no inmunizados)")
    ax.set_ylabel("Probabilidad")
    ax.legend()
    _guardar(fig, "F15_poisson.png")

    return res


# ---------------------------------------------------------------------------
# 4. Muestreo
# ---------------------------------------------------------------------------
def muestreo(df: pd.DataFrame) -> dict:
    res: dict = {}
    y = df[COL_COBERTURA]
    res["poblacion"] = {"n": len(df), "media": round(float(y.mean()), 4),
                        "sd": round(float(y.std()), 4)}

    # 4.1 Muestreo aleatorio simple
    mas = df.sample(n=100, random_state=SEED)
    res["mas"] = {"n": 100,
                  "media": round(float(mas[COL_COBERTURA].mean()), 4),
                  "sd": round(float(mas[COL_COBERTURA].std()), 4)}

    # 4.2 Estratificado proporcional por condado
    n_obj = 200
    props = df.groupby("county").size() / len(df)
    n_estrato = (props * n_obj).round().astype(int)
    partes = [df[df["county"] == c].sample(n=k, random_state=SEED)
              for c, k in n_estrato.items() if k > 0]
    estr = pd.concat(partes)
    res["estratificado"] = {"n": len(estr), "n_estratos": int(df["county"].nunique()),
                            "media": round(float(estr[COL_COBERTURA].mean()), 4),
                            "sd": round(float(estr[COL_COBERTURA].std()), 4)}

    # 4.3 Conglomerados: 10 distritos escolares completos
    rng = np.random.default_rng(SEED)
    distritos = rng.choice(df["school_district"].unique(), size=10, replace=False)
    cong = df[df["school_district"].isin(distritos)]
    res["conglomerados"] = {"n": len(cong), "k_distritos": 10,
                            "distritos": sorted(distritos.tolist()),
                            "media": round(float(cong[COL_COBERTURA].mean()), 4),
                            "sd": round(float(cong[COL_COBERTURA].std()), 4)}

    # F16 — pequeños múltiplos: población y las tres muestras
    series = [
        ("Población (n=2.441)", y, MUTED),
        ("Aleatorio simple (n=100)", mas[COL_COBERTURA], AZUL),
        (f"Estratificado por condado (n={len(estr)})", estr[COL_COBERTURA], VERDE),
        (f"Conglomerados: 10 distritos (n={len(cong)})", cong[COL_COBERTURA], MAGENTA),
    ]
    fig, axs = plt.subplots(2, 2, figsize=(9.6, 6.4), sharex=True)
    bins = np.linspace(0, 100, 26)
    for ax, (titulo, serie, color) in zip(axs.flat, series):
        ax.hist(serie.dropna(), bins=bins, color=color, edgecolor=SURFACE)
        m = serie.mean()
        ax.axvline(m, color=INK2, linewidth=1.3, linestyle="--")
        ax.set_title(titulo, fontsize=10.5)
        ax.annotate(f"media = {m:.1f}", (0.03, 0.88), xycoords="axes fraction",
                    fontsize=9, color=INK2)
    fig.suptitle("Distribución de la cobertura según método de muestreo",
                 x=0.02, ha="left", fontweight="bold", color=INK)
    fig.supxlabel("% completamente inmunizados", color=INK2, fontsize=10.5)
    _guardar(fig, "F16_muestreo_distribuciones.png")

    # F17 — comparación de medias y desviaciones
    metodos = ["Población", "Aleatorio\nsimple", "Estratificado", "Conglomerados"]
    medias = [res["poblacion"]["media"], res["mas"]["media"],
              res["estratificado"]["media"], res["conglomerados"]["media"]]
    sds = [res["poblacion"]["sd"], res["mas"]["sd"],
           res["estratificado"]["sd"], res["conglomerados"]["sd"]]
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(9.6, 4.2))
    b1 = ax1.bar(metodos, medias, color=[MUTED, AZUL, VERDE, MAGENTA],
                 edgecolor=SURFACE, width=0.62)
    _etiquetar_barras(ax1, b1, "{:.1f}")
    ax1.axhline(medias[0], color=INK2, linewidth=1.1, linestyle="--")
    ax1.set_title("Media estimada de cobertura (%)")
    ax1.set_ylim(0, 100)
    b2 = ax2.bar(metodos, sds, color=[MUTED, AZUL, VERDE, MAGENTA],
                 edgecolor=SURFACE, width=0.62)
    _etiquetar_barras(ax2, b2, "{:.1f}")
    ax2.axhline(sds[0], color=INK2, linewidth=1.1, linestyle="--")
    ax2.set_title("Desviación estándar (%)")
    _guardar(fig, "F17_muestreo_comparacion.png")

    return res


# ---------------------------------------------------------------------------
# 5. Inferencia estadística
# ---------------------------------------------------------------------------
def inferencia(df: pd.DataFrame) -> dict:
    res: dict = {}
    alpha = 0.05
    y = df[COL_COBERTURA].dropna()

    # 5.1 IC 95% para la media poblacional (t de Student)
    n = len(y)
    media, sd = float(y.mean()), float(y.std())
    t_crit = stats.t.ppf(1 - alpha / 2, df=n - 1)
    se = sd / np.sqrt(n)
    res["ic_media"] = {"n": n, "media": round(media, 4),
                       "ic_95": [round(float(media - t_crit * se), 4),
                                 round(float(media + t_crit * se), 4)]}

    # 5.2 Prueba t de Welch: alta (>=5%) vs baja (<5%) exención personal
    d = df[[COL_PERSONAL, COL_COBERTURA]].dropna()
    alta = d.loc[d[COL_PERSONAL] >= UMBRAL_ALTA_EXENCION, COL_COBERTURA]
    baja = d.loc[d[COL_PERSONAL] < UMBRAL_ALTA_EXENCION, COL_COBERTURA]
    t_stat, p_val = stats.ttest_ind(alta, baja, equal_var=False)
    res["prueba_t_welch"] = {
        "n_alta": len(alta), "n_baja": len(baja),
        "media_alta": round(float(alta.mean()), 4),
        "media_baja": round(float(baja.mean()), 4),
        "t": round(float(t_stat), 4), "p_valor": float(p_val),
    }

    # 5.3 IC 95% para la diferencia de medias (Welch: gl efectivos)
    va, vb = alta.var() / len(alta), baja.var() / len(baja)
    gl_welch = (va + vb) ** 2 / (va ** 2 / (len(alta) - 1) + vb ** 2 / (len(baja) - 1))
    t_w = stats.t.ppf(1 - alpha / 2, df=gl_welch)
    dif = float(alta.mean() - baja.mean())
    se_dif = float(np.sqrt(va + vb))
    ic_dif = [float(dif - t_w * se_dif), float(dif + t_w * se_dif)]
    res["ic_diferencia"] = {"diferencia": round(dif, 4),
                            "gl_welch": round(float(gl_welch), 1),
                            "ic_95": [round(ic_dif[0], 4), round(ic_dif[1], 4)]}

    # 5.4 IC 95% para la proporción de escuelas con cobertura >= 90%
    prop = float((y >= UMBRAL_COBERTURA_OK).mean())
    se_p = np.sqrt(prop * (1 - prop) / n)
    z = stats.norm.ppf(1 - alpha / 2)
    res["ic_proporcion_90"] = {"proporcion": round(prop, 4),
                               "ic_95": [round(float(prop - z * se_p), 4),
                                         round(float(prop + z * se_p), 4)]}

    # F18 — comparación de grupos
    fig, ax = plt.subplots(figsize=(7.2, 5))
    cajas = ax.boxplot([baja, alta],
                       tick_labels=[f"Baja exención (<5%)\nn={len(baja)}",
                                    f"Alta exención (≥5%)\nn={len(alta)}"],
                       patch_artist=True, widths=0.5,
                       medianprops={"color": INK, "linewidth": 1.6},
                       whiskerprops={"color": MUTED}, capprops={"color": MUTED},
                       flierprops={"marker": "o", "markersize": 3.5,
                                   "markerfacecolor": MUTED, "markeredgecolor": "none",
                                   "alpha": 0.5})
    for caja, color in zip(cajas["boxes"], [AZUL, ROJO]):
        caja.set_facecolor(color)
        caja.set_edgecolor(SURFACE)
    for i, g in enumerate([baja, alta], start=1):
        ax.annotate(f"media = {g.mean():.1f}%", (i, g.mean()),
                    xytext=(38, 0), textcoords="offset points",
                    va="center", fontsize=9, color=INK2)
    ax.set_title("Cobertura según nivel de exención personal")
    ax.set_ylabel("% completamente inmunizados")
    _guardar(fig, "F18_comparacion_grupos.png")

    # F19 — IC de la diferencia de medias
    fig, ax = plt.subplots(figsize=(7.6, 2.8))
    ax.errorbar([dif], [0], xerr=[[dif - ic_dif[0]], [ic_dif[1] - dif]],
                fmt="o", color=ROJO, capsize=6, markersize=9, linewidth=2)
    ax.axvline(0, color=BASELINE, linewidth=1.2)
    ax.annotate(f"{dif:.2f} pp  (IC 95%: {ic_dif[0]:.2f} a {ic_dif[1]:.2f})",
                (dif, 0), xytext=(0, 14), textcoords="offset points",
                ha="center", fontsize=9.5, color=INK2)
    ax.set_yticks([])
    ax.set_xlabel("Diferencia en cobertura: escuelas con alta − baja exención (puntos porcentuales)")
    ax.set_title("La brecha entre grupos es negativa incluso en el peor caso del IC")
    _guardar(fig, "F19_ic_diferencia_medias.png")

    return res


# ---------------------------------------------------------------------------
# 6. Regresión y asociación
# ---------------------------------------------------------------------------
def regresion(df: pd.DataFrame) -> dict:
    res: dict = {}
    datos = df.rename(columns={
        COL_COBERTURA: "cobertura", COL_PERSONAL: "ex_personal",
        COL_RELIGIOSA: "ex_religiosa", COL_MEDICA: "ex_medica",
        COL_MATRICULA: "matricula",
    })[["cobertura", "ex_personal", "ex_religiosa", "ex_medica", "matricula"]].dropna()
    res["n_modelos"] = len(datos)

    # 6.1 Correlaciones y normalidad
    correl = {}
    for var in ["ex_personal", "ex_religiosa", "ex_medica", "matricula"]:
        r, p = stats.pearsonr(datos[var], datos["cobertura"])
        correl[var] = {"r": round(float(r), 4), "p_valor": float(p)}
    res["correlaciones"] = correl

    sub = datos.sample(n=500, random_state=SEED)
    sw_c = stats.shapiro(sub["cobertura"])
    sw_p = stats.shapiro(sub["ex_personal"])
    res["shapiro_wilk_n500"] = {
        "cobertura": {"W": round(float(sw_c.statistic), 4), "p_valor": float(sw_c.pvalue)},
        "ex_personal": {"W": round(float(sw_p.statistic), 4), "p_valor": float(sw_p.pvalue)},
    }

    # 6.2 Regresión lineal simple
    m1 = smf.ols("cobertura ~ ex_personal", data=datos).fit()
    res["ols_simple"] = {
        "intercepto": round(float(m1.params["Intercept"]), 4),
        "beta_ex_personal": round(float(m1.params["ex_personal"]), 4),
        "r2": round(float(m1.rsquared), 4),
        "p_valor_beta": float(m1.pvalues["ex_personal"]),
    }

    # 6.3 Regresión lineal múltiple
    m2 = smf.ols("cobertura ~ ex_personal + ex_religiosa + ex_medica + matricula",
                 data=datos).fit()
    res["ols_multiple"] = {
        "coeficientes": {k: round(float(v), 4) for k, v in m2.params.items()},
        "p_valores": {k: float(v) for k, v in m2.pvalues.items()},
        "r2": round(float(m2.rsquared), 4),
        "r2_ajustado": round(float(m2.rsquared_adj), 4),
    }

    # 6.4 Regresión logística: alcanzar cobertura >= 90%
    datos = datos.copy()
    datos["alta_cobertura"] = (datos["cobertura"] >= UMBRAL_COBERTURA_OK).astype(int)
    X = sm.add_constant(datos[["ex_personal", "ex_religiosa", "ex_medica", "matricula"]])
    logit = sm.Logit(datos["alta_cobertura"], X).fit(disp=False)
    orat = np.exp(logit.params)
    or_ci = np.exp(logit.conf_int())
    res["logit"] = {
        "coeficientes": {k: round(float(v), 4) for k, v in logit.params.items()},
        "odds_ratios": {k: round(float(v), 4) for k, v in orat.items()},
        "or_ic_95": {k: [round(float(or_ci.loc[k, 0]), 4), round(float(or_ci.loc[k, 1]), 4)]
                     for k in orat.index},
        "pseudo_r2": round(float(logit.prsquared), 4),
        "p_valor_lr": float(logit.llr_pvalue),
    }

    # 6.5 Escenarios de predicción (matrícula fija en 500 estudiantes)
    escenarios = pd.DataFrame({
        "const": [1.0, 1.0],
        "ex_personal": [2.0, 8.0],
        "ex_religiosa": [1.0, 2.0],
        "ex_medica": [0.2, 0.2],
        "matricula": [500.0, 500.0],
    }, index=["baja_exencion", "alta_exencion"])
    pred_lin = m2.predict(escenarios.drop(columns="const"))
    pred_log = logit.predict(escenarios)
    res["escenarios"] = {
        "definicion": {"baja_exencion": "personal 2%, religiosa 1%, médica 0.2%, matrícula 500",
                       "alta_exencion": "personal 8%, religiosa 2%, médica 0.2%, matrícula 500"},
        "cobertura_esperada_ols": {k: round(float(v), 2) for k, v in pred_lin.items()},
        "prob_cobertura_90_logit": {k: round(float(v), 4) for k, v in pred_log.items()},
    }

    # F20 — regresión lineal simple
    fig, ax = plt.subplots(figsize=(8, 5))
    ax.scatter(datos["ex_personal"], datos["cobertura"], s=14, alpha=0.35,
               color=AZUL, edgecolors="none")
    xs = np.linspace(0, datos["ex_personal"].max(), 100)
    ax.plot(xs, m1.params["Intercept"] + m1.params["ex_personal"] * xs,
            color=NARANJA, linewidth=2.2)
    ax.annotate(f"cobertura = {m1.params['Intercept']:.1f} "
                f"{m1.params['ex_personal']:+.2f} · exención personal\n"
                f"R² = {m1.rsquared:.3f}",
                (0.97, 0.06), xycoords="axes fraction", ha="right",
                fontsize=9.5, color=INK2)
    ax.set_title("Regresión lineal simple: cobertura ~ exención personal")
    ax.set_xlabel("% de exención personal")
    ax.set_ylabel("% completamente inmunizados")
    _guardar(fig, "F20_regresion_simple.png")

    # F21 — diagnóstico de residuos (simple y múltiple)
    fig, axs = plt.subplots(2, 2, figsize=(9.6, 7.6))
    for fila, (modelo, nombre) in enumerate([(m1, "modelo simple"),
                                             (m2, "modelo múltiple")]):
        ax_r = axs[fila, 0]
        ax_r.scatter(modelo.fittedvalues, modelo.resid, s=10, alpha=0.35,
                     color=AZUL, edgecolors="none")
        ax_r.axhline(0, color=ROJO, linewidth=1.2, linestyle="--")
        ax_r.set_title(f"Residuos vs ajustados — {nombre}", fontsize=10.5)
        ax_r.set_xlabel("Valores ajustados")
        ax_r.set_ylabel("Residuos")
        ax_q = axs[fila, 1]
        sm.qqplot(modelo.resid, line="45", fit=True, ax=ax_q,
                  markerfacecolor=AZUL, markeredgecolor="none",
                  markersize=3.5, alpha=0.4)
        ax_q.get_lines()[1].set_color(ROJO)
        ax_q.set_title(f"QQ-plot de residuos — {nombre}", fontsize=10.5)
    _guardar(fig, "F21_diagnostico_residuos.png")

    # F22 — curva logística (demás variables en su mediana)
    xs = np.linspace(0, float(datos["ex_personal"].quantile(0.99)), 200)
    grid = pd.DataFrame({
        "const": 1.0,
        "ex_personal": xs,
        "ex_religiosa": float(datos["ex_religiosa"].median()),
        "ex_medica": float(datos["ex_medica"].median()),
        "matricula": float(datos["matricula"].median()),
    })
    probs = logit.predict(grid)
    fig, ax = plt.subplots(figsize=(8, 5))
    rng = np.random.default_rng(SEED)
    jitter = rng.uniform(-0.03, 0.03, len(datos))
    ax.scatter(datos["ex_personal"], datos["alta_cobertura"] + jitter, s=8,
               alpha=0.18, color=MUTED, edgecolors="none",
               label="Escuelas (1 = cobertura ≥ 90%)")
    ax.plot(xs, probs, color=AZUL, linewidth=2.4, label="Probabilidad predicha")
    for nombre, color in [("baja_exencion", VERDE), ("alta_exencion", ROJO)]:
        px = escenarios.loc[nombre, "ex_personal"]
        py = pred_log[nombre]
        ax.plot([px], [py], "o", color=color, markersize=9)
        ax.annotate(f"{py:.2f}", (px, py), xytext=(10, 6),
                    textcoords="offset points", fontsize=9.5, color=INK2)
    ax.set_xlim(0, xs.max())
    ax.set_title("Probabilidad de alcanzar cobertura ≥ 90% según exención personal")
    ax.set_xlabel("% de exención personal")
    ax.set_ylabel("Probabilidad")
    ax.legend(loc="center right")
    _guardar(fig, "F22_curva_logistica.png")

    # F23 — odds ratios con IC 95% (escala log)
    variables = ["ex_personal", "ex_religiosa", "ex_medica", "matricula"]
    nombres = ["Exención personal", "Exención religiosa", "Exención médica",
               "Matrícula (por estudiante)"]
    fig, ax = plt.subplots(figsize=(8.4, 4.2))
    for i, (v, nom) in enumerate(zip(variables, nombres)):
        lo, hi = res["logit"]["or_ic_95"][v]
        o = res["logit"]["odds_ratios"][v]
        ax.plot([lo, hi], [i, i], color=AZUL, linewidth=2)
        ax.plot([o], [i], "o", color=AZUL, markersize=8)
        ax.annotate(f"{o:.3f}", (o, i), xytext=(0, 10), textcoords="offset points",
                    ha="center", fontsize=9, color=INK2)
    ax.axvline(1, color=BASELINE, linewidth=1.2)
    ax.annotate("OR = 1 · sin efecto", (1, -0.5), ha="right", va="center",
                xytext=(-6, 0), textcoords="offset points",
                fontsize=8.5, color=MUTED)
    ax.set_yticks(range(len(nombres)), nombres)
    ax.set_ylim(len(nombres) - 0.5, -0.7)  # invertido, con aire para las etiquetas
    ax.set_xscale("log")
    ax.set_xticks([0.6, 0.7, 0.8, 0.9, 1.0])
    ax.xaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda v, _: f"{v:g}"))
    ax.xaxis.set_minor_formatter(matplotlib.ticker.NullFormatter())
    ax.set_xlabel("Odds ratio (IC 95%, escala log) — por debajo de 1 reduce la probabilidad de cobertura ≥ 90%",
                  fontsize=9.5)
    ax.set_title("Efecto de cada variable sobre las odds de alta cobertura")
    _guardar(fig, "F23_odds_ratios.png")

    # F24 — escenarios comparados
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(9.6, 4.2))
    etiquetas = ["Baja exención\n(personal 2%)", "Alta exención\n(personal 8%)"]
    colores = [AZUL, ROJO]
    b1 = ax1.bar(etiquetas, [pred_lin["baja_exencion"], pred_lin["alta_exencion"]],
                 color=colores, edgecolor=SURFACE, width=0.55)
    _etiquetar_barras(ax1, b1, "{:.1f}%")
    ax1.axhline(90, color=INK2, linewidth=1.1, linestyle="--")
    ax1.annotate("umbral 90%", (0.98, 90), xycoords=("axes fraction", "data"),
                 ha="right", va="bottom", fontsize=8.5, color=MUTED)
    ax1.set_title("Cobertura esperada (modelo lineal)")
    ax1.set_ylabel("% completamente inmunizados")
    ax1.set_ylim(0, 100)
    b2 = ax2.bar(etiquetas, [pred_log["baja_exencion"], pred_log["alta_exencion"]],
                 color=colores, edgecolor=SURFACE, width=0.55)
    _etiquetar_barras(ax2, b2, "{:.2f}")
    ax2.set_title("Probabilidad de cobertura ≥ 90% (modelo logístico)")
    ax2.set_ylabel("Probabilidad")
    ax2.set_ylim(0, 1)
    _guardar(fig, "F24_escenarios.png")

    return res


# ---------------------------------------------------------------------------
# Orquestación
# ---------------------------------------------------------------------------
def ejecutar_todo(verbose: bool = True) -> dict:
    configurar_estilo()
    df = cargar_datos()
    resultados = {
        "eda": eda(df),
        "probabilidad": probabilidad(df),
        "distribuciones": distribuciones(df),
        "muestreo": muestreo(df),
        "inferencia": inferencia(df),
        "regresion": regresion(df),
    }
    RESULTS_JSON.parent.mkdir(parents=True, exist_ok=True)
    RESULTS_JSON.write_text(
        json.dumps(resultados, indent=2, ensure_ascii=False, default=float),
        encoding="utf-8",
    )
    if verbose:
        _imprimir_resumen(resultados)
    return resultados


def _imprimir_resumen(r: dict) -> None:
    e, p, i, g = r["eda"], r["probabilidad"], r["inferencia"], r["regresion"]
    print("=" * 72)
    print("RESUMEN — Inmunización escolar, Estado de Washington 2014-2015")
    print("=" * 72)
    print(f"Escuelas analizadas: {e['n_escuelas']} "
          f"(de {e['n_escuelas_base_limpia']} reportadas) en {e['n_condados']} condados")
    print(f"Cobertura media: {i['ic_media']['media']}%  "
          f"IC95% {i['ic_media']['ic_95']}")
    print(f"Escuelas con cobertura >= 90%: {i['ic_proporcion_90']['proporcion']:.1%}  "
          f"IC95% {i['ic_proporcion_90']['ic_95']}")
    print(f"P(baja cobertura | alta exención personal) = {p['experimento_B']['P(D|B)']}"
          f"  vs  P(baja cobertura | baja exención) = {p['experimento_B']['P(D|B^c)']}")
    print(f"Prueba t Welch (alta vs baja exención): t = {i['prueba_t_welch']['t']}, "
          f"p = {i['prueba_t_welch']['p_valor']:.2e}")
    print(f"Diferencia de medias: {i['ic_diferencia']['diferencia']} pp  "
          f"IC95% {i['ic_diferencia']['ic_95']}")
    print(f"OLS simple: beta(ex. personal) = {g['ols_simple']['beta_ex_personal']}, "
          f"R2 = {g['ols_simple']['r2']}")
    print(f"OLS múltiple: R2 = {g['ols_multiple']['r2']}  "
          f"coefs = {g['ols_multiple']['coeficientes']}")
    print(f"Logit: OR = {g['logit']['odds_ratios']}  "
          f"pseudo-R2 = {g['logit']['pseudo_r2']}")
    print(f"Escenarios (prob. cobertura>=90%): {g['escenarios']['prob_cobertura_90_logit']}")
    print(f"\nFiguras en:    {FIG_DIR}")
    print(f"Resultados en: {RESULTS_JSON}")


if __name__ == "__main__":
    ejecutar_todo()
