"""Líneas base para comparar el pronóstico de ChacraIA."""
from __future__ import annotations

from collections import Counter, defaultdict

import numpy as np


def clase_mas_frecuente(y_train: np.ndarray) -> int:
    valores, conteos = np.unique(np.asarray(y_train, dtype=int), return_counts=True)
    if len(valores) == 0:
        raise ValueError("No hay etiquetas para calcular la línea base trivial")
    return int(valores[np.argmax(conteos)])


def predecir_trivial(y_train: np.ndarray, n_muestras: int, horizonte: int = 7) -> np.ndarray:
    clase = clase_mas_frecuente(np.asarray(y_train).reshape(-1))
    return np.full((n_muestras, horizonte), clase, dtype=np.int64)


def predecir_persistencia(etiquetas_diarias: np.ndarray, posiciones_objetivo: np.ndarray, horizonte: int = 7) -> np.ndarray:
    """Repite para los 7 días el riesgo observado el día anterior a cada D."""
    etiquetas_diarias = np.asarray(etiquetas_diarias, dtype=np.int64)
    predicciones = []
    for pos in np.asarray(posiciones_objetivo, dtype=np.int64):
        if pos <= 0:
            raise ValueError("No existe etiqueta del día previo para persistencia")
        predicciones.append(np.repeat(etiquetas_diarias[pos - 1], horizonte))
    return np.asarray(predicciones, dtype=np.int64)


def ajustar_climatologia_mensual(
    etiquetas_diarias: np.ndarray,
    meses: np.ndarray,
    posiciones_entrenamiento: np.ndarray,
    horizonte: int = 7,
) -> dict:
    """Aprende una clase modal para cada mes usando solo días de entrenamiento."""
    y = np.asarray(etiquetas_diarias, dtype=np.int64)
    meses = np.asarray(meses, dtype=np.int64)
    max_pos = max((int(p) + horizonte - 1 for p in posiciones_entrenamiento), default=-1)
    max_pos = min(max_pos, len(y) - 1)
    mascara = np.zeros(len(y), dtype=bool)
    mascara[:max_pos + 1] = True
    indices = np.where(mascara)[0]
    global_mode = clase_mas_frecuente(y[indices])
    por_mes = {}
    recuentos = {}
    frecuencias = {}
    for mes in range(1, 13):
        subset = y[indices[meses[indices] == mes]]
        if len(subset):
            por_mes[str(mes)] = clase_mas_frecuente(subset)
            recuentos[str(mes)] = int(len(subset))
            counts = np.bincount(subset, minlength=3).astype(float)
            frecuencias[str(mes)] = (counts / counts.sum()).tolist()
        else:
            por_mes[str(mes)] = global_mode
            recuentos[str(mes)] = 0
            frecuencias[str(mes)] = [1.0 if i == global_mode else 0.0 for i in range(3)]
    return {"global": int(global_mode), "por_mes": por_mes, "frecuencias_por_mes": frecuencias, "dias_analizados_por_mes": recuentos, "dias_analizados": int(len(indices))}


def predecir_climatologia(
    climatologia: dict,
    fechas_objetivo: np.ndarray,
    horizonte: int = 7,
) -> np.ndarray:
    resultados = []
    por_mes = climatologia["por_mes"]
    for fecha in fechas_objetivo:
        inicio = np.datetime64(fecha, "D")
        meses = [(inicio + np.timedelta64(k, "D")).astype("datetime64[M]").astype(object).month for k in range(horizonte)]
        resultados.append([int(por_mes.get(str(m), climatologia["global"])) for m in meses])
    return np.asarray(resultados, dtype=np.int64)
