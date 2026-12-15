"""Cliente mínimo de LLM (API compatible con OpenAI `/chat/completions`). Sin claves en el código.

Variables de entorno (o archivo `.env` en la raíz, que debe estar en .gitignore):
    LLM_API_KEY, LLM_BASE_URL, LLM_MODEL
Cambiar de proveedor = cambiar estas 3 variables. Si falta alguna, `disponible()` da False
y el chatbot usa el modo plantilla.
"""
from __future__ import annotations

import os
from pathlib import Path

import requests

RAIZ = Path(__file__).resolve().parents[2]
TEMPERATURA = 0.1
TIMEOUT = float(os.environ.get("LLM_TIMEOUT", "20"))


def _cargar_env() -> None:
<<<<<<< Updated upstream
    ruta = RAIZ / ".env"
    if not ruta.exists():
        return
    for linea in ruta.read_text(encoding="utf-8").splitlines():
        linea = linea.strip()
        if linea and not linea.startswith("#") and "=" in linea:
            k, v = linea.split("=", 1)
            os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))
=======
    """Lee `.env` tolerando lo que produce Windows: BOM (Bloc de notas), CRLF, `export ` y comillas."""
    ruta = RAIZ / ".env"
    if not ruta.exists():
        return
    for linea in ruta.read_text(encoding="utf-8-sig").splitlines():
        linea = linea.strip()
        if linea.startswith("export "):
            linea = linea[7:].lstrip()
        if linea and not linea.startswith("#") and "=" in linea:
            k, v = linea.split("=", 1)
            k, v = k.strip().lstrip("\ufeff"), v.strip().strip('"').strip("'")
            if k and not os.environ.get(k):      # una variable vacía no bloquea el valor del .env
                os.environ[k] = v
>>>>>>> Stashed chansges


_cargar_env()


class LLMNoDisponible(Exception):
    """Sin clave/configuración, sin cuota, sin internet o respuesta inválida."""


def _cfg() -> tuple[str, str, str]:
    return (os.environ.get("LLM_API_KEY", ""),
            os.environ.get("LLM_BASE_URL", "").rstrip("/"),
            os.environ.get("LLM_MODEL", ""))


def disponible() -> bool:
    return all(_cfg())


def completar(sistema: str, usuario: str, max_tokens: int = 800) -> str:
    clave, base, modelo = _cfg()
    if not (clave and base and modelo):
        raise LLMNoDisponible("Falta LLM_API_KEY, LLM_BASE_URL o LLM_MODEL")
    try:
        r = requests.post(
            f"{base}/chat/completions",
            headers={"Authorization": f"Bearer {clave}", "Content-Type": "application/json"},
            json={"model": modelo, "temperature": TEMPERATURA, "max_tokens": max_tokens,
                  "messages": [{"role": "system", "content": sistema},
                               {"role": "user", "content": usuario}]},
            timeout=TIMEOUT,
        )
    except requests.RequestException as exc:
        raise LLMNoDisponible(f"Sin conexión con el servicio de lenguaje: {exc.__class__.__name__}") from exc
    if r.status_code != 200:   # 401 clave inválida, 429 cuota, 5xx...
        raise LLMNoDisponible(f"El servicio de lenguaje respondió {r.status_code}")
    try:
        texto = r.json()["choices"][0]["message"]["content"]
    except (ValueError, KeyError, IndexError, TypeError) as exc:
        raise LLMNoDisponible("Respuesta del servicio de lenguaje con formato inesperado") from exc
    if not isinstance(texto, str) or not texto.strip():
        raise LLMNoDisponible("Respuesta vacía del servicio de lenguaje")
    return texto.strip()