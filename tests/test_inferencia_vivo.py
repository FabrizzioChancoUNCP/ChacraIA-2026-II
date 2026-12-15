"""inferencia._ventana: CSV guardado vs. datos en vivo, y límites de fecha (necesita torch para importar)."""
from datetime import date, timedelta

import numpy as np
import pandas as pd
import pytest

pytest.importorskip("torch")
from src.modelo import datos_vivos, inferencia  # noqa: E402

COLS = ["precipitation_mm", "temperature_max_c", "temperature_min_c", "relative_humidity_mean_pct"]


def _df(inicio: date, fin: date) -> pd.DataFrame:
    f = pd.date_range(inicio, fin, freq="D")
    return pd.DataFrame({"date": f, "precipitation_mm": 2.0, "temperature_max_c": 17.0,
                         "temperature_min_c": 8.0, "relative_humidity_mean_pct": 80.0})


@pytest.fixture(autouse=True)
def cache(monkeypatch):
    monkeypatch.setattr(inferencia, "_CACHE", {"datos": _df(date(2025, 12, 1), date(2025, 12, 31))})
    monkeypatch.setattr(datos_vivos, "hoy", lambda: date(2026, 12, 14))

    def falso(inicio, fin):
        d = _df(inicio, fin)
        d["relative_humidity_mean_pct"] = np.nan
        return d
    monkeypatch.setattr(datos_vivos, "descargar_ventana", falso)


def test_fecha_guardada_no_usa_internet():
    h, info = inferencia._ventana(date(2025, 12, 20))
    assert len(h) == 7 and info["modo"] == "reproduccion_historica" and info["fuente_ventana"] == "csv_guardado"


def test_primero_de_enero_mezcla_csv_y_vivo():
    h, info = inferencia._ventana(date(2026, 1, 2))
    assert len(h) == 7 and info["fuente_ventana"] == "csv_guardado+open_meteo"
    assert info["humedad_imputada"] and not h["relative_humidity_mean_pct"].isna().any()


def test_hoy_es_tiempo_real_y_manana_prospectivo():
    assert inferencia._ventana(date(2026, 12, 14))[1]["modo"] == "tiempo_real"
    assert inferencia._ventana(date(2026, 12, 15))[1]["modo"] == "prospectivo"
    assert inferencia._ventana(date(2026, 6, 1))[1]["modo"] == "reproduccion_historica"


def test_mas_de_7_dias_en_el_futuro_da_400():
    with pytest.raises(ValueError, match="hasta 7 días"):
        inferencia._ventana(date(2026, 12, 14) + timedelta(days=8))
