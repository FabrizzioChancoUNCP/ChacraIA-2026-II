Bloque 3 terminado.

**Hecho**
- `conocimiento/recomendaciones.json`: 18 entradas (6 labores × 3 riesgos) + `granizada`. La cita de `drenaje_proteccion/alto` ahora es Andina (2026), no INIA.
- `tests/test_conocimiento.py` (19 pruebas) y `tests/test_casos_chatbot.py` (4 pruebas de forma del CSV).
- `tests/casos_chatbot.csv`: 21 casos (8+3+3+2+2+2+1), sin evaluar. Los ids siguen el orden de la tabla 10.3 (el 12 es el del fungicida).
- `docs/informe_secciones_1_2.md`: secciones 1 y 2, con 8 fuentes leídas.
- `bitacora_ia.md`: filas del Bloque 3.

**Falta o no funciona**
- **Las celdas † no fueron revisadas por un técnico ni por el docente.** Quedan declaradas como redacción del grupo (`sin_fuente_especifica: true`): `siembra/bajo`, `siembra/medio`, `drenaje_proteccion/bajo` (sin ninguna fuente), `aporque_deshierbe/alto`, `cosecha_secado/medio` y `cosecha_secado/alto` (con fuente solo para parte del texto). También `drenaje_proteccion/alto` (la frase de Defensa Civil no está en Andina 2026) y la parte de seguridad de `granizada`.
- **Teléfonos y correos** (Defensa Civil, INDECI, agencias agrarias): sin verificar y no incluidos. Tampoco abrí `gob.pe/547`.
- No anoté números de página de las citas; las frases se comprobaron leyendo cada documento.
- El borrador de las secciones 1 y 2 tiene unas 1 900 palabras. El informe completo tiene tope de 10 páginas: hay que condensarlo en el Bloque 6.

**Cómo probarlo**
```
pip install pytest
pytest -q        # 23 passed
```

**Decisiones tomadas** (cambios respecto del texto de 9.9)
1. **`verificado: true` en las 18 entradas y en la granizada.** Se leyeron completos el manual INIA (2020), Cabrera (2008) y las dos notas de Andina. Tres precisiones sobre qué significa:
   - En las 3 celdas sin ninguna fuente (`siembra/bajo`, `siembra/medio`, `drenaje/bajo`) significa «no afirman nada agronómico que necesite fuente», **no** «respaldado por una fuente». Llevan `fuente: null`. Si el grupo prefiere lo contrario, pasarlas a `false`, pero entonces esas celdas no se usarían en la demostración.
   - En `fertilizacion/medio` y `fertilizacion/alto`, INIA (2020) dice que el nitrógeno se reparte «para mitigar su pérdida por lixiviación» y habla de evitar el «lavado de nutrientes». La frase «la lluvia arrastra el nitrógeno» es una inferencia razonable, pero el manual no la escribe con la palabra lluvia.
   - La parte «evita sembrar esta semana» de `siembra/alto` y los consejos de consultar a un técnico son decisiones del grupo; la fuente respalda la relación con las condiciones de la rancha.
2. **`cosecha_secado/alto`:** Cabrera (2008) dice «dejar por un periodo de 15 a 20» **sin unidad**. Se reescribió sin la cifra («deja pasar un tiempo antes de arrancar… consulta a un técnico cuánto esperar») y quedó `verificado: true`. Si prefieren conservar «15 a 20 días» (INIA 2020 lo da, pero para el curado después de cosechar, que es otro momento), hay que poner `verificado: false` y esa entrada no se usa en la demostración.
3. **`siembra/alto`:** Cabrera habla de evadir las condiciones que favorecen la rancha (lluvias frecuentes, humedad relativa de 90 a 100 %), no de «época lluviosa». Se reescribió así.
4. **`drenaje_proteccion/medio`:** INIA (2020) respalda «el levantado de surcos favorece el drenaje», no «surcos de evacuación despejados».
5. **`drenaje_proteccion/alto`:** las zanjas de drenaje perimetrales aparecen solo en Andina (2026), que dice que el INIA **capacitó** en ellas; no dice que «recomiende». El manual INIA (2020) no las menciona.
6. **Alcance geográfico:** el manual INIA (2020) es de la Estación Illpa (Puno), y Cabrera y Andina (2026) son de Cajamarca. Solo Andina (2021) y SENAMHI (Huayao y Jauja) son del Valle del Mantaro. Quedó declarado en el informe, sección 2.1.
7. **`medidas`:** de 1 a 3 por entrada, sacadas del propio texto.
8. «Fecha por defecto = hoy» (9.3) choca con «labor sin fecha → preguntar» (9.2). En el caso 10 dejé `fecha_consulta` vacía: se espera que pregunte la fecha. El Bloque 4 debe decidir cuál manda y, si cambia, ajustar el caso 10.
9. Open-Meteo: la página «alienta» a citar (no dice «exige»); la clave solo se pide para uso comercial.

**Pendiente para el Bloque 4**
- Leer las entradas desde `conocimiento/recomendaciones.json` (claves `entradas` y `granizada`), usar solo las de `verificado: true` y manejar `fuente: null`.
- Casos 1 y 8 (febrero y julio de 2025): confirmar con la API real que dan riesgos máximos distintos; si no, cambiar las fechas.
- Caso 20: el nivel de confianza del día 5 debe salir de `modelos/ficha.json` real, no de la sintética.
- Rellenar las columnas de resultado real al evaluar (los casos no están evaluados).

**Avisos para el Bloque 2** (no edité nada de su trabajo)
- La tabla de la página de Open-Meteo marca la **precipitación como no disponible en ERA5-Land por sí solo** (con la nota de que ERA5-Land usa entradas de ERA5). En la primera descarga hay que comprobar si `models=era5_land` devuelve lluvia; si da vacíos, usar ERA5 o ERA5-Seamless y declararlo.
- La misma página lista **humedad relativa diaria** (media, máxima y mínima) entre las variables diarias adicionales. Falta confirmar el nombre exacto del parámetro; con eso se cierra el [VERIFICAR] de 7.1.
- SENAMHI no aclara si los percentiles se calculan con todos los días o solo con los lluviosos; el [VERIFICAR] de 7.3 sigue abierto.
