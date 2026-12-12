import numpy as np

from src.modelo.baselines import (
    ajustar_climatologia_mensual,
    predecir_climatologia,
    predecir_persistencia,
    predecir_trivial,
)


def test_linea_base_trivial_forma():
    y_train = np.array([[0, 0, 1], [0, 1, 0], [2, 0, 0]])
    pred = predecir_trivial(y_train, n_muestras=5, horizonte=7)
    assert pred.shape == (5, 7)
    assert np.all(pred == 0)


def test_persistencia_repite_riesgo_de_ayer_siete_veces():
    etiquetas = np.array([0, 2, 1, 0, 1, 2])
    pred = predecir_persistencia(etiquetas, np.array([2, 3]), horizonte=7)
    assert pred.shape == (2, 7)
    assert np.all(pred[0] == 2)
    assert np.all(pred[1] == 1)


def test_climatologia_se_ajusta_por_mes_y_pronostica_siete_dias():
    y = np.array([0, 0, 1, 2, 2, 1, 0, 0, 1, 1, 1, 2])
    meses = np.array([1, 1, 1, 2, 2, 2, 3, 3, 3, 4, 4, 4])
    clima = ajustar_climatologia_mensual(y, meses, np.array([0, 1, 2, 3, 4, 5]), horizonte=1)
    pred = predecir_climatologia(clima, np.array([np.datetime64("2000-01-31")]), horizonte=7)
    assert pred.shape == (1, 7)
    assert len(clima["frecuencias_por_mes"]) == 12
