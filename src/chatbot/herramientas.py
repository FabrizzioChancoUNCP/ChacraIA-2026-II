"""Cliente de la API real de ChacraIA (Maestro sección 8). Único canal de datos del modelo.

Errores (Maestro 5.3):
- ApiSolicitudInvalida: la API respondió 400 (fecha o mes inválidos) -> pedir el dato de nuevo.
- ApiNoDisponible: sin conexión, timeout, 5xx/503 o respuesta con formato raro -> avisar, no inventar.
"""
from __future__ import annotations

import os
from datetime import date

import requests

URL_BASE = os.environ.get("CHACRAIA_API_URL", "http://127.0.0.1:8000").rstrip("/")
TIMEOUT = float(os.environ.get("CHACRAIA_API_TIMEOUT", "5"))
CLASES = ("bajo", "medio", "alto")


class ApiError(Exception):
    pass


class ApiNoDisponible(ApiError):
    pass


class ApiSolicitudInvalida(ApiError):
    pass


def _get(ruta: str, params: dict | None = None) -> dict:
    try:
        r = requests.get(f"{URL_BASE}{ruta}", params=params, timeout=TIMEOUT)
    except requests.RequestException as exc:   # conexión, timeout, DNS...
        raise ApiNoDisponible(f"No se pudo conectar con la API: {exc.__class__.__name__}") from exc
    if r.status_code == 400:
        raise ApiSolicitudInvalida(_detalle(r))
    if r.status_code != 200:                   # 503, 5xx u otros
        raise ApiNoDisponible(f"La API respondió {r.status_code}: {_detalle(r)}")
    try:
        datos = r.json()
    except ValueError as exc:
        raise ApiNoDisponible("La API devolvió una respuesta que no es JSON") from exc
    if not isinstance(datos, dict):
        raise ApiNoDisponible("La API devolvió un formato inesperado")
    return datos


def _detalle(r: requests.Response) -> str:
    try:
        return str(r.json().get("detail", r.text))
    except ValueError:
        return r.text[:200]


def _validar_pronostico(d: dict) -> None:
    dias = d.get("dias")
    ok = isinstance(dias, list) and len(dias) == 7 and bool(d.get("fecha_consulta"))
    if ok:
        for i, x in enumerate(dias):
            p = x.get("probabilidades") if isinstance(x, dict) else None
            ok = ok and x.get("indice") == i and x.get("riesgo") in CLASES and x.get("fecha") \
                and isinstance(p, dict) and all(c in p for c in CLASES)
    if not ok:
        raise ApiNoDisponible("La respuesta de /pronostico no cumple el contrato")


def health() -> dict:
    """Nunca lanza: si la API no responde, devuelve estado «caida»."""
    try:
        return _get("/health")
    except ApiError as exc:
        return {"estado": "caida", "modelo_cargado": False, "detalle": str(exc)}


def modelo() -> dict:
    d = _get("/modelo")
    if not isinstance(d.get("clases"), list):
        raise ApiNoDisponible("La respuesta de /modelo no cumple el contrato")
    return d


def pronostico(fecha: date | str) -> dict:
    f = fecha.isoformat() if isinstance(fecha, date) else str(fecha)
    d = _get("/pronostico", {"fecha": f})
    _validar_pronostico(d)
    return d


def climatologia(mes: int) -> dict:
    d = _get("/climatologia", {"mes": mes})
    fr = d.get("frecuencia")
    if d.get("mes") != int(mes) or not isinstance(fr, dict) or not all(c in fr for c in CLASES):
        raise ApiNoDisponible("La respuesta de /climatologia no cumple el contrato")
    return d