import io
import zipfile
from pathlib import Path

import streamlit as st

from common import (
    current_engine,
    get_model,
    progress_ui,
    render_params,
    safe_name,
    synthesize_to_file,
)
from engines import split_text
from people import Person, list_people

engine = current_engine()

st.header("🗣️ Gerar fala com os perfis de voz")

if not engine.available():
    st.warning(f"{engine.label} não está baixado. Vá em **Modelos offline** para baixá-lo.")

all_people = list_people()
people = {p.slug: p for p in all_people if p.voices()}
if not people:
    st.info("Nenhum perfil com voz gravada ainda. Cadastre em **Perfis de voz**.")
    st.page_link("views/perfis.py", label="Cadastrar perfil de voz", icon="👥")
    st.stop()


# ---------------------------------------------------------------- quem fala
def select_all():
    st.session_state["synth_people"] = list(people)


# Descarta perfis apagados da seleção; com um perfil só, já vem marcado.
default = list(people) if len(people) == 1 else []
st.session_state["synth_people"] = [
    s for s in st.session_state.get("synth_people", default) if s in people
]
c1, c2 = st.columns([5, 1], vertical_alignment="bottom")
slugs = c1.multiselect(
    "Perfis de voz", list(people), format_func=lambda s: people[s].name, key="synth_people",
    placeholder="Escolha um ou mais perfis",
    help="Cada perfil escolhido gera o seu próprio áudio.",
)
c2.button("Todos", on_click=select_all, disabled=len(slugs) == len(people), width="stretch")

no_voice = [p.name for p in all_people if p.slug not in people]
if no_voice:
    st.caption("Ainda sem voz gravada: " + ", ".join(no_voice))


# ---------------------------------------------------------------- o que falar
def pick_voice(person: Person) -> str:
    """Voz do perfil. Só pergunta se a pessoa tiver mais de uma."""
    voices = [v.name for v in person.voices()]
    if len(voices) == 1:
        return str(person.dir / voices[0])
    chosen = st.selectbox(f"Voz de {person.name}", voices, key=f"synth_voice_{person.slug}",
                          index=voices.index(person.default_voice().name))
    return str(person.dir / chosen)


def parts_caption(text: str):
    n = len(split_text(text, engine.max_chars))
    if n > 1:
        st.caption(f"Texto longo: será gerado em {n} partes e emendado automaticamente.")


per_person = len(slugs) > 1 and st.toggle("Texto diferente para cada perfil", key="synth_per_person")

shared_text = ""
if not per_person:
    shared_text = st.text_area("Texto", height=160, key="synth_text",
                               placeholder="Digite o texto que cada perfil escolhido vai falar...")
    parts_caption(shared_text)

jobs: list[tuple[Person, str, str]] = []  # (pessoa, voz, texto)
without_text = []
for slug in slugs:
    person = people[slug]
    text = shared_text
    if per_person:
        with st.container(border=True):
            text = st.text_area(f"Texto de {person.name}", height=100, key=f"synth_text_{slug}")
            parts_caption(text)
            voice = pick_voice(person)
    else:
        voice = pick_voice(person)
    if text.strip():
        jobs.append((person, voice, text.strip()))
    else:
        without_text.append(person.name)
if per_person and jobs and without_text:
    st.caption("Sem texto, não serão gerados: " + ", ".join(without_text))

# ---------------------------------------------------------------- opções comuns
langs = engine.languages
lang_codes = list(langs)
col_lang, col_name = st.columns(2)
with col_lang:
    language = st.selectbox(
        "Idioma",
        lang_codes,
        index=lang_codes.index(engine.default_language),
        format_func=lambda c: f"{langs[c]} ({c})",
        key=f"lang_{engine.key}",
    )
with col_name:
    out_name = st.text_input("Nome do arquivo (opcional)", placeholder="o nome do perfil é acrescentado")

with st.expander("Parâmetros avançados"):
    params = render_params(engine)

# ---------------------------------------------------------------- gerar
label = f"Gerar {len(jobs)} áudios" if len(jobs) > 1 else "Gerar áudio"
if st.button(label, type="primary", disabled=not (jobs and engine.available())):
    with st.spinner(f"Carregando {engine.label}..."):
        get_model(engine)  # carrega antes, para a barra medir só a geração
    results = st.session_state["last_outputs"] = []
    for i, (person, voice, text) in enumerate(jobs, start=1):
        progress, clear_progress = progress_ui(f"Perfil {i}/{len(jobs)} · {person.name}")
        prefix = f"{safe_name(out_name)}_{person.slug}" if out_name.strip() else person.slug
        try:
            path, elapsed = synthesize_to_file(engine, text, language, params, voice,
                                               prefix=prefix, progress=progress)
            results.append({"name": person.name, "path": str(path), "elapsed": elapsed})
        except Exception as exc:  # um perfil com erro não impede os outros
            st.error(f"Falha ao gerar a fala de {person.name}: {exc}")
        clear_progress()

# ---------------------------------------------------------------- resultados
outputs = [r for r in st.session_state.get("last_outputs", []) if Path(r["path"]).exists()]
if outputs:
    st.divider()
    st.subheader("Áudios gerados")
for r in outputs:
    path = Path(r["path"])
    with st.container(border=True):
        c1, c2 = st.columns([4, 1], vertical_alignment="center")
        c1.markdown(f"**{r['name']}** · {r['elapsed']:.0f} s para gerar · `output/{path.name}`")
        c2.download_button("Baixar WAV", data=path.read_bytes(), file_name=path.name,
                           mime="audio/wav", key=f"dl_{path.name}", width="stretch")
        st.audio(str(path))
if len(outputs) > 1:
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as zf:
        for r in outputs:
            zf.write(r["path"], Path(r["path"]).name)
    st.download_button("Baixar todos (ZIP)", data=buffer.getvalue(),
                       file_name="localvoice.zip", mime="application/zip")
