"""Interface Streamlit para o LocalVoice (clonagem de voz com vários perfis).

Uso:
    .venv/bin/streamlit run app.py
"""

import streamlit as st

st.set_page_config(page_title="LocalVoice", page_icon="🎙️", layout="wide")

from engines import DEFAULT_ENGINE, ENGINES  # noqa: E402

# O Streamlit descarta o estado dos widgets ao trocar de página; reatribuir preserva.
for _key in ("person_slug", "synth_people", "synth_text", "synth_per_person"):
    if _key in st.session_state:
        st.session_state[_key] = st.session_state[_key]

nav = st.navigation(
    {
        "Voz": [
            st.Page("views/perfis.py", title="Perfis de voz", icon="👥"),
            st.Page("views/treinar.py", title="Treinar gravação", icon="🎤"),
            st.Page("views/sintetizar.py", title="Sintetizar", icon="🗣️", default=True),
            st.Page("views/historico.py", title="Histórico", icon="📂"),
        ],
        "Configuração": [
            st.Page("views/modelos.py", title="Modelos offline", icon="💾"),
        ],
    }
)

with st.sidebar:
    st.title("🎙️ LocalVoice")
    st.caption("Clonagem de voz local, com vários motores")

    def engine_label(key: str) -> str:
        e = ENGINES[key]
        if e.local_ready():
            return f"{e.label} · offline"
        return f"{e.label} · online" if e.available() else f"{e.label} · não baixado"

    if st.session_state.get("engine_key") not in ENGINES:
        st.session_state["engine_key"] = DEFAULT_ENGINE
    engine_key = st.selectbox("Motor de voz", list(ENGINES), format_func=engine_label, key="engine_key")
    engine = ENGINES[engine_key]
    st.caption(engine.description)
    if not engine.available():
        st.warning(f"{engine.label} ainda não foi baixado. Baixe em **Modelos offline**.")
    c1, c2 = st.columns(2)
    c1.metric("Dispositivo", engine.device().upper())
    if engine.local_ready():
        mode = "Offline"
    elif engine.available():
        mode = "Online"
    else:
        mode = "—"
    c2.metric("Modelo", mode)

nav.run()
