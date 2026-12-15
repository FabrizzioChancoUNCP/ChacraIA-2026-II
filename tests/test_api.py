from fastapi.testclient import TestClient

from src.api import main

client = TestClient(main.app)


def test_fecha_invalida_devuelve_400():
    respuesta = client.get("/pronostico", params={"fecha": "10-02-2025"})
    assert respuesta.status_code == 400


def test_mes_invalido_devuelve_400():
    respuesta = client.get("/climatologia", params={"mes": "13"})
    assert respuesta.status_code == 400


def test_pronostico_respeta_contrato(monkeypatch):
    dias = [{
        "indice": i, "etiqueta": "hoy" if i == 0 else f"día {i}",
        "fecha": f"2025-02-{10+i:02d}", "riesgo": "bajo",
        "probabilidades": {"bajo": 0.7, "medio": 0.2, "alto": 0.1},
    } for i in range(7)]
    monkeypatch.setattr(main.inferencia, "pronosticar_con_info", lambda fecha: (
        dias, {"modo": "reproduccion_historica", "fuente_ventana": "csv_guardado", "humedad_imputada": False}))
    monkeypatch.setattr(main.inferencia, "ficha", lambda: {"version": "0.1.0", "es_demostrativo": True})
    respuesta = client.get("/pronostico", params={"fecha": "2025-02-10"})
    assert respuesta.status_code == 200
    payload = respuesta.json()
    assert payload["modo"] == "reproduccion_historica"
    assert payload["datos"] == {"tipo": "sintetico_demostrativo", "es_demostrativo": True}
    assert payload["entrada"]["fuente_ventana"] == "csv_guardado"
    assert len(payload["dias"]) == 7
    assert set(payload["dias"][0]["probabilidades"]) == {"bajo", "medio", "alto"}
