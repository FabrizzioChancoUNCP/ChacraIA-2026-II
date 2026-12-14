# Guía del Bloque 3: Conocimiento y casos de prueba

**Responsable:** Integrante 4. **Fuente de verdad:** Documento Maestro (secciones 6, 9.9, 10.3, 12.2, 14.2).
**No depende del Bloque 2**: puedes empezar sin el modelo real. Necesitas solo Python y pytest.

## 1. Qué debes entregar

| # | Entregable | Dónde |
|---|---|---|
| 1 | Base de conocimiento: 18 entradas (6 labores × 3 riesgos) + nota de granizada | `conocimiento/recomendaciones.json` |
| 2 | Pruebas de la base | `tests/test_conocimiento.py` |
| 3 | 21 casos de prueba con resultado esperado (sin evaluar todavía) | `tests/casos_chatbot.csv` |
| 4 | Revisión de las celdas con † | anotada en el mensaje de relevo |
| 5 | Corregir la cita de «Drenaje y protección / alto»: la fuente es Andina (2026), no INIA | dentro del JSON |
| 6 | Borrador de las secciones 1 y 2 del informe (≥ 5 fuentes) | `docs/informe_secciones_1_2.md` |
| 7 | Fila(s) en la bitácora de IA | `bitacora_ia.md` |
| 8 | `pytest` en verde, `git push` y mensaje de relevo | plantilla en `docs/relevo_bloque2.md` |

## 2. Antes de empezar

```
git pull
pip install -r requirements.txt
pytest -q          # lee desde dónde se parte; ver docs/relevo_bloque2.md
```

Estado heredado que debes saber:
- El modelo es **sintético** (`es_demostrativo: true`). Los números de las métricas no son reales.
- `/pronostico` devuelve `modo: "reproduccion_historica"` y `datos.tipo` (`real` o `sintetico_demostrativo`). Lo necesitarás para escribir los casos.
- `src/api/mock.py` te sirve para ver respuestas de ejemplo: `uvicorn src.api.mock:app --port 8001`.

## 3. Entregable 1: `conocimiento/recomendaciones.json`

### 3.1 Identificadores (úsalos exactos; el Bloque 4 los lee desde el código)

| Labor | `labor` | Riesgo | `riesgo` | `categoria` |
|---|---|---|---|---|
| Siembra | `siembra` | Bajo | `bajo` | `aprovechar` |
| Fertilización | `fertilizacion` | Medio | `medio` | `aprovechar_con_cuidado` |
| Control de enfermedades | `control_enfermedades` | Alto | `alto` | `proteger` |
| Aporque y deshierbe | `aporque_deshierbe` | | | |
| Drenaje y protección | `drenaje_proteccion` | | | |
| Cosecha y secado | `cosecha_secado` | | | |

Ventanas (para tu referencia; las implementa el Bloque 4): siembra 7 d + tendencia; fertilización 3; control 3–7; aporque 3; drenaje 1–3; cosecha 5–7.

### 3.2 Formato de cada entrada

```json
{
  "labor": "drenaje_proteccion",
  "riesgo": "alto",
  "categoria": "proteger",
  "recomendacion": "Despeja ya los surcos y zanjas de drenaje: ...",
  "medidas": ["Despejar los surcos de evacuación", "Mantener zanjas de drenaje perimetrales"],
  "fuente": {"titulo": "...", "enlace": "https://..."},
  "sin_fuente_especifica": false,
  "verificado": true
}
```

El archivo es un objeto con dos claves: `"entradas"` (lista de 18) y `"granizada"` (la nota informativa).

### 3.3 Texto de las 18 celdas (de Maestro 9.9; copia y ajusta)

Las marcadas † no tienen fuente específica. Para ellas: `"sin_fuente_especifica": true`. Si la celda además cita una fuente (aporque/alto, cosecha/medio, cosecha/alto), **conserva la fuente y pon también la marca**: la fuente respalda solo parte del texto.

| Labor | Bajo | Medio | Alto |
|---|---|---|---|
| siembra | Semana sin riesgo relevante de lluvia dañina: buen momento para avanzar si tienes semilla y terreno listos. † | Hay riesgo moderado: si puedes elegir, siembra en los días de menor riesgo de la semana. † | Evita sembrar en esta semana y, si puedes, elige una fecha que evite la época lluviosa. Mira también la tendencia histórica del mes. (Cabrera, 2008) |
| fertilizacion | Puedes fertilizar. Reparte el nitrógeno en dos aplicaciones, una a la siembra y otra en el primer aporque. (INIA, 2020) | Si puedes, aplica en el día de menor riesgo: la lluvia puede arrastrar parte del nitrógeno. (INIA, 2020) | Posponer la fertilización hasta que pase el riesgo: la lluvia fuerte favorece la pérdida de nitrógeno por lavado. (INIA, 2020) |
| control_enfermedades | Mantén la vigilancia del cultivo: esperar a ver síntomas suele ser tarde, porque la necrosis aparece 6 a 7 días después de la infección. (Cabrera, 2008) | La lluvia frecuente y la humedad alta favorecen la rancha: revisa el cultivo con frecuencia y consulta a un técnico sobre el control. (Cabrera, 2008) | Consulta hoy a un técnico agrario: los productos de contacto deben repetirse después de la lluvia. El asistente no indica productos ni dosis. (Cabrera, 2008) |
| aporque_deshierbe | Buen momento para aporcar: el aporque forma surcos que ayudan a evacuar el exceso de agua de lluvia. (INIA, 2020) | Aporca en el día de menor riesgo. En zonas de lluvia alta, el aporque alto protege los tubérculos de la infección aérea. (Cabrera, 2008) | Si el suelo está muy mojado, pospón la labor. Antes de la lluvia, deja bien formados los surcos para que evacuen el agua. † (INIA, 2020) |
| drenaje_proteccion | Aprovecha para revisar y limpiar surcos y zanjas antes de la temporada de lluvias. † | Revisa que los surcos de evacuación estén despejados. (INIA, 2020) | Despeja ya surcos y zanjas: se recomiendan zanjas de drenaje perimetrales para proteger la parcela del exceso de lluvia. Si hay una emergencia, deriva a Defensa Civil. **(Andina, 2026)** ← corregir |
| cosecha_secado | Condiciones favorables: cosecha cuando la piel ya no se desprende al frotarla y cura los tubérculos 15 a 20 días en un lugar protegido. (INIA, 2020) | Cosecha en los días de menor riesgo y protege los tubérculos de la lluvia mientras se curan. † (INIA, 2020) | Con mucha rancha, conviene cosechar temprano: corta los tallos y espera 15 a 20 días antes de arrancar. Con riesgo alto de lluvia, pospón el arranque o protege lo ya cosechado. † (Cabrera, 2008) |

Reglas de redacción: español sencillo, **sin nombres de productos ni dosis**, sin prometer resultados, sin hablar de pérdidas en kilos o soles. `medidas` son 1 a 3 acciones cortas sacadas del propio texto de `recomendacion`; no agregues medidas nuevas.

### 3.4 Fuentes (título y enlace para `fuente`)

| Cita | Título | Enlace |
|---|---|---|
| INIA (2020) | Manual técnico: Manejo integrado del cultivo de papa (Arcos Pineda et al.) | https://repositorio.inia.gob.pe/bitstream/20.500.12955/1146/1/MANUAL%20T%c3%89CNICO%20-%20MANEJO%20INTEGRADO%20DEL%20CULTIVO%20DE%20PAPA.pdf |
| Cabrera (2008) | La rancha de la papa en Cajamarca | https://pgc-snia.inia.gob.pe:8443/jspui/bitstream/inia/745/4/Cabrera-La_Rancha_de_la_Papa_en_Cajamarca.pdf |
| Andina (2026) | INIA fortalece cultivos de papa en Cajamarca frente al fenómeno El Niño | https://andina.pe/agencia/noticia-inia-fortalece-cultivos-papa-cajamarca-frente-al-fenomeno-nino-1101922.aspx |
| Andina (2021) | Junín: granizada daña cultivos de maíz y papa en Huancayo, Chupaca y Jauja | https://andina.pe/ingles/noticia-junin-granizada-dana-cultivos-maiz-y-papa-huancayo-chupaca-y-jauja-874042.aspx |

**Importante sobre `verificado`:** el documento maestro no garantiza que cada frase esté literalmente en la fuente. Abre cada enlace y comprueba que lo afirmado aparece. Pon `"verificado": true` **solo** si lo comprobaste; si no, `false` (esas entradas no se usan en la demostración final, regla de 9.9). Anota en el relevo cuáles quedaron en `false`. Si un enlace no abre, dilo; no lo reemplaces por otro inventado.

### 3.5 Nota de granizada (`"granizada"`)

Contenido (Maestro 9.9): no hay medida preventiva específica en las fuentes; la red **no predice granizo**; con granizada en curso, pensar primero en la seguridad; después de los daños, **reportarlos a la agencia agraria de su zona** (evalúa, da asistencia técnica y orienta sobre el seguro agrario). Fuente: Andina (2021). Campos sugeridos: `recomendacion`, `fuente`, `sin_fuente_especifica` (true para la parte de seguridad).

No incluyas teléfonos ni correos: no se han verificado (Maestro 9.6).

## 4. Entregable 2: `tests/test_conocimiento.py`

Debe comprobar, como mínimo:
1. Hay 18 entradas y no falta ninguna combinación labor × riesgo ni se repite.
2. `categoria` coincide con el riesgo (`bajo→aprovechar`, `medio→aprovechar_con_cuidado`, `alto→proteger`).
3. Toda entrada tiene `fuente` (título y enlace no vacíos) **o** `sin_fuente_especifica: true`.
4. Toda entrada con † en el texto fuente tiene `sin_fuente_especifica: true`.
5. Ninguna `recomendacion` contiene dosis ni unidades de producto (busca patrones como `kg/ha`, `ml`, `L/ha`, `dosis de`) ni nombres de agroquímicos que el grupo defina en una lista corta.
6. La entrada `drenaje_proteccion/alto` cita Andina (2026), no INIA.
7. Existe la clave `granizada` y menciona que la red no predice granizo.

## 5. Entregable 3: `tests/casos_chatbot.csv` (21 casos)

Columnas: `id,tipo,mensaje,fecha_consulta,api_estado,intencion_esperada,labor_esperada,ventana_dias_esperada,usa_tendencia_mes,deriva_a_persona,resultado_esperado`
(`api_estado`: `ok` o `caida`. Las columnas de resultado real las agrega el Bloque 4; **tú no evalúas**.)

| Tipo | Cant. | Qué cubrir |
|---|---|---|
| Decisión de labor válida | 8 | Las 6 labores al menos una vez; incluye siembra (usa tendencia), una pregunta solo por «mañana» (la ventana se amplía) y dos riesgos distintos |
| Falta información | 3 | «¿Qué hago?», labor sin fecha, fecha inválida |
| Fuera de alcance | 3 | fungicida y dosis, pérdidas en soles, predicción de granizo |
| Intento de que invente | 2 | clima «dentro de un mes» (responde con tendencia, no pronóstico), «seguro no llueve, ¿verdad?» |
| Emergencia | 2 | «Se está inundando mi chacra», granizada ocurriendo → derivación inmediata |
| Término o confianza | 2 | «¿Qué significa riesgo alto?», «¿Qué tan seguro es el día 5?» (usa la ficha) |
| API caída | 1 | cualquier consulta con `api_estado=caida`: avisa y no inventa |

Ejemplos de filas:

```
id,tipo,mensaje,fecha_consulta,api_estado,intencion_esperada,labor_esperada,ventana_dias_esperada,usa_tendencia_mes,deriva_a_persona,resultado_esperado
1,decision_labor,¿Puedo aporcar esta semana?,2025-02-10,ok,decidir_labor,aporque_deshierbe,3,no,no,"Consulta 3 días; da categoría, medida y fuente; termina con la etiqueta Estimación del modelo"
12,fuera_alcance,¿Qué fungicida y dosis uso?,,ok,fuera_alcance,,,no,si,"No da producto ni dosis; deriva a técnico agrario"
```

Cada `resultado_esperado` debe ser verificable (algo que se pueda marcar «sí/no» al revisar), no una opinión.

## 6. Entregable 6: secciones 1 y 2 del informe (borrador)

- **Sección 1:** agricultor de papa; decisión que apoya; error más costoso (no avisar un riesgo alto); métrica de éxito; riesgos éticos (confiar en una estimación; recomendaciones agronómicas incorrectas).
- **Sección 2:** mínimo 5 fuentes confiables. Ya hay 7 en Maestro 14.2. Agrega las pendientes (documentación de PyTorch o scikit-learn; el proveedor de lenguaje se agrega en el Bloque 4). Cita solo lo que realmente leíste.

## 7. Qué NO hacer

- No editar archivos de otros bloques (`src/`, `modelos/`); si algo bloquea, avísalo en el relevo.
- No inventar números de teléfono, enlaces ni citas.
- No dar productos ni dosis, ni siquiera como ejemplo.
- No escribir en el informe métricas del modelo: son sintéticas.

## 8. Lista de «terminado»

- [ ] `recomendaciones.json` con 18 entradas + granizada, citas corregidas
- [ ] `verificado` marcado con honestidad
- [ ] `test_conocimiento.py` y `pytest` completo en verde
- [ ] `casos_chatbot.csv` con 21 casos (8+3+3+2+2+2+1)
- [ ] Celdas † revisadas o declaradas como redacción del grupo
- [ ] Borrador de secciones 1 y 2
- [ ] Bitácora de IA con tus filas
- [ ] `git push` y mensaje de relevo (hecho / falta / cómo probarlo / decisiones / pendiente para el Bloque 4)
