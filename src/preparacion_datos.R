# ==============================================================================
# preparacion_datos.R
# Preparación de la base de inmunización escolar — Washington, 2014-2015
#
# Toma la base original del Washington State Department of Health
# (data/raw/BaseWH_original.csv, dataset i89p-imif de data.wa.gov) y produce
# las dos bases de trabajo del proyecto:
#
#   data/BaseWH_limpia.csv      todas las escuelas reportadas (2.636)
#   data/BaseWH_analitica.csv   escuelas con información clave (2.441)
#
# Es el equivalente en R de src/inmunizacion/datos.py (que se ejecuta con
# `python src/preparar_datos.py`): ambos aplican las mismas reglas y generan
# bases idénticas; puede usarse cualquiera de los dos según el stack disponible.
#
# Uso (desde la raíz del proyecto):
#   Rscript src/preparacion_datos.R
#
# Autor: Samuel Galeano
# ==============================================================================

pkgs <- c("tidyverse", "janitor")
faltantes <- setdiff(pkgs, rownames(installed.packages()))
if (length(faltantes)) install.packages(faltantes)
invisible(lapply(pkgs, library, character.only = TRUE))

options(stringsAsFactors = FALSE, scipen = 999)

RUTA_ORIGINAL  <- "data/raw/BaseWH_original.csv"
RUTA_LIMPIA    <- "data/BaseWH_limpia.csv"
RUTA_ANALITICA <- "data/BaseWH_analitica.csv"

# ------------------------------------------------------------------------------
# Utilidades
# ------------------------------------------------------------------------------

# Conversión numérica robusta: quita comas, símbolos % y espacios
a_numerico <- function(x) {
  x <- gsub(",", "", as.character(x))
  x <- gsub("%", "", x)
  suppressWarnings(as.numeric(trimws(x)))
}

# Verificación explícita de estructura: el script se detiene si faltan columnas
verificar_columnas <- function(df, requeridas) {
  faltan <- setdiff(requeridas, names(df))
  if (length(faltan)) {
    stop(paste0("Faltan columnas en la base original: ",
                paste(faltan, collapse = ", ")))
  }
}

# ------------------------------------------------------------------------------
# 1. Importación y estandarización de nombres
# ------------------------------------------------------------------------------
base <- readr::read_csv(RUTA_ORIGINAL, show_col_types = FALSE) |>
  janitor::clean_names()

# clean_names() produce percent_exempt_for_hepatitis_b, has_6th_grade, etc.
cols_id <- c("school_name", "school_year", "address", "city",
             "school_district", "county", "esd", "grade_levels")
cols_bandera <- c("reported", "has_kindergarten", "has_6th_grade")
cols_pct <- grep("^percent_", names(base), value = TRUE)
cols_num <- c(grep("^number_", names(base), value = TRUE), "k_12_enrollment")

verificar_columnas(base, c(cols_id, cols_bandera, cols_pct, cols_num))

# ------------------------------------------------------------------------------
# 2. Limpieza
# ------------------------------------------------------------------------------
base <- base |>
  # Identificadores: texto sin espacios sobrantes
  mutate(across(all_of(cols_id), ~ trimws(as.character(.)))) |>
  # Banderas Y/N -> Yes/No
  mutate(across(all_of(cols_bandera),
                ~ dplyr::recode(toupper(trimws(as.character(.))),
                                "Y" = "Yes", "N" = "No",
                                .default = NA_character_))) |>
  # Conversión numérica robusta
  mutate(across(all_of(c(cols_pct, cols_num)), a_numerico)) |>
  # Porcentajes dentro del rango lógico [0, 100]
  mutate(across(all_of(cols_pct), ~ pmax(pmin(., 100), 0))) |>
  # Conteos como enteros
  mutate(across(all_of(cols_num), ~ round(.)))

# ------------------------------------------------------------------------------
# 3. Base analítica: exigir al menos una de las dos variables centrales
# ------------------------------------------------------------------------------
incompleta <- is.na(base$k_12_enrollment) &
  is.na(base$percent_complete_for_all_immunizations)

analitica <- base[!incompleta, ]

# Validaciones mínimas antes de exportar
stopifnot(
  is.numeric(base$k_12_enrollment),
  is.numeric(base$percent_complete_for_all_immunizations),
  all(base$reported %in% c("Yes", "No") | is.na(base$reported))
)

# ------------------------------------------------------------------------------
# 4. Exportación y resumen
# ------------------------------------------------------------------------------
readr::write_csv(base, RUTA_LIMPIA, na = "")
readr::write_csv(analitica, RUTA_ANALITICA, na = "")

cat("Base limpia:    ", nrow(base), " escuelas, ", ncol(base), " variables\n", sep = "")
cat("Base analítica: ", nrow(analitica), " escuelas (",
    nrow(base) - nrow(analitica), " excluidas, ",
    round(100 * (nrow(base) - nrow(analitica)) / nrow(base), 1), "%)\n", sep = "")
cat("Condados: ", dplyr::n_distinct(analitica$county),
    " · Distritos: ", dplyr::n_distinct(analitica$school_district),
    " · ESD: ", dplyr::n_distinct(analitica$esd), "\n", sep = "")
