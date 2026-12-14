"""Genera una serie sintética para probar el software cuando no hay conexión.

ATENCIÓN: no es un registro meteorológico ni sirve para asesorar a agricultores.
Solo permite verificar el pipeline, los tests, la serialización y la API.
"""
from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
import pandas as pd

RAIZ = Path(__file__).resolve().parents[2]


def generar(ruta: Path | None = None, semilla: int = 20261212) -> pd.DataFrame:
    rng = np.random.default_rng(semilla)
    fechas = pd.date_range("2000-01-01", "2025-12-31", freq="D")
    mes = fechas.month.to_numpy()
    dia_ano = fechas.dayofyear.to_numpy()
    temporada_lluviosa = np.isin(mes, [11, 12, 1, 2, 3, 4])
    prob_lluvia = np.where(temporada_lluviosa, 0.42, 0.10)
    llueve = rng.random(len(fechas)) < prob_lluvia
    lluvia = np.zeros(len(fechas), dtype=float)
    lluvia[llueve] = rng.gamma(shape=1.45, scale=np.where(temporada_lluviosa[llueve], 4.3, 2.2))
    eventos_fuertes = llueve & (rng.random(len(fechas)) < 0.08)
    lluvia[eventos_fuertes] += rng.gamma(shape=2.0, scale=6.5, size=eventos_fuertes.sum())

    ciclo_temp = np.sin(2 * np.pi * (dia_ano - 30) / 365.25)
    tmax = 18.0 + 1.8 * ciclo_temp + rng.normal(0, 1.8, len(fechas))
    tmin = 5.0 + 1.2 * ciclo_temp + rng.normal(0, 1.6, len(fechas))
    humedad = 48 + 28 * (lluvia > 0) + 0.45 * lluvia + rng.normal(0, 8, len(fechas))
    humedad = np.clip(humedad, 20, 100)

    df = pd.DataFrame({
        "date": fechas.strftime("%Y-%m-%d"),
        "precipitation_mm": np.round(lluvia, 3),
        "temperature_max_c": np.round(tmax, 2),
        "temperature_min_c": np.round(tmin, 2),
        "relative_humidity_mean_pct": np.round(humedad, 2),
    })
    if ruta is None:
        ruta = RAIZ / "datos" / "huancayo_demo_sintetico.csv"
    ruta.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(ruta, index=False)
    return df


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--salida", type=Path, default=RAIZ / "datos" / "huancayo_demo_sintetico.csv")
    parser.add_argument("--semilla", type=int, default=20261212)
    args = parser.parse_args()
    df = generar(args.salida, args.semilla)
    print(f"Serie DEMOSTRATIVA sintética creada: {len(df):,} filas en {args.salida}")
    print("No usar como clima observado ni para decisiones agrícolas.")


if __name__ == "__main__":
    main()
