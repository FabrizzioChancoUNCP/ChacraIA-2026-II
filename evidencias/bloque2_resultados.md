# Evidencia de ejecución — Bloque 2

**Fecha de entrenamiento:** 2026-12-12  
**Procedencia del conjunto:** sintético demostrativo (la descarga a fuentes meteorológicas no estuvo disponible en el entorno de construcción).  
**Advertencia:** ningún resultado de este archivo representa rendimiento meteorológico real ni debe usarse para decisiones agrícolas.

## Datos y partición

- Filas diarias: 9 497 (2000-01-01 a 2025-12-31).
- Variables de entrada: precipitación, temperatura máxima, temperatura mínima, humedad relativa promedio, mes seno y mes coseno.
- Ventanas: siete días previos como entrada y siete días siguientes como objetivo.
- Entrenamiento: 6 619 muestras.
- Validación: 1 418 muestras.
- Prueba: 1 419 muestras.
- Separación: dos huecos de 14 muestras (28 en total), sin mezcla aleatoria.
- Frecuencia de clase `alto` en entrenamiento: 5.79 %.
- Umbrales de acumulación (entrenamiento): p90 = 17.1498 mm y p95 = 23.8440 mm.

## Resultado de clasificación por horizonte

| Día | Recall alto | F1 macro | Confianza según regla del proyecto |
|---:|---:|---:|---|
| 0 (hoy) | 0.544 | 0.499 | Media |
| 1 | 0.353 | 0.380 | Baja |
| 2 | 0.485 | 0.338 | Media |
| 3 | 0.618 | 0.340 | Alta |
| 4 | 0.265 | 0.351 | Baja |
| 5 | 0.368 | 0.338 | Baja |
| 6 | 0.632 | 0.337 | Alta |

## Comparación de líneas base

La comparación utiliza el promedio de F1 macro de los siete días:

| Método | F1 macro promedio |
|---|---:|
| Base trivial | 0.317 |
| Persistencia | 0.422 |
| Climatología mensual | 0.317 |
| MLP | 0.369 |

En este conjunto sintético, el MLP supera a la base trivial y a la climatología, pero **no supera a persistencia**. Se conserva el resultado, sin ocultarlo. La evaluación con ERA5-Land o NASA POWER puede ser distinta y debe repetirse tras descargar los datos reales.

## Pruebas técnicas

- `pytest -q`: 14 pruebas aprobadas.
- API smoke test: `/health`, `/modelo`, `/pronostico?fecha=2025-02-10` y `/climatologia?mes=2` responden correctamente con el checkpoint demostrativo.
- Fecha inválida en `/pronostico`: HTTP 400.
- La respuesta de pronóstico contiene siete días, tres probabilidades por día y el modo `demostracion_sintetica`.


## Notas de interpretación (revisión posterior)

- **Persistencia supera al MLP (0.422 contra 0.369).** Resultado sobre datos sintéticos; se conserva. Repetir con datos reales antes de escribir conclusiones en el informe.
- **Climatología = base trivial (0.317 ambas).** No es un error: en cada mes la clase más frecuente es «bajo», así que la climatología mensual predice siempre «bajo», igual que la base trivial.
- **Contrato de la API.** `modo` es siempre `reproduccion_historica`; el origen de los datos está en `datos.tipo` (`sintetico_demostrativo` o `real`). Las líneas de arriba que citan `demostracion_sintetica` se refieren a la versión anterior.
- **Pendiente:** descarga y entrenamiento con datos reales; correr `pytest` completo con torch instalado.
