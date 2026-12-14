"""Métricas de evaluación por horizonte para ChacraIA."""
from __future__ import annotations

import numpy as np
from sklearn.metrics import confusion_matrix, f1_score, precision_score, recall_score

from .etiquetas import CLASES


def metricas_por_dia(y_real: np.ndarray, y_pred: np.ndarray) -> dict:
    y_real = np.asarray(y_real, dtype=np.int64)
    y_pred = np.asarray(y_pred, dtype=np.int64)
    if y_real.shape != y_pred.shape or y_real.ndim != 2:
        raise ValueError("y_real e y_pred deben tener la misma forma (muestras, horizonte)")
    salida = []
    for dia in range(y_real.shape[1]):
        real = y_real[:, dia]
        pred = y_pred[:, dia]
        conteos = np.bincount(real, minlength=3)
        salida.append({
            "dia": dia,
            "recall_alto": float(recall_score(real, pred, labels=[2], average="macro", zero_division=0)),
            "precision_alto": float(precision_score(real, pred, labels=[2], average="macro", zero_division=0)),
            "f1_macro": float(f1_score(real, pred, labels=[0, 1, 2], average="macro", zero_division=0)),
            "matriz_confusion": confusion_matrix(real, pred, labels=[0, 1, 2]).tolist(),
            "soporte": {CLASES[i]: int(conteos[i]) for i in range(3)},
            "total": int(len(real)),
        })
    return {
        "por_dia": salida,
        "recall_alto_promedio": float(np.mean([x["recall_alto"] for x in salida])),
        "f1_macro_promedio": float(np.mean([x["f1_macro"] for x in salida])),
    }
