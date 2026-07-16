# -*- coding: utf-8 -*-
"""
Orquestación del análisis completo
==================================

Encadena las seis etapas sobre la base analítica y deja tres salidas:

    reports/figures/F01..F24.png   las figuras del informe
    reports/tables/*.csv           las tablas de apoyo
    reports/resultados.json        todas las métricas calculadas

resultados.json es la fuente única de las cifras: el informe y el notebook leen
de ahí, de modo que ningún número del proyecto está escrito a mano.

Autor: Samuel Galeano
"""

from __future__ import annotations

import json

from . import distribuciones, estilo, exploratorio, inferencia, muestreo, probabilidad, regresion
from .config import FIG_DIR, RESULTS_JSON, TAB_DIR
from .datos import cargar_datos

ETAPAS = [
    ("eda", exploratorio.analizar),
    ("probabilidad", probabilidad.analizar),
    ("distribuciones", distribuciones.analizar),
    ("muestreo", muestreo.analizar),
    ("inferencia", inferencia.analizar),
    ("regresion", regresion.analizar),
]


def ejecutar_todo(verbose: bool = True) -> dict:
    """Ejecuta las seis etapas y escribe resultados.json."""
    estilo.configurar_estilo()
    df = cargar_datos()

    resultados = {}
    for nombre, funcion in ETAPAS:
        if verbose:
            print(f"  · {nombre} ...")
        resultados[nombre] = funcion(df)

    RESULTS_JSON.parent.mkdir(parents=True, exist_ok=True)
    RESULTS_JSON.write_text(
        json.dumps(resultados, indent=2, ensure_ascii=False, default=float),
        encoding="utf-8",
    )
    if verbose:
        imprimir_resumen(resultados)
    return resultados


def imprimir_resumen(r: dict) -> None:
    """Resumen en consola con las cifras que sostienen el informe."""
    e, p, i, g = r["eda"], r["probabilidad"], r["inferencia"], r["regresion"]
    print()
    print("=" * 74)
    print("RESUMEN — Inmunización escolar, Estado de Washington 2014-2015")
    print("=" * 74)
    print(f"Escuelas analizadas: {e['n_escuelas']} "
          f"(de {e['n_escuelas_base_limpia']} reportadas) en {e['n_condados']} condados")
    print(f"Cobertura media: {i['ic_media']['media']}%  IC95% {i['ic_media']['ic_95']}")
    print(f"Escuelas con cobertura >= 90%: {i['ic_proporcion_90']['proporcion']:.1%}  "
          f"IC95% {i['ic_proporcion_90']['ic_95']}")
    print(f"P(baja cobertura | alta exención) = {p['experimento_B']['P(D|B)']}  vs  "
          f"P(baja cobertura | baja exención) = {p['experimento_B']['P(D|B^c)']}")
    print(f"Prueba t Welch (alta vs baja exención): t = {i['prueba_t_welch']['t']}, "
          f"p = {i['prueba_t_welch']['p_valor']:.2e}")
    print(f"Diferencia de medias: {i['ic_diferencia']['diferencia']} pp  "
          f"IC95% {i['ic_diferencia']['ic_95']}")
    print(f"OLS simple: beta(ex. personal) = {g['ols_simple']['beta_ex_personal']}, "
          f"R2 = {g['ols_simple']['r2']}")
    print(f"OLS múltiple: R2 = {g['ols_multiple']['r2']}")
    print(f"Logit: OR(ex. personal) = {g['logit']['odds_ratios']['ex_personal']}, "
          f"pseudo-R2 = {g['logit']['pseudo_r2']}")
    print(f"Escenarios (prob. cobertura >= 90%): "
          f"{g['escenarios']['prob_cobertura_90_logit']}")
    print()
    print(f"Figuras:    {FIG_DIR}")
    print(f"Tablas:     {TAB_DIR}")
    print(f"Resultados: {RESULTS_JSON}")


def cargar_resultados() -> dict:
    """Lee reports/resultados.json (requiere haber ejecutado el análisis)."""
    if not RESULTS_JSON.exists():
        raise FileNotFoundError(
            f"No existe {RESULTS_JSON}. Ejecuta antes: python src/ejecutar_analisis.py")
    return json.loads(RESULTS_JSON.read_text(encoding="utf-8"))
