import csv
from pathlib import Path

ruta = Path("evidencias/resultados_casos.csv")

with ruta.open("r", encoding="utf-8", newline="") as f:
    reader = csv.DictReader(f)
    fieldnames = reader.fieldnames
    filas = list(reader)

for r in filas:
    print("\n" + "=" * 70)
    print(f"ID: {r['id']} | Tipo: {r['tipo']} | API: {r['api_estado']}")
    print(f"Mensaje: {r['mensaje']} | Fecha: {r['fecha_consulta']}")
    print(
        f"Auto -> int:{r['intencion_ok']} | vent:{r['ventana_ok']} "
        f"({r['ventana_dias_esperada']} vs {r['ventana_real']}) | "
        f"etiq:{r['etiqueta_ok']} | deriv:{r['deriva_ok']}"
    )
    print(f"Respuesta real:\n{r['respuesta_real']}")
    print("-" * 70)
    print(
        f"Actual -> anclada_manual: '{r.get('anclada_manual', '')}' | "
        f"observacion: '{r.get('observacion', '')}'"
    )

    anc = input("anclada_manual [si/no/Enter para mantener]: ").strip().lower()
    if anc in ("si", "no"):
        r["anclada_manual"] = anc

    obs = input("observacion [Enter para mantener]: ").strip()
    if obs:
        r["observacion"] = obs

with ruta.open("w", encoding="utf-8", newline="") as f:
    writer = csv.DictWriter(f, fieldnames=fieldnames)
    writer.writeheader()
    writer.writerows(filas)

si_count = sum(1 for r in filas if r.get("anclada_manual") == "si")
pct = round(si_count * 100 / len(filas), 1) if filas else 0.0
print(f"\nGuardado en {ruta}. anclada_manual='si': {si_count}/{len(filas)} ({pct}%)")