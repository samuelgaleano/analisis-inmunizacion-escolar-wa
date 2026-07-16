# Datos

## Fuente

**Washington State Department of Health (DOH)** en conjunto con la *Office of Superintendent of Public Instruction* (OSPI):

> *Immunization data for all students (kindergarten through 12th grade), 2014-2015 school year*
> Washington Open Data Portal · dataset `i89p-imif`
> https://data.wa.gov/Health/Immunization-data-for-all-students-kindergarten-th/i89p-imif

Datos públicos, agregados a nivel de escuela. **No contienen información individual de estudiantes.**

## Cómo obtener la base original

```bash
curl -o data/raw/BaseWH_original.csv \
  "https://data.wa.gov/api/views/i89p-imif/rows.csv?accessType=DOWNLOAD"
```

## Archivos

| Archivo | Escuelas | Descripción |
|---|---|---|
| `raw/BaseWH_original.csv` | 2.636 | descarga directa del portal, sin modificar |
| `BaseWH_limpia.csv` | 2.636 | todas las escuelas reportadas, tras limpieza y tipificación |
| `BaseWH_analitica.csv` | **2.441** | base de trabajo: excluye 195 registros (7.4%) sin matrícula *ni* porcentaje de cobertura |

Las dos bases derivadas se regeneran con:

```bash
python src/preparacion_datos.py     # o: Rscript src/preparacion_datos.R
```

Ambos scripts aplican las mismas reglas y producen bases idénticas.

## Reglas de preparación

1. Nombres de columna estandarizados a `snake_case`.
2. Conversión numérica robusta de conteos y porcentajes (elimina comas, `%` y espacios).
3. Porcentajes recortados al rango lógico [0, 100]; conteos redondeados a entero.
4. Banderas `Y`/`N` recodificadas a `Yes`/`No`; identificadores de texto normalizados.
5. Base analítica: se excluyen los registros sin ninguna de las dos variables centrales del estudio (matrícula y porcentaje de cobertura).

Los nombres de variable se conservan en inglés para mantener la trazabilidad con la fuente oficial.

## Diccionario de datos

**36 variables.** Cada fila es una escuela.

### Identificación y contexto (8)

| Variable | Tipo | Descripción |
|---|---|---|
| `school_name` | texto | nombre de la escuela |
| `school_year` | texto | curso académico (`2014-15` en todos los registros) |
| `address` | texto | dirección |
| `city` | texto | ciudad |
| `school_district` | texto | distrito escolar (280 distintos) |
| `county` | texto | condado (39 distintos) |
| `esd` | texto | Educational Service District: región administrativa (9 distintos) |
| `grade_levels` | texto | niveles escolares que atiende (p. ej. `K-12`, `9-12`) |

### Banderas (3)

| Variable | Valores | Descripción |
|---|---|---|
| `reported` | `Yes` / `No` | la escuela reportó datos al DOH |
| `has_kindergarten` | `Yes` / `No` | atiende kindergarten |
| `has_6th_grade` | `Yes` / `No` | atiende sexto grado |

### Matrícula (1)

| Variable | Tipo | Descripción |
|---|---|---|
| `k_12_enrollment` | entero | total de estudiantes matriculados (K–12) |

### Cobertura y exenciones — porcentajes (12)

| Variable | Descripción |
|---|---|
| `percent_complete_for_all_immunizations` | **variable dependiente del estudio**: % de estudiantes con esquema completo |
| `percent_with_any_exemption` | % con exención de cualquier tipo |
| `percent_with_medical_exemption` | % con exención médica |
| `percent_with_personal_exemption` | % con exención personal o filosófica |
| `percent_with_religious_exemption` | % con exención religiosa |
| `percent_with_religious_membership_exemption` | % con exención por pertenencia religiosa |
| `percent_exempt_for_diphtheria_tetanus` | % exento de difteria–tétanos |
| `percent_exempt_for_pertussis` | % exento de tos ferina |
| `percent_exempt_for_measles_mumps_rubella` | % exento de sarampión–paperas–rubéola |
| `percent_exempt_for_polio` | % exento de polio |
| `percent_exempt_for_hepatitis_b` | % exento de hepatitis B |
| `percent_exempt_for_varicella` | % exento de varicela |

### Cobertura y exenciones — conteos (12)

Las mismas doce categorías anteriores, expresadas en número de estudiantes en lugar de porcentaje:

`number_complete_for_all_immunizations`, `number_with_any_exemption`, `number_with_medical_exemption`, `number_with_personal_exemption`, `number_with_religious_exemption`, `number_with_religious_membership_exemption`, `number_exempt_for_diphtheria_tetanus`, `number_exempt_for_pertussis`, `number_exempt_for_measles_mumps_rubella`, `number_exempt_for_polio`, `number_exempt_for_hepatitis_b`, `number_exempt_for_varicella`

## Notas de calidad

- **195 escuelas (7.4%)** no reportan matrícula ni cobertura: quedan fuera de la base analítica.
- **Un registro** presentaba un porcentaje fuera del rango [0, 100]; se recortó al límite.
- Las tres exenciones son legales bajo la normativa estatal de Washington: **médica** (contraindicación clínica documentada), **religiosa** (creencias reconocidas) y **personal o filosófica** (convicción individual).
- Distribuciones muy asimétricas: la cobertura está sesgada a la izquierda (asimetría −2.68) y las exenciones a la derecha (asimetría entre 4.9 y 8.5). Tenerlo en cuenta al elegir métodos.
