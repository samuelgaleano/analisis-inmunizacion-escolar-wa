# Exenciones de vacunación y cobertura de inmunización escolar

**Estado de Washington · curso académico 2014-2015**

Autor: **Samuel Galeano**

---

## Ficha técnica

| | |
|---|---|
| **Objeto del estudio** | Relación entre las exenciones de vacunación y la cobertura de inmunización escolar |
| **Unidad de análisis** | La escuela (no el estudiante) |
| **Alcance** | 2.441 escuelas · 280 distritos · 39 condados · 9 ESD |
| **Periodo** | Curso académico 2014-2015 (un solo curso) |
| **Fuente** | Washington State Department of Health — *Immunization data for all students (K–12), 2014-2015 school year* · [data.wa.gov, dataset `i89p-imif`](https://data.wa.gov/Health/Immunization-data-for-all-students-kindergarten-th/i89p-imif) |
| **Tipo de diseño** | Observacional, transversal (censo de las escuelas reportadas) |
| **Métodos** | Estadística descriptiva · probabilidad condicional y Bayes · simulación Monte Carlo · variables aleatorias · diseño muestral · inferencia (IC y prueba *t*) · regresión lineal y logística |
| **Herramientas** | Python 3.12 (pandas, NumPy, SciPy, statsmodels, matplotlib) · R (preparación alternativa) |
| **Reproducibilidad** | Determinista, semilla fija (`SEED = 42`) |
| **Consideración ética** | Datos públicos, agregados a nivel de escuela, sin información individual de estudiantes |

---

## Cómo leer este informe

**Si dispone de dos minutos**, lea el *Resumen ejecutivo*: contiene el hallazgo y las cinco
cifras que lo sostienen.

**Si dispone de diez**, añada la sección 3 (*Panorama de los datos*), la 4.2 (*el teorema de
Bayes*, que es donde está la conclusión útil para decidir) y la 8.5 (*Escenarios*, que traduce
todo el análisis a dos escuelas concretas).

**Si quiere auditar el trabajo**, cada cifra de este documento sale de
[`reports/resultados.json`](resultados.json), que genera un único script; las tablas de apoyo
están en [`reports/tables/`](tables/) como CSV abribles en cualquier hoja de cálculo, y el
recorrido comentado del análisis, en
[`notebooks/analisis_inmunizacion.ipynb`](../notebooks/analisis_inmunizacion.ipynb).

**No hace falta saber programar** para leer este informe. Los términos estadísticos que
aparecen están explicados en lenguaje llano en el [glosario](#glosario), al final. Tres que
conviene tener a mano desde el principio:

- **Punto porcentual (pp)** — la diferencia entre dos porcentajes. De 80 % a 85 % hay 5 pp.
- **Umbral del 90 %** — el nivel de cobertura a partir del cual se considera que una comunidad
  tiene *inmunidad de grupo*: hay suficientes personas vacunadas como para frenar la
  circulación de la enfermedad y proteger también a quien no puede vacunarse.
- **Exención personal** — permiso para no vacunar por convicción individual, sin necesidad de
  motivo médico ni religioso. Es una de las tres figuras legales, y la protagonista de este
  informe.

---

## Resumen ejecutivo

Las escuelas del Estado de Washington reportan una cobertura media de inmunización completa del
**85.7 %** (IC 95 %: 85.05 – 86.30), pero **el 45.5 % de ellas no alcanza el umbral del 90 %**
que se toma como referencia para la inmunidad de grupo.

El factor asociado con mayor fuerza a ese déficit es la **exención personal**, la más frecuente
de las tres figuras legales de exención: concentra el **74.8 %** de los estudiantes exentos del
estado. La evidencia es consistente en todos los niveles de análisis:

| Hallazgo | Cifra |
|---|---|
| Diferencia de cobertura: escuelas con alta exención personal (≥5 %) vs baja (<5 %) | **−9.08 pp** (IC 95 %: −10.38 a −7.79); *t* = −13.76, *p* ≈ 9.8·10⁻⁴¹ |
| Efecto por punto porcentual de exención personal (regresión lineal simple) | **−1.04 pp** de cobertura (R² = 0.195) |
| Probabilidad de baja cobertura (<90 %) con alta exención personal | **74.1 %**, frente a 31.7 % con baja exención |
| Odds de alcanzar cobertura ≥90 % por cada punto de exención personal | **OR = 0.757** (IC 95 %: 0.731 – 0.785) |
| Escenario: pasar una escuela de 2 % a 8 % de exención personal | probabilidad de cobertura ≥90 % cae de **69.5 % a 21.9 %** |

Y el resultado más útil para decidir: **un tercio de las escuelas concentra más de la mitad de
los casos de baja cobertura**. El riesgo epidemiológico **no está distribuido al azar** — se
concentra en un subconjunto identificable de escuelas y territorios, lo que hace viable
priorizar dónde intervenir en lugar de repartir el esfuerzo de forma uniforme.

---

## Índice

1. [Contexto y pregunta](#1-contexto-y-pregunta)
2. [Datos y preparación](#2-datos-y-preparación)
3. [Panorama de los datos](#3-panorama-de-los-datos)
4. [Probabilidad: cuantificar el riesgo](#4-probabilidad-cuantificar-el-riesgo)
5. [Variables aleatorias y distribuciones](#5-variables-aleatorias-y-distribuciones)
6. [Muestreo](#6-muestreo)
7. [Inferencia estadística](#7-inferencia-estadística)
8. [Regresión y modelos predictivos](#8-regresión-y-modelos-predictivos)
9. [Discusión](#9-discusión)
10. [Conclusiones](#10-conclusiones)
    · [Glosario](#glosario) · [Índice de figuras y tablas](#índice-de-figuras-y-tablas)
    · [Reproducibilidad](#reproducibilidad) · [Referencias](#referencias)

---

## 1. Contexto y pregunta

En el sistema escolar de Washington, los padres pueden solicitar exención a las vacunas
obligatorias por tres vías: **médica** (contraindicación clínica documentada), **religiosa**
(creencias reconocidas) y **personal o filosófica** (convicción individual). Las tres son
legales; la pregunta es qué efecto tienen sobre la protección colectiva.

> **Pregunta de análisis:** ¿cuál es la relación entre los distintos tipos de exención y la tasa
> de vacunación completa en las escuelas del Estado de Washington durante el curso 2014-2015, y
> qué magnitud tiene ese efecto?

**Hipótesis de trabajo (H₁):** las exenciones —en particular la personal— tienen un efecto
negativo y estadísticamente significativo sobre el porcentaje de estudiantes completamente
inmunizados.

El periodo elegido no es casual: 2014-2015 coincide con brotes localizados de sarampión y tos
ferina en la costa oeste de EE. UU. y con el debate público que llevó a endurecer la normativa
de exenciones. Es un buen banco de pruebas para medir el fenómeno antes de que la política
cambiara.

## 2. Datos y preparación

El conjunto original publica un registro por escuela, con matrícula, conteos y porcentajes de
inmunización completa, exención por tipo y exención por vacuna específica, además de variables
de ubicación (dirección, ciudad, distrito, condado, ESD) y nivel escolar.

**Reglas de preparación** (implementadas en `src/inmunizacion/datos.py`, con equivalente en R
en `src/preparacion_datos.R`):

1. Nombres de columna estandarizados a `snake_case`.
2. Conversión numérica robusta de conteos y porcentajes (elimina comas, símbolos `%` y espacios).
3. Porcentajes recortados al rango lógico [0, 100] —un registro lo requería— y conteos
   redondeados a entero.
4. Banderas `Y`/`N` recodificadas a `Yes`/`No`; identificadores de texto normalizados.
5. **Base analítica:** se excluyen los registros que no reportan *ni* matrícula *ni* porcentaje
   de cobertura, es decir, aquellos a los que les faltan a la vez las dos variables centrales
   del estudio.

**Tabla 1 — Bases de trabajo**

| Base | Escuelas | Descripción |
|---|---|---|
| `BaseWH_limpia.csv` | 2.636 | todas las escuelas reportadas al DOH |
| `BaseWH_analitica.csv` | **2.441** | escuelas con información aprovechable (se excluyen 195, el 7.4 %) |

La depuración no altera la codificación original del DOH: los nombres de variable se conservan
en inglés para mantener trazabilidad con la fuente. El detalle de cada campo está en
[`data/README.md`](../data/README.md).

**Consideración ética:** el dataset es público, está agregado a nivel de escuela y no contiene
información individual de estudiantes.

## 3. Panorama de los datos

**Tabla 2 — Estadísticos descriptivos** (n = 2.441 escuelas; porcentajes salvo matrícula)

| Variable | n | Media | Desv. est. | Mín | P25 | Mediana | P75 | Máx | Asimetría | Curtosis |
|---|---|---|---|---|---|---|---|---|---|---|
| Cobertura | 2441 | 85.68 | 15.74 | 0.0 | 83.10 | 91.10 | 94.80 | 100.0 | −2.68 | 8.80 |
| Exención personal | 2441 | 5.03 | 6.68 | 0.0 | 1.70 | 3.40 | 5.90 | 100.0 | 4.94 | 40.01 |
| Exención religiosa | 2441 | 0.37 | 1.04 | 0.0 | 0.00 | 0.00 | 0.40 | 17.9 | 8.46 | 100.09 |
| Exención médica | 2441 | 1.03 | 1.96 | 0.0 | 0.00 | 0.50 | 1.20 | 33.3 | 6.21 | 59.31 |
| Exención (cualquier tipo) | 2441 | 6.41 | 7.57 | 0.0 | 2.60 | 4.60 | 7.50 | 100.0 | 4.46 | 33.37 |
| Matrícula (estudiantes) | 2441 | 452.43 | 386.39 | 1.0 | 172.00 | 407.00 | 584.00 | 3466.0 | 1.94 | 5.70 |

*Fuente: [`reports/tables/01_descriptivos_globales.csv`](tables/01_descriptivos_globales.csv)*

Las dos últimas columnas son las que cuentan la historia. La **asimetría** mide si la
distribución está inclinada hacia un lado; la **curtosis**, si tiene colas más largas de lo
normal. Ninguna de estas variables se parece a una campana simétrica.

### 3.1 Cómo se distribuye la cobertura

![Distribución de la cobertura](figures/F01_distribucion_cobertura.png)

**Figura 1** — Cobertura de inmunización completa por escuela. La línea discontinua marca la media.

La distribución está **fuertemente sesgada a la izquierda** (asimetría = −2.68, curtosis =
8.80): la masa se concentra en valores altos —mediana 91.1 %, tercer cuartil 94.8 %— pero
arrastra una cola larga de escuelas con cobertura muy baja, algunas cercanas a cero. La media
(85.7 %) queda por debajo de la mediana precisamente por el peso de esa cola.

Esa asimetría es el hecho estructural del problema: **el sistema no falla en promedio, falla en
una minoría concreta de escuelas.** Todo lo que sigue es una consecuencia de este hecho.

![Escuelas por rango de cobertura](figures/F08_rangos_cobertura.png)

**Figura 2** — Reparto de las escuelas en bandas operativas de cobertura.

**Tabla 3 — Escuelas por rango de cobertura**

| Rango de cobertura | % de escuelas | Lectura |
|---|---|---|
| < 70 % | 11.06 % | riesgo epidemiológico alto |
| 70 – 80 % | 9.59 % | por debajo del umbral, margen amplio |
| 80 – 90 % | 25.24 % | por debajo del umbral |
| 90 – 95 % | 31.42 % | umbral alcanzado |
| 95 – 100 % | 22.70 % | cobertura sobresaliente |

*Fuente: [`reports/tables/06_rangos_cobertura.csv`](tables/06_rangos_cobertura.csv)*

Una de cada cinco escuelas (20.7 %) está por debajo del 80 % de cobertura, y el 11.1 % no llega
ni al 70 %.

### 3.2 Qué peso tiene cada tipo de exención

![Exención promedio por tipo](figures/F02_exenciones_promedio_por_tipo.png)

**Figura 3** — Porcentaje promedio de estudiantes exentos por escuela, según tipo.

![Participación por tipo dentro del total de exenciones](figures/F03_participacion_exenciones.png)

**Figura 4** — Reparto de los 58.150 estudiantes exentos del estado entre los tres tipos.

**Tabla 4 — Exenciones por tipo**

| Tipo | Promedio por escuela | Estudiantes exentos | Participación en el total | Asimetría | Máximo observado |
|---|---|---|---|---|---|
| **Personal** | **5.03 %** | **43.477** | **74.77 %** | 4.94 | 100.0 % |
| Médica | 1.03 % | 11.390 | 19.59 % | 6.21 | 33.3 % |
| Religiosa | 0.37 % | 3.283 | 5.65 % | 8.46 | 17.9 % |

*Fuente: [`reports/tables/02_exencion_por_tipo.csv`](tables/02_exencion_por_tipo.csv)*

La jerarquía es clara. La exención **personal** promedia 5.03 % de los estudiantes por escuela y
agrupa el **74.8 %** de todos los estudiantes exentos del estado. La **médica** (19.6 % del
total) y la **religiosa** (5.7 %) son marginales en volumen.

Las tres distribuciones son extremadamente asimétricas (4.9 / 6.2 / 8.5): en la mayoría de
escuelas la exención es baja o nula, y unas pocas concentran valores altísimos —hasta el 100 %
de exención personal en casos extremos—. Otra vez: **el fenómeno es de concentración, no de
promedio**.

![Escuelas por rango de exención personal](figures/F09_rangos_exencion_personal.png)

**Figura 5** — Reparto de las escuelas según su nivel de exención personal.

Visto por rangos: el 44.5 % de las escuelas se mantiene por debajo del 3 % de exención personal,
pero un **31.6 % supera el 5 %** y casi una de cada diez (9.7 %) rebasa el 10 %.

### 3.3 La relación central, a simple vista

![Exención personal vs cobertura](figures/F04_dispersion_personal_vs_cobertura.png)

**Figura 6** — Cada punto es una escuela. La recta naranja es el ajuste lineal.

![Matriz de correlaciones](figures/F06_correlaciones.png)

**Figura 7** — Correlaciones de Pearson entre todas las variables del estudio.

La pendiente negativa es inequívoca.

**Tabla 5 — Correlación de Pearson con la cobertura**

| Variable | *r* | *p*-valor |
|---|---|---|
| **Exención personal** | **−0.442** | 3.8·10⁻¹¹⁷ |
| Exención médica | −0.210 | 8.6·10⁻²⁶ |
| Exención religiosa | −0.161 | 1.2·10⁻¹⁵ |
| Matrícula | +0.162 | 7.2·10⁻¹⁶ |

*Fuente: [`reports/tables/03_correlaciones_con_cobertura.csv`](tables/03_correlaciones_con_cobertura.csv)*

Las tres exenciones correlacionan negativamente con la cobertura; la personal, con diferencia,
es la más fuerte. El tamaño de matrícula muestra una correlación positiva leve: las escuelas
grandes tienden marginalmente a mejor cobertura.

> **Nota metodológica.** Una correlación de −0.44 es moderada, no extrema. Es un dato
> importante: la exención personal es el factor individual más potente que contiene este
> conjunto de datos, pero **explica una parte del fenómeno, no su totalidad**. El resto vive en
> variables que el dataset no captura (nivel socioeconómico, acceso a servicios de salud,
> composición cultural de cada comunidad). Cualquier lectura honesta de estos resultados tiene
> que sostener las dos cosas a la vez.

### 3.4 Contraste por cuartiles

Un contraste que no asume ninguna forma funcional: si la relación existe, tiene que verse al
partir las escuelas en cuatro grupos según su exención personal.

![Cobertura por cuartiles de exención personal](figures/F07_cobertura_por_cuartiles.png)

**Figura 8** — Distribución de la cobertura en cada cuartil de exención personal.

**Tabla 6 — Cobertura por cuartil de exención personal**

| Cuartil | Escuelas | Exención personal media | Cobertura media | Cobertura mediana |
|---|---|---|---|---|
| Q1 (baja) | 629 | 0.67 % | 89.06 % | **95.3 %** |
| Q2 | 599 | 2.62 % | 89.01 % | 93.5 % |
| Q3 | 618 | 4.56 % | 87.01 % | 91.2 % |
| Q4 (alta) | 595 | 12.55 % | 77.37 % | **83.4 %** |

*Fuente: [`reports/tables/05_cobertura_por_cuartiles.csv`](tables/05_cobertura_por_cuartiles.csv)*

La mediana de cobertura cae de **95.3 % en Q1** a **83.4 % en Q4**: **11.9 puntos** de
diferencia. La prueba *t* unilateral (Q4 < Q1) da *t* = −11.74 con *p* = 1.6·10⁻³⁰. La relación
está ahí sin necesidad de modelar nada.

### 3.5 Dimensión territorial

![Cobertura promedio por ESD](figures/F05_cobertura_por_esd.png)

**Figura 9** — Cobertura promedio en los 9 Educational Service Districts del estado.

**Tabla 7 — Cobertura por Educational Service District**

| ESD | Escuelas | Cobertura media | Exención personal media |
|---|---|---|---|
| ESD 101 (Spokane) | 271 | **80.20 %** | 7.70 % |
| ESD 113 | 196 | 82.03 % | 4.98 % |
| ESD 112 | 203 | 82.99 % | 5.37 % |
| Olympic ESD 114 | 110 | 83.11 % | 5.60 % |
| Northwest ESD 189 | 365 | 85.83 % | 6.88 % |
| Puget Sound ESD 121 | 909 | 86.97 % | 4.28 % |
| North Central ESD 171 | 120 | 89.19 % | 3.92 % |
| ESD 105 | 129 | 90.26 % | 1.95 % |
| ESD 123 (sureste) | 138 | **91.40 %** | 2.78 % |

*Fuente: [`reports/tables/04_cobertura_por_esd.csv`](tables/04_cobertura_por_esd.csv)*

El rango va de **80.2 %** (ESD 101, región de Spokane) a **91.4 %** (ESD 123, sureste del
estado): **más de 11 puntos de brecha** entre regiones administrativas del mismo sistema.

La columna de exención personal acompaña la tendencia sin ser un espejo exacto: los dos ESD de
mayor cobertura son también los de menor exención (1.95 % y 2.78 %), y el de menor cobertura es
el de mayor exención (7.70 %), pero hay excepciones claras —Northwest ESD 189 tiene la segunda
exención más alta del estado (6.88 %) y aun así una cobertura por encima de la media—. Es el
mismo mensaje de §3.3 visto desde el territorio: la exención personal explica una parte
importante del fenómeno, no toda.

Sea cual sea el resto de la explicación, la brecha existe y justifica estrategias diferenciadas
por territorio en lugar de una campaña estatal uniforme.

## 4. Probabilidad: cuantificar el riesgo

Una correlación no se lleva a una reunión de decisión; una probabilidad sí. Para pasar de "hay
relación" a "cuánto riesgo hay", traducimos el fenómeno a eventos sobre una escuela elegida al
azar:

- **A** — cobertura alta: ≥ 95 %
- **B** — exención personal alta: ≥ 5 %
- **D** — baja cobertura: < 90 % (bajo el umbral de inmunidad de grupo)

### 4.1 Eventos básicos

![Probabilidades del experimento A](figures/F10_probabilidades_eventos.png)

**Figura 10** — Probabilidades de los eventos A y B, y de su intersección y unión.

**Tabla 8 — Probabilidades de los eventos básicos**

| Medida | Valor | Lectura |
|---|---|---|
| P(A) | 0.2364 | 23.6 % de las escuelas tiene cobertura sobresaliente |
| P(B) | 0.3261 | 32.6 % tiene exención personal alta |
| P(A ∩ B) | **0.0004** | tener las dos cosas es casi imposible |
| P(A ∪ B) | 0.5621 | 56.2 % tiene al menos una de las dos |
| P(A \| B) | 0.0013 | si la exención es alta, la cobertura alta se desploma |
| P(B \| A) | 0.0017 | si la cobertura es alta, casi nunca hay exención alta |

*Fuente: [`reports/tables/08_probabilidad_eventos.csv`](tables/08_probabilidad_eventos.csv)*

El número que importa es P(A ∩ B) = 0.0004: en 2.441 escuelas, la combinación de cobertura
sobresaliente y exención personal alta es **prácticamente inexistente**. Condicionar a alta
exención hunde la probabilidad de cobertura alta del 23.6 % al 0.13 %: los dos rasgos son casi
mutuamente excluyentes en la práctica.

*(Verificación de la ley de la multiplicación: P(B)·P(A|B) = 0.0004 = P(A ∩ B). ✓)*

### 4.2 Probabilidad total y teorema de Bayes

![Riesgo de baja cobertura](figures/F11_probabilidad_condicional_riesgo.png)

**Figura 11** — Riesgo de quedar bajo el umbral, global y según nivel de exención personal.

Particionando la población en B (alta exención) y Bᶜ (baja exención):

**Tabla 9 — Riesgo condicional de baja cobertura**

| Medida | Valor |
|---|---|
| P(D) global | 0.4551 |
| **P(D \| B)** — baja cobertura dado alta exención | **0.7412** |
| **P(D \| Bᶜ)** — baja cobertura dado baja exención | **0.3167** |
| Razón de riesgo — P(D\|B) ÷ P(D\|Bᶜ) | **2.34×** |
| P(D) reconstruida por probabilidad total | 0.4551 ✓ |
| **P(B \| D)** — alta exención dado baja cobertura (Bayes) | **0.5311** |

*Fuente: [`reports/tables/09_probabilidad_riesgo.csv`](tables/09_probabilidad_riesgo.csv)*

Dos lecturas complementarias:

- **Hacia adelante:** una escuela con alta exención personal tiene un **74.1 %** de probabilidad
  de estar bajo el umbral del 90 %, frente al **31.7 %** de una con baja exención. El riesgo se
  multiplica por 2.3.
- **Hacia atrás (Bayes):** **el 53.1 %** de las escuelas con baja cobertura pertenece al grupo
  de alta exención, un grupo que solo representa el 32.6 % del total. Es decir, **un tercio de
  las escuelas aporta más de la mitad del problema**.

Esa asimetría es exactamente lo que hace viable la focalización, y es el resultado más
accionable de todo el informe.

### 4.3 Validación por simulación Monte Carlo

![Monte Carlo vs analítico](figures/F12_simulacion_montecarlo.png)

**Figura 12** — Frecuencias observadas en 10.000 selecciones al azar contra los valores exactos.

La simulación no aporta información nueva —las probabilidades ya se conocen exactamente— pero sí
una comprobación independiente. Con 10.000 selecciones aleatorias con reemplazo, las frecuencias
relativas convergen a los valores analíticos (P(D|E): 0.743 simulado vs 0.741 analítico). La
coincidencia confirma que las cifras no son un artefacto de cálculo.

*Fuente: [`reports/tables/10_montecarlo_vs_analitico.csv`](tables/10_montecarlo_vs_analitico.csv)*

## 5. Variables aleatorias y distribuciones

Se modelan tres cantidades del sistema con la distribución que les corresponde por su
naturaleza, contrastando cada modelo teórico contra una simulación de 10.000 réplicas.

**Tabla 10 — Resumen de los tres modelos**

| | X ~ Binomial | Y ~ Normal | Z ~ Poisson |
|---|---|---|---|
| **Qué modela** | escuelas con alta exención en una muestra de 30 | cobertura de una escuela al azar | estudiantes sin esquema completo por escuela |
| **Parámetros** | n = 30, p = 0.3261 | μ = 85.68, σ = 15.74 | λ = 54.93 |
| **Media teórica** | 9.78 | 85.68 | 54.93 |
| **Media simulada** | 9.73 | — | 55.00 |
| **Varianza teórica** | 6.59 | — | 54.93 |
| **Varianza simulada** | 6.51 | — | 54.99 |

*Fuente: [`reports/tables/11_distribuciones.csv`](tables/11_distribuciones.csv)*

### 5.1 X ~ Binomial — escuelas con alta exención en una muestra

![Binomial](figures/F13_binomial.png)

**Figura 13** — Función de probabilidad teórica contra las frecuencias simuladas.

Con *p* = P(B) = 0.3261 y *n* = 30 escuelas: E[X] = 9.78, Var(X) = 6.59. La simulación devuelve
media 9.73 y varianza 6.51. P(X = 10) = 0.153 y P(X ≥ 12) = 0.248 — es decir, en una muestra
rutinaria de 30 escuelas, **una de cada cuatro veces habrá 12 o más con exención personal
alta**.

### 5.2 Y ~ Normal — cobertura de una escuela al azar

![Normal](figures/F14_normal.png)

**Figura 14** — Cobertura observada contra la normal ajustada. El desajuste está en la cola izquierda.

Con μ = 85.68 y σ = 15.74: P(Y > 95 %) = 0.277 y P(85 % ≤ Y ≤ 92 %) = 0.173.

Esta figura es importante por lo que **no** encaja. La aproximación normal es **útil pero
imperfecta**: no captura la cola izquierda real, precisamente por la asimetría documentada en
§3.1, y esa cola es la que contiene las escuelas que importan. Sirve para ubicar el grueso de la
distribución, **no para estimar el riesgo extremo**. Para eso están los modelos de §8.

### 5.3 Z ~ Poisson — estudiantes sin esquema completo por escuela

![Poisson](figures/F15_poisson.png)

**Figura 15** — Función de probabilidad de Poisson contra las frecuencias simuladas.

Definiendo Z = matrícula × (1 − cobertura/100), el parámetro estimado es **λ = 54.93**: en
promedio, cada escuela tiene ~55 estudiantes sin esquema completo. De ahí que P(Z = 5) ≈ 0 y
P(Z ≥ 20) ≈ 1.

La simulación da varianza 54.99 frente a λ = 54.93, cumpliendo la propiedad Var(Z) = λ que es la
firma de esta distribución.

Traducido a magnitud absoluta: **el sistema escolar del estado acumula 134.073 estudiantes sin
inmunización completa**. Los porcentajes esconden escalas; esta cifra es la que dimensiona el
problema.

## 6. Muestreo

Aquí se dispone del censo completo, así que este ejercicio no busca estimar nada desconocido:
busca responder **cómo habría que recoger estos datos si no se tuvieran**, y qué precio tiene
cada opción.

![Distribuciones por método de muestreo](figures/F16_muestreo_distribuciones.png)

**Figura 16** — La misma variable vista por la población y por cada diseño muestral.

![Comparación de medias y desviaciones](figures/F17_muestreo_comparacion.png)

**Figura 17** — Media y desviación estándar por método. La línea discontinua es el valor poblacional.

**Tabla 11 — Comparación de diseños muestrales**

| Método | n | Media | Desv. estándar | vs población | Comentario |
|---|---|---|---|---|---|
| **Población** | 2.441 | 85.68 | 15.74 | 1.00× | valor real de referencia |
| **Aleatorio simple** | 100 | 86.69 | 13.80 | 0.88× | estimador insesgado; el más cercano |
| **Estratificado por condado** | 197 | 86.51 | 14.35 | 0.91× | garantiza presencia de los 39 condados |
| **Conglomerados (10 distritos)** | 107 | 85.28 | 20.50 | **1.30×** | media cercana, variabilidad mucho mayor |

*Fuente: [`reports/tables/12_muestreo_comparacion.csv`](tables/12_muestreo_comparacion.csv)*

Lo relevante no es cuál "gana" en la media —las tres quedan cerca— sino **la desviación estándar
del muestreo por conglomerados: 20.5 frente a 15.7 poblacional, un 30 % más**.

La razón es la correlación intra-cluster típica de datos educativos: las escuelas de un mismo
distrito se parecen entre sí, así que sortear distritos completos aporta menos información
independiente que sortear el mismo número de escuelas sueltas. El estimador queda a merced de
qué distritos entraron en el sorteo.

Es **barato de ejecutar en campo y caro en precisión**: un compromiso a tener presente en
cualquier diseño de recolección real.

## 7. Inferencia estadística

Hasta aquí las cifras describen las 2.441 escuelas observadas. Esta sección las convierte en
afirmaciones sobre la población, con su margen de error explícito.

**Tabla 12 — Resumen de estimaciones**

| Estimación | Valor | IC 95 % | n |
|---|---|---|---|
| Cobertura media | 85.68 % | [85.05, 86.30] | 2.441 |
| Cobertura media · baja exención | 88.64 % | — | 1.645 |
| Cobertura media · alta exención | 79.56 % | — | 796 |
| **Diferencia alta − baja** | **−9.08 pp** | **[−10.38, −7.79]** | 2.441 |
| Proporción con cobertura ≥ 90 % | 54.49 % | [52.51, 56.46] | 2.441 |
| **Proporción bajo el umbral** | **45.51 %** | **[43.54, 47.49]** | 2.441 |

*Fuente: [`reports/tables/13_inferencia_resumen.csv`](tables/13_inferencia_resumen.csv)*

### 7.1 Intervalo de confianza para la media

Con *n* = 2.441 y distribución *t* de Student:

> **Cobertura media: 85.68 %** · IC 95 %: **[85.05 %, 86.30 %]**

El intervalo es estrecho (±0.62 pp) gracias al tamaño de la base: la estimación de la media es
precisa.

### 7.2 Prueba de hipótesis: alta vs baja exención personal

![Comparación entre grupos](figures/F18_comparacion_grupos.png)

**Figura 18** — Distribución de la cobertura en los dos grupos de exención.

Se usa la prueba *t* de **Welch** y no la *t* clásica porque los dos grupos tienen tamaños (796
vs 1.645) y varianzas muy distintos, y Welch no exige que sean iguales.

- **H₀:** las dos medias son iguales.
- **H₁:** difieren.

| | Escuelas | Cobertura media |
|---|---|---|
| Baja exención personal (<5 %) | 1.645 | **88.64 %** |
| Alta exención personal (≥5 %) | 796 | **79.56 %** |

> *t* = **−13.76**, gl ≈ 1540, *p* ≈ **9.8·10⁻⁴¹**

Se rechaza la hipótesis nula sin ambigüedad. Un *p*-valor de ese orden significa que, si no
existiera diferencia real entre los grupos, observar esta brecha sería astronómicamente
improbable.

### 7.3 Intervalo de confianza para la diferencia

![IC de la diferencia de medias](figures/F19_ic_diferencia_medias.png)

**Figura 19** — La diferencia de medias y su intervalo, contra la referencia de cero.

> **Diferencia: −9.08 pp** · IC 95 %: **[−10.38, −7.79]**

Este intervalo es más informativo que el *p*-valor: no solo dice que hay diferencia, sino que
acota su magnitud. **Incluso en el extremo más conservador del intervalo, la penalización supera
los 7.8 puntos porcentuales.** El intervalo completo está lejos de cero.

### 7.4 Proporción de escuelas que alcanzan el umbral

> **Cobertura ≥ 90 %: 54.49 %** de las escuelas · IC 95 %: **[52.51 %, 56.46 %]**

Dicho al revés: **entre el 43.5 % y el 47.5 % de las escuelas del estado opera por debajo del
umbral de inmunidad de grupo.** Casi la mitad del sistema.

## 8. Regresión y modelos predictivos

### 8.1 Nota previa sobre normalidad

La prueba de Shapiro-Wilk sobre una submuestra de 500 escuelas rechaza la normalidad tanto para
la cobertura (*W* = 0.719, *p* = 3.9·10⁻²⁸) como para la exención personal (*W* = 0.704,
*p* = 1.0·10⁻²⁸), lo cual es coherente con la asimetría ya documentada. (Se usa una submuestra
porque con *n* = 2.441 esta prueba rechaza siempre y deja de ser informativa.)

Los modelos lineales se mantienen igualmente **como aproximación informativa**: con *n* = 2.441,
el teorema central del límite protege la inferencia sobre los coeficientes, aunque los
intervalos de predicción individuales deben leerse con cautela.

### 8.2 Regresión lineal simple

![Regresión lineal simple](figures/F20_regresion_simple.png)

**Figura 20** — Recta de regresión sobre la nube de escuelas.

```
cobertura = 90.91 − 1.04 · exención_personal        R² = 0.195,  p ≈ 3.8·10⁻¹¹⁷
```

**Cada punto porcentual adicional de exención personal se asocia a 1.04 puntos menos de
cobertura** — una relación casi uno a uno, notablemente interpretable. Una sola variable explica
el 19.5 % de la varianza de la cobertura entre escuelas.

*Fuente: [`reports/tables/14_ols_simple.csv`](tables/14_ols_simple.csv)*

### 8.3 Regresión lineal múltiple

Incorporando los tres tipos de exención y el tamaño de matrícula:

**Tabla 13 — Regresión lineal múltiple**

| Variable | Coeficiente | Error est. | *t* | *p*-valor | IC 95 % |
|---|---|---|---|---|---|
| Intercepto | 90.023 | 0.529 | 170.18 | ≈ 0 | [88.99, 91.06] |
| **Exención personal** | **−0.906** | 0.045 | −20.04 | 7.6·10⁻⁸³ | [−0.99, −0.82] |
| Exención religiosa | **−1.072** | 0.278 | −3.86 | 1.2·10⁻⁴ | [−1.62, −0.53] |
| Exención médica | **−0.888** | 0.149 | −5.97 | 2.7·10⁻⁹ | [−1.18, −0.60] |
| Matrícula (por estudiante) | +0.0034 | 0.0007 | 4.52 | 6.4·10⁻⁶ | [0.002, 0.005] |

> R² = 0.218 · R² ajustado = 0.217

*Fuente: [`reports/tables/15_ols_multiple.csv`](tables/15_ols_multiple.csv)*

Las cuatro variables son significativas. **Las tres exenciones penalizan la cobertura con
magnitudes similares por punto porcentual** (entre −0.89 y −1.07).

Aquí conviene precisar algo que se pierde fácil: la exención religiosa tiene el coeficiente *por
punto* más grande, pero su impacto agregado es el menor de los tres, simplemente porque casi
ninguna escuela tiene exención religiosa alta (media 0.37 %). **El coeficiente mide intensidad;
el promedio mide prevalencia.** La exención personal domina el fenómeno por prevalencia, no por
intensidad unitaria.

El efecto de la matrícula es positivo pero minúsculo (+0.0034 pp por estudiante): entre una
escuela de 100 y una de 1.000 alumnos la diferencia esperada es de ~3 puntos.

### 8.4 Diagnóstico de los residuos

![Diagnóstico de residuos](figures/F21_diagnostico_residuos.png)

**Figura 21** — Residuos y QQ-plots de los dos modelos lineales.

Los QQ-plots se desvían en las colas: la misma asimetría del fenómeno, vista ahora desde el
residuo. El modelo describe bien el centro y se queda corto en los extremos — justo lo que
anticipaba el desajuste de la normal en §5.2.

Esta es la razón de pasar a un modelo logístico: en lugar de predecir *cuánta* cobertura tendrá
una escuela, predecir la **probabilidad de que cruce el umbral**, que es la pregunta que
realmente importa y no depende de que los residuos sean normales.

### 8.5 Regresión logística: probabilidad de alcanzar el umbral

Variable dependiente binaria: `alta_cobertura = 1` si cobertura ≥ 90 %.

![Curva logística](figures/F22_curva_logistica.png)

**Figura 22** — Probabilidad predicha de alcanzar el umbral, según exención personal.

![Odds ratios](figures/F23_odds_ratios.png)

**Figura 23** — Odds ratios con IC 95 %. La línea vertical marca OR = 1 (sin efecto).

**Tabla 14 — Regresión logística: odds ratios**

| Variable | Coeficiente | **Odds ratio** | IC 95 % del OR | Lectura |
|---|---|---|---|---|
| Constante | 1.469 | 4.345 | [3.496, 5.399] | — |
| **Exención personal** | −0.278 | **0.757** | [0.731, 0.785] | −24.3 % de odds por punto |
| Exención religiosa | −0.425 | **0.654** | [0.548, 0.781] | −34.6 % por punto |
| Exención médica | −0.407 | **0.666** | [0.606, 0.731] | −33.4 % por punto |
| Matrícula (por estudiante) | +0.0008 | 1.0008 | [1.0006, 1.0011] | efecto despreciable |

> Pseudo-R² = 0.224 · *p*-valor global ≈ 8.5·10⁻¹⁶²

*Fuente: [`reports/tables/16_logit_odds_ratios.csv`](tables/16_logit_odds_ratios.csv)*

Los tres OR de exención están **por debajo de 1 y sus intervalos de confianza no cruzan el 1**:
cada tipo de exención reduce las odds de alcanzar el umbral. Por cada punto porcentual adicional
de exención personal, las odds de llegar al 90 % se multiplican por 0.757, **una caída del
24.3 %**. El efecto se compone: seis puntos más de exención personal multiplican las odds por
0.757⁶ ≈ 0.19.

### 8.6 Escenarios

![Escenarios comparados](figures/F24_escenarios.png)

**Figura 24** — Las dos escuelas hipotéticas, en cobertura esperada y en probabilidad de umbral.

Dos escuelas hipotéticas, ambas con 500 estudiantes, que solo difieren en su perfil de exención:

**Tabla 15 — Escenarios comparados**

| | Escuela A (baja exención) | Escuela B (alta exención) |
|---|---|---|
| Exención personal | 2 % | 8 % |
| Exención religiosa | 1 % | 2 % |
| Exención médica | 0.2 % | 0.2 % |
| Matrícula | 500 | 500 |
| **Cobertura esperada** (modelo lineal) | **88.65 %** | **82.14 %** |
| **Probabilidad de cobertura ≥90 %** (modelo logístico) | **69.5 %** | **21.9 %** |

*Fuente: [`reports/tables/17_escenarios.csv`](tables/17_escenarios.csv)*

Seis puntos de diferencia en exención personal **cuestan 6.5 puntos de cobertura esperada y
hunden la probabilidad de alcanzar el umbral de ~70 % a ~22 %**. Es la traducción más directa de
todo el análisis: la misma escuela, con el mismo tamaño, pasa de probablemente segura a
probablemente vulnerable.

## 9. Discusión

### 9.1 Convergencia de la evidencia

El valor de este análisis no está en ningún resultado aislado, sino en que **cinco
aproximaciones metodológicamente independientes apuntan en la misma dirección**:

| Método | Evidencia |
|---|---|
| Descriptivo | correlación −0.44; brecha de 11.9 pp entre cuartiles extremos |
| Probabilístico | riesgo de baja cobertura 2.3× mayor con alta exención |
| Inferencial | −9.08 pp (IC 95 %: −10.38 a −7.79), *p* ≈ 10⁻⁴¹ |
| Regresión lineal | −1.04 pp por punto de exención personal |
| Regresión logística | OR = 0.757; probabilidad de umbral 69.5 % → 21.9 % |

Que técnicas con supuestos distintos —algunas paramétricas, otras no; algunas sobre medias,
otras sobre probabilidades— produzcan conclusiones coherentes es lo que da solidez al hallazgo.
No es un artefacto de un método concreto.

### 9.2 Qué no dice este análisis

Tres límites que conviene declarar explícitamente:

1. **Asociación, no causalidad.** El diseño es observacional. La exención personal alta y la
   baja cobertura conviven, pero ambas pueden ser efecto de una causa común no observada:
   desconfianza institucional, composición socioeconómica, acceso a servicios de salud. Los
   datos son consistentes con la hipótesis causal; no la demuestran.
2. **Poder explicativo parcial.** Un R² de 0.218 significa que **el 78 % de la variación en
   cobertura entre escuelas queda sin explicar** por las variables disponibles. La exención
   personal es el factor más potente del dataset, no el único del fenómeno.
3. **Foto de un momento.** Los datos son de un solo curso académico. No permiten separar
   tendencia de coyuntura, ni evaluar el efecto de cambios normativos posteriores.

### 9.3 Implicaciones prácticas

Con eso dicho, los resultados soportan tres decisiones operativas:

- **Focalizar, no generalizar.** Bayes lo dice con precisión: un tercio de las escuelas (las de
  alta exención) concentra más de la mitad de los casos de baja cobertura. Una intervención
  dirigida a ese tercio alcanza la mayor parte del problema con un tercio del esfuerzo.
- **Regionalizar.** Una brecha de 11 puntos entre ESD indica que el fenómeno tiene geografía.
  Una campaña estatal uniforme desperdicia recursos donde la cobertura ya es alta y se queda
  corta donde hace falta.
- **Priorizar la exención personal.** Es la única de las tres que combina alto impacto unitario
  con alta prevalencia. Las exenciones médicas responden a criterio clínico legítimo; las
  religiosas son estadísticamente marginales por su baja frecuencia.

El modelo logístico es directamente utilizable como **herramienta de tamizaje**: alimentado con
el perfil de exención de una escuela, estima su probabilidad de quedar bajo el umbral y permite
construir una lista priorizada de intervención.

## 10. Conclusiones

1. **Las exenciones reducen la cobertura de inmunización escolar de forma consistente y
   estadísticamente significativa.** El efecto se sostiene en el análisis descriptivo,
   probabilístico, inferencial y predictivo.

2. **La exención personal es el factor dominante.** Concentra el 74.8 % de los estudiantes
   exentos, y cada punto porcentual adicional cuesta ~1 punto de cobertura. Escuelas con alta
   exención personal promedian 9.08 pp menos de cobertura (IC 95 %: −10.38 a −7.79).

3. **Las tres exenciones penalizan con intensidad similar por punto porcentual**, pero difieren
   radicalmente en prevalencia: la personal domina por frecuencia, no por potencia unitaria.

4. **Casi la mitad del sistema opera bajo el umbral de seguridad.** El 45.5 % de las escuelas no
   alcanza el 90 % de cobertura (IC 95 %: 43.5 % – 47.5 %), y el estado acumula 134.073
   estudiantes sin esquema completo.

5. **El riesgo es identificable y focalizable.** Un tercio de las escuelas concentra más de la
   mitad de los casos de baja cobertura, y existen brechas territoriales de más de 11 puntos
   entre regiones. Esto convierte un problema estatal difuso en una lista concreta de
   intervención.

6. **El tamaño de matrícula tiene efecto positivo pero despreciable** frente a las exenciones.

7. **Los modelos son operativos, no solo descriptivos.** La regresión logística permite estimar
   el riesgo de una escuela a partir de su perfil de exención y priorizar recursos en
   consecuencia.

---

## Glosario

Términos estadísticos del informe, en lenguaje llano.

| Término | Qué significa aquí |
|---|---|
| **Punto porcentual (pp)** | La diferencia entre dos porcentajes. De 80 % a 85 % hay 5 pp (no "5 %"). |
| **Media** | El promedio. Sensible a los valores extremos. |
| **Mediana** | El valor del medio: la mitad de las escuelas está por encima y la mitad por debajo. No le afectan los extremos, por eso cuando media y mediana difieren mucho, hay cola. |
| **Cuartil** | Al ordenar las escuelas y partirlas en cuatro grupos iguales, cada grupo es un cuartil. Q1 son las de valor más bajo; Q4, las más altas. |
| **Desviación estándar** | Cuánto se dispersan los datos alrededor de la media. Grande = escuelas muy distintas entre sí. |
| **Asimetría** | Si la distribución está inclinada. Negativa = cola hacia la izquierda (muchos valores altos y unos pocos muy bajos), que es el caso de la cobertura. |
| **Curtosis** | Cuánto pesan las colas. Alta = hay más valores extremos de lo que cabría esperar. |
| **Correlación (*r*)** | Mide si dos variables se mueven juntas, de −1 a +1. Negativa = cuando una sube, la otra baja. 0 = sin relación lineal. −0.44 es una relación moderada. |
| **Intervalo de confianza (IC 95 %)** | El rango donde razonablemente está el valor real de la población. "85.68 % [85.05, 86.30]" quiere decir: la mejor estimación es 85.68, y el valor real casi seguro cae entre 85.05 y 86.30. |
| ***p*-valor** | La probabilidad de observar un resultado así de extremo si en realidad no hubiera ningún efecto. Muy pequeño (< 0.05) = el resultado difícilmente es casualidad. Un *p* de 10⁻⁴¹ es una certeza a efectos prácticos. |
| **Hipótesis nula (H₀)** | La hipótesis aburrida: "no pasa nada, no hay diferencia". El análisis intenta refutarla. |
| **Prueba *t* de Welch** | Compara las medias de dos grupos sin exigir que tengan la misma dispersión ni el mismo tamaño. |
| **Probabilidad condicional P(D\|B)** | La probabilidad de D **sabiendo que** ha ocurrido B. Aquí: el riesgo de baja cobertura *entre las escuelas de alta exención*. |
| **Teorema de Bayes** | Permite dar la vuelta a la pregunta: de "¿qué riesgo tiene este grupo?" a "¿de qué grupo vienen los casos?". Es lo que revela que un tercio de las escuelas aporta la mitad del problema. |
| **Monte Carlo** | Repetir el experimento al azar miles de veces por ordenador para comprobar que las cuentas dan lo mismo. |
| **R²** | Qué parte de la variación entre escuelas explica el modelo, de 0 a 1. R² = 0.218 = explica el 22 %; el 78 % restante depende de cosas que el modelo no ve. |
| **Odds** | Una forma de expresar probabilidad: cuántas veces ocurre algo frente a cuántas no. Probabilidad 0.75 = odds de 3 a 1. |
| **Odds ratio (OR)** | Por cuánto se multiplican las odds al subir una unidad la variable. OR = 0.757 = las odds caen un 24.3 % por cada punto de exención. Por debajo de 1 = efecto negativo; si su IC no incluye el 1, el efecto es concluyente. |
| **Regresión logística** | Modelo que predice una probabilidad (aquí: la de superar el 90 % de cobertura) en vez de una cantidad. |
| **Residuo** | La diferencia entre lo que el modelo predice y lo que realmente pasa. Mirarlos revela dónde falla el modelo. |
| **Inmunidad de grupo** | Cuando hay tantas personas vacunadas que la enfermedad no logra circular, protegiendo también a quien no puede vacunarse. El umbral de referencia aquí es el 90 %. |
| **ESD** | *Educational Service District* — una de las 9 regiones administrativas en que se organiza el sistema escolar de Washington. |

## Índice de figuras y tablas

**Figuras** — todas en [`reports/figures/`](figures/).

La numeración del informe sigue el orden del relato; el nombre del archivo sigue el orden en
que las genera el pipeline (por etapa de análisis). Por eso no coinciden, y por eso esta tabla
incluye el archivo: es lo que permite localizar cualquier figura en disco.

| # | Figura | Sección | Archivo |
|---|---|---|---|
| 1 | Distribución de la cobertura | 3.1 | `F01_distribucion_cobertura.png` |
| 2 | Escuelas por rango de cobertura | 3.1 | `F08_rangos_cobertura.png` |
| 3 | Exención promedio por tipo | 3.2 | `F02_exenciones_promedio_por_tipo.png` |
| 4 | Participación por tipo en el total de exenciones | 3.2 | `F03_participacion_exenciones.png` |
| 5 | Escuelas por rango de exención personal | 3.2 | `F09_rangos_exencion_personal.png` |
| 6 | Dispersión: exención personal vs cobertura | 3.3 | `F04_dispersion_personal_vs_cobertura.png` |
| 7 | Matriz de correlaciones | 3.3 | `F06_correlaciones.png` |
| 8 | Cobertura por cuartiles de exención personal | 3.4 | `F07_cobertura_por_cuartiles.png` |
| 9 | Cobertura promedio por ESD | 3.5 | `F05_cobertura_por_esd.png` |
| 10 | Probabilidades de los eventos básicos | 4.1 | `F10_probabilidades_eventos.png` |
| 11 | Riesgo condicional de baja cobertura | 4.2 | `F11_probabilidad_condicional_riesgo.png` |
| 12 | Monte Carlo vs cálculo analítico | 4.3 | `F12_simulacion_montecarlo.png` |
| 13 | X ~ Binomial | 5.1 | `F13_binomial.png` |
| 14 | Y ~ Normal | 5.2 | `F14_normal.png` |
| 15 | Z ~ Poisson | 5.3 | `F15_poisson.png` |
| 16 | Distribuciones por método de muestreo | 6 | `F16_muestreo_distribuciones.png` |
| 17 | Comparación de medias y desviaciones | 6 | `F17_muestreo_comparacion.png` |
| 18 | Comparación entre grupos de exención | 7.2 | `F18_comparacion_grupos.png` |
| 19 | IC de la diferencia de medias | 7.3 | `F19_ic_diferencia_medias.png` |
| 20 | Regresión lineal simple | 8.2 | `F20_regresion_simple.png` |
| 21 | Diagnóstico de residuos | 8.4 | `F21_diagnostico_residuos.png` |
| 22 | Curva logística | 8.5 | `F22_curva_logistica.png` |
| 23 | Odds ratios | 8.5 | `F23_odds_ratios.png` |
| 24 | Escenarios comparados | 8.6 | `F24_escenarios.png` |

**Tablas** — las del informe, y el CSV de apoyo correspondiente en
[`reports/tables/`](tables/) cuando lo hay.

| # | Tabla | Sección | CSV de apoyo |
|---|---|---|---|
| 1 | Bases de trabajo | 2 | — |
| 2 | Estadísticos descriptivos | 3 | `01_descriptivos_globales.csv` |
| 3 | Escuelas por rango de cobertura | 3.1 | `06_rangos_cobertura.csv` |
| 4 | Exenciones por tipo | 3.2 | `02_exencion_por_tipo.csv` |
| 5 | Correlación de Pearson con la cobertura | 3.3 | `03_correlaciones_con_cobertura.csv` |
| 6 | Cobertura por cuartil de exención personal | 3.4 | `05_cobertura_por_cuartiles.csv` |
| 7 | Cobertura por Educational Service District | 3.5 | `04_cobertura_por_esd.csv` |
| 8 | Probabilidades de los eventos básicos | 4.1 | `08_probabilidad_eventos.csv` |
| 9 | Riesgo condicional de baja cobertura | 4.2 | `09_probabilidad_riesgo.csv` |
| 10 | Resumen de los tres modelos de distribución | 5 | `11_distribuciones.csv` |
| 11 | Comparación de diseños muestrales | 6 | `12_muestreo_comparacion.csv` |
| 12 | Resumen de estimaciones | 7 | `13_inferencia_resumen.csv` |
| 13 | Regresión lineal múltiple | 8.3 | `15_ols_multiple.csv` |
| 14 | Regresión logística: odds ratios | 8.5 | `16_logit_odds_ratios.csv` |
| 15 | Escenarios comparados | 8.6 | `17_escenarios.csv` |

Los CSV restantes no tienen una tabla equivalente en el informe:
`07_rangos_exencion_personal.csv` (Figura 5), `10_montecarlo_vs_analitico.csv` (Figura 12) y
`14_ols_simple.csv` (§8.2).

## Reproducibilidad

Todas las cifras de este informe se generan ejecutando:

```bash
pip install -r requirements.txt

python src/preparar_datos.py       # base original -> bases de trabajo
python src/ejecutar_analisis.py    # análisis completo -> figuras + tablas + resultados.json
python src/construir_informe.py    # informe_final.md -> informe_final.html
```

Las semillas aleatorias están fijadas (`SEED = 42`), de modo que simulaciones y muestreos son
reproducibles. Los valores numéricos completos quedan en
[`reports/resultados.json`](resultados.json); las tablas de apoyo, en
[`reports/tables/`](tables/); el recorrido comentado del análisis, en
[`notebooks/analisis_inmunizacion.ipynb`](../notebooks/analisis_inmunizacion.ipynb).

Ningún número de este documento está escrito a mano: todos salen del mismo pipeline.

## Referencias

- Washington State Department of Health. *Immunization data for all students (kindergarten
  through 12th grade), 2014-2015 school year* [Dataset]. Washington Open Data Portal.
  https://data.wa.gov/Health/Immunization-data-for-all-students-kindergarten-th/i89p-imif
- Washington State Department of Health. *School and child care immunization requirements.*
  https://doh.wa.gov/community-and-environment/schools/immunization
- Centers for Disease Control and Prevention. *Vaccination coverage and exemptions among
  kindergartners.* https://www.cdc.gov/vaccines/imz-managers/coverage/schoolvaxview/
