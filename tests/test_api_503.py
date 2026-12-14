"""API real (main.py) sin modelo (503), /health y parámetros faltantes. Complementa tests/test_api.py."""
import pytest
from fastapi.testclient import TestClient

from src.api.main import app
from src.modelo import inferencia

client = TestClient(app)


@pytest.fixture
def sin_modelo(monkeypatch):
    def falla():
        raise FileNotFoundError("modelos/ no tiene el modelo")
    monkeypatch.setattr(inferencia, "cargar_modelo", falla)


@pytest.mark.parametrize("ruta", ["/modelo", "/pronostico?fecha=2025-02-10", "/climatologia?mes=2"])
def test_sin_modelo_da_503(sin_modelo, ruta):
    assert client.get(ruta).status_code == 503


def test_health_sin_modelo(sin_modelo):
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json()["modelo_cargado"] is False and r.json()["estado"] == "degradado"


def test_health_con_modelo(monkeypatch):
    monkeypatch.setattr(inferencia, "cargar_modelo", lambda: None)
    r = client.get("/health")
    assert r.status_code == 200 and r.json()["modelo_cargado"] is True


def test_fecha_invalida_da_400_aunque_no_haya_modelo(sin_modelo):
    assert client.get("/pronostico", params={"fecha": "10-02-2025"}).status_code == 400


def test_sin_datos_suficientes_da_400(monkeypatch):
    def sin_datos(fecha):
        raise ValueError("Sin datos suficientes antes de esa fecha")
    monkeypatch.setattr(inferencia, "pronosticar_con_info", sin_datos)
    assert client.get("/pronostico", params={"fecha": "1999-01-01"}).status_code == 400


# Contrato 8.4: parámetro ausente = 400. Requieren el parche de main.py (ver instrucciones del Bloque 5).
def test_pronostico_sin_fecha_da_400():
    assert client.get("/pronostico").status_code == 400


def test_climatologia_sin_mes_da_400():
    assert client.get("/climatologia").status_code == 400
