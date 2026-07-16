# -*- coding: utf-8 -*-
"""
Exportación de tablas de apoyo
==============================

Cada etapa del análisis produce, además de figuras y métricas, una o varias
tablas. Se guardan en reports/tables/ como CSV para que cualquiera pueda
abrirlas en una hoja de cálculo y verificar las cifras del informe sin ejecutar
una línea de código.

Autor: Samuel Galeano
"""

from __future__ import annotations

import pandas as pd

from .config import TAB_DIR


def guardar_tabla(tabla: pd.DataFrame, nombre: str, decimales: int = 4) -> pd.DataFrame:
    """Guarda la tabla en reports/tables/<nombre>.csv y la devuelve.

    Devolver la tabla permite encadenar: en el pipeline se guarda, y en el
    notebook la misma llamada sirve para mostrarla.
    """
    TAB_DIR.mkdir(parents=True, exist_ok=True)
    tabla.round(decimales).to_csv(TAB_DIR / f"{nombre}.csv", encoding="utf-8")
    return tabla


def formato_p(p: float) -> str:
    """Formatea un p-valor para lectura humana.

    Por debajo de 0.001 la notación científica es la única honesta: escribir
    'p = 0.000' sugiere cero, y ningún p-valor es cero.
    """
    if p < 1e-300:
        return "< 1e-300"
    if p < 0.001:
        return f"{p:.2e}"
    return f"{p:.4f}"
