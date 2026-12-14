"""Descarga de clima diario de Huancayo: Open-Meteo ERA5-Land y plan B NASA POWER.

Uso: python -m src.modelo.descargar_datos
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import pandas as pd
import requests

LATITUD = -12.07
LONGITUD = -75.21
FECHA_INICIO = "2000-01-01"
FECHA_FIN = "2025-12-31"
DIRECTORIO_DATOS = Path(__file__).resolve().parents[2] / "datos"
ARCHIVO_SALIDA = DIRECTORIO_DATOS / "huancayo_diario.csv"


def descargar_open_meteo() -> pd.DataFrame:
    url = "https://archive-api.open-meteo.com/v1/archive"
    params = {
        "latitude": LATITUD,
        "longitude": LONGITUD,
        "start_date": FECHA_INICIO,
        "end_date": FECHA_FIN,
        "daily": "precipitation_sum,temperature_2m_max,temperature_2m_min",
        "models": "era5",
        "timezone": "America/Lima",
    }
    # Primero se solicita también humedad horaria; si no estuviera disponible,
    # se conserva el conjunto diario esencial y el modelo funciona sin humedad.
    payload = None
    try:
        respuesta = requests.get(url, params={**params, "hourly": "relative_humidity_2m"}, timeout=180)
        respuesta.raise_for_status()
        payload = respuesta.json()
    except Exception:
        respuesta = requests.get(url, params=params, timeout=180)
        respuesta.raise_for_status()
        payload = respuesta.json()
    if "daily" not in payload:
        raise RuntimeError(f"Open-Meteo no devolvió datos diarios: {payload}")
    daily = pd.DataFrame(payload["daily"]).rename(columns={
        "time": "date", "precipitation_sum": "precipitation_mm",
        "temperature_2m_max": "temperature_max_c", "temperature_2m_min": "temperature_min_c",
    })
    hourly = payload.get("hourly")
    if hourly and hourly.get("time") and hourly.get("relative_humidity_2m"):
        hr = pd.DataFrame(hourly)
        hr["date"] = pd.to_datetime(hr["time"]).dt.strftime("%Y-%m-%d")
        humedad = hr.groupby("date", as_index=False)["relative_humidity_2m"].mean().rename(
            columns={"relative_humidity_2m": "relative_humidity_mean_pct"}
        )
        daily = daily.merge(humedad, on="date", how="left")
    daily["date"] = pd.to_datetime(daily["date"]).dt.strftime("%Y-%m-%d")
    daily["source"] = "Open-Meteo ERA5"
    if daily["precipitation_mm"].notna().sum() < 1000:
        raise RuntimeError("Open-Meteo devolvió la precipitación vacía con este modelo")
    return daily


def descargar_nasa_power() -> pd.DataFrame:
    url = "https://power.larc.nasa.gov/api/temporal/daily/point"
    params = {
        "parameters": "PRECTOTCORR,T2M_MAX,T2M_MIN,RH2M",
        "community": "AG",
        "longitude": LONGITUD,
        "latitude": LATITUD,
        "start": FECHA_INICIO.replace("-", ""),
        "end": FECHA_FIN.replace("-", ""),
        "format": "JSON",
    }
    respuesta = requests.get(url, params=params, timeout=180)
    respuesta.raise_for_status()
    payload = respuesta.json()
    parametros = payload["properties"]["parameter"]
    lluvia = parametros["PRECTOTCORR"]
    fechas = sorted(lluvia.keys())
    filas = []
    for fecha in fechas:
        def valor(nombre: str):
            if nombre not in parametros:
                return None
            dato = parametros[nombre].get(fecha)
            return None if dato is None or float(dato) <= -900 else float(dato)
        filas.append({
            "date": pd.to_datetime(fecha, format="%Y%m%d").strftime("%Y-%m-%d"),
            "precipitation_mm": valor("PRECTOTCORR"),
            "temperature_max_c": valor("T2M_MAX"),
            "temperature_min_c": valor("T2M_MIN"),
            "relative_humidity_mean_pct": valor("RH2M"),
            "source": "NASA POWER",
        })
    return pd.DataFrame(filas)


def descargar(ruta_salida: Path = ARCHIVO_SALIDA, permitir_nasa: bool = True) -> tuple[pd.DataFrame, str]:
    errores = []
    try:
        datos = descargar_open_meteo()
        fuente = "Open-Meteo (ERA5)"
    except Exception as exc:
        errores.append(f"Open-Meteo: {exc}")
        if not permitir_nasa:
            raise RuntimeError("No se pudo descargar Open-Meteo. " + " | ".join(errores)) from exc
        try:
            datos = descargar_nasa_power()
            fuente = "NASA POWER"
        except Exception as exc_nasa:
            errores.append(f"NASA POWER: {exc_nasa}")
            raise RuntimeError("Fallaron las dos fuentes. " + " | ".join(errores)) from exc_nasa

    columnas = ["date", "precipitation_mm", "temperature_max_c", "temperature_min_c"]
    if "relative_humidity_mean_pct" in datos.columns:
        columnas.append("relative_humidity_mean_pct")
    datos = datos[columnas].copy()
    ruta_salida.parent.mkdir(parents=True, exist_ok=True)
    datos.to_csv(ruta_salida, index=False, float_format="%.4f")
    metadata = {
        "fuente": fuente,
        "ubicacion": {"nombre": "Huancayo", "latitud": LATITUD, "longitud": LONGITUD},
        "periodo_solicitado": f"{FECHA_INICIO} a {FECHA_FIN}",
        "archivo": ruta_salida.name,
        "filas": int(len(datos)),
        "humedad_disponible": bool("relative_humidity_mean_pct" in datos.columns and datos["relative_humidity_mean_pct"].notna().any()),
        "descarga": "diaria; la humedad relativa se promedia desde valores horarios si Open-Meteo la entrega",
        "advertencia": "ERA5-Land es reanálisis, no una estación meteorológica. NASA POWER es el plan B.",
        "errores_fuente_preferida": errores,
    }
    (ruta_salida.parent / "metadata_descarga.json").write_text(json.dumps(metadata, ensure_ascii=False, indent=2), encoding="utf-8")
    return datos, fuente


def main() -> None:
    parser = argparse.ArgumentParser(description="Descarga la serie meteorológica diaria de Huancayo")
    parser.add_argument("--salida", type=Path, default=ARCHIVO_SALIDA)
    parser.add_argument("--solo-open-meteo", action="store_true", help="No usar NASA POWER como plan B")
    args = parser.parse_args()
    datos, fuente = descargar(args.salida, permitir_nasa=not args.solo_open_meteo)
    print(f"Fuente: {fuente}")
    print(f"Filas: {len(datos):,}")
    print(f"Periodo: {datos['date'].min()} a {datos['date'].max()}")
    print(f"CSV: {args.salida}")


if __name__ == "__main__":
    main()
