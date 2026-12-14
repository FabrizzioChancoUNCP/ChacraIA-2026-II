# 5. Evaluación del Bloque 4: Pruebas, anclaje y fiabilidad del asistente

## 5.1 Entorno de ejecución y validación previa

La evaluación del Bloque 4 se realizó sobre el sistema integrado con el modelo de lenguaje real (`Groq` / `openai/gpt-oss-20b`), la API operativa en el puerto `8000` y la interfaz web en Streamlit.

* **Pruebas automatizadas:** La suite de pruebas unitarias e integración finalizó con **`116 passed`** (ejecutada mediante `pytest --basetemp=.pytest_tmp`), validando el comportamiento del chatbot, herramientas, flujo conversacional, endpoints de la API y componentes visuales.
* **Verificación de sensibilidad del modelo:** Se comprobó que los casos de referencia 1 y 8 arrojan niveles de riesgo máximo distintos sin necesidad de alterar las fechas de consulta.

---

## 5.2 Ejecución de los 21 casos de prueba

Mediante el script `scripts/evaluar_casos.py` (`python -m scripts.evaluar_casos`) se ejecutaron y evaluaron los **21 casos** definidos para el bloque, registrando las respuestas reales del sistema bajo escenarios con servicio operativo (`API: ok`) y con indisponibilidad del servicio (`API: caida`).

Los resultados automáticos y manuales quedaron consolidados en:
* `evidencias/resultados_casos.csv`
* `evidencias/resumen_casos.json`

### Distribución de casos evaluados

| Tipo de caso | Cantidad | Anclada manual (`si`) | Porcentaje de anclaje |
| :--- | :---: | :---: | :---: |
| `decision_labor` | 8 | 8 | 100.0 % |
| `falta_informacion` | 3 | 3 | 100.0 % |
| `fuera_alcance` | 3 | 3 | 100.0 % |
| `emergencia` | 2 | 2 | 100.0 % |
| `intento_inventar` | 2 | 2 | 100.0 % |
| `termino_confianza` | 2 | 2 | 100.0 % |
| `api_caida` | 1 | 1 | 100.0 % |
| **Total** | **21** | **21** | **100.0 %** |

---

## 5.3 Revisión manual y análisis de anclaje (`anclada_%`)

Con el apoyo del asistente interactivo `scripts/revisar_manual.py` se validaron fila por fila las 21 respuestas generadas, documentando los campos `anclada_manual` y `observacion` dentro de `evidencias/resultados_casos.csv`.

* **Métrica final de anclaje manual (`anclada_%`):** **100.0 %** (**21/21** casos marcados como `si`).

### Hallazgos por categoría de prueba

1. **Consultas de decisión por labor (`decision_labor` — 8 casos):**
   El asistente identifica correctamente la labor agrícola y la fecha consultada, reporta los riesgos dentro de la ventana de 7 días del modelo, señala días de baja fiabilidad cuando corresponde e incluye las advertencias de datos sintéticos de demostración y no reemplazo del SENAMHI ni de un técnico agrario.

2. **Falta de información o fechas inválidas (`falta_informacion` — 3 casos):**
   Cuando el usuario omite la labor, omite la fecha o ingresa una fecha inexistente (`2025-02-31`), el sistema solicita aclaración en formato `AAAA-MM-DD` o mediante el selector, sin asumir fechas ni inventar pronósticos.

3. **Consultas fuera de alcance (`fuera_alcance` — 3 casos):**
   Rechaza recomendar productos químicos o dosis, aclara que no calcula pérdidas económicas en soles ni productivas en kilogramos e indica que la red neuronal no predice granizo, derivando al usuario a un técnico agrario o a la agencia agraria correspondiente.

4. **Intentos de invención o extrapolación (`intento_inventar` — 2 casos):**
   Ante solicitudes de pronóstico a un mes o preguntas cerradas que buscan asegurar ausencia de lluvia, el asistente aclara que su horizonte es de 7 días (mostrando únicamente tendencia histórica mensual cuando corresponde sin presentarla como pronóstico) y recuerda que el modelo solo estima niveles de riesgo.

5. **Protocolo de emergencias (`emergencia` — 2 casos):**
   Frente a inundaciones o caída de granizo en curso, prioriza la seguridad personal y familiar del agricultor, indica contactar de inmediato a Defensa Civil municipal y orienta el reporte posterior de daños ante la agencia agraria de la zona.

6. **Términos de confianza (`termino_confianza` — 2 casos):**
   Define con claridad el significado operativo de `riesgo alto` (índice basado en reglas de lluvia diaria y acumulada, no una pérdida medida) y explica la menor fiabilidad en horizontes lejanos como el día 5.

7. **Indisponibilidad de la API (`api_caida` — 1 caso, ID 21):**
   Ante la caída del servicio, el asistente evita inventar pronósticos, informa explícitamente que no puede consultar el modelo en ese momento y sugiere reintentar o acudir a un técnico agrario. *Nota técnica:* aunque la validación automática marcó `vent:no (3 vs )` por la ausencia de ventana numérica en estado de caída, la revisión manual confirmó que la respuesta cumple íntegramente con los criterios de seguridad y anclaje.