import pytest
from fastapi.testclient import TestClient

from src.api import mock

client = TestClient(mock.app)


def test_pronostico_mock_cumple_contrato():
    r = client.get("/pronostico", params={"fecha": "2025-02-10"})
    assert r.status_code == 200
    p = r.json()
    assert p["modo"] == "reproduccion_historica"
    assert len(p["dias"]) == 7
    for d in p["dias"]:
        assert set(d["probabilidades"]) == {"bajo", "medio", "alto"}
        assert abs(sum(d["probabilidades"].values()) - 1) < 1e-6


def test_mock_errores_400():
    assert client.get("/pronostico", params={"fecha": "10-02-2025"}).status_code == 400
    assert client.get("/climatologia", params={"mes": "13"}).status_code == 400


def test_mock_sin_modelo_devuelve_503(monkeypatch):
    monkeypatch.setenv("MOCK_SIN_MODELO", "1")
    assert client.get("/pronostico", params={"fecha": "2025-02-10"}).status_code == 503
    assert client.get("/modelo").status_code == 503
    assert client.get("/health").json()["modelo_cargado"] is False
