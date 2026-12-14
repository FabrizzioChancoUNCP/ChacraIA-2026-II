"""API simulada (mock) de ChacraIA.

Implementa el MISMO contrato que `src/api/main.py` (Documento Maestro, sección 8)
con datos inventados. Sirve para desarrollo y pruebas del chatbot sin depender del
modelo. NO se usa en la entrega final.

Simular que el modelo no está cargado:  MOCK_SIN_MODELO=1
Levantar:  uvicorn src.api.mock:app --port 8001
"""
from __future__ import annotations

import os
from datetime import datetime, timedelta

from fastapi import FastAPI, HTTPException, Query

app = FastAPI(title="ChacraIA API (MOCK)", version="0.1.0-mock")

ETIQUETAS = ["hoy", "mañana", "pasado mañana", "día 3", "día 4", "día 5", "día 6"]
RIESGOS = ["alto", "medio", "medio", "bajo", "bajo", "bajo", "bajo"]
PROBS = [
    {"bajo": 0.08, "medio": 0.24, "alto": 0.68},
    {"bajo": 0.20, "medio": 0.50, "alto": 0.30},
    {"bajo": 0.30, "medio": 0.46, "alto": 0.24},
    {"bajo": 0.52, "medio": 0.33, "alto": 0.15},
    {"bajo": 0.55, "medio": 0.31, "alto": 0.14},
    {"bajo": 0.56, "medio": 0.30, "alto": 0.14},
    {"bajo": 0.57, "medio": 0.29, "alto": 0.14},
]
FICHA = {
    "nombre": "chacraia_mlp_mock",
    "version": "0.1.0-mock",
    "ubicacion": "Huancayo (aprox. -12.07, -75.21)",
    "clases": ["bajo", "medio", "alto"],
    "salida": "riesgo de daño por lluvia para 7 días (hoy a hoy+6)",
    "confianza_por_dia": ["alta", "alta", "media", "media", "baja", "baja", "baja"],
    "es_demostrativo": True,
    "limites": ["datos inventados (mock)", "el riesgo es un índice por reglas, no una pérdida medida"],
}


def _sin_modelo() -> None:
    if os.environ.get("MOCK_SIN_MODELO") == "1":
        raise HTTPException(status_code=503, detail="El modelo no está cargado (mock).")


@app.get("/health")
def health() -> dict:
    cargado = os.environ.get("MOCK_SIN_MODELO") != "1"
    return {"estado": "ok" if cargado else "degradado", "modelo_cargado": cargado}


@app.get("/modelo")
def modelo() -> dict:
    _sin_modelo()
    return FICHA


@app.get("/pronostico")
def pronostico(fecha: str | None = Query(None)) -> dict:
    try:
        if fecha is None: 
            raise ValueError("Falta el parámetro fecha (AAAA-MM-DD)")
        d = datetime.strptime(fecha, "%Y-%m-%d").date()
    except ValueError:
        raise HTTPException(status_code=400, detail="La fecha debe tener formato AAAA-MM-DD")
    _sin_modelo()
    dias = [
        {"indice": i, "etiqueta": ETIQUETAS[i], "fecha": (d + timedelta(days=i)).isoformat(),
         "riesgo": RIESGOS[i], "probabilidades": PROBS[i]}
        for i in range(7)
    ]
    return {
        "version_modelo": FICHA["version"],
        "ubicacion": "Huancayo",
        "modo": "reproduccion_historica",
        "datos": {"tipo": "sintetico_demostrativo", "es_demostrativo": True},
        "fecha_consulta": d.isoformat(),
        "dias": dias,
        "advertencia": "API SIMULADA con datos inventados.",
    }


@app.get("/climatologia")
def climatologia(mes: str | None = Query(None)) -> dict:
    try:
        m = int(mes)
    except ValueError:
        raise HTTPException(status_code=400, detail="El mes debe ser un entero entre 1 y 12")
    if not 1 <= m <= 12:
        raise HTTPException(status_code=400, detail="El mes debe estar entre 1 y 12")
    _sin_modelo()
    return {"mes": m, "periodo": "2000-2025", "dias_analizados": 0,
            "frecuencia": {"bajo": 0.60, "medio": 0.25, "alto": 0.15}}
