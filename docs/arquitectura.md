# Arquitectura de ChacraIA

Fuente: Documento Maestro, secciones 5.1 a 5.3 y 8.

## Componentes y flujo

```mermaid
flowchart LR
    A["Datos climaticos diarios (CSV)"] --> B["Entrenamiento (Python)"]
    B --> C[("Modelo + ficha.json")]
    C --> D["API FastAPI"]
    K[("Base de conocimiento con fuentes")] --> E
    D -->|"JSON por HTTP"| E["Chatbot: flujo + reglas"]
    E <-->|"texto"| L["Modelo de lenguaje (servicio)"]
    E --> F["Interfaz web de chat"]
    G["Agricultor"] <--> F
```

## Qué viaja entre componentes

| Origen → Destino | Qué viaja | Formato |
|---|---|---|
| Datos → Entrenamiento | Lluvia, temperaturas, humedad diarias | CSV |
| Entrenamiento → API | Modelo y ficha | `.pt` + JSON |
| API → Chatbot | Riesgo de 7 días con probabilidades; ficha; tendencia del mes | JSON por HTTP |
| Base de conocimiento → Chatbot | Medidas por labor y riesgo, con fuente | JSON |
| Chatbot → Modelo de lenguaje | Datos ya decididos por el código + instrucciones | Texto por API |

## Fallas

| Falla | Comportamiento |
|---|---|
| API apagada | El chatbot avisa y no da pronóstico |
| Modelo no encontrado | La API responde 503 |
| Fecha o mes inválidos | La API responde 400 |
| Servicio de lenguaje caído | Modo plantilla |

## Contrato de `/pronostico` (aclaración del Bloque 2)

`modo` es **siempre** `"reproduccion_historica"` (Maestro 8.2). El origen de los datos va en un campo aparte:

```json
"datos": {"tipo": "sintetico_demostrativo" | "real", "es_demostrativo": true | false}
```

Si `es_demostrativo` es `true`, el chatbot debe avisarlo además de la etiqueta «Reproducción histórica».
`src/api/mock.py` y `src/api/main.py` cumplen este mismo contrato.
