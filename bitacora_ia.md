# Bitácora de uso de IA

| Fecha | Para qué se usó | Qué se aceptó | Qué se corrigió | Cómo se verificó |
|---|---|---|---|---|
| 2026-12-12 | Bloque 2: generar código de descarga, etiquetas, partición, líneas base, MLP e `inferencia.py` | Estructura de módulos y MLP 128-64 | — | 14 pruebas pytest declaradas por el generador; **repetir en la máquina del grupo** |
| 2026-12-12 | Bloque 2: generar conjunto sintético de demostración | Solo como prueba de ejecución | Marcado `es_demostrativo` en la ficha | Revisión de `ficha.json`; **reemplazar por datos reales** |
| 2026-12-12 | Revisión del Bloque 2 contra el Documento Maestro | Lista de hallazgos | `modo` de la API vuelto al contrato; `mock.py` implementado; `src/unity/` eliminado | pytest en `test_api_mock`, `test_datos`, `test_etiquetas`, `test_baselines` (sin torch). `test_api` y `test_modelo` pendientes de correr con torch |
| | | | | |

> Quien haga cada bloque agrega sus filas aquí durante su trabajo.
