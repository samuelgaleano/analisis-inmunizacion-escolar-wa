# -*- coding: utf-8 -*-
"""
Punto de entrada: preparación de los datos
==========================================

Reconstruye las dos bases de trabajo a partir de la descarga original del
Washington State Department of Health (data/raw/BaseWH_original.csv).

    data/BaseWH_limpia.csv      todas las escuelas reportadas (2.636)
    data/BaseWH_analitica.csv   escuelas con información clave (2.441)

El mismo proceso está escrito en R en src/preparacion_datos.R.

Uso:
    python src/preparar_datos.py

Autor: Samuel Galeano
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from inmunizacion.datos import escribir_bases  # noqa: E402

if __name__ == "__main__":
    escribir_bases()
