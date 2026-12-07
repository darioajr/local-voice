from pathlib import Path

import streamlit as st

from common import RECORD_SAMPLE_RATE, analyze_audio, read_audio, show_audio_metrics
from people import Person, create_person, delete_person, list_people, rename_person


def new_profile_form():
    # O número entra nas chaves dos widgets: ao cadastrar, muda e o formulário volta vazio.
    n = st.session_state.setdefault("new_profile_n", 0)
    name = st.text_input("Nome", key=f"new_name_{n}", placeholder="Ex.: Maria")
    c1, c2 = st.columns(2)
    recorded = c1.audio_input("Gravar a voz (10 a 60 s)", sample_rate=RECORD_SAMPLE_RATE, key=f"new_rec_{n}")
    uploaded = c2.file_uploader("Ou enviar um áudio", type=["wav", "mp3", "flac", "ogg"], key=f"new_up_{n}")
    source = recorded or uploaded
    st.caption(
        "A voz é opcional agora: dá para cadastrar só o nome e gravar depois em **Treinar gravação** "
        "(melhor qualidade). Cadastre apenas a voz de quem autorizou."
    )
    if source is not None:
        try:
            show_audio_metrics(analyze_audio(*read_audio(source.getvalue())))
        except Exception:
            st.caption("Não foi possível analisar este formato; ele ainda pode ser salvo.")

    if st.button("Cadastrar perfil", type="primary", disabled=not name.strip()):
        try:
            person = create_person(name)
        except ValueError as exc:
            st.error(str(exc))
            return
        if source is not None:
            ext = Path(source.name).suffix.lower() or ".wav"
            (person.dir / f"{person.slug}{ext}").write_bytes(source.getvalue())
        st.session_state["new_profile_n"] = n + 1
        st.session_state["profile_created"] = person.name
        st.rerun()


def profile_card(person: Person):
    voices = person.voices()
    with st.container(border=True):
        c1, c2, c3 = st.columns([4, 1, 1], vertical_alignment="center")
        status = f"✅ {len(voices)} voz{'es' if len(voices) > 1 else ''}" if voices else "⚠️ sem voz gravada"
        c1.markdown(f"**{person.name}** · {status}")
        if c2.button("🎤 Gravar", key=f"rec_{person.slug}", width="stretch"):
            st.session_state["person_slug"] = person.slug
            st.switch_page("views/treinar.py")
        with c3.popover("Editar", width="stretch"):
            edit_profile(person)
        for voice in voices:
            if len(voices) > 1:
                st.caption(voice.name)
            st.audio(str(voice))


def edit_profile(person: Person):
    renamed = st.text_input("Nome", value=person.name, key=f"rename_{person.slug}")
    if st.button("Salvar nome", key=f"rename_btn_{person.slug}",
                 disabled=renamed.strip() in ("", person.name)):
        rename_person(person, renamed)
        st.rerun()
    st.divider()
    confirm = st.checkbox(f"Apagar {person.name} com todas as gravações e vozes",
                          key=f"confirm_del_{person.slug}")
    if st.button("Apagar perfil", key=f"del_{person.slug}", disabled=not confirm):
        delete_person(person)
        st.rerun()


st.header("👥 Perfis de voz")
st.write("Cadastre quantas pessoas quiser. Depois, em **Sintetizar**, escolha quem vai falar.")

if created := st.session_state.pop("profile_created", None):
    st.toast(f"Perfil de {created} cadastrado.", icon="✅")

people = list_people()
with st.expander("➕ Cadastrar novo perfil", expanded=True):
    new_profile_form()

st.subheader(f"Cadastrados ({len(people)})")
if not people:
    st.info("Nenhum perfil ainda. Cadastre o primeiro acima.")
for person in people:
    profile_card(person)
