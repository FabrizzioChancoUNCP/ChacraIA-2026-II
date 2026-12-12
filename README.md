# ChacraIA — Bloque 2: Datos y red neuronal

Implementación del componente de datos y MLP para estimar un **índice de riesgo de daño por lluvia** en el cultivo de papa, en Huancayo. El modelo devuelve una clase por día para hoy y los seis días siguientes: `bajo`, `medio` o `alto`.

> **Estado de este ZIP:** la estructura inicial recibida tenía los archivos del proyecto vacíos y el entorno de ejecución no tenía conexión para descargar Open-Meteo o NASA POWER. Por eso se incluye un modelo entrenado con datos sintéticos solo para comprobar el pipeline. La ficha JSON marca `es_demostrativo: true`, la API devuelve `modo: reproduccion_historica` y `datos.tipo: sintetico_demostrativo` y se advierte que no debe usarse para orientar labores agrícolas. Para un resultado válido, descargue la serie real y vuelva a entrenar.

## 1. Entorno

Python 3.11 o 3.12 recomendado.

```bash
python -m venv .venv
# Windows PowerShell
.venv\Scripts\Activate.ps1
# Linux/macOS
source .venv/bin/activate

python -m pip install --upgrade pip
pip install -r requirements.txt
```

## 2. Descargar los datos reales

```bash
python -m src.modelo.descargar_datos
```

El descargador usa Open-Meteo Archive API (ERA5-Land) para Huancayo, 2000–2025. Si esa descarga falla, intenta NASA POWER. El resultado se guarda en `datos/huancayo_diario.csv` y la procedencia en `datos/metadata_descarga.json`.

## 3. Entrenar el modelo con datos reales

```bash
python -m src.modelo.entrenar --datos datos/huancayo_diario.csv --tipo-datos real
```

Se generan o sobrescriben:

- `modelos/chacraia_mlp.pt`: pesos del MLP, escalador, variables de entrada y climatología mensual de entrenamiento.
- `modelos/ficha.json`: procedencia de datos, umbrales, partición, métricas por día, comparación con líneas base y confianza.

Si Open-Meteo no entrega humedad relativa, esta variable se excluye de la entrada y la red se entrena con precipitación, temperaturas y mes (seno/coseno).

## 4. Ejecución sin conexión (solo demostración)

```bash
python -m src.modelo.generar_datos_demo
python -m src.modelo.entrenar --datos datos/huancayo_demo_sintetico.csv --tipo-datos sintetico
```

Este procedimiento reproduce el estado demostrativo incluido. **No usar sus predicciones ni sus métricas como evidencia de rendimiento meteorológico real.**

## 5. API real

```bash
uvicorn src.api.main:app --reload
```

Rutas:

- `GET http://127.0.0.1:8000/health`
- `GET http://127.0.0.1:8000/modelo`
- `GET http://127.0.0.1:8000/pronostico?fecha=2025-02-10`
- `GET http://127.0.0.1:8000/climatologia?mes=2`
- Documentación interactiva: `http://127.0.0.1:8000/docs`

El endpoint `/pronostico` necesita los siete días anteriores a la fecha consultada y devuelve siete resultados con probabilidades. El `modo` es siempre `reproduccion_historica`; el campo `datos.tipo` indica `real` o `sintetico_demostrativo` según el conjunto con que se entrenó el modelo.

La climatología es una frecuencia mensual calculada a partir del segmento de entrenamiento; **no es un pronóstico**.

## 6. Pruebas

```bash
pytest -q
```

Las pruebas verifican las formas de las ventanas, los huecos cronológicos, los límites de las etiquetas, las líneas base, la salida 7×3 del MLP y el contrato básico de la API.

## 7. Diseño metodológico implementado

- Entrada: siete días previos, con precipitación, temperaturas, humedad opcional y mes codificado con seno/coseno.
- Salida: siete días × tres clases.
- Etiquetado: intensidad diaria SENAMHI Huayao (bajo hasta 11.9 mm; medio >11.9 y ≤16.2 mm; alto >16.2 mm) y acumulación móvil de tres días. Los percentiles p90/p95 del acumulado se estiman solo con entrenamiento.
- Recalibración: si alto representa menos del 3 % de las etiquetas de entrenamiento, se usan p90/p95 de la precipitación diaria del tramo de entrenamiento, conservando la referencia SENAMHI y documentando el ajuste.
- Partición: cronológica 70/15/15, con dos huecos de 14 días descartados. No se mezclan fechas al azar.
- Normalización: el escalador se ajusta únicamente con las ventanas de entrenamiento.
- Líneas base: clase más frecuente, persistencia (riesgo de ayer repetido siete días) y climatología mensual modal de entrenamiento.
- Métricas: recall de la clase alto, F1 macro, matriz de confusión y soporte de clases para cada día de horizonte.

## 8. Limitaciones

El resultado es un índice definido por reglas y no una pérdida real en kilos o soles. El modelo no predice granizo. Los datos ERA5-Land/NASA POWER representan productos de malla y no sustituyen mediciones de la parcela. Las métricas del modelo sintético incluido no son resultados científicos ni deben extrapolarse a Huancayo.
