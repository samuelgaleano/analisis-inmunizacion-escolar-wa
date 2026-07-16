# -*- coding: utf-8 -*-
"""
Inmunización escolar en el Estado de Washington (2014-2015)
===========================================================

Análisis del efecto de las exenciones de vacunación (personal, religiosa y
médica) sobre la cobertura de inmunización en 2.441 escuelas.

Organización del paquete
------------------------
    config          rutas, columnas, umbrales y semilla — un solo sitio que tocar
    estilo          paleta y ajustes de matplotlib comunes a todas las figuras
    datos           preparación desde la fuente original + carga con validación
    tablas          exportación de las tablas de apoyo a CSV

    exploratorio    etapa 1 — descriptivos, distribuciones, territorio, cuartiles
    probabilidad    etapa 2 — eventos, Bayes, Monte Carlo
    distribuciones  etapa 3 — Binomial, Normal, Poisson
    muestreo        etapa 4 — aleatorio simple, estratificado, conglomerados
    inferencia      etapa 5 — intervalos de confianza y prueba t de Welch
    regresion       etapa 6 — OLS simple y múltiple, logística, escenarios

    pipeline        encadena las seis etapas y escribe reports/resultados.json

Cada módulo de etapa sigue el mismo patrón: funciones de cálculo que devuelven
métricas o modelos, funciones ``figura_*`` que devuelven una figura sin guardarla
(para poder mostrarla en vivo en el notebook), y una función ``analizar(df)`` que
ejecuta la etapa completa y persiste sus salidas.

Uso rápido
----------
    import inmunizacion as inm

    inm.configurar_estilo()
    df = inm.cargar_datos()

    fig = inm.exploratorio.figura_dispersion(df)   # figura suelta
    m = inm.regresion.ajustar_ols_multiple(inm.regresion.datos_modelo(df))
    print(m.summary())

    resultados = inm.ejecutar_todo()               # análisis completo

Autor: Samuel Galeano
"""

from . import (
    config,
    datos,
    distribuciones,
    estilo,
    exploratorio,
    inferencia,
    muestreo,
    pipeline,
    probabilidad,
    regresion,
    tablas,
)
from .config import FIG_DIR, RESULTS_JSON, SEED, TAB_DIR
from .datos import cargar_datos, preparar
from .estilo import configurar_estilo
from .pipeline import cargar_resultados, ejecutar_todo

__all__ = [
    # módulos
    "config", "datos", "distribuciones", "estilo", "exploratorio", "inferencia",
    "muestreo", "pipeline", "probabilidad", "regresion", "tablas",
    # atajos de uso frecuente
    "cargar_datos", "preparar", "configurar_estilo", "ejecutar_todo",
    "cargar_resultados", "FIG_DIR", "TAB_DIR", "RESULTS_JSON", "SEED",
]

__version__ = "1.0.0"
__author__ = "Samuel Galeano"
