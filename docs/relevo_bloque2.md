Bloque 2 terminado en código; validación con datos reales PENDIENTE.

Hecho:
- descargar_datos.py (Open-Meteo ERA5-Land, plan B NASA POWER), etiquetas, partición con huecos de 14, líneas base, MLP, ficha.json, inferencia.py, API real sobre inferencia.
- Correcciones posteriores: `modo` = "reproduccion_historica" siempre + campo `datos`; mock.py implementado; src/unity eliminado; arquitectura.md y bitácora completados.

Falta o no funciona:
- El modelo incluido está entrenado con datos SINTÉTICOS (ficha: es_demostrativo=true). No citar sus métricas.
- Nunca se ejecutó la descarga real: siguen abiertos los [VERIFICAR] de Maestro 7.1 y 7.3.
- No se pudo correr test_api.py ni test_modelo.py tras las correcciones (requieren torch).

Cómo probarlo:
  pip install -r requirements.txt
  pytest -q
  uvicorn src.api.main:app   ->  /pronostico?fecha=2025-02-10
  (con internet) python -m src.modelo.descargar_datos
  python -m src.modelo.entrenar --datos datos/huancayo_diario.csv --tipo-datos real

Decisiones tomadas:
- `modo` queda fijo; el origen sintético/real va en `datos`.
- Con 5.79 % de «alto» en entrenamiento no hubo recalibración (umbral 3 %).

Pendiente para el siguiente bloque:
- Bloque 3 no depende de este; ver docs/guia_bloque3.md.
- Bloque 4 usará la API real; al reentrenar con datos reales, ajustar la ficha y el recall por día.
