"""Datos en vivo: se simula Open-Meteo (sin internet) y se comprueba el armado de la ventana."""
from datetime import date, timedelta

import pandas as pd
import pytest

from src.modelo import datos_vivos as dv


def _payload(inicio: date, dias: int, con_humedad=True, lluvia=1.0):
    fechas = [(inicio + timedelta(days=i)).isoformat() for i in range(dias)]
    p = {"daily": {"time": fechas, "precipitation_sum": [lluvia] * dias,
                   "temperature_2m_max": [18.0] * dias, "temperature_2m_min": [8.0] * dias}}
    if con_humedad:
        p["hourly"] = {"time": [f"{f}T{h:02d}:00" for f in fechas for h in range(24)],
                       "relative_humidity_2m": [80.0] * (24 * dias)}
    return p


@pytest.fixture(autouse=True)
def limpio(monkeypatch):
    dv._CACHE.clear()
    monkeypatch.setattr(dv, "hoy", lambda: date(2026, 12, 14))


def test_dias_recientes_usan_pronostico_y_promedian_humedad(monkeypatch):
    llamadas = []

    def falso(url, params):
        llamadas.append(url)
        return _payload(date(2026, 12, 7), 20)          # trae de más: se recorta a lo pedido

    monkeypatch.setattr(dv, "_pedir", falso)
    df = dv.descargar_ventana(date(2026, 12, 10), date(2026, 12, 13))
    assert llamadas == [dv.URL_PRONOSTICO]
    assert list(df.columns) == dv.COLUMNAS and len(df) == 4
    assert df["relative_humidity_mean_pct"].eq(80.0).all()


def test_dias_antiguos_usan_archivo_y_los_recientes_pronostico(monkeypatch):
    usadas = []

    def falso(url, params):
        usadas.append(url)
        ini = date.fromisoformat(params["start_date"]) if "start_date" in params else date(2026, 12, 9)
        return _payload(ini, 10)

    monkeypatch.setattr(dv, "_pedir", falso)
    df = dv.descargar_ventana(date(2026, 12, 4), date(2026, 12, 10))
    assert usadas == [dv.URL_ARCHIVO, dv.URL_PRONOSTICO] and len(df) == 7


def test_sin_humedad_queda_en_nan(monkeypatch):
    monkeypatch.setattr(dv, "_pedir", lambda u, p: _payload(date(2026, 12, 7), 10, con_humedad=False))
    df = dv.descargar_ventana(date(2026, 12, 7), date(2026, 12, 13))
    assert df["relative_humidity_mean_pct"].isna().all()


def test_datos_incompletos_lanzan_error(monkeypatch):
    monkeypatch.setattr(dv, "_pedir", lambda u, p: _payload(date(2026, 12, 7), 3))
    with pytest.raises(dv.DatosVivosNoDisponibles):
        dv.descargar_ventana(date(2026, 12, 7), date(2026, 12, 13))


def test_sin_internet_lanza_error(monkeypatch):
    def caido(*a, **k):
        raise dv.requests.ConnectionError("sin red")
    monkeypatch.setattr(dv.requests, "get", caido)
    with pytest.raises(dv.DatosVivosNoDisponibles):
        dv.descargar_ventana(date(2026, 12, 7), date(2026, 12, 13))


def test_si_era5_no_esta_listo_se_completa_con_pronostico(monkeypatch):
    usadas = []

    def falso(url, params):
        usadas.append(url)
        if url == dv.URL_ARCHIVO:
            return _payload(date(2026, 12, 4), 5, lluvia=None)       # ERA5 con vacíos
        return _payload(date(2026, 12, 4), 12)

    monkeypatch.setattr(dv, "_pedir", falso)
    df = dv.descargar_ventana(date(2026, 12, 4), date(2026, 12, 10))
    assert len(df) == 7 and dv.URL_PRONOSTICO in usadas
