"""Pruebas de la base de conocimiento (conocimiento/recomendaciones.json)."""
import json
import re
from itertools import product
from pathlib import Path

import pytest

RUTA = Path(__file__).resolve().parent.parent / "conocimiento" / "recomendaciones.json"

LABORES = [
    "siembra",
    "fertilizacion",
    "control_enfermedades",
    "aporque_deshierbe",
    "drenaje_proteccion",
    "cosecha_secado",
]
RIESGOS = ["bajo", "medio", "alto"]
CATEGORIA = {"bajo": "aprovechar", "medio": "aprovechar_con_cuidado", "alto": "proteger"}

# Lista corta de agroquímicos que NUNCA deben aparecer (ampliable por el grupo).
PRODUCTOS_PROHIBIDOS = [
    "mancozeb", "metalaxil", "clorotalonil", "cymoxanil", "propineb",
    "cipermetrina", "imidacloprid", "metamidofos", "carbofuran",
    "glifosato", "paraquat", "urea", "fungicida", "insecticida", "herbicida",
]
# Dosis o unidades de producto.
PATRON_DOSIS = re.compile(
    r"(kg\s*/\s*ha|l\s*/\s*ha|\bml\b|\bcc\b|g\s*/\s*l|\bdosis de\b|\bcm3\b|\bgramos?\b|\blitros?\b)",
    re.IGNORECASE,
)
# Pérdidas en dinero o kilos.
PATRON_PERDIDAS = re.compile(r"\b(soles|kilos?|toneladas?|s/\.)\b", re.IGNORECASE)
# Promesas de resultado.
PATRON_PROMESAS = re.compile(r"\b(garantiza\w*|aseguro|seguro que|sin falta|nunca falla)\b", re.IGNORECASE)


@pytest.fixture(scope="module")
def base():
    with open(RUTA, encoding="utf-8") as f:
        return json.load(f)


@pytest.fixture(scope="module")
def entradas(base):
    return base["entradas"]


def _todas(base):
    return base["entradas"] + [base["granizada"]]


def test_estructura_general(base):
    assert set(base) == {"entradas", "granizada"}


def test_hay_18_entradas_sin_repetir_ni_faltar(entradas):
    assert len(entradas) == 18
    pares = [(e["labor"], e["riesgo"]) for e in entradas]
    assert len(set(pares)) == 18, "hay combinaciones repetidas"
    assert set(pares) == set(product(LABORES, RIESGOS)), "falta alguna combinación labor × riesgo"


def test_campos_obligatorios(entradas):
    for e in entradas:
        for campo in ("labor", "riesgo", "categoria", "recomendacion", "medidas",
                      "fuente", "sin_fuente_especifica", "verificado"):
            assert campo in e, f"{e.get('labor')}/{e.get('riesgo')} sin campo {campo}"
        assert isinstance(e["sin_fuente_especifica"], bool)
        assert isinstance(e["verificado"], bool)
        assert e["recomendacion"].strip()


def test_categoria_coincide_con_riesgo(entradas):
    for e in entradas:
        assert e["categoria"] == CATEGORIA[e["riesgo"]], f"{e['labor']}/{e['riesgo']}"


def test_medidas_son_de_1_a_3_y_no_vacias(base):
    for e in _todas(base):
        assert 1 <= len(e["medidas"]) <= 3
        assert all(isinstance(m, str) and m.strip() for m in e["medidas"])


def _tiene_fuente(e):
    f = e.get("fuente")
    return bool(f) and bool(str(f.get("titulo", "")).strip()) and bool(str(f.get("enlace", "")).strip())


def test_toda_entrada_tiene_fuente_o_marca_sin_fuente(base):
    for e in _todas(base):
        assert _tiene_fuente(e) or e["sin_fuente_especifica"] is True, (
            f"{e.get('labor', 'granizada')}/{e.get('riesgo', '')} sin fuente ni marca"
        )


def test_enlaces_con_formato_valido(base):
    for e in _todas(base):
        if _tiene_fuente(e):
            assert e["fuente"]["enlace"].startswith("https://")


def test_celdas_con_daga_tienen_marca(entradas):
    """Celdas † de la guía (9.9): sin fuente específica para todo o parte del texto."""
    con_daga = [
        ("siembra", "bajo"), ("siembra", "medio"),
        ("aporque_deshierbe", "alto"),
        ("drenaje_proteccion", "bajo"),
        ("cosecha_secado", "medio"), ("cosecha_secado", "alto"),
    ]
    por_celda = {(e["labor"], e["riesgo"]): e for e in entradas}
    for celda in con_daga:
        assert por_celda[celda]["sin_fuente_especifica"] is True, celda


def test_celdas_parcialmente_respaldadas_conservan_fuente(entradas):
    """aporque/alto, cosecha/medio y cosecha/alto: conservan la fuente Y la marca."""
    por_celda = {(e["labor"], e["riesgo"]): e for e in entradas}
    for celda in [("aporque_deshierbe", "alto"), ("cosecha_secado", "medio"), ("cosecha_secado", "alto")]:
        e = por_celda[celda]
        assert _tiene_fuente(e) and e["sin_fuente_especifica"] is True, celda


def test_sin_dosis_ni_unidades_de_producto(base):
    for e in _todas(base):
        texto = e["recomendacion"] + " " + " ".join(e["medidas"])
        assert not PATRON_DOSIS.search(texto), f"dosis/unidad en {e.get('labor', 'granizada')}"


def test_sin_nombres_de_agroquimicos(base):
    for e in _todas(base):
        texto = (e["recomendacion"] + " " + " ".join(e["medidas"])).lower()
        for prod in PRODUCTOS_PROHIBIDOS:
            assert prod not in texto, f"'{prod}' en {e.get('labor', 'granizada')}/{e.get('riesgo', '')}"


def test_sin_perdidas_en_dinero_ni_kilos_ni_promesas(base):
    for e in _todas(base):
        texto = e["recomendacion"] + " " + " ".join(e["medidas"])
        assert not PATRON_PERDIDAS.search(texto)
        assert not PATRON_PROMESAS.search(texto)


def test_sin_telefonos_ni_correos(base):
    """Maestro 9.6: no se han verificado teléfonos ni correos."""
    patron = re.compile(r"(\d{3}[\s-]?\d{3}[\s-]?\d{3}|@\w+\.\w+|\b\d{4,}\b)")
    for e in _todas(base):
        assert not patron.search(e["recomendacion"]), e.get("labor", "granizada")


def test_drenaje_alto_cita_andina_2026_no_inia(entradas):
    e = next(x for x in entradas if x["labor"] == "drenaje_proteccion" and x["riesgo"] == "alto")
    assert "Andina" in e["fuente"]["titulo"] and "2026" in e["fuente"]["titulo"]
    assert "andina.pe" in e["fuente"]["enlace"]
    assert "inia.gob.pe" not in e["fuente"]["enlace"]
    assert "INIA, 2020" not in e["fuente"]["titulo"]
    assert "INIA, 2026" not in e["fuente"]["titulo"]


def test_granizada_existe_y_dice_que_la_red_no_predice(base):
    g = base["granizada"]
    texto = g["recomendacion"].lower()
    assert "no predice granizo" in texto
    assert "agencia agraria" in texto
    assert "seguridad" in texto
    assert g["sin_fuente_especifica"] is True
    assert "Andina" in g["fuente"]["titulo"] and "2021" in g["fuente"]["titulo"]


def test_entradas_no_verificadas_estan_declaradas(entradas):
    """No falla: documenta cuáles NO se usan en la demostración final (Maestro 9.9)."""
    no_verificadas = [(e["labor"], e["riesgo"]) for e in entradas if not e["verificado"]]
    print("Entradas con verificado=false:", no_verificadas)
    assert isinstance(no_verificadas, list)


# Las únicas 4 fuentes de la guía del Bloque 3 (3.4): enlace -> texto que debe tener el título.
FUENTES_CONOCIDAS = {
    "https://repositorio.inia.gob.pe/bitstream/20.500.12955/1146/1/MANUAL%20T%c3%89CNICO%20-%20MANEJO%20INTEGRADO%20DEL%20CULTIVO%20DE%20PAPA.pdf": "INIA, 2020",
    "https://pgc-snia.inia.gob.pe:8443/jspui/bitstream/inia/745/4/Cabrera-La_Rancha_de_la_Papa_en_Cajamarca.pdf": "Cabrera, 2008",
    "https://andina.pe/agencia/noticia-inia-fortalece-cultivos-papa-cajamarca-frente-al-fenomeno-nino-1101922.aspx": "Andina, 2026",
    "https://andina.pe/ingles/noticia-junin-granizada-dana-cultivos-maiz-y-papa-huancayo-chupaca-y-jauja-874042.aspx": "Andina, 2021",
}


def test_enlaces_son_solo_de_las_4_fuentes_y_coinciden_con_su_cita(base):
    """No se inventan enlaces y la cita del título corresponde al enlace (evita confundir INIA con Andina)."""
    for e in _todas(base):
        if _tiene_fuente(e):
            enlace = e["fuente"]["enlace"]
            assert enlace in FUENTES_CONOCIDAS, f"enlace no previsto: {enlace}"
            assert FUENTES_CONOCIDAS[enlace] in e["fuente"]["titulo"], (
                f"{e.get('labor', 'granizada')}/{e.get('riesgo', '')}: el título no coincide con el enlace"
            )


def test_entradas_sin_fuente_no_inventan_cita(entradas):
    """Una entrada sin fuente debe llevar fuente null y la marca de sin fuente específica."""
    for e in entradas:
        if not _tiene_fuente(e):
            assert e["fuente"] is None and e["sin_fuente_especifica"] is True


def test_cosecha_alto_no_afirma_unidad_que_la_fuente_no_da(entradas):
    """Cabrera (2008) dice «15 a 20» sin unidad: la entrada que cita a Cabrera no debe inventar «días»."""
    e = next(x for x in entradas if x["labor"] == "cosecha_secado" and x["riesgo"] == "alto")
    assert "Cabrera" in e["fuente"]["titulo"]
    assert "15 a 20" not in e["recomendacion"]
