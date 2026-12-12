# Bloque 2 — Datos y red neuronal

## Alcance entregado

El Bloque 2 implementa el descargador de datos, limpieza, etiquetado, partición temporal, tres líneas base, MLP, evaluación por horizonte, serialización del modelo y el contrato `src/modelo/inferencia.py`.

## Tratamiento de los datos

El descargador consulta Open-Meteo Archive API para Huancayo (-12.07, -75.21), 2000–2025, con ERA5-Land. Se descargan precipitación diaria, temperatura máxima y mínima; la humedad relativa se obtiene como promedio de `relative_humidity_2m` horario cuando está disponible. Si falla la fuente preferida se intenta NASA POWER. La serie es de reanálisis/modelo de malla, no de una estación meteorológica local.

El conjunto de demostración que acompaña a este ZIP es sintético porque el entorno de construcción no dispuso de conexión a ninguna fuente meteorológica. Por ello, el checkpoint incluido sirve para comprobar la ejecución, pero no para asesoramiento agrícola. Al descargar los datos reales hay que volver a ejecutar el entrenamiento; `ficha.json` y el checkpoint se actualizan automáticamente.

## Etiquetas

Se asigna `bajo` hasta 11.9 mm/día, `medio` por encima de 11.9 y hasta 16.2 mm/día, y `alto` por encima de 16.2 mm/día, tomando como referencia SENAMHI Huayao. Se combina con el acumulado de tres días: `medio` desde p90 y `alto` desde p95, percentiles calculados solo con días del segmento de entrenamiento. Si la clase `alto` queda por debajo del 3 % del entrenamiento, se recalibran los cortes de intensidad con p90/p95 de la precipitación diaria del mismo segmento. La etiqueta resultante es un índice de riesgo definido por el grupo, no una medición de daño.

## Partición y prevención de fuga

Se crean muestras con siete días de entrada previos a D y siete días objetivo D…D+6. Las fechas se ordenan cronológicamente. Se reserva 70/15/15 de las muestras disponibles y se retiran 14 fechas entre entrenamiento/validación y validación/prueba. El escalador y las estadísticas de las líneas base se ajustan solo con entrenamiento.

## Modelo y evaluación

El estimador es un MLP de dos capas ocultas (128 y 64 neuronas), con salida de siete pasos y tres clases. La pérdida usa pesos inversos a la frecuencia de las clases presentes en el entrenamiento. Se aplica parada temprana según pérdida de validación.

Se comparan la clase más frecuente, persistencia y climatología mensual. La métrica principal es recall de `alto`, porque el error de no advertir un riesgo alto puede ser el más costoso. Se reportan además F1 macro, matriz de confusión y soporte por día de horizonte. La exactitud sola no es suficiente porque una clase dominante `bajo` podría ocultar que la red no detecta episodios `alto`.

## Evidencia incluida

Los resultados exactos del entrenamiento y el origen del conjunto aparecen en `modelos/ficha.json`. En esta entrega la ficha indica que el conjunto es sintético. No deben citarse esos valores como rendimiento real de ERA5-Land. La validación final con meteorología real queda pendiente de ejecutar en un entorno con acceso a Open-Meteo o NASA POWER.


## Cambios posteriores a la entrega

`/pronostico` devuelve `modo: "reproduccion_historica"` y, aparte, `datos: {"tipo", "es_demostrativo"}` para indicar si el modelo se entrenó con datos sintéticos o reales (Maestro 8.2 y 8.3). Se completaron `src/api/mock.py`, `docs/arquitectura.md`, `bitacora_ia.md` y se eliminó `src/unity/`.
