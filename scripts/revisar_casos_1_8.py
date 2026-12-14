import csv, sys, requests
from datetime import date, timedelta

API = "http://127.0.0.1:8000"
ORDEN = {"bajo": 0, "medio": 1, "alto": 2}
VENTANA = {"siembra": 7, "fertilizacion": 3, "control_enfermedades": 7,
           "aporque_deshierbe": 3, "drenaje_proteccion": 3, "cosecha_secado": 7}  # ventana máxima de 6.3

def riesgo_max(fecha, dias):
    r = requests.get(f"{API}/pronostico", params={"fecha": fecha}, timeout=10).json()
    return max((d["riesgo"] for d in r["dias"][:dias]), key=ORDEN.get), [d["riesgo"] for d in r["dias"]]

filas = {f["id"]: f for f in csv.DictReader(open("tests/casos_chatbot.csv", encoding="utf-8"))}
res = {}
for cid in ("1", "8"):
    f = filas[cid]
    res[cid] = riesgo_max(f["fecha_consulta"], int(f["ventana_dias_esperada"].split("-")[0] or 3))
    print(f"Caso {cid} {f['fecha_consulta']} ({f['labor_esperada']}): max={res[cid][0]}  dias={res[cid][1]}")

if res["1"][0] == res["8"][0]:
    print("\nIguales. Candidatas para el caso 8 (julio 2025) con riesgo máximo distinto:")
    d0 = date(2025, 7, 1)
    for i in range(31):
        d = (d0 + timedelta(days=i)).isoformat()
        try:
            m, _ = riesgo_max(d, int(filas["8"]["ventana_dias_esperada"].split("-")[0] or 3))
        except Exception:
            continue
        if m != res["1"][0]:
            print(" ", d, m)
else:
    print("\nOK: riesgos máximos distintos. No cambies fechas.")