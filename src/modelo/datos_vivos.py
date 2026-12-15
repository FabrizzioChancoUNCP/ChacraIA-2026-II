"""Datos recientes en vivo (Open-Meteo) para consultas posteriores al CSV guardado.

El CSV de entrenamiento termina en 2025-12-31. Para consultar «hoy» (o una fecha posterior) el modelo
necesita igual los 7 días anteriores a la fecha: este módulo los pide a Open-Meteo.

- Días con más de ~6 días de antigüedad: API de archivo (ERA5), la misma fuente del entrenamiento.
- Días recientes (y los de la semana próxima): API de pronóstico, que NO es ERA5. Hay un pequeño desajuste
  de fuente que se declara en el informe, y para fechas futuras la entrada contiene valores pronosticados.
Sin clave (uso no comercial). Si no hay internet, se lanza `DatosVivosNoDisponibles` y la API responde 503.
"""
from __future__ import annotations

import time
from datetime import date, datetime, timedelta, timezone

import pandas as pd
import requests

LATITUD, LONGITUD = -12.07, -75.21
ZONA_LIMA = timezone(timedelta(hours=-5))      # Lima no tiene horario de verano
MAX_DIAS_FUTURO = 7                            # más allá no se consulta: la confianza ya es baja
RETRASO_ARCHIVO_DIAS = 6                       # ERA5 se publica con ~5 días de retraso
TTL_SEGUNDOS = 1800                            # la interfaz repite la consulta en cada interacción
TIMEOUT = 20

URL_ARCHIVO = "https://archive-api.open-meteo.com/v1/archive"
URL_PRONOSTICO = "https://api.open-meteo.com/v1/forecast"
DIARIAS = "precipitation_sum,temperature_2m_max,temperature_2m_min"
COLUMNAS = ["date", "precipitation_mm", "temperature_max_c", "temperature_min_c", "relative_humidity_mean_pct"]

_CACHE: dict[tuple, tuple[float, pd.DataFrame]] = {}


class DatosVivosNoDisponibles(Exception):
    """No se pudieron obtener los días recientes (sin internet, servicio caído o datos incompletos)."""


def hoy() -> date:
    return datetime.now(ZONA_LIMA).date()


def _parsear(payload: dict, inicio: date, fin: date) -> pd.DataFrame:
    daily = payload.get("daily") or {}
    if not daily.get("time"):
        raise DatosVivosNoDisponibles("Open-Meteo no devolvió datos diarios")
    df = pd.DataFrame({
        "date": pd.to_datetime(daily["time"]),
        "precipitation_mm": daily.get("precipitation_sum"),
        "temperature_max_c": daily.get("temperature_2m_max"),
        "temperature_min_c": daily.get("temperature_2m_min"),
    })
    hourly = payload.get("hourly") or {}
    if hourly.get("time") and hourly.get("relative_humidity_2m"):
        hr = pd.DataFrame({"date": pd.to_datetime([t[:10] for t in hourly["time"]]),
                           "h": hourly["relative_humidity_2m"]})
        hum = hr.groupby("date", as_index=False)["h"].mean().rename(columns={"h": "relative_humidity_mean_pct"})
        df = df.merge(hum, on="date", how="left")
    else:
        df["relative_humidity_mean_pct"] = float("nan")
    df = df[(df["date"] >= pd.Timestamp(inicio)) & (df["date"] <= pd.Timestamp(fin))]
    return df[COLUMNAS].reset_index(drop=True)


def _pedir(url: str, params: dict) -> dict:
    try:
        r = requests.get(url, params=params, timeout=TIMEOUT)
        if r.status_code != 200:
            raise DatosVivosNoDisponibles(f"Open-Meteo respondió {r.status_code}")
        return r.json()
    except (requests.RequestException, ValueError) as exc:
        raise DatosVivosNoDisponibles(f"Sin conexión con Open-Meteo ({exc.__class__.__name__})") from exc


def _archivo(inicio: date, fin: date) -> pd.DataFrame:
    p = {"latitude": LATITUD, "longitude": LONGITUD, "start_date": inicio.isoformat(), "end_date": fin.isoformat(),
         "daily": DIARIAS, "hourly": "relative_humidity_2m", "models": "era5", "timezone": "America/Lima"}
    return _parsear(_pedir(URL_ARCHIVO, p), inicio, fin)


def _pronostico(inicio: date, fin: date, hoy_: date) -> pd.DataFrame:
    p = {"latitude": LATITUD, "longitude": LONGITUD, "daily": DIARIAS, "hourly": "relative_humidity_2m",
         "past_days": min(92, max(0, (hoy_ - inicio).days)),
         "forecast_days": min(16, max(1, (fin - hoy_).days + 1)), "timezone": "America/Lima"}
    return _parsear(_pedir(URL_PRONOSTICO, p), inicio, fin)


def _completo(df: pd.DataFrame, inicio: date, fin: date) -> bool:
    esenciales = ["precipitation_mm", "temperature_max_c", "temperature_min_c"]
    return len(df) == (fin - inicio).days + 1 and not df[esenciales].isna().any().any()


def _archivo_o_pronostico(inicio: date, fin: date, hoy_: date) -> pd.DataFrame:
    """ERA5 de los últimos días a veces aún no está publicado o viene con vacíos: se completa con la API de pronóstico."""
    try:
        df = _archivo(inicio, fin)
        if _completo(df, inicio, fin):
            return df
    except DatosVivosNoDisponibles:
        pass
    if (hoy_ - inicio).days <= 92:
        return _pronostico(inicio, fin, hoy_)
    raise DatosVivosNoDisponibles("ERA5 no devolvió datos completos para esos días")


def descargar_ventana(inicio: date, fin: date) -> pd.DataFrame:
    """Días [inicio, fin] con las columnas del CSV de entrenamiento. Exige que no falte ningún día de lluvia o temperatura."""
    if inicio > fin:
        raise ValueError("inicio no puede ser posterior a fin")
    clave = (inicio, fin)
    en_cache = _CACHE.get(clave)
    if en_cache and time.monotonic() - en_cache[0] < TTL_SEGUNDOS:
        return en_cache[1].copy()

    h = hoy()
    limite = h - timedelta(days=RETRASO_ARCHIVO_DIAS)
    partes = []
    if inicio <= limite:
        partes.append(_archivo_o_pronostico(inicio, min(fin, limite), h))
    if fin > limite:
        partes.append(_pronostico(max(inicio, limite + timedelta(days=1)), fin, h))
    df = pd.concat(partes, ignore_index=True).drop_duplicates("date").sort_values("date").reset_index(drop=True)

    esperados = (fin - inicio).days + 1
    esenciales = ["precipitation_mm", "temperature_max_c", "temperature_min_c"]
    if len(df) != esperados or df[esenciales].isna().any().any():
        pedidos = {d.date() for d in pd.date_range(inicio, fin)}
        sin_fila = sorted(d.isoformat() for d in pedidos - {pd.Timestamp(x).date() for x in df["date"]})
        con_nulos = df.loc[df[esenciales].isna().any(axis=1), "date"].dt.date.astype(str).tolist()
        raise DatosVivosNoDisponibles(
            f"Open-Meteo devolvió datos incompletos: sin fila {sin_fila or 'ninguno'}; con valores vacíos {con_nulos or 'ninguno'}")
    df["precipitation_mm"] = df["precipitation_mm"].clip(lower=0)
    _CACHE[clave] = (time.monotonic(), df)
    return df.copy()
