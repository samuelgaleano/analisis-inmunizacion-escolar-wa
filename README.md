# Exenciones de vacunación y cobertura de inmunización escolar

**Análisis estadístico de 2.441 escuelas del Estado de Washington · curso 2014-2015**

Proyecto de análisis de datos que cuantifica el efecto de las exenciones de vacunación (personal, religiosa y médica) sobre la cobertura de inmunización escolar, combinando análisis exploratorio, probabilidad, muestreo, inferencia y modelos predictivos.

**Autor:** Samuel Galeano

---

## El hallazgo

> Una escuela con **alta exención personal** (≥5%) tiene un **74% de probabilidad** de quedar por debajo del umbral de inmunidad de grupo (90% de cobertura), frente al **32%** de una con baja exención. La brecha entre ambos grupos es de **−9.08 puntos porcentuales** (IC 95%: −10.38 a −7.79; *p* ≈ 10⁻⁴¹).

Y lo más útil para decidir: **un tercio de las escuelas concentra más de la mitad de los casos de baja cobertura**. El riesgo no está repartido al azar — se puede focalizar.

![Riesgo de baja cobertura según nivel de exención personal](reports/figures/F11_probabilidad_condicional_riesgo.png)

## Resultados principales

| Métrica | Valor |
|---|---|
| Cobertura media del estado | **85.68%** (IC 95%: 85.05 – 86.30) |
| Escuelas que **no** alcanzan el 90% | **45.5%** (IC 95%: 43.5 – 47.5) |
| Efecto por punto de exención personal (OLS simple) | **−1.04 pp** de cobertura (R² = 0.195) |
| Odds de alcanzar ≥90% por punto de exención personal | **OR = 0.757** (IC 95%: 0.731 – 0.785) |
| Escenario: exención personal 2% → 8% | probabilidad de ≥90% cae de **69.5% a 21.9%** |
| Peso de la exención personal en el total de exenciones | **74.8%** |

Cinco aproximaciones metodológicamente independientes —descriptiva, probabilística, inferencial, lineal y logística— convergen en la misma conclusión.

📄 **[Informe completo](reports/informe_final.md)** · 📓 **[Notebook con el análisis paso a paso](notebooks/analisis_inmunizacion.ipynb)**

## Estructura del repositorio

```
.
├── data/
│   ├── README.md                    fuente, diccionario de datos y notas de calidad
│   ├── raw/BaseWH_original.csv      descarga directa del portal del DOH (2.636 escuelas)
│   ├── BaseWH_limpia.csv            base limpia completa (2.636)
│   └── BaseWH_analitica.csv         base de trabajo (2.441)
├── src/
│   ├── preparacion_datos.py         limpieza y construcción de las bases (Python)
│   ├── preparacion_datos.R          mismo proceso en R
│   └── analisis_inmunizacion.py     pipeline de análisis: EDA, probabilidad,
│                                    distribuciones, muestreo, inferencia, regresión
├── notebooks/
│   └── analisis_inmunizacion.ipynb  recorrido narrativo del análisis (ejecutado)
├── reports/
│   ├── informe_final.md             informe completo con metodología y conclusiones
│   ├── resultados.json              todas las métricas calculadas
│   ├── tables/                      tablas de apoyo en CSV
│   └── figures/                     24 figuras
└── requirements.txt
```

## Cómo reproducirlo

```bash
pip install -r requirements.txt

python src/preparacion_datos.py      # base original -> bases de trabajo
python src/analisis_inmunizacion.py  # análisis completo -> figuras + resultados.json
```

El pipeline es determinista (`SEED = 42`): simulaciones y muestreos se reproducen exactamente. Cada etapa puede ejecutarse por separado desde el módulo:

```python
import sys; sys.path.insert(0, "src")
import analisis_inmunizacion as ai

ai.configurar_estilo()
df = ai.cargar_datos()

resultados = ai.regresion(df)   # o: ai.eda, ai.probabilidad, ai.distribuciones,
                                #    ai.muestreo, ai.inferencia
```

## Metodología

| Etapa | Técnicas |
|---|---|
| **Preparación** | estandarización de nombres, conversión numérica robusta, control de rangos, criterio explícito de exclusión |
| **Exploratorio** | descriptivos con medidas de forma, distribuciones, análisis territorial, estratificación por cuartiles |
| **Probabilidad** | eventos y probabilidad condicional, ley de la multiplicación, probabilidad total, teorema de Bayes, simulación Monte Carlo (10.000 réplicas) |
| **Distribuciones** | Binomial, Normal y Poisson: parámetros teóricos vs simulación |
| **Muestreo** | aleatorio simple, estratificado proporcional por condado, conglomerados por distrito |
| **Inferencia** | IC para media y proporción, prueba *t* de Welch, IC para diferencia de medias |
| **Regresión** | lineal simple y múltiple (OLS), logística con odds ratios e IC, diagnóstico de residuos, escenarios |

Los supuestos se verifican explícitamente (Shapiro-Wilk, residuos, QQ-plots) y los límites del análisis —asociación sin causalidad, R² = 0.218, datos de un solo curso— están declarados en el [informe](reports/informe_final.md#92-qué-no-dice-este-análisis).

## Stack

`Python 3.12` · pandas · NumPy · SciPy · statsmodels · matplotlib
`R` (script alternativo de preparación) · tidyverse · janitor

Las figuras usan una paleta validada para daltonismo y contraste, con etiquetado directo para que la identidad de cada serie nunca dependa solo del color.

## Datos

Washington State Department of Health — *Immunization data for all students (K–12), 2014-2015 school year* · [data.wa.gov, dataset `i89p-imif`](https://data.wa.gov/Health/Immunization-data-for-all-students-kindergarten-th/i89p-imif)

Datos públicos, agregados a nivel de escuela, sin información individual de estudiantes. Detalle completo en [`data/README.md`](data/README.md).
