# -*- coding: utf-8 -*-
"""
Preparación de la base de datos de inmunización escolar (Washington, 2014-2015)
================================================================================

Toma la base original del Washington State Department of Health
(data/raw/BaseWH_original.csv, dataset i89p-imif del portal data.wa.gov)
y produce las dos bases de trabajo del proyecto:

    data/BaseWH_limpia.csv      todas las escuelas reportadas (2.636)
    data/BaseWH_analitica.csv   escuelas con información clave (2.441)

Reglas de limpieza (equivalentes al flujo original en R, src/preparacion_datos.R):
    1. Nombres de columna estandarizados a snake_case.
    2. Conversión numérica robusta de conteos y porcentajes (quita comas y '%').
    3. Porcentajes recortados al rango lógico [0, 100]; conteos redondeados a enteros.
    4. Banderas Y/N recodificadas a Yes/No; textos identificadores sin espacios sobrantes.
    5. Base analítica: se excluyen los registros sin matrícula NI porcentaje de
       cobertura (las dos variables centrales del estudio ausentes a la vez).

Uso:
    python src/preparacion_datos.py

Autor: Samuel Galeano
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

BASE_DIR = Path(__file__).resolve().parents[1]
RUTA_ORIGINAL = BASE_DIR / "data" / "raw" / "BaseWH_original.csv"
RUTA_LIMPIA = BASE_DIR / "data" / "BaseWH_limpia.csv"
RUTA_ANALITICA = BASE_DIR / "data" / "BaseWH_analitica.csv"

# Nombre original (DOH) -> nombre estandarizado del proyecto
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


def preparar() -> tuple[pd.DataFrame, pd.DataFrame]:
    df = pd.read_csv(RUTA_ORIGINAL)
    df.columns = [_a_snake_case(c) for c in df.columns]

    cols_pct = [c for c in df.columns if c.startswith("percent_")]
    cols_num = [c for c in df.columns if c.startswith("number_")] + ["k_12_enrollment"]

    esperadas = set(COLS_ID + COLS_BANDERA + cols_pct + cols_num)
    faltantes = esperadas - set(df.columns)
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
    if fuera:
        print(f"Aviso: {fuera} porcentajes fuera de [0, 100] fueron recortados al rango.")
    for c in cols_pct:
        df[c] = df[c].clip(0, 100)

    # Conteos como enteros
    for c in cols_num:
        df[c] = df[c].round()

    # Base analítica: exigir al menos una de las dos variables centrales
    incompleta = df["k_12_enrollment"].isna() & \
        df["percent_complete_for_all_immunizations"].isna()
    analitica = df.loc[~incompleta].reset_index(drop=True)

    return df, analitica


def main() -> None:
    limpia, analitica = preparar()
    limpia.to_csv(RUTA_LIMPIA, index=False, encoding="utf-8")
    analitica.to_csv(RUTA_ANALITICA, index=False, encoding="utf-8")

    n_excluidas = len(limpia) - len(analitica)
    print(f"Base limpia:    {len(limpia)} escuelas, {limpia.shape[1]} variables "
          f"-> {RUTA_LIMPIA.name}")
    print(f"Base analítica: {len(analitica)} escuelas "
          f"({n_excluidas} excluidas, {100 * n_excluidas / len(limpia):.1f}%) "
          f"-> {RUTA_ANALITICA.name}")
    print(f"Condados: {analitica['county'].nunique()} · "
          f"Distritos: {analitica['school_district'].nunique()} · "
          f"ESD: {analitica['esd'].nunique()}")


if __name__ == "__main__":
    main()
