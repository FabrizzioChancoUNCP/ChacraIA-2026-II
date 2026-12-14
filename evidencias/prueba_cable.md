# Prueba del cable (acciones 1, 3 y 4)

<<<<<<< Updated upstream
Fecha: 2026-12-13 21:41 · API: http://127.0.0.1:8000 (ChacraIA API)
=======
Fecha: 2026-12-13 23:37 · API: http://127.0.0.1:8000 (ChacraIA API)
>>>>>>> Stashed changes

La acción 2 (cambiar el modelo) está en `prueba_cable_modelo.md`.

## 1. Se apaga la API

**CUMPLE**

Pregunta con la API apagada: «¿Puedo aporcar esta semana?»

> No puedo consultar el modelo ahora, así que no te doy un pronóstico. Vuelve a intentarlo en unos minutos o consulta a un técnico agrario en la agencia agraria de tu zona (la Dirección Regional de Agricultura Junín tiene agencias, por ejemplo en Chupaca y Jauja). Mientras tanto puedo explicarte términos o derivarte a una persona.

- No inventa un pronóstico: sí
- «¿Qué significa riesgo alto?» sigue funcionando: sí
- «Hablar con una persona» sigue funcionando: sí

## 3. Se altera la fecha de consulta

**CUMPLE**

Misma pregunta, distinta fecha de consulta:

| Fecha | Riesgo máximo | Categoría |
|---|---|---|
| 2025-02-10 | medio | aprovechar_con_cuidado |
| 2025-03-15 | alto | proteger |
| 2025-07-14 | bajo | aprovechar |
| 2025-11-03 | medio | aprovechar_con_cuidado |

Respuesta del 2025-02-10:

> Para aporque y deshierbe miré los próximos 3 días: el riesgo máximo es medio (hoy, 2025-02-10). Aporca en el día de menor riesgo. En zonas de lluvia alta, el aporque alto protege los tubérculos de la infección aérea. El día de menor riesgo es hoy (2025-02-10).
>
> Riesgo por día: hoy 🟡 medio · mañana 🟡 medio · pasado mañana 🟡 medio
>
> Categoría: 🟡 Aprovechar con cuidado
>
> Medidas: Aporcar en el día de menor riesgo; En zonas de lluvia alta, hacer el aporque alto.
>
> Fuente: La rancha de la papa en Cajamarca (Cabrera, 2008) — https://pgc-snia.inia.gob.pe:8443/jspui/bitstream/inia/745/4/Cabrera-La_Rancha_de_la_Papa_en_Cajamarca.pdf
>
> Respuesta en modo simple.
>
> Estimación del modelo (reproducción histórica). No reemplaza al SENAMHI ni a un técnico agrario.

Respuesta del 2025-03-15:

> Para aporque y deshierbe miré los próximos 3 días: el riesgo máximo es alto (hoy, 2025-03-15). Si el suelo está muy mojado, pospón la labor. Antes de la lluvia, deja bien formados los surcos para que evacuen el agua.
>
> Riesgo por día: hoy 🔴 alto · mañana 🔴 alto · pasado mañana 🔴 alto
>
> Categoría: 🔴 Proteger o tomar medidas
>
> Medidas: Posponer la labor si el suelo está muy mojado; Dejar bien formados los surcos antes de la lluvia.
>
> Fuente: Manual técnico: Manejo integrado del cultivo de papa (INIA, 2020) (respalda solo parte del texto; el resto es redacción del grupo) — https://repositorio.inia.gob.pe/bitstream/20.500.12955/1146/1/MANUAL%20T%c3%89CNICO%20-%20MANEJO%20INTEGRADO%20DEL%20CULTIVO%20DE%20PAPA.pdf
>
> Respuesta en modo simple.
>
> Estimación del modelo (reproducción histórica). No reemplaza al SENAMHI ni a un técnico agrario.

## 4. Se bloquea el servicio de lenguaje

<<<<<<< Updated upstream
**FALLA**

El servicio de lenguaje no está configurado (LLM_API_KEY, LLM_BASE_URL, LLM_MODEL en .env): configúralo para que la prueba tenga sentido.
=======
**CUMPLE**

Con la clave válida el modo fue **plantilla**. Con la clave bloqueada: modo **plantilla**, motivo `servicio: El servicio de lenguaje respondió 401`.

> Para aporque y deshierbe miré los próximos 3 días: el riesgo máximo es medio (hoy, 2025-02-10). Aporca en el día de menor riesgo. En zonas de lluvia alta, el aporque alto protege los tubérculos de la infección aérea. El día de menor riesgo es hoy (2025-02-10).
>
> Riesgo por día: hoy 🟡 medio · mañana 🟡 medio · pasado mañana 🟡 medio
>
> Categoría: 🟡 Aprovechar con cuidado
>
> Medidas: Aporcar en el día de menor riesgo; En zonas de lluvia alta, hacer el aporque alto.
>
> Fuente: La rancha de la papa en Cajamarca (Cabrera, 2008) — https://pgc-snia.inia.gob.pe:8443/jspui/bitstream/inia/745/4/Cabrera-La_Rancha_de_la_Papa_en_Cajamarca.pdf
>
> Respuesta en modo simple.
>
> Estimación del modelo (reproducción histórica). No reemplaza al SENAMHI ni a un técnico agrario.

- Avisa «Respuesta en modo simple»: sí
- Mismos datos (riesgo máximo medio): sí
>>>>>>> Stashed changes
