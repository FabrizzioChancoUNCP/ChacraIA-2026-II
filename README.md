# ChacraIA

Asistente de riesgo por lluvias para el cultivo de papa en el Valle del Mantaro (red neuronal + chatbot).
Un agricultor pregunta en un chat («¿Puedo aporcar esta semana?»); el chatbot consulta una API que ejecuta una
red neuronal (MLP) y responde con el riesgo de lluvia (bajo, medio o alto) de los próximos 7 días, la ventana que
corresponde a cada labor y medidas con fuente. **El código decide; el modelo de lenguaje solo redacta.**

> El riesgo es un índice definido por reglas, no una pérdida medida. `/pronostico` es una **reproducción histórica**,
> no un pronóstico del futuro. El modelo no predice granizo.

## Requisitos
- Python 3.12 o superior
- Internet solo para descargar los datos y para el servicio de lenguaje (sin él, el chatbot funciona en modo simple)

## 1. Instalación

**Windows (PowerShell)**

    python -m venv .venv
    .venv\Scripts\Activate.ps1
    pip install -r requirements.txt

Si PowerShell bloquea la activación: `Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass`

**Linux / macOS**

    python3 -m venv .venv
    source .venv/bin/activate
    pip install -r requirements.txt

## 2. Clave del servicio de lenguaje
Copiar `.env.example` como `.env` y completar `LLM_API_KEY` (y, si se cambia de proveedor, `LLM_BASE_URL` y `LLM_MODEL`).
**Nunca subir `.env` al repositorio.** Sin las tres variables el chatbot responde en modo plantilla («Respuesta en modo simple»).

## 3. Datos y entrenamiento
El repositorio puede traer un modelo **demostrativo** entrenado con datos sintéticos (`es_demostrativo: true` en
`modelos/ficha.json`). Para el modelo real:

    python -m src.modelo.descargar_datos
    python -m src.modelo.entrenar --datos datos/huancayo_diario.csv --tipo-datos real

Revisar `datos/metadata_descarga.json` (fuente y filas) y que la ficha ya no diga `es_demostrativo: true`.
Más detalle en `datos/README.md` y `docs/bloque2_red_neuronal.md`.

## 4. API real

    uvicorn src.api.main:app --port 8000

Documentación interactiva: http://127.0.0.1:8000/docs

| Endpoint | Para qué sirve |
|---|---|
| `GET /health` | Indica si la API y el modelo están disponibles |
| `GET /modelo` | Ficha del modelo (métricas y confianza por día) |
| `GET /pronostico?fecha=AAAA-MM-DD` | Riesgo de 7 días (reproducción histórica) |
| `GET /climatologia?mes=M` | Frecuencia histórica de cada nivel de riesgo en ese mes (no es pronóstico) |

Errores: 400 (fecha o mes inválidos, o sin datos suficientes) y 503 (modelo no disponible).

### API simulada (solo desarrollo y pruebas)

    uvicorn src.api.mock:app --port 8001

Datos inventados con el mismo contrato. **No se usa en la entrega.** Se usa otro puerto para no confundirla con la real;
para que el chatbot la use: `CHACRAIA_API_URL=http://127.0.0.1:8001`.
Comprobar cuál corre: `http://127.0.0.1:8000/openapi.json` muestra «ChacraIA API» (real) o «ChacraIA API (MOCK)».

## 5. Interfaz de chat (con la API real levantada)

    streamlit run src/interfaz/app.py

## 6. Pruebas

    pytest -q

En Windows, si falla por permisos de la carpeta temporal: `pytest -q --basetemp=.pytest_tmp`.

### Evaluación del chatbot (21 casos) y prueba del cable (con la API real levantada)

    python -m scripts.evaluar_casos          # evidencias/resultados_casos.csv y resumen_casos.json
    python -m scripts.prueba_cable           # evidencias/prueba_cable.md (acciones 1, 3 y 4)
    python -m scripts.prueba_cable --snapshot antes
    #   cambiar el modelo (p. ej. entrenar con --semilla 7) y reiniciar la API
    python -m scripts.prueba_cable --snapshot despues
    python -m scripts.prueba_cable --comparar   # evidencias/prueba_cable_modelo.md (acción 2)

## 7. Estructura

    src/modelo/      datos, etiquetas, partición, líneas base, entrenamiento e inferencia
    src/api/         API real (main.py) y simulada (mock.py)
    src/chatbot/     flujo, reglas, herramientas (cliente de la API), llm, prompts, plantillas, conocimiento
    src/interfaz/    chat web (Streamlit)
    conocimiento/    recomendaciones.json (medidas por labor y riesgo, con fuente)
    tests/           pytest y casos_chatbot.csv
    modelos/         modelo guardado y ficha.json
    docs/            arquitectura, flujo del chatbot, guías por bloque
    evidencias/      resultados de los 21 casos y de la prueba del cable

## 8. Limitaciones
Datos de reanálisis (no de estación) para un solo punto; riesgo por reglas, no pérdida medida; reproducción histórica;
no predice granizo; no da productos ni dosis; no se hicieron pruebas con usuarios reales. Ver el informe, sección 7.
