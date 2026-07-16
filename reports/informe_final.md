# Exenciones de vacunación y cobertura de inmunización escolar

**Estado de Washington · curso académico 2014-2015**

Autor: **Samuel Galeano**
Fuente de datos: Washington State Department of Health — *Immunization data for all students (K–12), 2014-2015 school year* ([data.wa.gov, dataset `i89p-imif`](https://data.wa.gov/Health/Immunization-data-for-all-students-kindergarten-th/i89p-imif))
Alcance: 2.441 escuelas · 39 condados · 280 distritos escolares

---

## Resumen ejecutivo

Las escuelas del Estado de Washington reportan una cobertura media de inmunización completa del **85.7%** (IC 95%: 85.05% – 86.30%), pero **el 45.5% de ellas no alcanza el umbral del 90%** que se toma como referencia para la inmunidad de grupo.

El factor asociado con mayor fuerza a ese déficit es la **exención personal**, la más frecuente de las tres figuras legales de exención (concentra el 74.8% de los estudiantes exentos del estado). La evidencia es consistente en todos los niveles de análisis:

| Hallazgo | Cifra |
|---|---|
| Diferencia de cobertura: escuelas con alta exención personal (≥5%) vs baja (<5%) | **−9.08 pp** (IC 95%: −10.38 a −7.79); *t* = −13.76, *p* ≈ 9.8·10⁻⁴¹ |
| Efecto por punto porcentual de exención personal (regresión lineal simple) | **−1.04 pp** de cobertura (R² = 0.195) |
| Probabilidad de baja cobertura (<90%) con alta exención personal | **74.1%**, frente a 31.7% con baja exención |
| Odds de alcanzar cobertura ≥90% por cada punto de exención personal | **OR = 0.757** (IC 95%: 0.731 – 0.785) |
| Escenario: pasar una escuela de 2% a 8% de exención personal | probabilidad de cobertura ≥90% cae de **69.5% a 21.9%** |

La conclusión operativa es que el riesgo epidemiológico **no está distribuido al azar**: se concentra en un subconjunto identificable de escuelas y territorios, lo que hace viable priorizar dónde intervenir.

---

## 1. Contexto y pregunta

En el sistema escolar de Washington, los padres pueden solicitar exención a las vacunas obligatorias por tres vías: **médica** (contraindicación clínica documentada), **religiosa** (creencias reconocidas) y **personal o filosófica** (convicción individual). Las tres son legales; la pregunta es qué efecto tienen sobre la protección colectiva.

> **Pregunta de análisis:** ¿cuál es la relación entre los distintos tipos de exención y la tasa de vacunación completa en las escuelas del Estado de Washington durante el curso 2014-2015, y qué magnitud tiene ese efecto?

**Hipótesis de trabajo (H₁):** las exenciones —en particular la personal— tienen un efecto negativo y estadísticamente significativo sobre el porcentaje de estudiantes completamente inmunizados.

El periodo elegido no es casual: 2014-2015 coincide con brotes localizados de sarampión y tos ferina en la costa oeste de EE. UU. y con el debate público que llevó a endurecer la normativa de exenciones. Es un buen banco de pruebas para medir el fenómeno antes de que la política cambiara.

## 2. Datos y preparación

El conjunto original publica un registro por escuela, con matrícula, conteos y porcentajes de inmunización completa, exención por tipo y exención por vacuna específica, además de variables de ubicación (dirección, ciudad, distrito, condado, ESD) y nivel escolar.

**Reglas de preparación** (implementadas en `src/preparacion_datos.py`, con equivalente en `src/preparacion_datos.R`):

1. Nombres de columna estandarizados a `snake_case`.
2. Conversión numérica robusta de conteos y porcentajes (elimina comas, símbolos `%` y espacios).
3. Porcentajes recortados al rango lógico [0, 100] — un registro lo requería — y conteos redondeados a entero.
4. Banderas `Y`/`N` recodificadas a `Yes`/`No`; identificadores de texto normalizados.
5. **Base analítica:** se excluyen los registros que no reportan *ni* matrícula *ni* porcentaje de cobertura, es decir, aquellos sin ninguna de las dos variables centrales del estudio.

| Base | Escuelas | Descripción |
|---|---|---|
| `BaseWH_limpia.csv` | 2.636 | todas las escuelas reportadas al DOH |
| `BaseWH_analitica.csv` | **2.441** | escuelas con información aprovechable (se excluyen 195, el 7.4%) |

La depuración no altera la codificación original del DOH: los nombres de variable se conservan en inglés para mantener trazabilidad con la fuente. El detalle de cada campo está en [`data/README.md`](../data/README.md).

**Consideración ética:** el dataset es público, está agregado a nivel de escuela y no contiene información individual de estudiantes.

## 3. Panorama de los datos

### 3.1 Cómo se distribuye la cobertura

![Distribución de la cobertura](figures/F01_distribucion_cobertura.png)

La distribución está **fuertemente sesgada a la izquierda** (asimetría = −2.68, curtosis = 8.80): la masa se concentra en valores altos —mediana 91.1%, tercer cuartil 94.8%— pero arrastra una cola larga de escuelas con cobertura muy baja, algunas cercanas a cero. La media (85.7%) queda por debajo de la mediana precisamente por el peso de esa cola.

Esa asimetría es el hecho estructural del problema: **el sistema no falla en promedio, falla en una minoría concreta de escuelas.**

![Escuelas por rango de cobertura](figures/F08_rangos_cobertura.png)

Una de cada cinco escuelas (20.7%) está por debajo del 80% de cobertura, y el 11.1% no llega ni al 70%.

### 3.2 Qué peso tiene cada tipo de exención

![Exención promedio por tipo](figures/F02_exenciones_promedio_por_tipo.png)

![Participación por tipo dentro del total de exenciones](figures/F03_participacion_exenciones.png)

La jerarquía es clara. La exención **personal** promedia 5.03% de los estudiantes por escuela y agrupa el **74.8%** de todos los estudiantes exentos del estado. La **médica** (1.03% promedio, 19.6% del total) y la **religiosa** (0.37% promedio, 5.7% del total) son marginales en volumen.

Las tres distribuciones son extremadamente asimétricas (asimetría 4.9 / 6.2 / 8.5): en la mayoría de escuelas la exención es baja o nula, y unas pocas concentran valores altísimos —hasta 100% de exención personal en casos extremos—. Otra vez: el fenómeno es de concentración, no de promedio.

![Escuelas por rango de exención personal](figures/F09_rangos_exencion_personal.png)

Visto por rangos: el 44.5% de las escuelas se mantiene por debajo del 3% de exención personal, pero un **31.6% supera el 5%** y casi una de cada diez (9.7%) rebasa el 10%.

### 3.3 La relación central, a simple vista

![Exención personal vs cobertura](figures/F04_dispersion_personal_vs_cobertura.png)

![Matriz de correlaciones](figures/F06_correlaciones.png)

La pendiente negativa es inequívoca. Las correlaciones de Pearson con la cobertura:

| Variable | *r* | *p*-valor |
|---|---|---|
| Exención personal | **−0.442** | 3.8·10⁻¹¹⁷ |
| Exención médica | −0.210 | 8.6·10⁻²⁶ |
| Exención religiosa | −0.161 | 1.2·10⁻¹⁵ |
| Matrícula | +0.162 | 7.2·10⁻¹⁶ |

Las tres exenciones correlacionan negativamente con la cobertura; la personal, con diferencia, es la más fuerte. El tamaño de matrícula muestra una correlación positiva leve: las escuelas grandes tienden marginalmente a mejor cobertura.

> **Nota metodológica.** Una correlación de −0.44 es moderada, no extrema. Es un dato importante: la exención personal es el factor individual más potente que contiene este conjunto de datos, pero **explica una parte del fenómeno, no su totalidad**. El resto vive en variables que el dataset no captura (nivel socioeconómico, acceso a servicios de salud, composición cultural de cada comunidad). Cualquier lectura honesta de estos resultados tiene que sostener las dos cosas a la vez.

### 3.4 Contraste por cuartiles

![Cobertura por cuartiles de exención personal](figures/F07_cobertura_por_cuartiles.png)

Dividiendo las escuelas en cuartiles según su exención personal, la mediana de cobertura cae de **95.3% en Q1** (baja exención) a **83.4% en Q4** (alta exención): 11.9 puntos de diferencia. La prueba *t* unilateral (Q4 < Q1) da *t* = −11.74 con *p* = 1.6·10⁻³⁰.

### 3.5 Dimensión territorial

![Cobertura promedio por ESD](figures/F05_cobertura_por_esd.png)

Agrupando por Educational Service District, el rango va de **80.2%** (ESD 101, región de Spokane) a **91.4%** (ESD 123, sureste del estado): más de 11 puntos de brecha entre regiones administrativas del mismo sistema. Esto justifica estrategias diferenciadas por territorio en lugar de una campaña estatal uniforme.

## 4. Probabilidad: cuantificar el riesgo

Para pasar de "hay relación" a "cuánto riesgo hay", traducimos el fenómeno a eventos sobre una escuela elegida al azar:

- **A** — cobertura alta: ≥ 95%
- **B** — exención personal alta: ≥ 5%
- **D** — baja cobertura: < 90% (bajo el umbral de inmunidad de grupo)

### 4.1 Eventos básicos

![Probabilidades del experimento A](figures/F10_probabilidades_eventos.png)

| Medida | Valor |
|---|---|
| P(A) | 0.2364 |
| P(B) | 0.3261 |
| P(A ∩ B) | **0.0004** |
| P(A ∪ B) | 0.5621 |
| P(A \| B) | 0.0013 |
| P(B \| A) | 0.0017 |

El número que importa es P(A ∩ B) = 0.0004: en 2.441 escuelas, la combinación de cobertura sobresaliente y exención personal alta es **prácticamente inexistente**. Condicionar a alta exención hunde la probabilidad de cobertura alta del 23.6% al 0.13%: los dos rasgos son casi mutuamente excluyentes en la práctica.

*(Verificación de la ley de la multiplicación: P(B)·P(A|B) = 0.0004 = P(A ∩ B). ✓)*

### 4.2 Probabilidad total y teorema de Bayes

![Riesgo de baja cobertura](figures/F11_probabilidad_condicional_riesgo.png)

Particionando la población en B (alta exención) y Bᶜ (baja exención):

| Medida | Valor |
|---|---|
| P(D) global | 0.4551 |
| **P(D \| B)** — baja cobertura dado alta exención | **0.7412** |
| **P(D \| Bᶜ)** — baja cobertura dado baja exención | **0.3167** |
| P(D) por probabilidad total | 0.4551 ✓ |
| **P(B \| D)** — alta exención dado baja cobertura (Bayes) | **0.5311** |

Dos lecturas complementarias:

- **Hacia adelante:** una escuela con alta exención personal tiene un **74.1%** de probabilidad de estar bajo el umbral del 90%, frente al **31.7%** de una con baja exención. El riesgo se multiplica por 2.3.
- **Hacia atrás (Bayes):** **el 53.1%** de las escuelas con baja cobertura pertenece al grupo de alta exención, un grupo que solo representa el 32.6% del total. Es decir, un tercio de las escuelas aporta más de la mitad del problema.

Esa asimetría es exactamente lo que hace viable la focalización.

### 4.3 Validación por simulación Monte Carlo

![Monte Carlo vs analítico](figures/F12_simulacion_montecarlo.png)

Con 10.000 selecciones aleatorias con reemplazo, las frecuencias relativas convergen a los valores analíticos (P(D|E): 0.743 simulado vs 0.741 analítico). La coincidencia confirma que las cifras no son un artefacto de cálculo.

## 5. Variables aleatorias y distribuciones

Se modelan tres cantidades del sistema con la distribución que les corresponde, contrastando el modelo teórico contra una simulación de 10.000 réplicas.

### 5.1 X ~ Binomial — escuelas con alta exención en una muestra

![Binomial](figures/F13_binomial.png)

Con *p* = P(B) = 0.3261 y *n* = 30 escuelas: E[X] = 9.78, Var(X) = 6.59. La simulación devuelve media 9.73 y varianza 6.51. P(X = 10) = 0.153 y P(X ≥ 12) = 0.248 — es decir, en una muestra rutinaria de 30 escuelas, **una de cada cuatro veces habrá 12 o más con exención personal alta**.

### 5.2 Y ~ Normal — cobertura de una escuela al azar

![Normal](figures/F14_normal.png)

Con μ = 85.68 y σ = 15.74: P(Y > 95%) = 0.277 y P(85% ≤ Y ≤ 92%) = 0.173.

La aproximación normal es **útil pero imperfecta**: la figura muestra que el modelo no captura la cola izquierda real, precisamente por la asimetría documentada en §3.1. Sirve para ubicar el grueso de la distribución, no para estimar el riesgo extremo. Para eso están los modelos de §7.

### 5.3 Z ~ Poisson — estudiantes sin esquema completo por escuela

![Poisson](figures/F15_poisson.png)

Definiendo Z = matrícula × (1 − cobertura/100), el parámetro estimado es **λ = 54.93**: en promedio, cada escuela tiene ~55 estudiantes sin esquema completo. De ahí que P(Z = 5) ≈ 0 y P(Z ≥ 20) ≈ 1.

La simulación da varianza 54.99 frente a λ = 54.93, cumpliendo la propiedad Var(Z) = λ. Traducido: **el sistema escolar del estado acumula del orden de 134.000 estudiantes sin inmunización completa** — la magnitud absoluta del problema, más allá de los porcentajes.

## 6. Muestreo

Ejercicio de diseño muestral sobre la misma variable (cobertura), para ver cómo la estructura territorial afecta a la estimación.

![Distribuciones por método de muestreo](figures/F16_muestreo_distribuciones.png)

![Comparación de medias y desviaciones](figures/F17_muestreo_comparacion.png)

| Método | n | Media | Desv. estándar | Comentario |
|---|---|---|---|---|
| **Población** | 2.441 | 85.68 | 15.74 | valor real de referencia |
| **Aleatorio simple** | 100 | 86.69 | 13.80 | estimador insesgado; el más cercano a la población |
| **Estratificado por condado** | 197 | 86.51 | 14.35 | garantiza presencia de los 39 condados |
| **Conglomerados (10 distritos)** | 107 | 85.28 | 20.50 | media cercana, pero variabilidad mucho mayor |

Lo relevante no es cuál "gana" en la media —las tres quedan cerca— sino **la desviación estándar del muestreo por conglomerados: 20.5 frente a 15.7 poblacional**. Al tomar distritos completos, la correlación intra-cluster típica de datos educativos (escuelas del mismo distrito se parecen entre sí) infla la varianza y hace el estimador dependiente de qué distritos entraron en el sorteo. Es barato de ejecutar en campo y caro en precisión: un compromiso a tener presente en cualquier diseño de recolección real.

## 7. Inferencia estadística

### 7.1 Intervalo de confianza para la media

Con *n* = 2.441 y distribución *t* de Student:

> **Cobertura media: 85.68%** · IC 95%: **[85.05%, 86.30%]**

El intervalo es estrecho (±0.62 pp) gracias al tamaño de la base: la estimación de la media es precisa.

### 7.2 Prueba de hipótesis: alta vs baja exención personal

![Comparación entre grupos](figures/F18_comparacion_grupos.png)

Prueba *t* de Welch (dos muestras, varianzas desiguales):

| | Escuelas | Cobertura media |
|---|---|---|
| Baja exención personal (<5%) | 1.645 | **88.64%** |
| Alta exención personal (≥5%) | 796 | **79.56%** |

> *t* = **−13.76**, gl ≈ 1540, *p* ≈ **9.8·10⁻⁴¹**

Se rechaza la hipótesis nula sin ambigüedad. Un *p*-valor de ese orden significa que, si no existiera diferencia real entre los grupos, observar esta brecha sería astronómicamente improbable.

### 7.3 Intervalo de confianza para la diferencia

![IC de la diferencia de medias](figures/F19_ic_diferencia_medias.png)

> **Diferencia: −9.08 pp** · IC 95%: **[−10.38, −7.79]**

Este intervalo es más informativo que el *p*-valor: no solo dice que hay diferencia, sino que acota su magnitud. **Incluso en el extremo más conservador del intervalo, la penalización supera los 7.8 puntos porcentuales.** El intervalo completo está lejos de cero.

### 7.4 Proporción de escuelas que alcanzan el umbral

> **Cobertura ≥ 90%: 54.49%** de las escuelas · IC 95%: **[52.51%, 56.46%]**

Dicho al revés: **entre el 43.5% y el 47.5% de las escuelas del estado opera por debajo del umbral de inmunidad de grupo.** Casi la mitad del sistema.

## 8. Regresión y modelos predictivos

### 8.1 Nota previa sobre normalidad

La prueba de Shapiro-Wilk sobre una submuestra de 500 escuelas rechaza la normalidad tanto para la cobertura (*W* = 0.719, *p* = 3.9·10⁻²⁸) como para la exención personal (*W* = 0.704, *p* = 1.0·10⁻²⁸), lo cual es coherente con la asimetría ya documentada.

Los modelos lineales se mantienen igualmente **como aproximación informativa**: con *n* = 2.441, el teorema central del límite protege la inferencia sobre los coeficientes, aunque los intervalos de predicción individuales deben leerse con cautela. Los diagnósticos de residuos ([F21](figures/F21_diagnostico_residuos.png)) muestran la desviación esperable en las colas.

### 8.2 Regresión lineal simple

![Regresión lineal simple](figures/F20_regresion_simple.png)

```
cobertura = 90.91 − 1.04 · exención_personal        R² = 0.195,  p ≈ 3.8·10⁻¹¹⁷
```

**Cada punto porcentual adicional de exención personal se asocia a 1.04 puntos menos de cobertura** — una relación casi uno a uno, notablemente interpretable. Una sola variable explica el 19.5% de la varianza de la cobertura entre escuelas.

### 8.3 Regresión lineal múltiple

Incorporando los tres tipos de exención y el tamaño de matrícula:

| Variable | Coeficiente | *p*-valor |
|---|---|---|
| Intercepto | 90.02 | ≈ 0 |
| Exención personal | **−0.906** | 7.6·10⁻⁸³ |
| Exención religiosa | **−1.072** | 1.2·10⁻⁴ |
| Exención médica | **−0.888** | 2.7·10⁻⁹ |
| Matrícula (por estudiante) | +0.0034 | 6.4·10⁻⁶ |

> R² = 0.218 · R² ajustado = 0.217

Las cuatro variables son significativas. **Las tres exenciones penalizan la cobertura con magnitudes similares por punto porcentual** (entre −0.89 y −1.07). Aquí conviene precisar algo que se pierde fácil: la exención religiosa tiene el coeficiente *por punto* más grande, pero su impacto agregado es el menor de los tres, simplemente porque casi ninguna escuela tiene exención religiosa alta (media 0.37%). **El coeficiente mide intensidad; el promedio mide prevalencia.** La exención personal domina el fenómeno por prevalencia, no por intensidad unitaria.

El efecto de la matrícula es positivo pero minúsculo (+0.0034 pp por estudiante): entre una escuela de 100 y una de 1.000 alumnos la diferencia esperada es de ~3 puntos.

### 8.4 Regresión logística: probabilidad de alcanzar el umbral

Variable dependiente binaria: `alta_cobertura = 1` si cobertura ≥ 90%.

![Curva logística](figures/F22_curva_logistica.png)

![Odds ratios](figures/F23_odds_ratios.png)

| Variable | Coeficiente | **Odds ratio** | IC 95% del OR |
|---|---|---|---|
| Constante | 1.469 | 4.345 | [3.496, 5.399] |
| Exención personal | −0.278 | **0.757** | [0.731, 0.785] |
| Exención religiosa | −0.425 | **0.654** | [0.548, 0.781] |
| Exención médica | −0.407 | **0.666** | [0.606, 0.731] |
| Matrícula | +0.0008 | 1.0008 | [1.0006, 1.0011] |

> Pseudo-R² = 0.224 · *p*-valor global ≈ 8.5·10⁻¹⁶²

Los tres OR de exención están **por debajo de 1 y sus intervalos de confianza no cruzan el 1**: cada tipo de exención reduce las odds de alcanzar el umbral. Por cada punto porcentual adicional de exención personal, las odds de llegar al 90% se multiplican por 0.757, **una caída del 24.3%**. El efecto se compone: seis puntos más de exención personal multiplican las odds por 0.757⁶ ≈ 0.19.

### 8.5 Escenarios

![Escenarios comparados](figures/F24_escenarios.png)

Dos escuelas hipotéticas, ambas con 500 estudiantes, que solo difieren en su perfil de exención:

| | Escuela A (baja exención) | Escuela B (alta exención) |
|---|---|---|
| Exención personal | 2% | 8% |
| Exención religiosa | 1% | 2% |
| Exención médica | 0.2% | 0.2% |
| **Cobertura esperada** (modelo lineal) | **88.6%** | **82.1%** |
| **Probabilidad de cobertura ≥90%** (modelo logístico) | **69.5%** | **21.9%** |

Seis puntos de diferencia en exención personal **cuestan 6.5 puntos de cobertura esperada y hunden la probabilidad de alcanzar el umbral de ~70% a ~22%**. Es la traducción más directa de todo el análisis: la misma escuela, con el mismo tamaño, pasa de probablemente segura a probablemente vulnerable.

## 9. Discusión

### 9.1 Convergencia de la evidencia

El valor de este análisis no está en ningún resultado aislado, sino en que **cinco aproximaciones metodológicamente independientes apuntan en la misma dirección**:

| Método | Evidencia |
|---|---|
| Descriptivo | correlación −0.44; brecha de 11.9 pp entre cuartiles extremos |
| Probabilístico | riesgo de baja cobertura 2.3× mayor con alta exención |
| Inferencial | −9.08 pp (IC 95%: −10.38 a −7.79), *p* ≈ 10⁻⁴¹ |
| Regresión lineal | −1.04 pp por punto de exención personal |
| Regresión logística | OR = 0.757; probabilidad de umbral 69.5% → 21.9% |

Que técnicas con supuestos distintos —algunas paramétricas, otras no; algunas sobre medias, otras sobre probabilidades— produzcan conclusiones coherentes es lo que da solidez al hallazgo. No es un artefacto de un método concreto.

### 9.2 Qué no dice este análisis

Tres límites que conviene declarar explícitamente:

1. **Asociación, no causalidad.** El diseño es observacional. La exención personal alta y la baja cobertura conviven, pero ambas pueden ser efecto de una causa común no observada: desconfianza institucional, composición socioeconómica, acceso a servicios de salud. Los datos son consistentes con la hipótesis causal; no la demuestran.
2. **Poder explicativo parcial.** Un R² de 0.218 significa que **el 78% de la variación en cobertura entre escuelas queda sin explicar** por las variables disponibles. La exención personal es el factor más potente del dataset, no el único del fenómeno.
3. **Foto de un momento.** Los datos son de un solo curso académico. No permiten separar tendencia de coyuntura, ni evaluar el efecto de cambios normativos posteriores.

### 9.3 Implicaciones prácticas

Con eso dicho, los resultados soportan tres decisiones operativas:

- **Focalizar, no generalizar.** Bayes lo dice con precisión: un tercio de las escuelas (las de alta exención) concentra más de la mitad de los casos de baja cobertura. Una intervención dirigida a ese tercio alcanza la mayor parte del problema con un tercio del esfuerzo.
- **Regionalizar.** Una brecha de 11 puntos entre ESD indica que el fenómeno tiene geografía. Una campaña estatal uniforme desperdicia recursos donde la cobertura ya es alta y se queda corta donde hace falta.
- **Priorizar la exención personal.** Es la única de las tres que combina alto impacto unitario con alta prevalencia. Las exenciones médicas responden a criterio clínico legítimo; las religiosas son estadísticamente marginales por su baja frecuencia.

El modelo logístico es directamente utilizable como **herramienta de tamizaje**: alimentado con el perfil de exención de una escuela, estima su probabilidad de quedar bajo el umbral y permite construir una lista priorizada de intervención.

## 10. Conclusiones

1. **Las exenciones reducen la cobertura de inmunización escolar de forma consistente y estadísticamente significativa.** El efecto se sostiene en el análisis descriptivo, probabilístico, inferencial y predictivo.

2. **La exención personal es el factor dominante.** Concentra el 74.8% de los estudiantes exentos, y cada punto porcentual adicional cuesta ~1 punto de cobertura. Escuelas con alta exención personal promedian 9.08 pp menos de cobertura (IC 95%: −10.38 a −7.79).

3. **Las tres exenciones penalizan con intensidad similar por punto porcentual**, pero difieren radicalmente en prevalencia: la personal domina por frecuencia, no por potencia unitaria.

4. **Casi la mitad del sistema opera bajo el umbral de seguridad.** El 45.5% de las escuelas no alcanza el 90% de cobertura (IC 95%: 43.5% – 47.5%), y el estado acumula del orden de 134.000 estudiantes sin esquema completo.

5. **El riesgo es identificable y focalizable.** Un tercio de las escuelas concentra más de la mitad de los casos de baja cobertura, y existen brechas territoriales de más de 11 puntos entre regiones. Esto convierte un problema estatal difuso en una lista concreta de intervención.

6. **El tamaño de matrícula tiene efecto positivo pero despreciable** frente a las exenciones.

7. **Los modelos son operativos, no solo descriptivos.** La regresión logística permite estimar el riesgo de una escuela a partir de su perfil de exención y priorizar recursos en consecuencia.

---

## Reproducibilidad

Todas las cifras de este informe se generan ejecutando:

```bash
python src/preparacion_datos.py      # base original -> bases de trabajo
python src/analisis_inmunizacion.py  # análisis completo -> figuras + resultados.json
```

Las semillas aleatorias están fijadas (`SEED = 42`), de modo que simulaciones y muestreos son reproducibles. Los valores numéricos completos quedan en [`reports/resultados.json`](resultados.json); el recorrido comentado del análisis, en [`notebooks/analisis_inmunizacion.ipynb`](../notebooks/analisis_inmunizacion.ipynb).

## Referencias

- Washington State Department of Health. *Immunization data for all students (kindergarten through 12th grade), 2014-2015 school year* [Dataset]. Washington Open Data Portal. https://data.wa.gov/Health/Immunization-data-for-all-students-kindergarten-th/i89p-imif
- Washington State Department of Health. *School and child care immunization requirements.* https://doh.wa.gov/community-and-environment/schools/immunization
- Centers for Disease Control and Prevention. *Vaccination coverage and exemptions among kindergartners.* https://www.cdc.gov/vaccines/imz-managers/coverage/schoolvaxview/
