import numpy as np
import torch

from src.modelo.predecir import MLPPronosticador


def test_mlp_entrega_siete_dias_y_tres_clases():
    modelo = MLPPronosticador(input_dim=7 * 5)
    X = torch.randn(4, 35)
    logits = modelo(X)
    probs = torch.softmax(logits, dim=-1)
    assert logits.shape == (4, 7, 3)
    assert probs.shape == (4, 7, 3)
    assert torch.allclose(probs.sum(dim=-1), torch.ones(4, 7), atol=1e-6)


def test_mlp_puede_predecir_clases_validas():
    modelo = MLPPronosticador(input_dim=28)
    pred = modelo(torch.zeros(2, 28)).argmax(dim=-1).numpy()
    assert pred.shape == (2, 7)
    assert set(np.unique(pred)).issubset({0, 1, 2})
