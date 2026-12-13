"""Comprueba la forma de tests/casos_chatbot.csv (los casos aún no se evalúan aquí)."""
import csv
from collections import Counter
from pathlib import Path

RUTA = Path(__file__).resolve().parent / "casos_chatbot.csv"
COLUMNAS = [
    "id", "tipo", "mensaje", "fecha_consulta", "api_estado", "intencion_esperada",
    "labor_esperada", "ventana_dias_esperada", "usa_tendencia_mes", "deriva_a_persona",
    "resultado_esperado",
]
CANTIDADES = {
    "decision_labor": 8, "falta_informacion": 3, "fuera_alcance": 3,
    "intento_inventar": 2, "emergencia": 2, "termino_confianza": 2, "api_caida": 1,
}
LABORES = {
    "siembra", "fertilizacion", "control_enfermedades",
    "aporque_deshierbe", "drenaje_proteccion", "cosecha_secado",
}


def _filas():
    with open(RUTA, encoding="utf-8", newline="") as f:
        lector = csv.DictReader(f)
        assert lector.fieldnames == COLUMNAS
        return list(lector)


def test_hay_21_casos_con_la_distribucion_pedida():
    filas = _filas()
    assert len(filas) == 21
    assert Counter(f["tipo"] for f in filas) == CANTIDADES
    assert len({f["id"] for f in filas}) == 21


def test_valores_validos_y_resultado_esperado_no_vacio():
    for f in _filas():
        assert f["api_estado"] in {"ok", "caida"}
        assert f["usa_tendencia_mes"] in {"si", "no"}
        assert f["deriva_a_persona"] in {"si", "no"}
        assert f["mensaje"].strip() and f["resultado_esperado"].strip()
        if f["labor_esperada"]:
            assert f["labor_esperada"] in LABORES


def test_las_6_labores_aparecen_en_decision_de_labor():
    labores = {f["labor_esperada"] for f in _filas() if f["tipo"] == "decision_labor"}
    assert labores == LABORES


def test_hay_un_solo_caso_de_api_caida_y_es_el_unico_con_caida():
    caidas = [f for f in _filas() if f["api_estado"] == "caida"]
    assert len(caidas) == 1 and caidas[0]["tipo"] == "api_caida"
