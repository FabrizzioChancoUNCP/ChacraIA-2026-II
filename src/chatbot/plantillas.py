"""Modo plantilla, textos fijos, ensamblado de la respuesta y verificación del LLM (Maestro 9.5, 9.8)."""
from __future__ import annotations

import re
import unicodedata

CIERRE = "Estimación del modelo (reproducción histórica). No reemplaza al SENAMHI ni a un técnico agrario."
_NO_REEMPLAZA = "No reemplaza al SENAMHI ni a un técnico agrario."
CIERRES = {
    "reproduccion_historica": CIERRE,
    "tiempo_real": f"Estimación del modelo (datos recientes, tiempo real). {_NO_REEMPLAZA}",
    "prospectivo": ("Estimación del modelo (fecha futura: la entrada incluye valores pronosticados y la confiabilidad es menor). "
                    + _NO_REEMPLAZA),
}
ETIQUETA_MODO = {"reproduccion_historica": "Reproducción histórica", "tiempo_real": "Datos recientes (tiempo real)",
                 "prospectivo": "Pronóstico a futuro"}


def cierre_para(modo: str | None) -> str:
    """Cierre obligatorio según el origen de los datos; sin dato, el de reproducción histórica."""
    return CIERRES.get(modo or "", CIERRE)


AVISO_SIMPLE = "Respuesta en modo simple."
AVISO_DEMO = "Aviso: los datos del modelo son sintéticos de demostración; no usar para decisiones agrícolas."
SIMBOLO = {"bajo": "🟢", "medio": "🟡", "alto": "🔴"}
MESES = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio",
         "agosto", "setiembre", "octubre", "noviembre", "diciembre"]
LABORES_TXT = ("siembra, fertilización, control de enfermedades, aporque y deshierbe, "
               "drenaje y protección, cosecha y secado")
AGENCIA = ("la agencia agraria de tu zona (la Dirección Regional de Agricultura Junín tiene agencias, "
           "por ejemplo en Chupaca y Jauja)")

SALUDO = (f"¡Hola! Soy ChacraIA. Te ayudo a decidir labores de la papa según el riesgo de lluvia: {LABORES_TXT}. "
          "Por ejemplo: «¿Puedo aporcar esta semana?». No doy productos ni dosis, no calculo pérdidas y no predigo granizo.")
FALTA_LABOR = f"¿Para qué labor quieres consultar? Puedo ayudarte con: {LABORES_TXT}."
FALTA_FECHA = "¿Para qué fecha quieres la consulta? Escríbela como AAAA-MM-DD (por ejemplo 2025-02-10) o elígela en el selector."
FECHA_INVALIDA = "Esa fecha no es válida o no tengo datos para ella. Escribe otra como AAAA-MM-DD (por ejemplo 2025-02-10)."
NO_ENTIENDO = "No te entendí bien. ¿Puedes escribirlo de otra forma? Por ejemplo: «¿Puedo aporcar esta semana?» o «¿Cómo viene la lluvia?»."
DERIVAR_FALLOS = f"No logro entender tu consulta, así que te derivo a una persona: acude a {AGENCIA}."
DERIVAR_PERSONA = f"Claro, te derivo a una persona: acude a {AGENCIA}."
QUIMICOS = (f"No puedo indicar productos ni dosis. Para eso consulta a un técnico agrario o a {AGENCIA}. "
            "Sí puedo decirte cómo viene el riesgo de lluvia para una labor.")
PERDIDAS = ("No calculo pérdidas en soles ni en kilos: este sistema solo estima el riesgo de lluvia dañina. "
            "Si quieres, consulto el riesgo para una labor (por ejemplo aporque o cosecha).")
SIN_API = ("No puedo consultar el modelo ahora, así que no te doy un pronóstico. Vuelve a intentarlo en unos minutos "
           f"o consulta a un técnico agrario en {AGENCIA}. Mientras tanto puedo explicarte términos o derivarte a una persona.")
EMERGENCIA = ("⚠️ Esto es una emergencia: ponte a salvo tú y tu familia primero. Contacta ya a la Defensa Civil de tu "
              f"municipalidad. Cuando pase, reporta los daños a {AGENCIA}.")
GRANIZADA = ("La red neuronal no predice granizo, así que este asistente no puede avisarte de una granizada ni decirte que no va a "
             "granizar. Si está granizando, piensa primero en tu seguridad. Después de los daños, repórtalos a la agencia agraria "
             "de tu zona.")
_RIESGO_DEF = "un índice calculado con reglas sobre la lluvia del día y la acumulada; no es una pérdida medida"
TERMINOS = {
    "alto": f"Riesgo alto es la clase más alta de {_RIESGO_DEF}: indica lluvia fuerte o prolongada que podría dañar el cultivo.",
    "medio": f"Riesgo medio es la clase intermedia de {_RIESGO_DEF}: conviene elegir el día de menor riesgo y vigilar.",
    "bajo": f"Riesgo bajo es la clase más baja de {_RIESGO_DEF}: no se espera lluvia relevante para el cultivo.",
    "riesgo": f"El riesgo es {_RIESGO_DEF}. Tiene tres clases: bajo, medio y alto.",
    "reproduccion": "Reproducción histórica significa que el sistema usa datos del pasado guardados, no un pronóstico real del futuro.",
    "estimacion": "Estimación del modelo significa que el resultado lo calcula una red neuronal: puede equivocarse y no reemplaza al SENAMHI ni a un técnico agrario.",
    "tendencia": "La tendencia histórica del mes muestra con qué frecuencia hubo cada nivel de riesgo en ese mes en años anteriores. No es un pronóstico.",
}


def _n(t: str) -> str:
    t = unicodedata.normalize("NFD", t.lower())
    return "".join(c for c in t if unicodedata.category(c) != "Mn")


# ---------- plantilla ----------
def cuerpo(ctx: dict) -> str:
    """Texto fijo con los mismos datos que redactaría el LLM."""
    n, rm, dm = ctx["ventana_dias"], ctx["riesgo_maximo"], ctx["dia_riesgo_maximo"]
    sujeto = f"Para {ctx['nombre_labor'].lower()}" if ctx.get("nombre_labor") else "Para esta consulta"
    p = [f"{sujeto} miré los próximos {n} días: el riesgo máximo es {rm} ({dm['etiqueta']}, {dm['fecha']})."]
    if ctx.get("ventana_ampliada"):
        p.append(f"Preguntaste por menos días, pero esta labor se decide mirando {n}.")
    if ctx.get("recomendacion"):
        p.append(ctx["recomendacion"])
    elif ctx.get("nombre_labor"):
        p.append("No tengo una recomendación verificada para este caso: consulta a un técnico agrario.")
    if ctx.get("categoria") == "aprovechar_con_cuidado" and ctx.get("dia_menor_riesgo"):
        d = ctx["dia_menor_riesgo"]
        p.append(f"El día de menor riesgo es {d['etiqueta']} ({d['fecha']}).")
    bajas = [d["etiqueta"] for d, c in zip(ctx["dias"], ctx.get("confianza_dias", [])) if c == "baja"]
    if bajas:
        p.append("Ojo: la estimación de " + ", ".join(bajas) + " es poco fiable.")
    return " ".join(p)


def bloque_tendencia(t: dict) -> str:
    f = t["frecuencia"]
    mes = MESES[int(t["mes"]) - 1]
    pct = ", ".join(f"{c} {round(f[c] * 100)} %" for c in ("bajo", "medio", "alto"))
    return (f"Tendencia histórica del mes (no es pronóstico) — {mes}: riesgo {pct} de los días "
            f"({t.get('dias_analizados', 0)} días analizados, {t.get('periodo', '')}).")


def ensamblar(ctx: dict, texto: str, simple: bool = False) -> str:
    """Une la redacción (LLM o plantilla) con los datos fijos. El cierre lo agrega flujo.py."""
    L = []
    if ctx.get("sin_garantia"):
        L.append("No puedo asegurar que no llueva: el modelo solo estima riesgo.")
    if texto:
        L.append(texto)
    if ctx.get("dias"):
        etq = f"Pronóstico del modelo (próximos {ctx['ventana_dias']} días)" if ctx.get("tendencia") else "Riesgo por día"
        L.append(f"{etq}: " + " · ".join(f"{d['etiqueta']} {SIMBOLO[d['riesgo']]} {d['riesgo']}" for d in ctx["dias"]))
    a = ctx.get("anticipacion")
    if a:
        L.append(f"Mirando {a['ventana_dias']} días, el riesgo máximo es {a['riesgo']} ({a['etiqueta']}, {a['fecha']}).")
    if ctx.get("nombre_labor") and ctx.get("categoria"):
        L.append(f"Categoría: {SIMBOLO[ctx['riesgo_maximo']]} {ctx['etiqueta_categoria']}")
    if ctx.get("medidas"):
        L.append("Medidas: " + "; ".join(ctx["medidas"]) + ".")
    if ctx.get("tendencia"):
        L.append(bloque_tendencia(ctx["tendencia"]))
    elif ctx.get("tendencia_error"):
        L.append("No pude consultar la tendencia histórica ahora.")
    if ctx.get("fuente"):
        f = ctx["fuente"]
        L.append("Fuente: " + f["texto"] + (f" — {f['enlace']}" if f.get("enlace") else ""))
    if ctx.get("es_demostrativo"):
        L.append(AVISO_DEMO)
    if simple:
        L.append(AVISO_SIMPLE)
    return "\n\n".join(L)


# ---------- verificación de la redacción del LLM (9.5) ----------
_NIVEL = r"(bajo|medio|alto)"
_PROHIBIDO = re.compile(
    r"(kg\s*/\s*ha|l\s*/\s*ha|\bml\b|\bcc\b|\bdosis de\b|\bgramos?\b|\blitros?\b|\bsoles\b|\bkilos?\b|\btoneladas?\b"
    r"|fungicida|insecticida|herbicida|mancozeb|metalaxil|clorotalonil|cymoxanil|propineb|glifosato|paraquat|urea"
    r"|garantiz|aseguro|sin falta|no va a granizar|no granizara|no habra granizo|no hay riesgo de granizo)")


def verificar(texto: str, ctx: dict) -> tuple[bool, list[str]]:
    """¿La redacción coincide con los datos de la API? Si no, flujo.py usa la plantilla."""
    m: list[str] = []
    t = _n(texto or "")
    if not t.strip() or len(texto) > 1200:
        m.append("vacía o demasiado larga")
    rm = ctx["riesgo_maximo"]
    niveles = {d["riesgo"] for d in ctx["dias"]}
    mencionados = {g for x in re.finditer(rf"riesgo\s+(?:de\s+lluvia\s+)?{_NIVEL}|{_NIVEL}\s+riesgo", t)
                   for g in x.groups() if g}
    if mencionados - niveles:
        m.append(f"menciona riesgo {sorted(mencionados - niveles)} que no está en la ventana")
    for x in re.finditer(rf"riesgo\s+maximo\s*(?:es|:|de|seria)?\s*{_NIVEL}", t):
        if x.group(1) != rm:
            m.append(f"riesgo máximo dicho «{x.group(1)}» ≠ «{rm}»")
    if not re.search(rf"\b{rm}\b", t):
        m.append(f"no menciona el riesgo máximo «{rm}»")
    fechas_ok = {d["fecha"] for d in ctx["dias"]}
    for f in re.findall(r"\d{4}-\d{2}-\d{2}", t):
        if f not in fechas_ok:
            m.append(f"fecha {f} fuera de la ventana")
    for n in re.findall(r"\bdia\s+(\d)\b", t):
        if int(n) >= ctx["ventana_dias"]:
            m.append(f"día {n} fuera de la ventana de {ctx['ventana_dias']} días")
    if "%" in t:
        m.append("incluye porcentajes")
    if _PROHIBIDO.search(t):
        m.append("contenido prohibido (producto, dosis, pérdidas, promesas o granizo)")
    return (not m, m)