"""Reglas de decisión del chatbot (Maestro 6.3 a 6.6). El código decide; el LLM solo redacta.

Funciones puras: reciben los JSON de la API ya obtenidos; no hacen llamadas de red.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime, timedelta

DIAS_PRONOSTICO = 7
ORDEN_RIESGO = {"bajo": 0, "medio": 1, "alto": 2}
ORDEN_CONFIANZA = {"alta": 2, "media": 1, "baja": 0}

# Corte provisional de 6.5 (recall de «alto» por día)
CORTE_ALTA, CORTE_MEDIA = 0.60, 0.40


@dataclass(frozen=True)
class Labor:
    id: str
    nombre: str
    ventana_min: int          # límite inferior del rango de 6.3
    ventana_max: int          # días que se consultan siempre
    dias_decision: int        # días sobre los que se calcula el riesgo máximo de la decisión
    usa_tendencia: bool = False

    @property
    def rango(self) -> str:
        return str(self.ventana_max) if self.ventana_min == self.ventana_max else f"{self.ventana_min}-{self.ventana_max}"


# Duraciones = decisión de diseño del grupo (6.2). Rangos iguales a los del CSV de casos.
LABORES: dict[str, Labor] = {l.id: l for l in (
    Labor("siembra", "Siembra", 7, 7, 7, usa_tendencia=True),
    Labor("fertilizacion", "Fertilización", 3, 3, 3),
    Labor("control_enfermedades", "Control de enfermedades", 3, 7, 3),  # 3 decide, 7 anticipa
    Labor("aporque_deshierbe", "Aporque y deshierbe", 3, 3, 3),
    Labor("drenaje_proteccion", "Drenaje y protección", 1, 3, 3),
    Labor("cosecha_secado", "Cosecha y secado", 5, 7, 7),  # 7: conservador (arranque + inicio del curado)
)}

# Las claves coinciden con `categoria` de recomendaciones.json
CATEGORIAS = {
    "bajo": ("aprovechar", "Aprovechar"),
    "medio": ("aprovechar_con_cuidado", "Aprovechar con cuidado"),
    "alto": ("proteger", "Proteger o tomar medidas"),
}


# ---------- confianza (6.5) ----------
def _nivel(recall: float) -> str:
    return "alta" if recall >= CORTE_ALTA else "media" if recall >= CORTE_MEDIA else "baja"


def confianza_por_dia(ficha: dict) -> list[str]:
    """7 niveles (alta/media/baja). Prefiere `confianza_por_dia` de la ficha; si no, la calcula
    del recall de «alto»; si no hay nada, «baja» (conservador)."""
    lista = ficha.get("confianza_por_dia")
    if isinstance(lista, list) and len(lista) == 7 and all(c in ORDEN_CONFIANZA for c in lista):
        return list(lista)
    recalls = (ficha.get("metricas_prueba") or {}).get("recall_alto_por_dia")
    if isinstance(recalls, list) and len(recalls) == 7:
        return [_nivel(float(r)) for r in recalls]
    return ["baja"] * 7


# ---------- riesgo ----------
def riesgo_maximo(dias: list[dict], n: int) -> tuple[str, dict]:
    """Riesgo máximo en los primeros n días y el primer día en que ocurre."""
    ventana = dias[:n]
    if not ventana:
        raise ValueError("Ventana vacía")
    dia = max(ventana, key=lambda d: (ORDEN_RIESGO[d["riesgo"]], -d["indice"]))
    return dia["riesgo"], dia


def dia_menor_riesgo(dias: list[dict], n: int) -> dict:
    """Día de menor riesgo (desempate: menor probabilidad de «alto», luego el más cercano)."""
    return min(dias[:n], key=lambda d: (ORDEN_RIESGO[d["riesgo"]],
                                        d["probabilidades"].get("alto", 0.0), d["indice"]))


# ---------- regla de horizonte (6.4) ----------
def resolver_horizonte(labor: str | None, horizonte_dias: int | None = None) -> dict:
    """Decide qué ventana consultar y si hace falta la tendencia histórica.

    - horizonte < ventana mínima de la labor -> se amplía a la ventana de la labor (ampliada=True).
    - horizonte entre 1 y 7 -> se consulta igualmente la ventana de la labor.
    - horizonte > 7 -> pronóstico (7 días) + tendencia del mes; sin labor, solo tendencia.
    """
    if labor is not None and labor not in LABORES:
        raise ValueError(f"Labor desconocida: {labor}")
    if horizonte_dias is not None and horizonte_dias < 1:
        raise ValueError("El horizonte debe ser de al menos 1 día")
    cfg = LABORES.get(labor) if labor else None
    mas_alla = horizonte_dias is not None and horizonte_dias > DIAS_PRONOSTICO
    solo_tendencia = mas_alla and cfg is None
    consulta = 0 if solo_tendencia else (cfg.ventana_max if cfg else DIAS_PRONOSTICO)
    ampliada = bool(cfg and horizonte_dias is not None and horizonte_dias < cfg.ventana_min)
    return {
        "ventana_dias": consulta,
        "ampliada": ampliada,
        "usa_tendencia": solo_tendencia or mas_alla or bool(cfg and cfg.usa_tendencia),
        "solo_tendencia": solo_tendencia,
        "horizonte_fuera_de_pronostico": mas_alla,
    }


def mes_tendencia(fecha: date, horizonte_dias: int | None = None) -> int:
    """Mes para /climatologia: el de la fecha objetivo si el horizonte pasa de 7 días."""
    if horizonte_dias and horizonte_dias > DIAS_PRONOSTICO:
        return (fecha + timedelta(days=horizonte_dias)).month
    return fecha.month


# ---------- decisión completa ----------
def evaluar(labor: str, pronostico: dict, ficha: dict, horizonte_dias: int | None = None) -> dict:
    """Resumen decidido por código para una labor. Lo que entra al LLM/plantilla sale de aquí."""
    if labor not in LABORES:
        raise ValueError(f"Labor desconocida: {labor}")
    cfg = LABORES[labor]
    h = resolver_horizonte(labor, horizonte_dias)
    dias = pronostico["dias"]
    n = h["ventana_dias"]
    if len(dias) < n:
        raise ValueError(f"La API devolvió {len(dias)} días y se necesitan {n}")

    riesgo, dia_max = riesgo_maximo(dias, cfg.dias_decision)
    riesgo_consulta, dia_max_consulta = riesgo_maximo(dias, n)
    categoria, etiqueta = CATEGORIAS[riesgo]
    conf = confianza_por_dia(ficha)
    conf_ventana = conf[:n]
    fecha_consulta = datetime.strptime(pronostico["fecha_consulta"], "%Y-%m-%d").date()
    datos = pronostico.get("datos") or {}

    return {
        "labor": labor,
        "nombre_labor": cfg.nombre,
        "ventana_dias": n,
        "dias_decision": cfg.dias_decision,
        "ventana_ampliada": h["ampliada"],
        "horizonte_preguntado": horizonte_dias,
        "dias_ventana": dias[:n],
        "riesgo_maximo": riesgo,
        "dia_riesgo_maximo": dia_max,
        "dia_menor_riesgo": dia_menor_riesgo(dias, cfg.dias_decision),
        "riesgo_maximo_consulta": riesgo_consulta,      # difiere solo si consulta > decisión (control)
        "dia_riesgo_maximo_consulta": dia_max_consulta,
        "categoria": categoria,
        "etiqueta_categoria": etiqueta,
        "confianza_por_dia": conf_ventana,
        "confianza_ventana": min(conf_ventana, key=ORDEN_CONFIANZA.get),   # la peor de la ventana
        "usa_tendencia": h["usa_tendencia"],
        "mes_tendencia": mes_tendencia(fecha_consulta, horizonte_dias) if h["usa_tendencia"] else None,
        "modo": pronostico.get("modo"),
        "es_demostrativo": bool(datos.get("es_demostrativo")),
        "version_modelo": pronostico.get("version_modelo"),
    }