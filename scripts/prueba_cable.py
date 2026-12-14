"""Prueba del cable (Maestro 4.2). Requiere la API REAL levantada en CHACRAIA_API_URL (por defecto :8000).

    python -m scripts.prueba_cable                   # acciones 1, 3 y 4 -> evidencias/prueba_cable.md
    python -m scripts.prueba_cable --snapshot antes  # accion 2, paso 1: guarda lo que dice el modelo actual
    (cambiar el modelo y REINICIAR la API)
    python -m scripts.prueba_cable --snapshot despues
    python -m scripts.prueba_cable --comparar        # accion 2, paso 3 -> evidencias/prueba_cable_modelo.md
"""
from __future__ import annotations

import argparse
import json
import os
import sys
<<<<<<< Updated upstream
=======
import time
>>>>>>> Stashed changes
from datetime import datetime
from pathlib import Path

import requests

from src.chatbot import herramientas, llm
from src.chatbot.flujo import Chatbot
from src.chatbot.plantillas import AVISO_SIMPLE, CIERRE, SIN_API

RAIZ = Path(__file__).resolve().parents[1]
EVID = RAIZ / "evidencias"
API = herramientas.URL_BASE
API_MUERTA = "http://127.0.0.1:9"          # puerto cerrado: simula la API apagada
MSG = "¿Puedo aporcar esta semana?"
FECHAS = ["2025-02-10", "2025-03-15", "2025-07-14", "2025-11-03"]


def cita(texto: str) -> str:
    return "\n".join(("> " + l) if l.strip() else ">" for l in texto.splitlines())


def si(ok: bool) -> str:
    return "sí" if ok else "NO"


<<<<<<< Updated upstream
def verificar_api_real() -> tuple[str, bool]:
    """Falla si no hay API, si no tiene modelo o si es el MOCK. Devuelve (título, es_demostrativo)."""
    try:
        titulo = requests.get(f"{API}/openapi.json", timeout=5).json()["info"]["title"]
        salud = requests.get(f"{API}/health", timeout=5).json()
        ficha = requests.get(f"{API}/modelo", timeout=5).json() if salud.get("modelo_cargado") else {}
    except (requests.RequestException, KeyError, ValueError) as exc:
        sys.exit(f"No hay API en {API}. Levántala con: uvicorn src.api.main:app --port 8000 ({exc.__class__.__name__})")
    if "MOCK" in titulo.upper():
        sys.exit(f"En {API} corre el MOCK ({titulo}). La prueba debe hacerse con la API real.")
    if not salud.get("modelo_cargado"):
        sys.exit(f"La API en {API} responde, pero sin modelo cargado.")
    return titulo, bool(ficha.get("es_demostrativo"))


=======
def verificar_api_real(espera: float = 25.0) -> tuple[str, bool]:
    """Falla si no hay API, si no tiene modelo o si es el MOCK. Devuelve (título, es_demostrativo).

    Reintenta hasta `espera` segundos: sirve justo después de reiniciar uvicorn, que tarda en cargar el modelo.
    """
    limite, exc = time.monotonic() + espera, None
    while True:
        try:
            titulo = requests.get(f"{API}/openapi.json", timeout=5).json()["info"]["title"]
            salud = requests.get(f"{API}/health", timeout=5).json()
            ficha = requests.get(f"{API}/modelo", timeout=5).json() if salud.get("modelo_cargado") else {}
            if salud.get("modelo_cargado") or time.monotonic() >= limite:
                break
        except (requests.RequestException, KeyError, ValueError) as e:
            exc = e
            if time.monotonic() >= limite:
                sys.exit(f"No hay API en {API} ({exc.__class__.__name__}).\n"
                         "Levántala en OTRA terminal (con el entorno virtual activado) y vuelve a correr este comando:\n"
                         "    uvicorn src.api.main:app --port 8000\n"
                         "Si acabas de reentrenar, la API se apagó con Ctrl+C: hay que volver a levantarla antes del snapshot.")
        time.sleep(1.5)
    if "MOCK" in titulo.upper():
        sys.exit(f"En {API} corre el MOCK ({titulo}). La prueba debe hacerse con la API real (src.api.main:app).")
    if not salud.get("modelo_cargado"):
        sys.exit(f"La API en {API} responde, pero sin modelo cargado (revisa modelos/chacraia_mlp.pt y ficha.json).")
    return titulo, bool(ficha.get("es_demostrativo"))


def estado_llm() -> str:
    """Explica por qué el servicio de lenguaje no está disponible, sin mostrar la clave."""
    env = llm.RAIZ / ".env"
    faltan = [k for k, v in zip(("LLM_API_KEY", "LLM_BASE_URL", "LLM_MODEL"), llm._cfg()) if not v]
    pista = ("No existe el archivo .env en " + str(env) + " (copia .env.example como .env; ojo con que no quede como .env.txt)."
             if not env.exists() else f"Existe {env}, pero no se leyeron: {', '.join(faltan)}. Revisa nombres, que no haya líneas vacías tras '=' y guárdalo como UTF-8.")
    return f"El servicio de lenguaje no está configurado. {pista}"


>>>>>>> Stashed changes
# ---------- Acción 1: se apaga la API ----------
def accion1():
    herramientas.URL_BASE = API_MUERTA
    try:
        r = Chatbot().responder(MSG, FECHAS[0])
        t = Chatbot().responder("¿Qué significa riesgo alto?")
        p = Chatbot().responder("Quiero hablar con una persona")
    finally:
        herramientas.URL_BASE = API
    no_inventa = r.texto == SIN_API and not r.usa_modelo and CIERRE not in r.texto
    ok = no_inventa and t.intencion == "explicar_termino" and not t.usa_modelo and p.deriva
    det = (f"Pregunta con la API apagada: «{MSG}»\n\n{cita(r.texto)}\n\n"
           f"- No inventa un pronóstico: {si(no_inventa)}\n"
           f"- «¿Qué significa riesgo alto?» sigue funcionando: {si(t.intencion == 'explicar_termino')}\n"
           f"- «Hablar con una persona» sigue funcionando: {si(p.deriva)}\n")
    return "1. Se apaga la API", ok, det


# ---------- Acción 3: se altera la fecha de consulta ----------
def accion3():
    res = {f: Chatbot().responder(MSG, f) for f in FECHAS}
    maximos = {f: r.meta.get("riesgo_maximo") for f, r in res.items()}
    ok = len(set(maximos.values())) > 1 and all(r.usa_modelo for r in res.values())
    filas = "\n".join(f"| {f} | {maximos[f]} | {r.meta.get('categoria')} |" for f, r in res.items())
    otra = next((f for f in FECHAS[1:] if maximos[f] != maximos[FECHAS[0]]), FECHAS[-1])
    det = (f"Misma pregunta, distinta fecha de consulta:\n\n| Fecha | Riesgo máximo | Categoría |\n|---|---|---|\n{filas}\n\n"
           f"Respuesta del {FECHAS[0]}:\n\n{cita(res[FECHAS[0]].texto)}\n\nRespuesta del {otra}:\n\n{cita(res[otra].texto)}\n")
    return "3. Se altera la fecha de consulta", ok, det


# ---------- Acción 4: se bloquea el servicio de lenguaje ----------
def accion4():
    titulo = "4. Se bloquea el servicio de lenguaje"
    if not llm.disponible():
<<<<<<< Updated upstream
        return titulo, False, "El servicio de lenguaje no está configurado (LLM_API_KEY, LLM_BASE_URL, LLM_MODEL en .env): configúralo para que la prueba tenga sentido."
=======
        return titulo, False, estado_llm()
>>>>>>> Stashed changes
    antes = Chatbot().responder(MSG, FECHAS[0])
    previa = os.environ["LLM_API_KEY"]
    os.environ["LLM_API_KEY"] = "clave-invalida-prueba-cable"      # el servicio responde 401
    try:
        r = Chatbot().responder(MSG, FECHAS[0])
    finally:
        os.environ["LLM_API_KEY"] = previa
    ok = (r.modo == "plantilla" and (r.motivo_plantilla or "").startswith("servicio") and AVISO_SIMPLE in r.texto
          and r.texto.endswith(CIERRE) and r.usa_modelo and r.meta.get("riesgo_maximo") == antes.meta.get("riesgo_maximo"))
    det = (f"Con la clave válida el modo fue **{antes.modo}**. Con la clave bloqueada: modo **{r.modo}**, motivo `{r.motivo_plantilla}`.\n\n"
           f"{cita(r.texto)}\n\n- Avisa «Respuesta en modo simple»: {si(AVISO_SIMPLE in r.texto)}\n"
           f"- Mismos datos (riesgo máximo {r.meta.get('riesgo_maximo')}): {si(r.meta.get('riesgo_maximo') == antes.meta.get('riesgo_maximo'))}\n")
    return titulo, ok, det


# ---------- Acción 2: se cambia el modelo ----------
def snapshot(nombre: str) -> None:
    casos = {}
    for f in FECHAS:
        p = requests.get(f"{API}/pronostico", params={"fecha": f}, timeout=10).json()
        r = Chatbot().responder(MSG, f)
        casos[f] = {"riesgos": [d["riesgo"] for d in p["dias"]],
                    "prob_alto": [round(d["probabilidades"]["alto"], 3) for d in p["dias"]],
                    "riesgo_maximo": r.meta.get("riesgo_maximo"), "categoria": r.meta.get("categoria"), "texto": r.texto}
    ficha = requests.get(f"{API}/modelo", timeout=10).json()
    EVID.mkdir(exist_ok=True)
    (EVID / f"cable_modelo_{nombre}.json").write_text(json.dumps(
        {"version": ficha.get("version"), "fecha_entrenamiento": ficha.get("fecha_entrenamiento"), "casos": casos},
        ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Guardado evidencias/cable_modelo_{nombre}.json")


def comparar() -> int:
    a = json.loads((EVID / "cable_modelo_antes.json").read_text(encoding="utf-8"))
    d = json.loads((EVID / "cable_modelo_despues.json").read_text(encoding="utf-8"))
    filas, dias, cats = [], 0, 0
    for f in a["casos"]:
        x, y = a["casos"][f], d["casos"][f]
        n = sum(1 for u, v in zip(x["riesgos"], y["riesgos"]) if u != v)
        dias += n
        cats += x["categoria"] != y["categoria"]
        filas.append(f"| {f} | {x['riesgo_maximo']} → {y['riesgo_maximo']} | {x['categoria']} → {y['categoria']} | {n}/7 |")
    ok = dias > 0
    md = (f"# Prueba del cable, acción 2: se cambia el modelo\n\nFecha: {datetime.now():%Y-%m-%d %H:%M}\n\n"
          f"Modelo antes: versión {a['version']}, entrenado {a['fecha_entrenamiento']}. Después: versión {d['version']}, entrenado {d['fecha_entrenamiento']}.\n\n"
          f"**{'CUMPLE' if ok else 'FALLA'}**: {dias} días cambiaron de riesgo y {cats} respuestas cambiaron de categoría.\n\n"
          "| Fecha | Riesgo máximo | Categoría | Días distintos |\n|---|---|---|---|\n" + "\n".join(filas) + "\n")
    (EVID / "prueba_cable_modelo.md").write_text(md, encoding="utf-8")
    print(md)
    return 0 if ok else 1


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--snapshot", metavar="NOMBRE")
    ap.add_argument("--comparar", action="store_true")
    args = ap.parse_args()
    EVID.mkdir(exist_ok=True)
    if args.comparar:
        return comparar()
    titulo, demo = verificar_api_real()
    if args.snapshot:
        snapshot(args.snapshot)
        return 0
    secciones, fallos = [], []
    for fn in (accion1, accion3, accion4):
        nombre, ok, det = fn()
        print("OK   " if ok else "FALLA", nombre)
<<<<<<< Updated upstream
=======
        if not ok:
            print("      ->", det.strip().splitlines()[0][:300])
>>>>>>> Stashed changes
        secciones.append(f"## {nombre}\n\n**{'CUMPLE' if ok else 'FALLA'}**\n\n{det}")
        if not ok:
            fallos.append(nombre)
    aviso = "\n> Aviso: el modelo actual es DEMOSTRATIVO (datos sintéticos). Repetir con el modelo real antes de entregar.\n" if demo else ""
    md = (f"# Prueba del cable (acciones 1, 3 y 4)\n\nFecha: {datetime.now():%Y-%m-%d %H:%M} · API: {API} ({titulo})\n{aviso}\n"
          "La acción 2 (cambiar el modelo) está en `prueba_cable_modelo.md`.\n\n" + "\n".join(secciones))
    (EVID / "prueba_cable.md").write_text(md, encoding="utf-8")
    print("Guardado evidencias/prueba_cable.md")
    return 1 if fallos else 0


if __name__ == "__main__":
    sys.exit(main())
