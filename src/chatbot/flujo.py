"""Flujo del chatbot (Maestro 9.2). El código decide; el LLM solo redacta.

Uso:  bot = Chatbot();  r = bot.responder("¿Puedo aporcar esta semana?", fecha="2025-02-10")
Una instancia = una conversación (guarda fallos seguidos y la consulta pendiente).
Fecha: la da el selector de la interfaz o el mensaje; no se asume «hoy» (en reproducción histórica
no hay datos de hoy). Si falta, se pregunta.
"""
from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass, field
from datetime import date, datetime

from . import conocimiento, herramientas, llm, plantillas as P, prompts, reglas
from .plantillas import CIERRE

ETIQUETAS_DIA = ["hoy", "mañana", "pasado mañana", "día 3", "día 4", "día 5", "día 6"]
MESES = {m: i + 1 for i, m in enumerate(
    ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "setiembre", "octubre", "noviembre", "diciembre"])}
MESES["septiembre"] = 9


def _n(t: str) -> str:
    t = unicodedata.normalize("NFD", t.lower())
    return "".join(c for c in t if unicodedata.category(c) != "Mn")


def _rx(p: str) -> re.Pattern:
    return re.compile(p)


# Patrones sobre texto normalizado (minúsculas, sin tildes)
PERSONA = _rx(r"(hablar|comunicar|contactar|pasar|derivar).{0,25}(persona|humano|tecnico|ingeniero|agente|alguien)|quiero (una )?persona")
EMERGENCIA = _rx(r"inundand|se inundo|se inundaron|huayco|desborde|deslizamiento|cayendo granizo|granizando|granizo ahora|granizada ahora|socorro|emergencia")
CONFIANZA = _rx(r"que tan (seguro|segura|confiable|fiable)|cuan (seguro|confiable)|confianza|fiabilidad")
QUIMICOS = _rx(r"fungicida|insecticida|herbicida|pesticida|agroquimic|dosis|veneno|mancozeb|metalaxil|que producto|cuanto \w+ (le )?(echo|pongo|aplico|uso)")
PERDIDAS = _rx(r"soles|perder|perdida|pierdo|kilos|toneladas|dinero|ganancia")
GRANIZO = _rx(r"granizo|granizad|granizar")
GRANIZO_PRED = _rx(r"granizar|granizara|habra granizo|hay granizo|caera granizo|va a caer granizo|predic|pronostic")
LLUVIA = _rx(r"llov|lluvia|llueve|clima|riesgo|tormenta|aguacero")
GARANTIA = _rx(r"seguro no|verdad|asegur|garantiz|no llueve|no llovera|no va a llover")
QUE_HAGO = _rx(r"que hago|que debo hacer|que hacer|ayudame")
SALUDO = _rx(r"\bhola\b|buenas|buenos dias|buenas tardes|\bayuda\b|que puedes hacer|que haces")
LABOR_RX = [
    ("siembra", _rx(r"siembr|sembr")),
    ("fertilizacion", _rx(r"fertiliz|abon|nitrogen")),
    ("control_enfermedades", _rx(r"rancha|enfermedad|hongo|fumig")),
    ("aporque_deshierbe", _rx(r"aporc|deshierb")),
    ("drenaje_proteccion", _rx(r"drenaj|zanja|proteg")),
    ("cosecha_secado", _rx(r"cosech|arranc|curad|secad")),
]
TERMINO_RX = _rx(r"que (significa|es|quiere decir)|a que se refiere|significado|explica")
ISO = _rx(r"(\d{4})-(\d{2})-(\d{2})")
LARGA = _rx(r"(\d{1,2})\s+de\s+(" + "|".join(MESES) + r")(?:\s+(?:de|del)\s+(\d{4}))?")


@dataclass
class Respuesta:
    texto: str
    intencion: str
    deriva: bool = False
    usa_modelo: bool = False
    modo: str = "fija"                 # fija | llm | plantilla
    motivo_plantilla: str | None = None
    meta: dict = field(default_factory=dict)


# ---------- extracción (reglas de palabras clave, validadas por código) ----------
def _labor(t: str) -> str | None:
    hallazgos = [(m.start(), lab) for lab, rx in LABOR_RX if (m := rx.search(t))]
    return min(hallazgos)[1] if hallazgos else None


def _horizonte(t: str) -> int | None:
    if re.search(r"un mes|proximo mes|mes que viene|30 dias", t):
        return 30
    m = re.search(r"dentro de (\d+)\s*(dia|semana|mes)", t)
    if m:
        return int(m.group(1)) * {"dia": 1, "semana": 7, "mes": 30}[m.group(2)]
    if re.search(r"semana", t):
        return 7
    if "pasado manana" in t:
        return 2
    if re.search(r"\bmanana\b", t):
        return 1
    if re.search(r"\bhoy\b|\bahora\b", t):
        return 1
    return None


def _dia(t: str) -> int | None:
    m = re.search(r"dia\s+(\d)", t)
    if m:
        return int(m.group(1))
    if "pasado manana" in t:
        return 2
    if re.search(r"\bmanana\b", t):
        return 1
    return 0 if re.search(r"\bhoy\b", t) else None


def _termino(t: str) -> str | None:
    if not TERMINO_RX.search(t):
        return None
    for clave, rx in [("alto", r"riesgo alto|\balto\b"), ("medio", r"riesgo medio|\bmedio\b"), ("bajo", r"riesgo bajo|\bbajo\b"),
                      ("reproduccion", r"reproduccion"), ("estimacion", r"estimacion"),
                      ("tendencia", r"tendencia|climatolog"), ("riesgo", r"riesgo")]:
        if re.search(rx, t):
            return clave
    return None


def _fecha_ui(f) -> tuple[date | None, bool]:
    if f in (None, ""):
        return None, False
    if isinstance(f, datetime):
        return f.date(), False
    if isinstance(f, date):
        return f, False
    try:
        return datetime.strptime(str(f), "%Y-%m-%d").date(), False
    except ValueError:
        return None, True


def _fecha_texto(t: str, ref: date | None) -> tuple[date | None, bool]:
    """(fecha, inválida). «31 de febrero» -> (None, True). Sin año ni referencia -> (None, False)."""
    try:
        if m := ISO.search(t):
            return date(int(m[1]), int(m[2]), int(m[3])), False
        if m := LARGA.search(t):
            anio = int(m[3]) if m[3] else (ref.year if ref else None)
            return (date(anio, MESES[m[2]], int(m[1])), False) if anio else (None, False)
    except ValueError:
        return None, True
    return None, False


def _intencion(t: str) -> tuple[str, dict]:
    if PERSONA.search(t):
        return "derivar", {}
    if EMERGENCIA.search(t):
        return "emergencia", {"granizo": bool(GRANIZO.search(t))}
    if ter := _termino(t):
        return "explicar_termino", {"termino": ter}
    if CONFIANZA.search(t):
        return "confianza", {"dia": _dia(t)}
    if QUIMICOS.search(t):
        return "fuera_alcance", {"sub": "quimicos"}
    if PERDIDAS.search(t):
        return "fuera_alcance", {"sub": "perdidas"}
    if GRANIZO.search(t):
        return ("fuera_alcance", {"sub": "granizo"}) if GRANIZO_PRED.search(t) else ("granizada_info", {})
    if _labor(t):
        return "decidir_labor", {}
    if LLUVIA.search(t):
        return "consultar_riesgo", {"sin_garantia": bool(GARANTIA.search(t))}
    if QUE_HAGO.search(t):
        return "decidir_labor", {}
    if SALUDO.search(t):
        return "saludo", {}
    return "desconocido", {}


class Chatbot:
    def __init__(self, api=None, completar=None, llm_disponible=None):
        self.api = api or herramientas
        self._completar = completar or llm.completar
        self._llm_ok = llm_disponible or llm.disponible
        self.fallos = 0
        self.pendiente: dict | None = None

    # ---------- API pública ----------
    def responder(self, mensaje: str, fecha=None) -> Respuesta:
        t = _n(mensaje)
        ui, ui_inv = _fecha_ui(fecha)
        f_msg, msg_inv = _fecha_texto(t, ui)
        intent, extra = _intencion(t)
        p = {"intent": intent, "labor": _labor(t), "horizonte": _horizonte(t),
             "fecha": f_msg or (None if msg_inv else ui), "fecha_invalida": msg_inv or (ui_inv and f_msg is None),
             "sin_garantia": False, **extra}
        r = self._atender(p)
        cierre = P.cierre_para((r.meta or {}).get("modo_datos"))
        if r.usa_modelo and cierre not in r.texto and CIERRE not in r.texto:   # cierre obligatorio con datos del modelo
            r.texto = f"{r.texto}\n\n{cierre}"
        return r

    # ---------- estado ----------
    def _ok(self, r: Respuesta) -> Respuesta:
        self.fallos, self.pendiente = 0, None
        return r

    def _fallo(self, p: dict, texto: str, intencion: str | None = None) -> Respuesta:
        """No se pudo avanzar. A la 2.ª vez seguida se deriva a una persona (9.6)."""
        self.fallos += 1
        if self.fallos >= 2:
            return self._ok(Respuesta(P.DERIVAR_FALLOS, intencion or p["intent"], deriva=True, meta={"motivo": "2_fallos"}))
        return Respuesta(texto, intencion or p["intent"])

    def _pedir(self, p: dict, falta: str) -> Respuesta:
        self.pendiente = {k: p[k] for k in ("intent", "labor", "horizonte", "fecha", "sin_garantia")}
        if falta == "labor":
            return self._fallo(p, P.FALTA_LABOR)
        return self._fallo(p, P.FECHA_INVALIDA if p["fecha_invalida"] else P.FALTA_FECHA)

    # ---------- despacho ----------
    def _atender(self, p: dict) -> Respuesta:
        i = p["intent"]
        if self.pendiente and i in ("desconocido", "decidir_labor", "consultar_riesgo"):
            base = self.pendiente        # los datos nuevos completan la consulta pendiente
            for k in ("labor", "horizonte", "fecha"):
                if p[k] is not None:
                    base[k] = p[k]
            if i != "desconocido":
                base["intent"] = i
            p = {**p, **base}
            i = p["intent"]

        if i == "derivar":
            return self._ok(Respuesta(P.DERIVAR_PERSONA, "derivar", deriva=True))
        if i == "emergencia":
            g = conocimiento.granizada() if p.get("granizo") else None
            extra = (g["recomendacion"] if g else P.GRANIZADA) if p.get("granizo") else ""
            return self._ok(Respuesta((P.EMERGENCIA + " " + extra).strip(), "emergencia", deriva=True))
        if i == "explicar_termino":
            return self._ok(Respuesta(P.TERMINOS[p["termino"]], i))
        if i == "granizada_info" or (i == "fuera_alcance" and p.get("sub") == "granizo"):
            g = conocimiento.granizada()
            txt = g["recomendacion"] if g else P.GRANIZADA
            return self._ok(Respuesta(txt, i, meta={"fuente": (g or {}).get("fuente")}))
        if i == "fuera_alcance":
            if p["sub"] == "quimicos":
                return self._ok(Respuesta(P.QUIMICOS, i, deriva=True))
            return self._ok(Respuesta(P.PERDIDAS, i))
        if i == "saludo":
            return self._ok(Respuesta(P.SALUDO, i))
        if i == "confianza":
            return self._confianza(p)
        if i in ("decidir_labor", "consultar_riesgo"):
            if i == "decidir_labor" and p["labor"] is None:
                return self._pedir(p, "labor")
            if p["fecha"] is None:
                return self._pedir(p, "fecha")
            return self._consulta(p)
        return self._fallo(p, P.NO_ENTIENDO, "desconocido")

    # ---------- consultas al modelo ----------
    def _caida(self, p: dict) -> Respuesta:
        self.fallos, self.pendiente = 0, None
        return Respuesta(P.SIN_API, p["intent"], meta={"api": "caida"})

    def _confianza(self, p: dict) -> Respuesta:
        try:
            ficha = self.api.modelo()
        except herramientas.ApiError:
            return self._caida(p)
        conf = reglas.confianza_por_dia(ficha)
        d = p.get("dia")
        if d is None:
            txt = "Confianza por día: " + "; ".join(f"{e} {c}" for e, c in zip(ETIQUETAS_DIA, conf)) + "."
        elif d > 6:
            txt = "El modelo solo cubre 7 días (de hoy a día 6)."
        else:
            txt = f"La confianza del modelo para {ETIQUETAS_DIA[d]} es {conf[d]}."
            if d >= 3 or conf[d] != "alta":
                txt += " Los días lejanos suelen ser menos fiables."
        if ficha.get("es_demostrativo"):
            txt += "\n\n" + P.AVISO_DEMO
        return self._ok(Respuesta(txt, "confianza", usa_modelo=True, meta={"dia": d}))

    def _tendencia(self, mes: int):
        try:
            return self.api.climatologia(mes)
        except herramientas.ApiError:
            return False

    def _consulta(self, p: dict) -> Respuesta:
        labor, fecha, h = p["labor"], p["fecha"], p["horizonte"]
        try:
            if labor is None and h and h > reglas.DIAS_PRONOSTICO:
                return self._solo_tendencia(p)
            pron, ficha = self.api.pronostico(fecha), self.api.modelo()
            if labor:
                res = reglas.evaluar(labor, pron, ficha, h)
                ent = self._entrada(labor, res["riesgo_maximo"])
                tend = self._tendencia(res["mes_tendencia"]) if res["usa_tendencia"] else None
                ctx = self._ctx_labor(res, ent, tend)
            else:
                ctx = self._ctx_general(pron, ficha, p["sin_garantia"])
        except herramientas.ApiSolicitudInvalida:
            p = {**p, "fecha": None, "fecha_invalida": True}
            return self._pedir(p, "fecha")
        except (herramientas.ApiNoDisponible, ValueError):
            return self._caida(p)

        cuerpo, modo, motivo = self._redactar(ctx)
        texto = P.ensamblar(ctx, cuerpo, simple=(modo == "plantilla"))
        meta = {"labor": labor, "ventana_dias": ctx["ventana_dias"], "usa_tendencia": bool(ctx.get("tendencia")),
                "riesgo_maximo": ctx["riesgo_maximo"], "categoria": ctx.get("categoria"), "ampliada": ctx["ventana_ampliada"],
                "modo_datos": pron.get("modo")}
        return self._ok(Respuesta(texto, p["intent"], usa_modelo=True, modo=modo, motivo_plantilla=motivo, meta=meta))

    def _solo_tendencia(self, p: dict) -> Respuesta:
        t = self.api.climatologia(reglas.mes_tendencia(p["fecha"], p["horizonte"]))
        ficha = self.api.modelo()
        ctx = {"dias": [], "tendencia": t, "es_demostrativo": bool(ficha.get("es_demostrativo"))}
        cuerpo = "El modelo solo pronostica 7 días; para más adelante solo puedo mostrar la tendencia histórica del mes."
        return self._ok(Respuesta(P.ensamblar(ctx, cuerpo), p["intent"], usa_modelo=True,
                                  meta={"usa_tendencia": True, "ventana_dias": 0}))

    # ---------- contexto y redacción ----------
    @staticmethod
    def _entrada(labor: str, riesgo: str):
        try:
            return conocimiento.obtener(labor, riesgo)
        except conocimiento.ConocimientoError:
            return None

    @staticmethod
    def _dia(d: dict) -> dict:
        return {"etiqueta": d["etiqueta"], "fecha": d["fecha"], "riesgo": d["riesgo"]}

    def _ctx_labor(self, res: dict, ent: dict | None, tend) -> dict:
        ctx = {
            "labor": res["labor"], "nombre_labor": res["nombre_labor"], "ventana_dias": res["ventana_dias"],
            "ventana_ampliada": res["ventana_ampliada"], "dias": [self._dia(d) for d in res["dias_ventana"]],
            "riesgo_maximo": res["riesgo_maximo"], "dia_riesgo_maximo": self._dia(res["dia_riesgo_maximo"]),
            "dia_menor_riesgo": self._dia(res["dia_menor_riesgo"]), "categoria": res["categoria"],
            "etiqueta_categoria": res["etiqueta_categoria"], "confianza_ventana": res["confianza_ventana"],
            "confianza_dias": res["confianza_por_dia"], "es_demostrativo": res["es_demostrativo"],
            "recomendacion": ent["recomendacion"] if ent else None,
            "medidas": ent["medidas"] if ent else [],
            "fuente": conocimiento.fuente_de(ent) if ent else None,
            "tendencia": tend or None, "tendencia_error": tend is False,
        }
        if res["riesgo_maximo_consulta"] != res["riesgo_maximo"]:
            d = res["dia_riesgo_maximo_consulta"]
            ctx["anticipacion"] = {"ventana_dias": res["ventana_dias"], "riesgo": res["riesgo_maximo_consulta"],
                                   "etiqueta": d["etiqueta"], "fecha": d["fecha"]}
        return ctx

    def _ctx_general(self, pron: dict, ficha: dict, sin_garantia: bool) -> dict:
        dias = pron["dias"]
        rm, dm = reglas.riesgo_maximo(dias, reglas.DIAS_PRONOSTICO)
        return {"labor": None, "nombre_labor": None, "ventana_dias": 7, "ventana_ampliada": False,
                "dias": [self._dia(d) for d in dias], "riesgo_maximo": rm, "dia_riesgo_maximo": self._dia(dm),
                "dia_menor_riesgo": self._dia(reglas.dia_menor_riesgo(dias, 7)), "categoria": None,
                "etiqueta_categoria": reglas.CATEGORIAS[rm][1], "confianza_ventana": None,
                "confianza_dias": reglas.confianza_por_dia(ficha), "es_demostrativo": bool((pron.get("datos") or {}).get("es_demostrativo")),
                "recomendacion": None, "medidas": [], "fuente": None, "tendencia": None, "sin_garantia": sin_garantia}

    def _redactar(self, ctx: dict) -> tuple[str, str, str | None]:
        """(texto, modo, motivo). Cualquier fallo del LLM o contradicción -> plantilla."""
        if not self._llm_ok():
            return P.cuerpo(ctx), "plantilla", "sin_clave"
        try:
            texto = self._completar(prompts.SISTEMA, prompts.mensaje_usuario(ctx))
        except llm.LLMNoDisponible as exc:
            return P.cuerpo(ctx), "plantilla", f"servicio: {exc}"
        ok, motivos = P.verificar(texto, ctx)
        if not ok:
            return P.cuerpo(ctx), "plantilla", "verificación: " + "; ".join(motivos)
        return texto.strip(), "llm", None


if __name__ == "__main__":   # prueba manual:  python -m src.chatbot.flujo 2025-02-10
    import sys
    bot, fecha = Chatbot(), (sys.argv[1] if len(sys.argv) > 1 else None)
    while (m := input("Tú: ").strip()):
        r = bot.responder(m, fecha)
        print(f"\n[{r.intencion} | {r.modo}{' | DERIVA' if r.deriva else ''}]\n{r.texto}\n")