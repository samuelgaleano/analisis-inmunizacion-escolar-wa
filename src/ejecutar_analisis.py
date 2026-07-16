# -*- coding: utf-8 -*-
"""
Punto de entrada: análisis completo
===================================

Ejecuta las seis etapas sobre la base analítica y regenera todas las salidas del
informe (figuras, tablas y resultados.json).

Uso:
    python src/ejecutar_analisis.py

Autor: Samuel Galeano
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from inmunizacion import ejecutar_todo  # noqa: E402

if __name__ == "__main__":
    print("Análisis de inmunización escolar — Estado de Washington 2014-2015\n")
    ejecutar_todo()
