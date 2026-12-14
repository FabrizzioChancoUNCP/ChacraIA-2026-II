import numpy as np
import pandas as pd

from src.modelo.datos import construir_ventanas, particion_cronologica


def _datos(n=180):
    fechas = pd.date_range("2000-01-01", periods=n, freq="D")
    return pd.DataFrame({
        "date": fechas,
        "precipitation_mm": np.random.default_rng(1).uniform(0, 15, n),
        "temperature_max_c": np.full(n, 18.0),
        "temperature_min_c": np.full(n, 5.0),
    })


def test_ventanas_tienen_forma_y_fechas_correctas():
    df = _datos()
    X, posiciones, fechas, finales, features = construir_ventanas(df)
    assert X.shape[1:] == (7, len(features))
    assert len(X) == len(posiciones) == len(fechas) == len(finales)
    assert (pd.Timestamp(fechas[0]) - pd.Timestamp(df.date.iloc[0])).days == 7
    assert (pd.Timestamp(finales[0]) - pd.Timestamp(fechas[0])).days == 6


def test_particion_es_cronologica_con_huecos_de_14_dias():
    fechas = pd.date_range("2000-01-01", periods=300, freq="D").to_numpy()
    split = particion_cronologica(fechas, hueco_dias=14)
    assert split.train[-1] < split.validacion[0] < split.prueba[0]
    assert len(split.descartes_huecos) == 28
    assert (pd.Timestamp(fechas[split.validacion[0]]) - pd.Timestamp(fechas[split.train[-1]])).days >= 15
    assert (pd.Timestamp(fechas[split.prueba[0]]) - pd.Timestamp(fechas[split.validacion[-1]])).days >= 15


def test_fechas_faltantes_no_se_convierten_en_ventanas_contiguas():
    df = _datos(180).drop(index=60).reset_index(drop=True)
    X, posiciones, fechas, finales, _ = construir_ventanas(df)
    assert len(X) < 180 - 7 - 7 + 1
    assert np.all(np.diff(fechas).astype("timedelta64[D]").astype(int) >= 1)
