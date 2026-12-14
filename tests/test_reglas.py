"""Pruebas de src/chatbot/reglas.py (puras, sin red)."""
import pytest

from src.chatbot import conocimiento, reglas as R

ETQ = ["hoy", "mañana", "pasado mañana", "día 3", "día 4", "día 5", "día 6"]
CONF = ["alta", "alta", "media", "media", "baja", "baja", "baja"]


def pron(riesgos, demo=False):
    dias = [{"indice": i, "etiqueta": ETQ[i], "fecha": f"2025-02-{10 + i:02d}", "riesgo": r,
             "probabilidades": {"bajo": 0.2, "medio": 0.3, "alto": 0.5 if r == "alto" else 0.1}}
            for i, r in enumerate(riesgos)]
    return {"modo": "reproduccion_historica", "fecha_consulta": "2025-02-10", "dias": dias,
            "datos": {"es_demostrativo": demo}, "version_modelo": "t"}


SIETE_BAJO = ["bajo"] * 7


@pytest.mark.parametrize("labor,vmin,vmax,dec,tend", [
    ("siembra", 7, 7, 7, True), ("fertilizacion", 3, 3, 3, False), ("control_enfermedades", 3, 7, 3, False),
    ("aporque_deshierbe", 3, 3, 3, False), ("drenaje_proteccion", 1, 3, 3, False), ("cosecha_secado", 5, 7, 7, False)])
def test_ventana_de_cada_labor(labor, vmin, vmax, dec, tend):
    c = R.LABORES[labor]
    assert (c.ventana_min, c.ventana_max, c.dias_decision, c.usa_tendencia) == (vmin, vmax, dec, tend)


def test_reglas_cubren_las_mismas_labores_que_la_base_de_conocimiento():
    assert set(R.LABORES) == set(conocimiento.LABORES)


@pytest.mark.parametrize("labor,h,ventana,ampliada,tendencia,solo", [
    ("aporque_deshierbe", None, 3, False, False, False),
    ("aporque_deshierbe", 1, 3, True, False, False),      # pregunta menos que la ventana -> se amplía
    ("aporque_deshierbe", 7, 3, False, False, False),     # «esta semana»: manda la ventana de la labor
    ("cosecha_secado", 1, 7, True, False, False),
    ("drenaje_proteccion", 1, 3, False, False, False),    # 1 está dentro del rango 1-3
    ("siembra", None, 7, False, True, False),             # siembra siempre lleva tendencia
    ("fertilizacion", 30, 3, False, True, False),         # >7 días: pronóstico + tendencia
    (None, 30, 0, False, True, True),                     # sin labor y >7 días: solo tendencia
    (None, None, 7, False, False, False)])
def test_resolver_horizonte(labor, h, ventana, ampliada, tendencia, solo):
    r = R.resolver_horizonte(labor, h)
    assert (r["ventana_dias"], r["ampliada"], r["usa_tendencia"], r["solo_tendencia"]) == (ventana, ampliada, tendencia, solo)


def test_horizonte_y_labor_invalidos():
    with pytest.raises(ValueError):
        R.resolver_horizonte("inventada")
    with pytest.raises(ValueError):
        R.resolver_horizonte("siembra", 0)


def test_mes_de_la_tendencia():
    from datetime import date
    assert R.mes_tendencia(date(2025, 2, 10)) == 2
    assert R.mes_tendencia(date(2025, 2, 10), 7) == 2
    assert R.mes_tendencia(date(2025, 2, 10), 30) == 3    # solo cambia de mes si el horizonte pasa de 7


def test_riesgo_maximo_y_primer_dia():
    dias = pron(["bajo", "medio", "alto", "alto", "bajo", "bajo", "bajo"])["dias"]
    assert R.riesgo_maximo(dias, 2)[0] == "medio"
    riesgo, dia = R.riesgo_maximo(dias, 7)
    assert (riesgo, dia["indice"]) == ("alto", 2)
    with pytest.raises(ValueError):
        R.riesgo_maximo(dias, 0)


def test_dia_menor_riesgo_desempata_por_prob_alto():
    dias = pron(["medio", "bajo", "bajo", "alto", "alto", "alto", "alto"])["dias"]
    dias[1]["probabilidades"]["alto"], dias[2]["probabilidades"]["alto"] = 0.30, 0.05
    assert R.dia_menor_riesgo(dias, 3)["indice"] == 2


def test_confianza_por_dia_usa_lista_de_la_ficha():
    assert R.confianza_por_dia({"confianza_por_dia": CONF}) == CONF


def test_confianza_por_dia_desde_recall_con_los_cortes():
    f = {"metricas_prueba": {"recall_alto_por_dia": [0.6, 0.59, 0.4, 0.39, 0, 1, 0.5]}}
    assert R.confianza_por_dia(f) == ["alta", "media", "media", "baja", "baja", "alta", "media"]


@pytest.mark.parametrize("ficha", [{}, {"confianza_por_dia": ["alta"]}, {"confianza_por_dia": ["x"] * 7}])
def test_confianza_sin_datos_es_baja(ficha):
    assert R.confianza_por_dia(ficha) == ["baja"] * 7


def test_evaluar_usa_la_ventana_de_decision_y_la_categoria():
    r = R.evaluar("aporque_deshierbe", pron(["bajo", "bajo", "medio", "alto", "alto", "alto", "alto"]), {"confianza_por_dia": CONF})
    assert (r["ventana_dias"], r["riesgo_maximo"], r["categoria"]) == (3, "medio", "aprovechar_con_cuidado")
    assert r["etiqueta_categoria"] == "Aprovechar con cuidado" and r["dia_menor_riesgo"]["indice"] == 0
    assert r["confianza_ventana"] == "media"              # la peor de los 3 días (alta, alta, media)
    assert r["usa_tendencia"] is False and r["mes_tendencia"] is None


@pytest.mark.parametrize("riesgo,cat,etq", [("bajo", "aprovechar", "Aprovechar"), ("alto", "proteger", "Proteger o tomar medidas")])
def test_categorias_extremas(riesgo, cat, etq):
    r = R.evaluar("fertilizacion", pron([riesgo] * 7), {})
    assert (r["categoria"], r["etiqueta_categoria"]) == (cat, etq)


def test_control_decide_a_3_dias_pero_anticipa_a_7():
    r = R.evaluar("control_enfermedades", pron(["bajo"] * 4 + ["alto", "bajo", "bajo"]), {})
    assert (r["ventana_dias"], r["riesgo_maximo"], r["riesgo_maximo_consulta"]) == (7, "bajo", "alto")
    assert r["dia_riesgo_maximo_consulta"]["indice"] == 4


def test_siembra_pide_tendencia_del_mes_y_horizonte_largo_cambia_el_mes():
    assert R.evaluar("siembra", pron(SIETE_BAJO), {})["mes_tendencia"] == 2
    assert R.evaluar("siembra", pron(SIETE_BAJO), {}, horizonte_dias=30)["mes_tendencia"] == 3


def test_evaluar_rechaza_labor_desconocida_y_pronostico_corto():
    with pytest.raises(ValueError):
        R.evaluar("inventada", pron(SIETE_BAJO), {})
    with pytest.raises(ValueError):
        R.evaluar("cosecha_secado", pron(["bajo"] * 4), {})   # necesita 7 días