"""Etiquetado de riesgo por lluvia para ChacraIA.

Las clases son un índice de riesgo definido por reglas; no representan daño medido.
Los umbrales de acumulación y, cuando corresponda, la recalibración se estiman
exclusivamente con el tramo de entrenamiento.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Any

import numpy as np
import pandas as pd

CLASES = ("bajo", "medio", "alto")
CLASE_A_BAJO = 0
CLASE_A_MEDIO = 1
CLASE_A_ALTO = 2


@dataclass
class UmbralesRiesgo:
    intensidad_medio_mm: float = 11.9
    intensidad_alto_mm: float = 16.2
    acumulado_3d_p90_mm: float = 0.0
    acumulado_3d_p95_mm: float = 0.0
    referencia_intensidad: str = "SENAMHI, estación Huayao (Nota Técnica 001-SENAMHI-DGM-2014)"
    metodo_acumulado: str = "percentiles 90 y 95 del acumulado móvil de 3 días, calculados en entrenamiento"
    recalibrado_intensidad: bool = False
    intensidad_p90_train_mm: float | None = None
    intensidad_p95_train_mm: float | None = None
    frecuencia_alto_train: float | None = None
    metodo_recalibracion_intensidad: str | None = None

    def a_dict(self) -> dict[str, Any]:
        return asdict(self)


def acumulado_tres_dias(precipitacion: pd.Series) -> pd.Series:
    """Suma móvil de 3 días consecutivos, incluido el día actual.

    Cuando el índice es temporal, los días ausentes se reinsertan como NaN para
    evitar sumar registros separados por saltos de calendario.
    """
    serie = precipitacion.astype(float)
    if isinstance(serie.index, pd.DatetimeIndex) and len(serie):
        indice_diario = pd.date_range(serie.index.min(), serie.index.max(), freq="D")
        completa = serie.reindex(indice_diario)
        acumulada = completa.rolling(window=3, min_periods=3).sum()
        return acumulada.reindex(serie.index)
    return serie.rolling(window=3, min_periods=3).sum()


def estimar_umbrales(
    df: pd.DataFrame,
    fecha_fin_entrenamiento: str | pd.Timestamp,
    columna_lluvia: str = "precipitation_mm",
    minimo_alto: float = 0.03,
) -> UmbralesRiesgo:
    """Estima p90/p95 de acumulación usando únicamente fechas de entrenamiento.

    Si la clase alta representa menos del 3 % del tramo de entrenamiento, ajusta
    los umbrales de intensidad a p90/p95 de la precipitación diaria de ese mismo
    tramo. Los cortes SENAMHI permanecen registrados como referencia externa.
    """
    if columna_lluvia not in df:
        raise ValueError(f"Falta la columna requerida: {columna_lluvia}")
    trabajo = df.copy()
    if "date" in trabajo.columns:
        trabajo["date"] = pd.to_datetime(trabajo["date"])
        trabajo = trabajo.set_index("date")
    trabajo = trabajo.sort_index()
    fecha_fin = pd.Timestamp(fecha_fin_entrenamiento)
    entrenamiento = trabajo.loc[trabajo.index <= fecha_fin, columna_lluvia].astype(float)
    entrenamiento = entrenamiento.dropna()
    if len(entrenamiento) < 30:
        raise ValueError("Se necesitan al menos 30 días de lluvia en entrenamiento para estimar umbrales.")

    acumulado = acumulado_tres_dias(entrenamiento).dropna()
    if acumulado.empty:
        raise ValueError("No hay suficientes días consecutivos para calcular el acumulado de 3 días.")
    p90_3d, p95_3d = (float(v) for v in np.quantile(acumulado.to_numpy(), [0.90, 0.95]))

    # Si la distribución contiene muchos ceros y los percentiles quedan en cero,
    # se estiman sobre acumulados positivos para evitar clasificar todos los días.
    if p90_3d <= 0 or p95_3d <= 0:
        acumulado_positivo = acumulado[acumulado > 0]
        if not acumulado_positivo.empty:
            p90_3d, p95_3d = (float(v) for v in np.quantile(acumulado_positivo, [0.90, 0.95]))

    umbrales = UmbralesRiesgo(
        acumulado_3d_p90_mm=p90_3d,
        acumulado_3d_p95_mm=max(p95_3d, p90_3d),
    )

    etiquetas_iniciales = etiquetar_serie(entrenamiento, umbrales, aplicar_acumulado=True)
    frecuencia_alto = float((etiquetas_iniciales == CLASE_A_ALTO).mean())
    umbrales.frecuencia_alto_train = frecuencia_alto

    if frecuencia_alto < minimo_alto:
        # Recalibración prevista en el documento maestro. Solo se usa entrenamiento.
        p90_dia, p95_dia = (float(v) for v in np.quantile(entrenamiento.to_numpy(), [0.90, 0.95]))
        metodo = "p90/p95 de toda la precipitación diaria del entrenamiento"
        if p95_dia <= p90_dia:
            lluvia_positiva = entrenamiento[entrenamiento > 0]
            if len(lluvia_positiva) >= 20:
                p90_dia, p95_dia = (float(v) for v in np.quantile(lluvia_positiva.to_numpy(), [0.90, 0.95]))
                metodo = "p90/p95 de días con precipitación positiva del entrenamiento (fallback por empates)"
        if p95_dia > p90_dia:
            umbrales.intensidad_medio_mm = p90_dia
            umbrales.intensidad_alto_mm = p95_dia
            umbrales.recalibrado_intensidad = True
            umbrales.intensidad_p90_train_mm = p90_dia
            umbrales.intensidad_p95_train_mm = p95_dia
            umbrales.metodo_recalibracion_intensidad = metodo
            etiquetas_recalibradas = etiquetar_serie(entrenamiento, umbrales, aplicar_acumulado=True)
            umbrales.frecuencia_alto_train = float((etiquetas_recalibradas == CLASE_A_ALTO).mean())

    return umbrales


def etiquetar_serie(
    precipitacion: pd.Series | np.ndarray,
    umbrales: UmbralesRiesgo | dict[str, Any],
    aplicar_acumulado: bool = True,
) -> pd.Series | np.ndarray:
    """Devuelve 0=bajo, 1=medio, 2=alto, combinando intensidad y acumulación.

    Los límites SENAMHI se aplican como: bajo <= 11.9; medio >11.9 y <=16.2;
    alto >16.2. El acumulado eleva a medio desde p90 y a alto desde p95.
    """
    u = umbrales if isinstance(umbrales, UmbralesRiesgo) else UmbralesRiesgo(**{
        k: v for k, v in umbrales.items() if k in UmbralesRiesgo.__dataclass_fields__
    })
    es_serie = isinstance(precipitacion, pd.Series)
    lluvia = pd.Series(precipitacion, copy=True, dtype=float) if es_serie else pd.Series(np.asarray(precipitacion, dtype=float))
    etiquetas = np.zeros(len(lluvia), dtype=np.int64)

    medio = lluvia.to_numpy() > u.intensidad_medio_mm
    alto = lluvia.to_numpy() > u.intensidad_alto_mm
    etiquetas[medio] = CLASE_A_MEDIO
    etiquetas[alto] = CLASE_A_ALTO

    if aplicar_acumulado:
        acumulado = acumulado_tres_dias(lluvia).to_numpy()
        p90 = float(u.acumulado_3d_p90_mm)
        p95 = float(u.acumulado_3d_p95_mm)
        if p90 > 0:
            etiquetas[(acumulado >= p90) & np.isfinite(acumulado)] = np.maximum(
                etiquetas[(acumulado >= p90) & np.isfinite(acumulado)], CLASE_A_MEDIO
            )
        if p95 > 0:
            etiquetas[(acumulado >= p95) & np.isfinite(acumulado)] = CLASE_A_ALTO

    if es_serie:
        return pd.Series(etiquetas, index=precipitacion.index, name="riesgo_id")
    return etiquetas


def etiquetas_a_nombres(etiquetas: list[int] | np.ndarray) -> list[str]:
    return [CLASES[int(x)] for x in etiquetas]
