"""Carga, limpieza, construcción de ventanas y partición cronológica de ChacraIA."""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Sequence

import numpy as np
import pandas as pd

COLUMNAS_ESENCIALES = ["precipitation_mm", "temperature_max_c", "temperature_min_c"]
COLUMNA_HUMEDAD = "relative_humidity_mean_pct"


@dataclass
class ParticionCronologica:
    train: np.ndarray
    validacion: np.ndarray
    prueba: np.ndarray
    descartes_huecos: np.ndarray
    fechas: dict[str, str | None]


def cargar_datos(ruta: str | Path) -> tuple[pd.DataFrame, dict]:
    """Carga CSV diario y normaliza nombres, tipos, duplicados y faltantes."""
    ruta = Path(ruta)
    if not ruta.exists():
        raise FileNotFoundError(f"No se encontró el CSV climático: {ruta}")
    df = pd.read_csv(ruta)
    aliases = {
        "time": "date", "precipitation_sum": "precipitation_mm",
        "temperature_2m_max": "temperature_max_c", "temperature_2m_min": "temperature_min_c",
        "relative_humidity_mean": COLUMNA_HUMEDAD,
        "relative_humidity_2m_mean": COLUMNA_HUMEDAD,
    }
    df = df.rename(columns={k: v for k, v in aliases.items() if k in df.columns and v not in df.columns})
    requeridas = ["date", *COLUMNAS_ESENCIALES]
    faltantes_columnas = [c for c in requeridas if c not in df.columns]
    if faltantes_columnas:
        raise ValueError(f"Al CSV le faltan columnas: {faltantes_columnas}")

    filas_originales = len(df)
    df["date"] = pd.to_datetime(df["date"], errors="coerce").dt.tz_localize(None)
    df = df.dropna(subset=["date"])
    df = df.sort_values("date").drop_duplicates(subset=["date"], keep="last")
    for col in COLUMNAS_ESENCIALES + ([COLUMNA_HUMEDAD] if COLUMNA_HUMEDAD in df.columns else []):
        df[col] = pd.to_numeric(df[col], errors="coerce")
    df["precipitation_mm"] = df["precipitation_mm"].clip(lower=0)

    filas_sin_esenciales = int(df[COLUMNAS_ESENCIALES].isna().any(axis=1).sum())
    df = df.dropna(subset=COLUMNAS_ESENCIALES).copy()
    usar_humedad = COLUMNA_HUMEDAD in df.columns and df[COLUMNA_HUMEDAD].notna().mean() >= 0.95
    if usar_humedad:
        # La interpolación solo cubre pequeñas ausencias; no se inventa una serie
        # completa cuando Open-Meteo no entrega humedad.
        df[COLUMNA_HUMEDAD] = df[COLUMNA_HUMEDAD].interpolate(limit=2, limit_direction="both")
        if df[COLUMNA_HUMEDAD].isna().any():
            usar_humedad = False
    if not usar_humedad and COLUMNA_HUMEDAD in df.columns:
        df = df.drop(columns=[COLUMNA_HUMEDAD])
    df = df.reset_index(drop=True)

    if len(df) < 100:
        raise ValueError(f"El CSV contiene solo {len(df)} filas válidas; se requieren al menos 100.")
    metadata = {
        "archivo": str(ruta.as_posix()),
        "filas_originales": filas_originales,
        "filas_validas": len(df),
        "filas_eliminadas_por_faltantes": filas_sin_esenciales,
        "filas_duplicadas_o_fecha_invalida": max(0, filas_originales - len(df) - filas_sin_esenciales),
        "fecha_inicio": df["date"].min().date().isoformat(),
        "fecha_fin": df["date"].max().date().isoformat(),
        "incluye_humedad": bool(usar_humedad),
        "columnas": list(df.columns),
    }
    return df, metadata


def columnas_entrada(df: pd.DataFrame) -> list[str]:
    columnas = COLUMNAS_ESENCIALES.copy()
    if COLUMNA_HUMEDAD in df.columns and df[COLUMNA_HUMEDAD].notna().all():
        columnas.append(COLUMNA_HUMEDAD)
    return columnas + ["month_sin", "month_cos"]


def agregar_variables_calendario(df: pd.DataFrame) -> pd.DataFrame:
    resultado = df.copy()
    meses = pd.to_datetime(resultado["date"]).dt.month.to_numpy()
    resultado["month_sin"] = np.sin(2 * np.pi * meses / 12.0)
    resultado["month_cos"] = np.cos(2 * np.pi * meses / 12.0)
    return resultado


def construir_ventanas(
    df: pd.DataFrame,
    window: int = 7,
    horizon: int = 7,
) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray, list[str]]:
    """Construye X con los 7 días previos a D; y se devuelve para asignar etiquetas.

    Devuelve X (N, ventana, variables), posiciones del primer día objetivo en df,
    fechas de inicio de pronóstico y fechas del último día objetivo.
    """
    if window < 1 or horizon < 1:
        raise ValueError("window y horizon deben ser positivos")
    trabajo = agregar_variables_calendario(df)
    features = columnas_entrada(trabajo)
    matriz = trabajo[features].to_numpy(dtype=np.float32)
    fechas = pd.to_datetime(trabajo["date"]).dt.normalize().to_numpy(dtype="datetime64[ns]")
    xs, posiciones, fechas_inicio, fechas_fin = [], [], [], []
    for i in range(window, len(trabajo) - horizon + 1):
        inicio = i - window
        fin = i + horizon - 1
        secuencia_fechas = fechas[inicio:fin + 1]
        esperadas = np.arange(secuencia_fechas[0], secuencia_fechas[0] + np.timedelta64(len(secuencia_fechas) - 1, "D") + np.timedelta64(1, "D"), np.timedelta64(1, "D"))
        if len(secuencia_fechas) != len(esperadas) or not np.array_equal(secuencia_fechas, esperadas):
            continue
        ventana = matriz[inicio:i]
        if not np.isfinite(ventana).all():
            continue
        xs.append(ventana)
        posiciones.append(i)
        fechas_inicio.append(fechas[i])
        fechas_fin.append(fechas[fin])
    if not xs:
        raise ValueError("No hay ventanas completas de 7 días de entrada y 7 días de salida.")
    return (
        np.asarray(xs, dtype=np.float32),
        np.asarray(posiciones, dtype=np.int64),
        np.asarray(fechas_inicio, dtype="datetime64[ns]"),
        np.asarray(fechas_fin, dtype="datetime64[ns]"),
        features,
    )


def particion_cronologica(
    fechas: Sequence[np.datetime64],
    proporcion_train: float = 0.70,
    proporcion_validacion: float = 0.15,
    hueco_dias: int = 14,
) -> ParticionCronologica:
    """Parte por orden temporal y retira 14 muestras entre conjuntos.

    Los porcentajes 70/15/15 se aplican al total disponible después de reservar
    los dos huecos. No mezcla ni baraja fechas.
    """
    fechas = np.asarray(fechas, dtype="datetime64[ns]")
    n = len(fechas)
    if not (0 < proporcion_train < 1 and 0 < proporcion_validacion < 1 and proporcion_train + proporcion_validacion < 1):
        raise ValueError("Las proporciones deben ser positivas y sumar menos de 1")
    if hueco_dias < 14:
        raise ValueError("El hueco mínimo entre particiones es de 14 días")
    if n <= 2 * hueco_dias + 20:
        raise ValueError("No hay suficientes muestras para separar train/validación/prueba con huecos")

    disponibles = n - 2 * hueco_dias
    n_train = int(np.floor(disponibles * proporcion_train))
    n_val = int(np.floor(disponibles * proporcion_validacion))
    n_test = disponibles - n_train - n_val
    train = np.arange(0, n_train, dtype=np.int64)
    gap1 = np.arange(n_train, n_train + hueco_dias, dtype=np.int64)
    val_start = n_train + hueco_dias
    validacion = np.arange(val_start, val_start + n_val, dtype=np.int64)
    gap2_start = val_start + n_val
    gap2 = np.arange(gap2_start, gap2_start + hueco_dias, dtype=np.int64)
    test_start = gap2_start + hueco_dias
    prueba = np.arange(test_start, test_start + n_test, dtype=np.int64)
    descartes = np.concatenate([gap1, gap2])

    def rango(indices: np.ndarray) -> dict:
        if len(indices) == 0:
            return {"inicio": None, "fin": None}
        return {"inicio": pd.Timestamp(fechas[indices[0]]).date().isoformat(), "fin": pd.Timestamp(fechas[indices[-1]]).date().isoformat()}

    return ParticionCronologica(train, validacion, prueba, descartes, {
        "entrenamiento": rango(train), "validacion": rango(validacion), "prueba": rango(prueba),
        "hueco_muestras": hueco_dias,
    })
