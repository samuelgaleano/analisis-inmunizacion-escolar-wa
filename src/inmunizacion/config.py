# -*- coding: utf-8 -*-
"""
Configuración central del proyecto
==================================

Un único lugar donde viven las rutas, los nombres de columna, los umbrales de
decisión y la semilla aleatoria. Todos los módulos del paquete leen de aquí, de
modo que cambiar un umbral o mover una carpeta se hace en un solo sitio.

Autor: Samuel Galeano
"""

from __future__ import annotations

from pathlib import Path

# ---------------------------------------------------------------------------
# Rutas del proyecto (relativas a la raíz del repositorio)
# ---------------------------------------------------------------------------
BASE_DIR = Path(__file__).resolve().parents[2]

DATA_DIR = BASE_DIR / "data"
DATA_ORIGINAL = DATA_DIR / "raw" / "BaseWH_original.csv"
DATA_LIMPIA = DATA_DIR / "BaseWH_limpia.csv"
DATA_ANALITICA = DATA_DIR / "BaseWH_analitica.csv"

REPORTS_DIR = BASE_DIR / "reports"
FIG_DIR = REPORTS_DIR / "figures"
TAB_DIR = REPORTS_DIR / "tables"
RESULTS_JSON = REPORTS_DIR / "resultados.json"
INFORME_MD = REPORTS_DIR / "informe_final.md"
INFORME_HTML = REPORTS_DIR / "informe_final.html"

# ---------------------------------------------------------------------------
# Reproducibilidad
# ---------------------------------------------------------------------------
SEED = 42

# ---------------------------------------------------------------------------
# Columnas de la base analítica
#
# Se conservan los nombres originales del Department of Health (en inglés) para
# mantener la trazabilidad con la fuente; ETIQUETAS traduce a lenguaje legible
# lo que se muestra en figuras, tablas e informe.
# ---------------------------------------------------------------------------
COL_COBERTURA = "percent_complete_for_all_immunizations"
COL_PERSONAL = "percent_with_personal_exemption"
COL_RELIGIOSA = "percent_with_religious_exemption"
COL_MEDICA = "percent_with_medical_exemption"
COL_CUALQUIER_EXENCION = "percent_with_any_exemption"
COL_MATRICULA = "k_12_enrollment"

N_PERSONAL = "number_with_personal_exemption"
N_RELIGIOSA = "number_with_religious_exemption"
N_MEDICA = "number_with_medical_exemption"

COLS_EXENCION_PCT = [COL_PERSONAL, COL_RELIGIOSA, COL_MEDICA]
COLS_EXENCION_N = [N_PERSONAL, N_RELIGIOSA, N_MEDICA]

# Tipo de exención -> (columna de porcentaje, columna de conteo).
# Un único mapa evita que porcentajes y conteos se nombren distinto y dejen de
# alinearse al cruzarlos en una misma tabla.
TIPOS_EXENCION = {
    "Personal": (COL_PERSONAL, N_PERSONAL),
    "Religiosa": (COL_RELIGIOSA, N_RELIGIOSA),
    "Médica": (COL_MEDICA, N_MEDICA),
}

ETIQUETAS = {
    COL_COBERTURA: "Cobertura",
    COL_PERSONAL: "Exención personal",
    COL_RELIGIOSA: "Exención religiosa",
    COL_MEDICA: "Exención médica",
    COL_CUALQUIER_EXENCION: "Exención (cualquier tipo)",
    COL_MATRICULA: "Matrícula",
    N_PERSONAL: "Personal",
    N_RELIGIOSA: "Religiosa",
    N_MEDICA: "Médica",
}

# Nombres cortos usados en los modelos (fórmulas de statsmodels)
RENOMBRE_MODELO = {
    COL_COBERTURA: "cobertura",
    COL_PERSONAL: "ex_personal",
    COL_RELIGIOSA: "ex_religiosa",
    COL_MEDICA: "ex_medica",
    COL_MATRICULA: "matricula",
}

ETIQUETA_MODELO = {
    "Intercept": "Intercepto",
    "const": "Constante",
    "ex_personal": "Exención personal",
    "ex_religiosa": "Exención religiosa",
    "ex_medica": "Exención médica",
    "matricula": "Matrícula (por estudiante)",
}

# ---------------------------------------------------------------------------
# Umbrales de decisión
#
# 90 % es la referencia epidemiológica de inmunidad de grupo que usa el propio
# DOH; 95 % marca cobertura sobresaliente; 5 % de exención personal separa a las
# escuelas de alta exención (aprox. el tercio superior de la distribución).
# ---------------------------------------------------------------------------
UMBRAL_ALTA_COBERTURA = 95   # evento A: cobertura sobresaliente
UMBRAL_COBERTURA_OK = 90     # umbral de inmunidad de grupo
UMBRAL_ALTA_EXENCION = 5     # evento B: exención personal alta

ALPHA = 0.05                 # nivel de significancia (IC 95 %)
N_SIMULACIONES = 10_000      # réplicas de Monte Carlo y de las distribuciones
