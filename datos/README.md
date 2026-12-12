# Datos climáticos de ChacraIA

## Archivo para el entrenamiento real

El archivo que utiliza el entrenamiento real es `huancayo_diario.csv`, generado por:

```bash
python -m src.modelo.descargar_datos
```

La fuente preferida es Open-Meteo Archive API con el modelo ERA5-Land, punto de Huancayo (aprox. -12.07, -75.21), periodo 2000-01-01 a 2025-12-31. Se solicitan precipitación diaria, temperatura máxima y mínima. La humedad relativa se obtiene promediando el valor horario `relative_humidity_2m`; si no está disponible, el modelo sigue funcionando sin esa variable.

Si Open-Meteo no responde, el script intenta NASA POWER (PRECTOTCORR, T2M_MAX, T2M_MIN y RH2M). La fuente usada y el número de filas quedan registrados en `metadata_descarga.json`.

**Importante:** ERA5-Land es un producto de reanálisis, no una estación de medición. Su resolución de malla puede suavizar los picos locales de lluvia.

## Archivo demostrativo incluido

`huancayo_demo_sintetico.csv` se incluye únicamente para poder ejecutar y probar el software sin conexión a internet. Se generó artificialmente con una semilla fija; no proviene de Open-Meteo, NASA POWER, SENAMHI ni de una estación meteorológica. No debe utilizarse para decisiones agrícolas, informes de desempeño real ni conclusiones climáticas.

Para sustituir el demostrativo por datos reales, descargue `huancayo_diario.csv` y vuelva a ejecutar el entrenamiento. El modelo y la ficha se sobrescribirán con resultados de la fuente descargada.

## Esquema del CSV

| Columna | Unidad | Obligatoria |
|---|---:|---|
| `date` | AAAA-MM-DD | Sí |
| `precipitation_mm` | mm/día | Sí |
| `temperature_max_c` | °C | Sí |
| `temperature_min_c` | °C | Sí |
| `relative_humidity_mean_pct` | % promedio diario | No |

Las fechas se ordenan, se eliminan duplicados y se descartan filas sin variables esenciales. La ventana de entrenamiento omite cualquier secuencia que no tenga 7 días previos y 7 días objetivo consecutivos.
