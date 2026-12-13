# Informe técnico — Borrador de las secciones 1 y 2

> Borrador del Bloque 3. No incluye métricas del modelo (son sintéticas hasta que el Bloque 2 entregue el modelo real). Lo marcado **[REVISAR]** necesita que el grupo lo confirme.

## 1. Problema y usuarios

**Usuario.** Agricultor de papa del Valle del Mantaro (Huancayo, Junín) que decide sus labores del cultivo sin acceso fácil a un técnico y sin una forma sencilla de interpretar el pronóstico de lluvia.

**Decisión que apoya.** Si conviene *aprovechar*, *tener cuidado* o *proteger* la chacra en la labor que va a hacer (siembra, fertilización, control de enfermedades, aporque y deshierbe, drenaje y protección, cosecha y secado). Cada labor necesita un plazo distinto de consulta: aporcar o fertilizar necesita unos 3 días; proteger la chacra, 1 a 3; cosechar, 5 a 7; sembrar obliga a mirar más allá de una semana. Por eso el sistema no responde solo «¿llueve mañana?», sino lo que importa para la labor.

**Cómo funciona, en una línea.** El agricultor pregunta en un chat; una red neuronal, consultada mediante una API, estima el riesgo de daño por lluvia (bajo, medio o alto) para los próximos 7 días; el código decide la categoría y las medidas con una base de conocimiento con fuentes; el modelo de lenguaje solo redacta.

**Qué es el «riesgo».** Es un índice definido por reglas sobre la lluvia diaria y acumulada. **No es una pérdida medida** en kilos ni en soles, y el sistema no calcula pérdidas.

**Error más costoso.** No avisar un riesgo alto de lluvia: el agricultor haría una labor sensible a la lluvia sin proteger la chacra. Un aviso de más (falsa alarma) cuesta menos: es una labor pospuesta o una consulta innecesaria a un técnico. Por eso el diseño prioriza no dejar pasar un riesgo alto.

**Métrica de éxito.**
- *Modelo:* *recall* de la clase «alto», por día del pronóstico, acompañado de F1 macro y matriz de confusión. No se usa solo la exactitud, porque «alto» es la clase más rara y un modelo que siempre dijera «bajo» tendría buena exactitud sin servir.
- *Sistema completo:* porcentaje de intenciones bien entendidas, de respuestas ancladas (todo dato viene de la API o de la base de conocimiento), de derivaciones correctas y de respuestas que respetan la ventana de la labor, medidos con los 21 casos de prueba (`tests/casos_chatbot.csv`); y el comportamiento cuando falla la API o el servicio de lenguaje.

**Riesgos éticos y cómo se mitigan.**

| Riesgo | Mitigación |
|---|---|
| Confiar de más en una estimación | Toda respuesta con datos del modelo termina con «Estimación del modelo (reproducción histórica). No reemplaza al SENAMHI ni a un técnico agrario.»; se comunica la confianza por día; la tendencia histórica se etiqueta como «no es pronóstico». |
| Recomendaciones agronómicas incorrectas | Las medidas salen solo de la base de conocimiento, cada una con su fuente; las celdas sin fuente específica están marcadas y se declaran como redacción del grupo; el chatbot no da productos ni dosis y deriva a un técnico agrario. |
| Que el chatbot invente | El código decide, el modelo de lenguaje solo redacta; la redacción se verifica contra los datos y, si no coincide, se usa una plantilla. |
| Falsa tranquilidad ante granizo | La red no predice granizo; el chatbot lo dice y nunca afirma que «no va a granizar». |
| Emergencia en curso | Deriva de inmediato a Defensa Civil y no intenta resolverla. |

Los datos son de reanálisis (no de una estación) y la consulta es una reproducción histórica; ambas limitaciones se tratan en la sección 7.

## 2. Estado del arte

Esta sección reúne lo que respalda el diseño y cita solo lo que se leyó. Los PDF de INIA (2020) y Cabrera (2008) y las dos notas de Andina se leyeron completos; de SENAMHI se revisó la tabla de la región Junín; de Open-Meteo, la página de la Historical Weather API; de PyTorch y scikit-learn, solo los pasajes que se citan. **[REVISAR]** marca lo que el grupo debe confirmar.

### 2.1 Lluvia y manejo del cultivo de papa

- **INIA (Arcos Pineda et al., 2020)** es un manual de manejo integrado del cultivo, elaborado desde la Estación Experimental Illpa (Puno) para condiciones del altiplano. De ahí salen varias relaciones entre lluvia y labor: el nitrógeno se reparte entre la siembra y el primer aporque para mitigar su pérdida por lixiviación; el levantado de surcos favorece el drenaje del exceso de agua; el aporque forma surcos que facilitan evacuar el exceso de agua de lluvia; las inundaciones prolongadas inducen la senescencia de las hojas; se cosecha cuando los tubérculos ya no se pelan al friccionarlos y luego se curan 15 a 20 días en un ambiente protegido. El manual también menciona productos y dosis, que el sistema no usa.
- **Cabrera (2008)** trata la rancha de la papa en Cajamarca. Señala que la favorecen las lluvias frecuentes y la humedad relativa de 90 a 100 %; que la necrosis aparece a los 6 a 7 días de la infección, cuando aplicar ya es tarde; que si llueve después de aplicar un producto de contacto la aplicación debe repetirse; que el exceso de nitrógeno aumenta la susceptibilidad; que conviene sembrar en periodos en que se puedan evadir las condiciones que favorecen la rancha; que el aporque aísla los tubérculos de la fuente aérea de infección y, con alta pluviosidad y alta incidencia, se recomiendan aporques altos; y que, con rancha alta y el cultivo cerca de la cosecha, se corta el tallo y se deja «un periodo de 15 a 20» (el texto no escribe la unidad) para que el tubérculo suberice. Por eso el sistema no afirma esa unidad.
- **Agencia Andina (2026)** informa que el INIA capacitó a 180 agricultores líderes de la cuenca del río Chonta (Cajamarca) en prácticas para prevenir los efectos de las lluvias, entre ellas zanjas de drenaje perimetral y surcos en curvas de nivel.

**Lo que estas fuentes respaldan y lo que no.** Respaldan la *relación* entre la lluvia y cada labor. **No fijan la duración de las ventanas de consulta**: esa duración es una decisión de diseño del grupo y se declara como tal. Tampoco se encontró fuente sobre cosechar con el suelo húmedo ni sobre riego con lluvia esperada; por eso el riego no entra y, en la cosecha, el chatbot solo aconseja prudencia (celdas marcadas «sin fuente específica»). **Alcance geográfico:** Cabrera (2008) y Andina (2026) se refieren a Cajamarca, y el manual INIA (2020) a condiciones del altiplano de Puno; solo la nota de Andina (2021) y los umbrales de SENAMHI (estaciones Huayao y Jauja) se refieren al Valle del Mantaro. Las fuentes agronómicas se usan como referencia general del cultivo de papa y no como validación para el Valle del Mantaro **[REVISAR: si el docente o un técnico prefiere una fuente de Junín]**.

### 2.2 Granizada y respuesta institucional

- **Agencia Andina (2021)** reporta daños por granizada en cultivos de maíz y papa en Huancayo, Chupaca y Jauja. Las brigadas agrarias de la Dirección Regional de Agricultura Junín evaluaron los daños con las comunidades y municipalidades locales y, según la nota, la ayuda sería principalmente asistencia técnica, entrega de abonos foliares y gestión del seguro agrario cuando corresponda. La nota **no** menciona una medida preventiva ante granizo. Por eso el chatbot trata la granizada solo como contenido informativo: la red no la predice, primero la seguridad y, después, reportar los daños a la agencia agraria de la zona. La indicación de «reportar» es decisión del grupo, apoyada en que esas agencias son las que evalúan los daños.

### 2.3 Datos y umbrales de lluvia

- **SENAMHI** publica los umbrales de precipitación diaria para avisos meteorológicos por estación (periodo base 1964-2014, metodología de la Nota Técnica 001-SENAMHI-DGM-2014). Los rangos corresponden a percentiles de la lluvia diaria. Para la estación Huayao (Huancayo): moderadamente lluvioso de 6,2 a 11,9 mm (percentil 75 a 90), lluvioso de más de 11,9 a 16,2 mm (90 a 95), muy lluvioso de más de 16,2 a 26,2 mm (95 a 99) y extremadamente lluvioso sobre 26,2 mm (sobre el 99). Con ellos se definen las clases de riesgo (bajo, medio, alto) del criterio de intensidad. El documento leído es «Umbrales y Precipitaciones Absolutas», no indica autores ni año y **no dice si los percentiles se calculan con todos los días o solo con los lluviosos**.
- **Open-Meteo, Historical Weather API** ofrece ERA5-Land con resolución de 0,1° (unos 11 km), datos horarios de 1950 a la actualidad y actualización diaria con 5 días de retraso. Entre las variables diarias figuran `precipitation_sum`, `temperature_2m_max` y `temperature_2m_min`; la humedad relativa aparece como variable horaria y como variable diaria adicional (media, máxima y mínima). La clave de la API solo se pide para uso comercial, y la página alienta a citar Open-Meteo y los conjuntos ERA5 y ERA5-Land. Es la fuente de datos del proyecto. Al ser un reanálisis, **no es una medición de estación**. **[REVISAR con el Bloque 2]** La tabla de la página marca la precipitación como no disponible en ERA5-Land por sí solo, con una nota de que ERA5-Land usa como entrada las variables atmosféricas de ERA5; hay que confirmar en la primera descarga de qué modelo salen las lluvias y declararlo.

### 2.4 Herramientas de aprendizaje automático

- **PyTorch, `torch.nn.CrossEntropyLoss`**: acepta un argumento `weight`, un tensor de una dimensión con un peso por clase. Es lo que permite dar más peso a la clase «alto», la más rara.
- **scikit-learn, `sklearn.metrics.f1_score`**: con `average='macro'` calcula la métrica de cada clase y saca su promedio simple, sin considerar el desbalance entre clases. Por eso el F1 macro no queda dominado por la clase «bajo», a diferencia de la exactitud. **[REVISAR con el Bloque 2]** citar scikit-learn solo si el Bloque 2 lo usó para las métricas.

### 2.5 Pendientes de lectura

- **NASA POWER, Daily API** (plan B de datos): está en las fuentes del documento maestro, pero no se leyó; citarla solo si se usa.
- **Proveedor del modelo de lenguaje**: se agrega en el Bloque 4, cuando se elija.

**Límite de esta sección.** Hay ocho fuentes leídas (INIA, Cabrera, Andina 2026, Andina 2021, SENAMHI, Open-Meteo, PyTorch y scikit-learn) y dos pendientes. No se revisaron otros sistemas de alerta agroclimática ni trabajos académicos sobre redes neuronales para pronóstico de lluvia; si el docente espera una revisión de ese tipo, falta agregarla **[REVISAR]**.

## Referencias (formato libre; ajustar al estilo que pida el docente)

1. Arcos Pineda, J. H., Mamani Huayta, H., Barreda Quispe, W. L., y Holguin Chuquimamani, V. (2020). *Manual técnico: Manejo integrado del cultivo de papa*. INIA, Ministerio de Desarrollo Agrario y Riego. https://repositorio.inia.gob.pe/bitstream/20.500.12955/1146/1/MANUAL%20T%c3%89CNICO%20-%20MANEJO%20INTEGRADO%20DEL%20CULTIVO%20DE%20PAPA.pdf
2. Cabrera Hoyos, H. (2008). *La rancha de la papa en Cajamarca*. INIA, Estación Experimental Agraria Baños del Inca. https://pgc-snia.inia.gob.pe:8443/jspui/bitstream/inia/745/4/Cabrera-La_Rancha_de_la_Papa_en_Cajamarca.pdf
3. Agencia Andina (29 de noviembre de 2026). *INIA fortalece cultivos de papa en Cajamarca frente al fenómeno El Niño*. https://andina.pe/agencia/noticia-inia-fortalece-cultivos-papa-cajamarca-frente-al-fenomeno-nino-1101922.aspx
4. Agencia Andina (20 de diciembre de 2021). *Junín: granizada daña cultivos de maíz y papa en Huancayo, Chupaca y Jauja*. https://andina.pe/ingles/noticia-junin-granizada-dana-cultivos-maiz-y-papa-huancayo-chupaca-y-jauja-874042.aspx
5. SENAMHI. *Umbrales y Precipitaciones Absolutas* (umbrales por estación; metodología: Nota Técnica 001-SENAMHI-DGM-2014, *Estimación de umbrales de precipitaciones extremas para la emisión de avisos meteorológicos*; periodo base 1964-2014). https://www.senamhi.gob.pe/pdf/clim/umbrales-recipitaciones-absol.pdf
6. Open-Meteo. *Historical Weather API* (ERA5 y ERA5-Land). https://open-meteo.com/en/docs/historical-weather-api
7. PyTorch. *torch.nn.CrossEntropyLoss*. https://pytorch.org/docs/stable/generated/torch.nn.CrossEntropyLoss
8. scikit-learn. *sklearn.metrics.f1_score*. https://scikit-learn.org/stable/modules/generated/sklearn.metrics.f1_score.html
9. *(Pendiente de lectura)* NASA POWER. *Daily API*. https://power.larc.nasa.gov/docs/services/api/temporal/daily/
