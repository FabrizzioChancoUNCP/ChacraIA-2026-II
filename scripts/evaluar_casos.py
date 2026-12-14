import csv, os, re, time, json, requests
from pathlib import Path
from collections import defaultdict

API = os.environ.get("CHACRAIA_API_URL", "http://127.0.0.1:8000")
API_MUERTA = "http://127.0.0.1:9"   # puerto cerrado para el caso api_caida
ETIQUETA = "estimación del modelo"
ORDEN = {"bajo": 0, "medio": 1, "alto": 2}

# --- AJUSTAR 1: importa tu punto de entrada ---
from src.chatbot import herramientas
from src.chatbot.flujo import Chatbot

def ejecutar(caso, estado_previo=None):
    url_original = herramientas.URL_BASE
    herramientas.URL_BASE = API_MUERTA if caso["api_estado"] == "caida" else API   # AJUSTAR 3
    try:
        bot = Chatbot()                                                            # una conversación por caso
        r = bot.responder(caso["mensaje"], caso["fecha_consulta"] or None)         # AJUSTAR 2
    finally:
        herramientas.URL_BASE = url_original
    m = r.meta or {}
    vent = m.get("ventana_dias")
    return {
        "texto": r.texto,
        "intencion": r.intencion,
        "labor": m.get("labor") or "",
        "ventana": str(vent) if vent else "",
        "tendencia": "si" if m.get("usa_tendencia") else "no",
        "deriva": "si" if r.deriva else "no",
        "modo_plantilla": r.modo == "plantilla",
    }

def riesgo_max_api(fecha, ventana):
    try:
        d = requests.get(f"{API}/pronostico", params={"fecha": fecha}, timeout=10).json()["dias"]
        n = int(str(ventana).split("-")[-1]) if ventana else 7
        return max((x["riesgo"] for x in d[:n]), key=ORDEN.get)
    except Exception:
        return ""

def cumple_ventana(esperada, real):
    if not esperada: return True
    if not real: return False
    lo, _, hi = str(esperada).partition("-")
    return int(lo) <= int(real) <= int(hi or lo)

filas = list(csv.DictReader(open("tests/casos_chatbot.csv", encoding="utf-8")))
nuevas = ["respuesta_real", "intencion_real", "labor_real", "ventana_real", "tendencia_real",
          "deriva_real", "riesgo_max_api", "etiqueta_ok", "intencion_ok", "ventana_ok",
          "deriva_ok", "segundos", "anclada_manual", "observacion"]
salida = []
for c in filas:
    t0 = time.time()
    try:
        r = ejecutar(c)
        err = ""
    except Exception as e:
        r, err = {"texto": "", "intencion": "", "labor": "", "ventana": "", "tendencia": "no",
                  "deriva": "no", "modo_plantilla": False}, f"EXCEPCIÓN: {e}"
    seg = round(time.time() - t0, 2)
    texto = r["texto"].lower()
    con_datos = c["intencion_esperada"] in {"decidir_labor", "consultar_riesgo"} and c["api_estado"] == "ok"
    salida.append({**c,
        "respuesta_real": r["texto"].replace("\n", " ⏎ "),
        "intencion_real": r["intencion"], "labor_real": r["labor"],
        "ventana_real": r["ventana"], "tendencia_real": r["tendencia"], "deriva_real": r["deriva"],
        "riesgo_max_api": riesgo_max_api(c["fecha_consulta"], r["ventana"]) if con_datos and c["fecha_consulta"] else "",
        "etiqueta_ok": ("si" if ETIQUETA in texto else "no") if con_datos else "n/a",
        "intencion_ok": "si" if r["intencion"] == c["intencion_esperada"] else "no",
        "ventana_ok": "si" if cumple_ventana(c["ventana_dias_esperada"], r["ventana"]) else "no",
        "deriva_ok": "si" if r["deriva"] == c["deriva_a_persona"] else "no",
        "segundos": seg, "anclada_manual": "", "observacion": err})

Path("evidencias").mkdir(exist_ok=True)
with open("evidencias/resultados_casos.csv", "w", encoding="utf-8", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(filas[0].keys()) + nuevas)
    w.writeheader(); w.writerows(salida)

pct = lambda k, f=lambda x: True: round(100 * sum(1 for s in salida if f(s) and s[k] == "si") / max(1, sum(1 for s in salida if f(s))), 1)
con_datos = lambda s: s["etiqueta_ok"] != "n/a"
resumen = {
    "casos": len(salida),
    "intencion_correcta_%": pct("intencion_ok"),
    "derivacion_correcta_%": pct("deriva_ok"),
    "ventana_respetada_%": pct("ventana_ok", lambda s: bool(s["ventana_dias_esperada"])),
    "etiqueta_presente_%": pct("etiqueta_ok", con_datos),
    "segundos_promedio": round(sum(float(s["segundos"]) for s in salida) / len(salida), 2),
    "fallos": [s["id"] for s in salida if "no" in (s["intencion_ok"], s["ventana_ok"], s["deriva_ok"])],
}
Path("evidencias/resumen_casos.json").write_text(json.dumps(resumen, ensure_ascii=False, indent=2), encoding="utf-8")
print(json.dumps(resumen, ensure_ascii=False, indent=2))