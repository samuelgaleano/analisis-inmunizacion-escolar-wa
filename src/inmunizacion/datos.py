# -*- coding: utf-8 -*-
"""
Preparación y carga de los datos
================================

Dos responsabilidades:

    preparar()      reconstruye las bases de trabajo desde la descarga original
                    del Washington State Department of Health.
    cargar_datos()  lee la base analítica y valida que sirva para el análisis.

Reglas de limpieza (equivalentes al flujo en R de src/preparacion_datos.R):

    1. Nombres de columna estandarizados a snake_case.
    2. Conversión numérica robusta de conteos y porcentajes (quita comas y '%').
    3. Porcentajes recortados al rango lógico [0, 100]; conteos redondeados.
    4. Banderas Y/N recodificadas a Yes/No; identificadores de texto sin
       espacios sobrantes.
    5. Base analítica: se excluyen los registros sin matrícula NI porcentaje de
       cobertura, es decir, aquellos a los que les faltan a la vez las dos
       variables centrales del estudio.

Autor: Samuel Galeano
"""

from __future__ import annotations

import pandas as pd

from .config import (
    COL_COBERTURA,
    COL_MATRICULA,
    COL_MEDICA,
    COL_PERSONAL,
    COL_RELIGIOSA,
    DATA_ANALITICA,
    DATA_LIMPIA,
    DATA_ORIGINAL,
)

# Nombre original (DOH) -> nombre estandarizado del proyecto.
# Solo los casos que `str.lower()` no resuelve bien por sí solo.
RENOMBRES = {
    "School_Name": "school_name",
    "School_year": "school_year",
    "K_12_enrollment": "k_12_enrollment",
    "Percent_exempt_for_HepatitisB": "percent_exempt_for_hepatitis_b",
    "Number_exempt_for_HepatitisB": "number_exempt_for_hepatitis_b",
    "Has_kindergarten": "has_kindergarten",
    "Has_6thGrade": "has_6th_grade",
    "ESD": "esd",
    "Grade_Levels": "grade_levels",
}

COLS_ID = ["school_name", "school_year", "address", "city",
           "school_district", "county", "esd", "grade_levels"]
COLS_BANDERA = ["reported", "has_kindergarten", "has_6th_grade"]


def _a_snake_case(nombre: str) -> str:
    return RENOMBRES.get(nombre, nombre.lower())


def _numerico_robusto(serie: pd.Series) -> pd.Series:
    """Convierte a numérico eliminando comas, símbolos % y espacios."""
    if pd.api.types.is_numeric_dtype(serie):
        return serie
    limpio = (serie.astype("string")
              .str.replace(",", "", regex=False)
              .str.replace("%", "", regex=False)
              .str.strip())
    return pd.to_numeric(limpio, errors="coerce")


def preparar(verbose: bool = True) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Construye (base limpia, base analítica) a partir de la descarga original.

    Returns
    -------
    limpia : todas las escuelas reportadas al DOH (2.636).
    analitica : escuelas con información aprovechable (2.441).
    """
    df = pd.read_csv(DATA_ORIGINAL)
    df.columns = [_a_snake_case(c) for c in df.columns]

    cols_pct = [c for c in df.columns if c.startswith("percent_")]
    cols_num = [c for c in df.columns if c.startswith("number_")] + [COL_MATRICULA]

    faltantes = set(COLS_ID + COLS_BANDERA + cols_pct + cols_num) - set(df.columns)
    if faltantes:
        raise ValueError(f"La base original no tiene las columnas esperadas: {faltantes}")

    # Identificadores: texto sin espacios sobrantes
    for c in COLS_ID:
        df[c] = df[c].astype("string").str.strip()

    # Banderas: Y/N -> Yes/No
    for c in COLS_BANDERA:
        df[c] = (df[c].astype("string").str.strip().str.upper()
                 .map({"Y": "Yes", "N": "No"}))

    # Conversión numérica robusta
    for c in cols_pct + cols_num:
        df[c] = _numerico_robusto(df[c])

    # Porcentajes dentro de [0, 100]
    fuera = int(sum(((df[c] < 0) | (df[c] > 100)).sum() for c in cols_pct))
    if fuera and verbose:
        print(f"Aviso: {fuera} porcentajes fuera de [0, 100] fueron recortados al rango.")
    for c in cols_pct:
        df[c] = df[c].clip(0, 100)

    # Conteos como enteros
    for c in cols_num:
        df[c] = df[c].round()

    # Base analítica: exigir al menos una de las dos variables centrales
    incompleta = df[COL_MATRICULA].isna() & df[COL_COBERTURA].isna()
    analitica = df.loc[~incompleta].reset_index(drop=True)

    return df, analitica


def escribir_bases(verbose: bool = True) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Ejecuta preparar() y guarda los dos CSV en data/."""
    limpia, analitica = preparar(verbose=verbose)
    limpia.to_csv(DATA_LIMPIA, index=False, encoding="utf-8")
    analitica.to_csv(DATA_ANALITICA, index=False, encoding="utf-8")

    if verbose:
        excluidas = len(limpia) - len(analitica)
        print(f"Base limpia:    {len(limpia)} escuelas, {limpia.shape[1]} variables "
              f"-> {DATA_LIMPIA.name}")
        print(f"Base analítica: {len(analitica)} escuelas "
              f"({excluidas} excluidas, {100 * excluidas / len(limpia):.1f}%) "
              f"-> {DATA_ANALITICA.name}")
        print(f"Condados: {analitica['county'].nunique()} · "
              f"Distritos: {analitica['school_district'].nunique()} · "
              f"ESD: {analitica['esd'].nunique()}")
    return limpia, analitica


def cargar_datos() -> pd.DataFrame:
    """Carga la base analítica (2.441 escuelas) y valida su estructura.

    Falla de inmediato si faltan columnas o si la cobertura sale del rango
    [0, 100]: es preferible un error explícito aquí que un resultado silenciosa
    y sutilmente equivocado tres etapas más adelante.
    """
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


def n_base_limpia() -> int | None:
    """Número de escuelas de la base limpia, si el archivo está disponible."""
    return len(pd.read_csv(DATA_LIMPIA)) if DATA_LIMPIA.exists() else None
