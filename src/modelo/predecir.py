"""Arquitectura MLP y utilidades compartidas para entrenar e inferir."""
from __future__ import annotations

import torch
from torch import nn


class MLPPronosticador(nn.Module):
    """MLP de dos capas ocultas con salida de 7 días × 3 clases."""

    def __init__(self, input_dim: int, horizonte: int = 7, n_clases: int = 3):
        super().__init__()
        self.horizonte = int(horizonte)
        self.n_clases = int(n_clases)
        self.red = nn.Sequential(
            nn.Linear(int(input_dim), 128),
            nn.ReLU(),
            nn.Dropout(0.15),
            nn.Linear(128, 64),
            nn.ReLU(),
            nn.Dropout(0.10),
            nn.Linear(64, self.horizonte * self.n_clases),
        )

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        logits = self.red(x)
        return logits.view(-1, self.horizonte, self.n_clases)


def probabilidades(modelo: MLPPronosticador, X: torch.Tensor) -> torch.Tensor:
    modelo.eval()
    with torch.no_grad():
        return torch.softmax(modelo(X), dim=-1)
