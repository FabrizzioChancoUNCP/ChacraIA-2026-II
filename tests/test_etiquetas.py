import numpy as np
import pandas as pd

from src.modelo.etiquetas import UmbralesRiesgo, estimar_umbrales, etiquetar_serie


def test_umbrales_de_intensidad_senamhi():
    lluvia = pd.Series([11.9, 12.0, 16.2, 16.3])
    resultado = etiquetar_serie(lluvia, UmbralesRiesgo(), aplicar_acumulado=False)
    assert resultado.tolist() == [0, 1, 1, 2]


def test_acumulado_eleva_riesgo_a_medio_y_alto():
    lluvia = pd.Series([2.0, 2.0, 4.0, 4.0, 4.0])
    umbrales = UmbralesRiesgo(acumulado_3d_p90_mm=8.0, acumulado_3d_p95_mm=9.5)
    resultado = etiquetar_serie(lluvia, umbrales)
    assert resultado.iloc[2] == 1
    assert resultado.iloc[3] == 2


def test_percentiles_solo_se_estiman_hasta_fin_de_entrenamiento():
    fechas = pd.date_range("2000-01-01", periods=100, freq="D")
    lluvia = np.linspace(0.1, 10.0, 100)
    df = pd.DataFrame({"date": fechas, "precipitation_mm": lluvia})
    fin = fechas[69]
    umbral = estimar_umbrales(df, fin)
    solo_train = df.loc[df.date <= fin, "precipitation_mm"]
    acumulado = solo_train.rolling(3, min_periods=3).sum().dropna()
    assert np.isclose(umbral.acumulado_3d_p90_mm, np.quantile(acumulado, 0.90))
    assert np.isclose(umbral.acumulado_3d_p95_mm, np.quantile(acumulado, 0.95))
