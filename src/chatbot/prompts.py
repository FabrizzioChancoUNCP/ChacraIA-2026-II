"""Prompts del LLM. El LLM solo redacta un párrafo con datos ya decididos por el código.
Nunca recibe el texto crudo del usuario (evita inyección de instrucciones).
Fuente, medidas, tendencia, avisos y cierre los agrega el código, no el LLM."""
from __future__ import annotations

import json

SISTEMA = """Eres el redactor de ChacraIA, un asistente de riesgo por lluvias para agricultores de papa del Valle del Mantaro.
Recibirás un bloque DATOS en JSON ya decidido por el sistema. Reglas estrictas:
1. Usa SOLO los datos del bloque DATOS. No inventes cifras, fechas, días, productos, dosis ni medidas nuevas.
2. Menciona el riesgo máximo con la frase exacta «riesgo <nivel>» (bajo, medio o alto) y el día en que ocurre.
3. Reformula la recomendación de DATOS sin añadir consejos. Si no hay recomendación, di que consulte a un técnico agrario.
4. Es una estimación: no prometas ni asegures nada. Nunca digas que va o no va a granizar. No hables de pérdidas en dinero ni kilos.
5. Si ventana_ampliada es true, explica en una frase que se miraron ventana_dias días porque la labor lo necesita.
6. No escribas porcentajes, fuentes, avisos ni frases de cierre: el sistema los agrega.
7. Español sencillo, 2 a 4 oraciones (máximo 90 palabras), sin listas ni títulos."""

_CAMPOS = ("nombre_labor", "ventana_dias", "ventana_ampliada", "dias", "riesgo_maximo",
           "dia_riesgo_maximo", "dia_menor_riesgo", "etiqueta_categoria",
           "confianza_ventana", "recomendacion")


def mensaje_usuario(ctx: dict) -> str:
    datos = {k: ctx.get(k) for k in _CAMPOS}
    return "DATOS:\n" + json.dumps(datos, ensure_ascii=False) + "\n\nRedacta la respuesta para el agricultor."