"""API real de ChacraIA. La API no inventa resultados si falta el modelo."""
from __future__ import annotations

from datetime import date, datetime

from fastapi import FastAPI, HTTPException, Query

from src.modelo import inferencia

app = FastAPI(
    title="ChacraIA API",
    description="API de inferencia del riesgo de daño por lluvia para papa en Huancayo.",
    version="0.1.0",
)


def _traducir_error(exc: Exception) -> HTTPException:
    if isinstance(exc, ValueError):
        return HTTPException(status_code=400, detail=str(exc))
    if isinstance(exc, (FileNotFoundError, NotImplementedError)):
        return HTTPException(status_code=503, detail=str(exc))
    return HTTPException(status_code=503, detail="No se pudo consultar el modelo en este momento.")


@app.get("/health")
def health() -> dict:
    try:
        inferencia.cargar_modelo()
        return {"estado": "ok", "modelo_cargado": True}
    except Exception as exc:
        return {"estado": "degradado", "modelo_cargado": False, "detalle": str(exc)}


@app.get("/modelo")
def obtener_modelo() -> dict:
    try:
        inferencia.cargar_modelo()
        return inferencia.ficha()
    except Exception as exc:
        raise _traducir_error(exc)


@app.get("/pronostico")
def pronostico(fecha: str | None = Query(None, description="Fecha D en formato AAAA-MM-DD")) -> dict:

    try:
        try:
            if fecha is None: raise ValueError("Falta el parámetro fecha (AAAA-MM-DD)")
            fecha_consulta = datetime.strptime(fecha, "%Y-%m-%d").date()
        except ValueError as exc:
            raise ValueError("La fecha debe tener formato AAAA-MM-DD") from exc
        dias = inferencia.pronosticar(fecha_consulta)
        ficha = inferencia.ficha()
        es_demo = bool(ficha.get("es_demostrativo", False))
        # Contrato (Maestro 8.3): `modo` es siempre "reproduccion_historica".
        # El origen de los datos va en `datos`, para que el chatbot avise si son sintéticos.
        return {
            "version_modelo": ficha.get("version", "sin_version"),
            "ubicacion": "Huancayo",
            "modo": "reproduccion_historica",
            "datos": {
                "tipo": "sintetico_demostrativo" if es_demo else "real",
                "es_demostrativo": es_demo,
            },
            "fecha_consulta": fecha_consulta.isoformat(),
            "dias": dias,
            "advertencia": ficha.get("advertencia_datos"),
        }
    except Exception as exc:
        raise _traducir_error(exc)


@app.get("/climatologia")
def obtener_climatologia(mes: str | None = Query(None, description="Mes entre 1 y 12")) -> dict:
    try:
        try:
            mes_int = int(mes)
        except (TypeError, ValueError) as exc:
            raise ValueError("El mes debe ser un entero entre 1 y 12") from exc
        if not 1 <= mes_int <= 12:
            raise ValueError("El mes debe estar entre 1 y 12")
        return inferencia.climatologia(mes_int)
    except Exception as exc:
        raise _traducir_error(exc)
