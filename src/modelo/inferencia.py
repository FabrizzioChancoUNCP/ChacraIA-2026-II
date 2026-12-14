"""Interfaz estable del Bloque 2: modelo -> API.

Contrato documentado en Documento Maestro ChacraIA, sección 12.3.
"""
from __future__ import annotations

import json
from datetime import date, datetime, timedelta
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
import torch

from . import datos_vivos
from .datos import COLUMNA_HUMEDAD, cargar_datos, agregar_variables_calendario
from .etiquetas import CLASES
from .predecir import MLPPronosticador

RAIZ = Path(__file__).resolve().parents[2]
RUTA_MODELO = RAIZ / "modelos" / "chacraia_mlp.pt"
RUTA_FICHA = RAIZ / "modelos" / "ficha.json"
_CACHE: dict[str, Any] = {}


def _resolver_ruta(valor: str | Path) -> Path:
    ruta = Path(valor)
    if ruta.is_absolute():
        return ruta
    return RAIZ / ruta


def _limpiar_cache() -> None:
    """Útil para pruebas o cuando se reemplaza el archivo del modelo."""
    _CACHE.clear()


def cargar_modelo() -> None:
    """Carga modelo, escalador y datos climáticos guardados en modelos/."""
    if _CACHE.get("cargado"):
        return None
    if not RUTA_MODELO.exists():
        raise FileNotFoundError(f"No se encontró el modelo guardado: {RUTA_MODELO}")
    if not RUTA_FICHA.exists():
        raise FileNotFoundError(f"No se encontró la ficha del modelo: {RUTA_FICHA}")
    ficha_data = json.loads(RUTA_FICHA.read_text(encoding="utf-8"))
    checkpoint = torch.load(RUTA_MODELO, map_location="cpu", weights_only=True)
    modelo = MLPPronosticador(
        input_dim=int(checkpoint["input_dim"]),
        horizonte=int(checkpoint.get("horizon", 7)),
        n_clases=int(checkpoint.get("n_classes", 3)),
    )
    modelo.load_state_dict(checkpoint["state_dict"])
    modelo.eval()

    archivo_datos = checkpoint.get("dataset_path") or ficha_data.get("datos", {}).get("archivo")
    if not archivo_datos:
        raise FileNotFoundError("La ficha/checkpoint no indica el archivo de datos utilizado")
    ruta_datos = _resolver_ruta(archivo_datos)
    df, _ = cargar_datos(ruta_datos)
    df["date"] = pd.to_datetime(df["date"]).dt.normalize()

    _CACHE.update({
        "cargado": True,
        "modelo": modelo,
        "checkpoint": checkpoint,
        "ficha": ficha_data,
        "datos": df,
        "ruta_datos": ruta_datos,
        "feature_columns": list(checkpoint["feature_columns"]),
        "scaler_mean": checkpoint["scaler_mean"].cpu().numpy().astype(np.float32),
        "scaler_scale": checkpoint["scaler_scale"].cpu().numpy().astype(np.float32),
    })
    return None


def ficha() -> dict:
    """Devuelve el JSON de confianza y métricas del modelo."""
    if not RUTA_FICHA.exists():
        raise FileNotFoundError(f"No se encontró la ficha del modelo: {RUTA_FICHA}")
    return json.loads(RUTA_FICHA.read_text(encoding="utf-8"))


def _ventana(fecha: date) -> tuple[pd.DataFrame, dict]:
    """Los 7 días anteriores a `fecha`: del CSV guardado y, si faltan, de Open-Meteo (datos en vivo)."""
    df = _CACHE["datos"]
    inicio = pd.Timestamp(fecha) - pd.Timedelta(days=7)
    fin = pd.Timestamp(fecha) - pd.Timedelta(days=1)
    guardados = df.loc[(df["date"] >= inicio) & (df["date"] <= fin)]
    info = {"modo": "reproduccion_historica", "fuente_ventana": "csv_guardado", "humedad_imputada": False}
    if len(guardados) == 7:
        return guardados.copy(), info

    ultimo = df["date"].max()
    if fin <= ultimo or inicio < df["date"].min():       # hueco dentro de lo guardado o fecha anterior al inicio
        raise ValueError(
            f"No hay 7 días consecutivos de datos antes de {fecha.isoformat()}; "
            "se necesitan datos desde la fecha de consulta menos 7 días hasta ayer.")
    hoy = datos_vivos.hoy()
    if fecha > hoy + timedelta(days=datos_vivos.MAX_DIAS_FUTURO):
        raise ValueError(
            f"Solo se puede consultar hasta {datos_vivos.MAX_DIAS_FUTURO} días después de hoy "
            f"({(hoy + timedelta(days=datos_vivos.MAX_DIAS_FUTURO)).isoformat()}).")

    desde = max(inicio, ultimo + pd.Timedelta(days=1))
    vivos = datos_vivos.descargar_ventana(desde.date(), fin.date())
    vivos["date"] = pd.to_datetime(vivos["date"]).dt.normalize()
    historia = pd.concat([guardados, vivos], ignore_index=True).sort_values("date").reset_index(drop=True)
    if COLUMNA_HUMEDAD in historia.columns and historia[COLUMNA_HUMEDAD].isna().any():
        historia[COLUMNA_HUMEDAD] = historia[COLUMNA_HUMEDAD].fillna(df[COLUMNA_HUMEDAD].mean())
        info["humedad_imputada"] = True                      # media del entrenamiento; se declara
    info["fuente_ventana"] = "csv_guardado+open_meteo" if len(guardados) else "open_meteo"
    info["modo"] = "prospectivo" if fecha > hoy else ("tiempo_real" if fecha == hoy else "reproduccion_historica")
    return historia, info


def _entrada_con_info(fecha: date) -> tuple[np.ndarray, dict]:
    inicio = pd.Timestamp(fecha) - pd.Timedelta(days=7)
    fin = pd.Timestamp(fecha) - pd.Timedelta(days=1)
    historia, info = _ventana(fecha)
    if len(historia) != 7:
        raise ValueError(
            f"No hay 7 días consecutivos de datos antes de {fecha.isoformat()}; "
            "se necesitan datos desde la fecha de consulta menos 7 días hasta ayer."
        )
    fechas = pd.to_datetime(historia["date"]).to_numpy(dtype="datetime64[ns]")
    esperadas = np.arange(np.datetime64(inicio), np.datetime64(fin) + np.timedelta64(1, "D"), np.timedelta64(1, "D"))
    if not np.array_equal(fechas, esperadas):
        raise ValueError(f"Hay fechas faltantes en la ventana de entrada anterior a {fecha.isoformat()}.")

    historia = agregar_variables_calendario(historia)
    columnas = _CACHE["feature_columns"]
    faltan = [c for c in columnas if c not in historia.columns]
    if faltan:
        raise ValueError(f"Los datos no contienen las variables de entrada del modelo: {faltan}")
    matriz = historia[columnas].to_numpy(dtype=np.float32)
    media = _CACHE["scaler_mean"]
    escala = _CACHE["scaler_scale"]
    if matriz.shape != (7, len(media)) or len(escala) != len(media):
        raise ValueError("La forma de las variables no coincide con el escalador guardado")
    escala = np.where(escala == 0, 1.0, escala)
    normalizada = (matriz - media) / escala
    return normalizada.reshape(1, -1).astype(np.float32), info


def _preparar_entrada(fecha: date) -> np.ndarray:
    return _entrada_con_info(fecha)[0]


def pronosticar(fecha: date) -> list[dict]:
    """Predice el riesgo de lluvia para D a D+6; D usa datos hasta D-1. (Contrato 12.3: devuelve solo los 7 días.)"""
    return pronosticar_con_info(fecha)[0]


def pronosticar_con_info(fecha: date) -> tuple[list[dict], dict]:
    """Igual que `pronosticar`, más el origen de la entrada: {modo, fuente_ventana, humedad_imputada}."""
    if isinstance(fecha, datetime):
        fecha = fecha.date()
    if not isinstance(fecha, date):
        raise ValueError("fecha debe ser un datetime.date")
    cargar_modelo()
    entrada, info = _entrada_con_info(fecha)
    tensor = torch.tensor(entrada, dtype=torch.float32)
    with torch.no_grad():
        logits = _CACHE["modelo"](tensor)
        probs = torch.softmax(logits, dim=-1).squeeze(0).cpu().numpy()
    clases = probs.argmax(axis=-1)
    salida = []
    etiquetas = ["hoy", "mañana", "pasado mañana", "día 3", "día 4", "día 5", "día 6"]
    for indice in range(7):
        fecha_dia = fecha + timedelta(days=indice)
        probabilidades = {CLASES[j]: float(probs[indice, j]) for j in range(3)}
        salida.append({
            "indice": indice,
            "etiqueta": etiquetas[indice],
            "fecha": fecha_dia.isoformat(),
            "riesgo": CLASES[int(clases[indice])],
            "probabilidades": probabilidades,
        })
    return salida, info


def climatologia(mes: int) -> dict:
    """Devuelve la frecuencia histórica mensual calculada solo en entrenamiento."""
    if not isinstance(mes, int) or not 1 <= mes <= 12:
        raise ValueError("mes debe ser un entero entre 1 y 12")
    cargar_modelo()
    climatologia_guardada = _CACHE["checkpoint"].get("climatologia")
    if not climatologia_guardada:
        raise FileNotFoundError("El modelo no contiene la climatología mensual de entrenamiento")
    frecuencia_lista = climatologia_guardada["frecuencias_por_mes"].get(str(mes))
    if frecuencia_lista is None:
        raise ValueError(f"No existe climatología para el mes {mes}")
    frecuencia = {CLASES[i]: float(frecuencia_lista[i]) for i in range(3)}
    return {
        "mes": mes,
        "periodo": _CACHE["ficha"].get("particion", {}).get("fechas", {}).get("entrenamiento", {}).get("inicio", "")[:4]
                   + "-" + _CACHE["ficha"].get("particion", {}).get("fechas", {}).get("entrenamiento", {}).get("fin", "")[:4],
        "dias_analizados": int(climatologia_guardada["dias_analizados_por_mes"].get(str(mes), 0)),
        "frecuencia": frecuencia,
        "tipo": "tendencia_historica_de_entrenamiento_no_pronostico",
    }
