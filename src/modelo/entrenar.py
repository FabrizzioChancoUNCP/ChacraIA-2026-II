"""Entrena el MLP de ChacraIA y guarda modelo, escalador y ficha JSON.

Para datos reales:
  python -m src.modelo.descargar_datos
  python -m src.modelo.entrenar --datos datos/huancayo_diario.csv

Para verificar el pipeline sin conexión (solo demostración):
  python -m src.modelo.generar_datos_demo
  python -m src.modelo.entrenar --datos datos/huancayo_demo_sintetico.csv --tipo-datos sintetico
"""
from __future__ import annotations

import argparse
import json
import random
from datetime import date
from pathlib import Path

import numpy as np
import pandas as pd
import torch
from sklearn.preprocessing import StandardScaler
from torch import nn
from torch.utils.data import DataLoader, TensorDataset

from .baselines import (
    ajustar_climatologia_mensual,
    predecir_climatologia,
    predecir_persistencia,
    predecir_trivial,
)
from .datos import cargar_datos, construir_ventanas, particion_cronologica
from .evaluar import metricas_por_dia
from .etiquetas import CLASES, estimar_umbrales, etiquetar_serie
from .predecir import MLPPronosticador

RAIZ = Path(__file__).resolve().parents[2]
RUTA_MODELO = RAIZ / "modelos" / "chacraia_mlp.pt"
RUTA_FICHA = RAIZ / "modelos" / "ficha.json"


def fijar_semillas(semilla: int) -> None:
    random.seed(semilla)
    np.random.seed(semilla)
    torch.manual_seed(semilla)
    if torch.cuda.is_available():
        torch.cuda.manual_seed_all(semilla)


def _fuente_datos(ruta: Path, tipo_datos: str) -> tuple[str, str, bool]:
    if tipo_datos == "sintetico" or "demo" in ruta.stem.lower() or "sintet" in ruta.stem.lower():
        return "Datos sintéticos de demostración (generados localmente)", "sintetico_demostrativo", True
    metadatos = ruta.parent / "metadata_descarga.json"
    if metadatos.exists():
        try:
            data = json.loads(metadatos.read_text(encoding="utf-8"))
            fuente = data.get("fuente", "Open-Meteo (ERA5-Land)")
            tipo = "reanálisis meteorológico (no estación)" if "ERA5" in fuente else "producto meteorológico de rejilla (no estación)"
            return fuente, tipo, False
        except (OSError, json.JSONDecodeError):
            pass
    return "Open-Meteo (ERA5-Land) o archivo climático compatible; verificar procedencia", "datos meteorológicos de rejilla; procedencia no verificada", False


def _escalar(X: np.ndarray, scaler: StandardScaler, ajustar: bool = False) -> np.ndarray:
    n, ventana, n_features = X.shape
    plano = X.reshape(-1, n_features)
    transformado = scaler.fit_transform(plano) if ajustar else scaler.transform(plano)
    return transformado.reshape(n, ventana, n_features).reshape(n, ventana * n_features).astype(np.float32)


def _entrenar_mlp(
    X_train: np.ndarray,
    y_train: np.ndarray,
    X_val: np.ndarray,
    y_val: np.ndarray,
    max_epochs: int = 45,
    paciencia: int = 8,
    batch_size: int = 128,
) -> tuple[MLPPronosticador, dict]:
    dispositivo = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    modelo = MLPPronosticador(X_train.shape[1]).to(dispositivo)

    conteos = np.bincount(y_train.reshape(-1), minlength=3).astype(np.float32)
    pesos = np.ones(3, dtype=np.float32)
    presentes = conteos > 0
    pesos[presentes] = conteos.sum() / (3.0 * conteos[presentes])
    pesos = np.clip(pesos, 0.25, 12.0)
    criterio = nn.CrossEntropyLoss(weight=torch.tensor(pesos, dtype=torch.float32, device=dispositivo))
    optimizador = torch.optim.AdamW(modelo.parameters(), lr=0.001, weight_decay=1e-4)

    dataset = TensorDataset(
        torch.tensor(X_train, dtype=torch.float32),
        torch.tensor(y_train, dtype=torch.long),
    )
    loader = DataLoader(dataset, batch_size=batch_size, shuffle=True, drop_last=False)
    xv = torch.tensor(X_val, dtype=torch.float32, device=dispositivo)
    yv = torch.tensor(y_val, dtype=torch.long, device=dispositivo)

    mejor_loss = float("inf")
    mejor_estado = None
    mejor_epoca = 0
    epocas_sin_mejora = 0
    historial = []
    for epoca in range(1, max_epochs + 1):
        modelo.train()
        perdida_entrenamiento = []
        for xb, yb in loader:
            xb = xb.to(dispositivo)
            yb = yb.to(dispositivo)
            optimizador.zero_grad(set_to_none=True)
            logits = modelo(xb)
            loss = criterio(logits.reshape(-1, 3), yb.reshape(-1))
            loss.backward()
            nn.utils.clip_grad_norm_(modelo.parameters(), max_norm=2.0)
            optimizador.step()
            perdida_entrenamiento.append(float(loss.detach().cpu()))

        modelo.eval()
        with torch.no_grad():
            logits_val = modelo(xv)
            loss_val = float(criterio(logits_val.reshape(-1, 3), yv.reshape(-1)).cpu())
        loss_train = float(np.mean(perdida_entrenamiento))
        historial.append({"epoca": epoca, "loss_entrenamiento": loss_train, "loss_validacion": loss_val})
        if loss_val < mejor_loss - 1e-5:
            mejor_loss = loss_val
            mejor_estado = {k: v.detach().cpu().clone() for k, v in modelo.state_dict().items()}
            mejor_epoca = epoca
            epocas_sin_mejora = 0
        else:
            epocas_sin_mejora += 1
            if epocas_sin_mejora >= paciencia:
                break

    if mejor_estado is None:
        raise RuntimeError("El entrenamiento no produjo un estado de modelo válido")
    modelo.load_state_dict(mejor_estado)
    modelo.to("cpu")
    modelo.eval()
    return modelo, {
        "epocas_ejecutadas": len(historial),
        "mejor_epoca": mejor_epoca,
        "loss_validacion_minimo": mejor_loss,
        "historial": historial,
        "pesos_clase": pesos.tolist(),
        "conteos_clase_entrenamiento": conteos.astype(int).tolist(),
        "dispositivo_entrenamiento": str(dispositivo),
    }


def entrenar(
    ruta_datos: Path,
    tipo_datos: str = "auto",
    ruta_modelo: Path = RUTA_MODELO,
    ruta_ficha: Path = RUTA_FICHA,
    semilla: int = 42,
    max_epochs: int = 45,
) -> dict:
    fijar_semillas(semilla)
    df, metadata_datos = cargar_datos(ruta_datos)
    X, posiciones, fechas_inicio, fechas_fin, features = construir_ventanas(df, window=7, horizon=7)
    particion = particion_cronologica(fechas_inicio, proporcion_train=0.70, proporcion_validacion=0.15, hueco_dias=14)

    ultimo_dia_etiqueta_train = pd.Timestamp(fechas_fin[particion.train[-1]])
    umbrales = estimar_umbrales(df, ultimo_dia_etiqueta_train)
    lluvia = pd.Series(df["precipitation_mm"].to_numpy(), index=pd.to_datetime(df["date"]))
    etiquetas_diarias = etiquetar_serie(lluvia, umbrales).to_numpy(dtype=np.int64)
    Y = np.stack([etiquetas_diarias[pos:pos + 7] for pos in posiciones]).astype(np.int64)

    ix_train, ix_val, ix_test = particion.train, particion.validacion, particion.prueba
    X_train_raw, X_val_raw, X_test_raw = X[ix_train], X[ix_val], X[ix_test]
    y_train, y_val, y_test = Y[ix_train], Y[ix_val], Y[ix_test]

    # El escalador se ajusta únicamente con los datos de entrada de entrenamiento.
    scaler = StandardScaler()
    X_train = _escalar(X_train_raw, scaler, ajustar=True)
    X_val = _escalar(X_val_raw, scaler)
    X_test = _escalar(X_test_raw, scaler)

    modelo, info_entrenamiento = _entrenar_mlp(
        X_train, y_train, X_val, y_val, max_epochs=max_epochs
    )
    with torch.no_grad():
        logits = modelo(torch.tensor(X_test, dtype=torch.float32))
        probabilidades = torch.softmax(logits, dim=-1).numpy()
    pred_mlp = probabilidades.argmax(axis=-1).astype(np.int64)

    # Líneas base entrenadas/calibradas solo con el segmento train.
    y_train_flat = y_train.reshape(-1)
    pred_trivial = predecir_trivial(y_train_flat, len(ix_test), horizonte=7)
    pred_persistencia = predecir_persistencia(etiquetas_diarias, posiciones[ix_test], horizonte=7)
    meses_diarios = pd.to_datetime(df["date"]).dt.month.to_numpy()
    climatologia_modelo = ajustar_climatologia_mensual(
        etiquetas_diarias, meses_diarios, posiciones[ix_train], horizonte=7
    )
    pred_climatologia = predecir_climatologia(climatologia_modelo, fechas_inicio[ix_test], horizonte=7)

    metricas_mlp = metricas_por_dia(y_test, pred_mlp)
    metricas_trivial = metricas_por_dia(y_test, pred_trivial)
    metricas_persistencia = metricas_por_dia(y_test, pred_persistencia)
    metricas_climatologia = metricas_por_dia(y_test, pred_climatologia)

    recall_por_dia = [float(x["recall_alto"]) for x in metricas_mlp["por_dia"]]
    f1_por_dia = [float(x["f1_macro"]) for x in metricas_mlp["por_dia"]]
    confianza = ["alta" if r >= 0.60 else "media" if r >= 0.40 else "baja" for r in recall_por_dia]

    fuente, tipo_fuente, es_demo = _fuente_datos(Path(ruta_datos), tipo_datos)
    filas = len(df)
    periodo = f"{pd.to_datetime(df['date']).min().year}-{pd.to_datetime(df['date']).max().year}"
    datos_ficha = {
        "fuente": fuente,
        "tipo": tipo_fuente,
        "periodo": periodo,
        "filas": int(filas),
        "archivo": Path(ruta_datos).as_posix(),
        "incluye_humedad": "relative_humidity_mean_pct" in features,
        "variables": features,
        "faltantes_eliminados": int(metadata_datos["filas_eliminadas_por_faltantes"]),
        "fecha_inicio": metadata_datos["fecha_inicio"],
        "fecha_fin": metadata_datos["fecha_fin"],
    }
    u = umbrales.a_dict()
    ficha = {
        "nombre": "chacraia_mlp",
        "version": "0.1.0",
        "fecha_entrenamiento": date.today().isoformat(),
        "ubicacion": "Huancayo (aprox. -12.07, -75.21)",
        "datos": datos_ficha,
        "entrada": "ventana de 7 días anteriores: precipitación, temperatura máxima, temperatura mínima, humedad relativa si existe y mes codificado con seno/coseno",
        "variables_entrada": features,
        "ventana_entrada_dias": 7,
        "salida": "riesgo de daño por lluvia para 7 días (D a D+6)",
        "clases": list(CLASES),
        "umbrales": {
            "intensidad_mm_dia": {
                "bajo": f"<= {u['intensidad_medio_mm']:.4f}",
                "medio": f"> {u['intensidad_medio_mm']:.4f} y <= {u['intensidad_alto_mm']:.4f}",
                "alto": f"> {u['intensidad_alto_mm']:.4f}",
                "referencia": u["referencia_intensidad"],
                "recalibrado_por_desbalance": bool(u["recalibrado_intensidad"]),
                "p90_lluvia_diaria_entrenamiento_mm": u["intensidad_p90_train_mm"],
                "p95_lluvia_diaria_entrenamiento_mm": u["intensidad_p95_train_mm"],
                "metodo_recalibracion": u["metodo_recalibracion_intensidad"],
            },
            "acumulado_3_dias_mm": {
                "medio": ">= p90 del entrenamiento",
                "alto": ">= p95 del entrenamiento",
                "valores": [u["acumulado_3d_p90_mm"], u["acumulado_3d_p95_mm"]],
                "metodo": u["metodo_acumulado"],
            },
            "frecuencia_alto_entrenamiento": u["frecuencia_alto_train"],
        },
        "particion": {
            "metodo": "cronológica 70/15/15 con dos huecos de 14 días; sin mezcla aleatoria",
            "fechas": particion.fechas,
            "muestras": {"entrenamiento": int(len(ix_train)), "validacion": int(len(ix_val)), "prueba": int(len(ix_test)), "descartadas_en_huecos": int(len(particion.descartes_huecos))},
            "hueco_dias": 14,
        },
        "metricas_prueba": {
            "recall_alto_por_dia": recall_por_dia,
            "f1_macro_por_dia": f1_por_dia,
            "soporte_por_dia": [x["soporte"] for x in metricas_mlp["por_dia"]],
            "matriz_confusion_por_dia": [x["matriz_confusion"] for x in metricas_mlp["por_dia"]],
            "recall_alto_promedio": metricas_mlp["recall_alto_promedio"],
            "f1_macro_promedio": metricas_mlp["f1_macro_promedio"],
        },
        "comparacion_base": {
            "metrica": "F1 macro promedio de los 7 días de pronóstico",
            "trivial": metricas_trivial["f1_macro_promedio"],
            "persistencia": metricas_persistencia["f1_macro_promedio"],
            "climatologia": metricas_climatologia["f1_macro_promedio"],
            "mlp": metricas_mlp["f1_macro_promedio"],
        },
        "metricas_lineas_base_por_dia": {
            "trivial": metricas_trivial["por_dia"],
            "persistencia": metricas_persistencia["por_dia"],
            "climatologia": metricas_climatologia["por_dia"],
        },
        "confianza_por_dia": confianza,
        "entrenamiento": info_entrenamiento,
        "es_demostrativo": es_demo,
        "advertencia_datos": (
            "MODELO DEMOSTRATIVO ENTRENADO CON DATOS SINTÉTICOS. NO UTILIZAR PARA DECISIONES AGRÍCOLAS. "
            "Descargue Open-Meteo ERA5-Land o NASA POWER y vuelva a entrenar."
            if es_demo else
            "Los datos de reanálisis no son mediciones de una estación; suavizan extremos locales. El riesgo es un índice por reglas, no una pérdida medida."
        ),
        "limites": [
            "datos de reanálisis o demostrativos, no necesariamente observaciones de estación",
            "un solo punto geográfico de referencia",
            "pocos ejemplos de riesgo alto pueden limitar el recall",
            "no predice granizo",
            "el riesgo es un índice definido por reglas, no una pérdida medida",
            "la inferencia histórica requiere 7 días previos disponibles",
        ],
    }

    ruta_modelo = Path(ruta_modelo)
    ruta_ficha = Path(ruta_ficha)
    ruta_modelo.parent.mkdir(parents=True, exist_ok=True)
    ruta_ficha.parent.mkdir(parents=True, exist_ok=True)
    checkpoint = {
        "state_dict": {k: v.detach().cpu() for k, v in modelo.state_dict().items()},
        "input_dim": int(X_train.shape[1]),
        "window": 7,
        "horizon": 7,
        "n_classes": 3,
        "feature_columns": features,
        "scaler_mean": torch.tensor(scaler.mean_, dtype=torch.float32),
        "scaler_scale": torch.tensor(scaler.scale_, dtype=torch.float32),
        "climatologia": climatologia_modelo,
        "fecha_fin_entrenamiento": str(pd.Timestamp(fechas_fin[ix_train[-1]]).date()),
        "dataset_path": Path(ruta_datos).as_posix(),
        "es_demostrativo": es_demo,
    }
    torch.save(checkpoint, ruta_modelo)
    ficha["modelo_archivo"] = ruta_modelo.relative_to(RAIZ).as_posix() if ruta_modelo.is_relative_to(RAIZ) else ruta_modelo.as_posix()
    ruta_ficha.write_text(json.dumps(ficha, ensure_ascii=False, indent=2), encoding="utf-8")

    resultados = {
        "ficha": ficha,
        "modelo": str(ruta_modelo),
        "ficha_json": str(ruta_ficha),
        "metricas": {"mlp": metricas_mlp, "trivial": metricas_trivial, "persistencia": metricas_persistencia, "climatologia": metricas_climatologia},
    }
    return resultados


def main() -> None:
    parser = argparse.ArgumentParser(description="Entrena el MLP para riesgo de daño por lluvia")
    parser.add_argument("--datos", type=Path, default=RAIZ / "datos" / "huancayo_diario.csv")
    parser.add_argument("--tipo-datos", choices=["auto", "real", "sintetico"], default="auto")
    parser.add_argument("--max-epochs", type=int, default=45)
    parser.add_argument("--semilla", type=int, default=42)
    args = parser.parse_args()
    resultados = entrenar(args.datos, args.tipo_datos, semilla=args.semilla, max_epochs=args.max_epochs)
    ficha = resultados["ficha"]
    print(f"Modelo guardado: {resultados['modelo']}")
    print(f"Ficha guardada: {resultados['ficha_json']}")
    print(f"Muestras train/val/test: {ficha['particion']['muestras']}")
    print("Recall alto por día:", [round(x, 3) for x in ficha["metricas_prueba"]["recall_alto_por_dia"]])
    print("F1 macro por día:", [round(x, 3) for x in ficha["metricas_prueba"]["f1_macro_por_dia"]])
    print("Comparación F1 macro:", ficha["comparacion_base"])
    if ficha["es_demostrativo"]:
        print("ADVERTENCIA: este modelo es solo demostrativo; no usar para decisiones agrícolas.")


if __name__ == "__main__":
    main()
