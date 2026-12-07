"""Interface Streamlit para o LocalVoice (clonagem de voz com Chatterbox).

Uso:
    .venv/bin/streamlit run app.py
"""

import streamlit as st

st.set_page_config(page_title="LocalVoice", page_icon="🎙️", layout="wide")

from engines import DEFAULT_ENGINE, ENGINES  # noqa: E402
from people import create_person, delete_person, list_people, rename_person  # noqa: E402


def manage_people(person):
    with st.expander("👥 Gerenciar pessoas"):
        new_name = st.text_input("Nome da nova pessoa", key="new_person_name")
        if st.button("Adicionar pessoa", disabled=not new_name.strip()):
            try:
                created = create_person(new_name)
                st.session_state["pending_person"] = created.slug
                st.rerun()
            except ValueError as exc:
                st.error(str(exc))

        if person is None:
            return
        st.divider()
        renamed = st.text_input("Renomear pessoa atual", value=person.name, key=f"rename_{person.slug}")
        if st.button("Salvar nome", disabled=renamed.strip() in ("", person.name)):
            rename_person(person, renamed)
            st.rerun()

        st.divider()
        confirm = st.checkbox(f"Apagar {person.name} com todas as gravações e vozes",
                              key=f"confirm_del_{person.slug}")
        if st.button("Apagar pessoa", disabled=not confirm, type="secondary"):
            delete_person(person)
            st.session_state.pop("person_slug", None)
            st.rerun()


def person_and_voice():
    """Escolha de pessoa e voz de referência. Guarda person_slug e voice_path na sessão."""
    # Páginas pedem trocas via pending_* (o widget já existe quando elas rodam).
    if "pending_person" in st.session_state:
        st.session_state["person_slug"] = st.session_state.pop("pending_person")
    if "pending_voice" in st.session_state:
        st.session_state["voice_select"] = st.session_state.pop("pending_voice")

    people = list_people()
    person = None
    if people:
        slugs = [p.slug for p in people]
        if st.session_state.get("person_slug") not in slugs:
            st.session_state["person_slug"] = slugs[0]
        names = {p.slug: p.name for p in people}
        slug = st.selectbox("Pessoa", slugs, format_func=names.get, key="person_slug")
        person = next(p for p in people if p.slug == slug)
    else:
        st.info("Nenhuma pessoa cadastrada. Adicione abaixo.")

    st.session_state["voice_path"] = select_voice(person) if person else None
    manage_people(person)


def select_voice(person) -> str | None:
    voices = person.voices()
    if not voices:
        st.warning(f"{person.name} ainda não tem voz. Crie em **Treinar gravação**.")
        return None
    vnames = [v.name for v in voices]
    if st.session_state.get("voice_select") not in vnames:
        st.session_state["voice_select"] = person.default_voice().name
    chosen = st.selectbox("Voz de referência", vnames, key="voice_select")
    path = str(person.dir / chosen)
    st.audio(path)
    return path

nav = st.navigation(
    {
        "Voz": [
            st.Page("views/sintetizar.py", title="Sintetizar", icon="🗣️", default=True),
            st.Page("views/treinar.py", title="Treinar gravação", icon="🎤"),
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

    st.divider()
    person_and_voice()

nav.run()
