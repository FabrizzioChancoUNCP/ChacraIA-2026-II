"""Interfaz de chat de ChacraIA (Streamlit).  Ejecutar:  streamlit run src/interfaz/app.py
Requiere la API levantada (CHACRAIA_API_URL, por defecto http://127.0.0.1:8000)."""
import sys
from datetime import date, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))   # raíz del repo en el path

import streamlit as st

from src.chatbot import herramientas, plantillas as P, reglas
from src.chatbot.flujo import Chatbot
from src.modelo import datos_vivos

st.set_page_config(page_title="ChacraIA", page_icon="🥔")
st.markdown("<style>html, body, .stMarkdown, .stChatMessage, td, th {font-size: 20px !important;}</style>",
            unsafe_allow_html=True)

st.title("🥔 ChacraIA")
st.caption("Riesgo de lluvia para tu chacra de papa · Valle del Mantaro")

# Etiquetas fijas (siempre visibles)
e1, e2 = st.columns(2)
e1.info("Estimación del modelo", icon="📊")

HOY = datos_vivos.hoy()
fecha = st.date_input("Fecha de consulta (hasta 7 días después de hoy)", value=HOY, min_value=date(2000, 1, 8),
                      max_value=HOY + timedelta(days=datos_vivos.MAX_DIAS_FUTURO), format="YYYY-MM-DD")
modo_datos = "reproduccion_historica"

# --- Panel de 7 días: texto + símbolo (no solo color) ---
st.subheader("Riesgo de los próximos 7 días")
try:
    pron = herramientas.pronostico(fecha)
    modo_datos = pron.get("modo") or modo_datos
    conf = reglas.confianza_por_dia(herramientas.modelo())
    st.table([{"Día": d["etiqueta"], "Fecha": d["fecha"], "Riesgo": f"{P.SIMBOLO[d['riesgo']]} {d['riesgo'].upper()}",
               "Confianza": c} for d, c in zip(pron["dias"], conf)])
    if (pron.get("datos") or {}).get("es_demostrativo"):
        st.warning(P.AVISO_DEMO)
except herramientas.ApiError as exc:
    st.warning("No puedo consultar el modelo ahora. No hay pronóstico disponible.")
    st.caption(f"Detalle técnico: {exc}")
e2.info(P.ETIQUETA_MODO.get(modo_datos, "Reproducción histórica"), icon="🕒")

# --- Chat ---
if "bot" not in st.session_state:
    st.session_state.bot = Chatbot()
    st.session_state.msgs = [("assistant", P.SALUDO)]


def enviar(texto: str) -> None:
    r = st.session_state.bot.responder(texto, fecha.isoformat())
    st.session_state.msgs += [("user", texto), ("assistant", r.texto)]


if st.button("Hablar con una persona"):
    enviar("Quiero hablar con una persona")
if pregunta := st.chat_input("Escribe tu pregunta, por ejemplo: ¿Puedo aporcar esta semana?"):
    enviar(pregunta)

for rol, texto in st.session_state.msgs:
    with st.chat_message(rol):
        st.markdown(texto)