"""Streamlit entry point. Transport and measurement run on the Python server."""
from pathlib import Path
from secrets import randbits

import streamlit as st
import streamlit.components.v1 as components

from physics import Settings, acquire, read_point, zero_series


ROOT = Path(__file__).resolve().parent
st.set_page_config(page_title="Franck–Hertz · Laboratorio de física", page_icon="⚛",
                   layout="wide", initial_sidebar_state="collapsed")
st.markdown("""
<style>
html,body,[data-testid="stAppViewContainer"],.stApp {background:#0b1423}
header[data-testid="stHeader"],#MainMenu,footer,[data-testid="stToolbar"] {display:none}
[data-testid="stMainBlockContainer"] {max-width:none;padding:0}
[data-testid="stVerticalBlock"] {gap:0}
iframe[title*="franck_hertz"] {width:100%;height:100dvh!important;display:block;border:0}
[data-testid="stMain"] {overflow:hidden}
</style>
""", unsafe_allow_html=True)

laboratory = components.declare_component("franck_hertz", path=str(ROOT / "static"))
last = st.session_state.get("reply", {})
request = laboratory(reply=last, key="laboratory", default=None)
if isinstance(request, dict) and request.get("id") and request["id"] != last.get("id"):
    reply = {"id": request["id"], "action": request.get("action")}
    try:
        correction = float(request.get("correction", 0))
        seed = randbits(32)
        if reply["action"] == "zero":
            reply["series"] = zero_series(correction, seed)
        elif reply["action"] == "scan":
            settings = Settings(**{k: float(v) for k, v in request["settings"].items()})
            reply["run"] = acquire(settings, correction, seed)
        elif reply["action"] == "point":
            settings = Settings(temperature=float(request["temperature"]), brake=float(request["brake"]))
            reply["point"] = read_point(settings, float(request["voltage"]), correction, seed)
        else:
            raise ValueError("Operación desconocida.")
    except (ValueError, TypeError, KeyError, OverflowError) as error:
        reply["error"] = str(error)
    st.session_state.reply = reply
    st.rerun()
