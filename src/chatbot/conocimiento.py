"""Lectura de la base de conocimiento (conocimiento/recomendaciones.json).

Solo se usan entradas con `verificado: true` (Maestro 9.9). `fuente: null` es válido.
"""
from __future__ import annotations

import json
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
RUTA_CONOCIMIENTO = RAIZ / "conocimiento" / "recomendaciones.json"

LABORES = ("siembra", "fertilizacion", "control_enfermedades",
           "aporque_deshierbe", "drenaje_proteccion", "cosecha_secado")
RIESGOS = ("bajo", "medio", "alto")
SIN_FUENTE = "Sin fuente específica (redacción del grupo)"

_CACHE: dict[str, dict] = {}


class ConocimientoError(Exception):
    """La base de conocimiento no existe o tiene un formato inválido."""


def cargar(ruta: str | Path | None = None, forzar: bool = False) -> dict:
    """Devuelve {"entradas": {(labor, riesgo): entrada}, "granizada": dict | None}."""
    ruta = Path(ruta) if ruta else RUTA_CONOCIMIENTO
    if not forzar and str(ruta) in _CACHE:
        return _CACHE[str(ruta)]
    try:
        datos = json.loads(ruta.read_text(encoding="utf-8"))
    except FileNotFoundError as exc:
        raise ConocimientoError(f"No se encontró la base de conocimiento: {ruta}") from exc
    except json.JSONDecodeError as exc:
        raise ConocimientoError(f"JSON inválido en {ruta}: {exc}") from exc
    if not isinstance(datos, dict) or not isinstance(datos.get("entradas"), list):
        raise ConocimientoError("Falta la clave 'entradas' (lista) en la base de conocimiento")

    entradas = {}
    for e in datos["entradas"]:
        if not isinstance(e, dict) or e.get("verificado") is not True:
            continue  # las no verificadas no se usan
        if e.get("labor") in LABORES and e.get("riesgo") in RIESGOS:
            entradas[(e["labor"], e["riesgo"])] = e
    g = datos.get("granizada")
    granizada = g if isinstance(g, dict) and g.get("verificado") is True else None
    _CACHE[str(ruta)] = {"entradas": entradas, "granizada": granizada}
    return _CACHE[str(ruta)]


def obtener(labor: str, riesgo: str) -> dict | None:
    """Entrada verificada para labor × riesgo, o None si no existe o no está verificada."""
    return cargar()["entradas"].get((labor, riesgo))


def granizada() -> dict | None:
    return cargar()["granizada"]


def fuente_de(entrada: dict) -> dict:
    """Fuente lista para citar. Maneja `fuente: null` y fuentes que respaldan solo una parte."""
    f = entrada.get("fuente")
    marca = bool(entrada.get("sin_fuente_especifica"))
    if isinstance(f, dict) and f.get("titulo") and f.get("enlace"):
        texto = f["titulo"] + (" (respalda solo parte del texto; el resto es redacción del grupo)" if marca else "")
        return {"titulo": f["titulo"], "enlace": f["enlace"], "parcial": marca, "texto": texto}
    return {"titulo": None, "enlace": None, "parcial": False, "texto": SIN_FUENTE}