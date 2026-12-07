from pathlib import Path

import streamlit as st

from common import (
    current_engine,
    current_person,
    get_model,
    progress_ui,
    render_params,
    safe_name,
    synthesize_to_file,
)
from engines import Segment, split_text
from people import list_people, match_person, parse_script

SINGLE, DIALOGUE = "Uma pessoa", "Diálogo (várias pessoas)"

engine = current_engine()

st.header("🗣️ Gerar áudio com voz clonada")

if not engine.available():
    st.warning(f"{engine.label} não está baixado. Vá em **Modelos offline** para baixá-lo.")

mode = st.segmented_control(
    "Modo", [SINGLE, DIALOGUE], default=SINGLE, key="synth_mode",
) or SINGLE


# ---------------------------------------------------------------- montar trechos
def single_person_segments() -> tuple[list[Segment], str]:
    person = current_person()
    voice_path = st.session_state.get("voice_path")
    if person and voice_path:
        st.caption(f"Motor: **{engine.label}** · Pessoa: **{person.name}** · "
                   f"Voz: `{Path(voice_path).name}` (troque na barra lateral)")
    else:
        st.warning("Escolha uma pessoa com voz na barra lateral.")

    text = st.text_area("Texto", height=160, key="single_text",
                        placeholder="Digite o texto que será falado com a voz escolhida...")
    n = len(split_text(text, engine.max_chars))
    if n > 1:
        st.caption(f"Texto longo: será gerado em {n} partes e emendado automaticamente.")
    if not (text.strip() and voice_path):
        return [], ""
    prefix = person.slug if person else "audio"
    return [Segment(text.strip(), voice_path, person.name if person else "")], prefix


def dialogue_segments() -> tuple[list[Segment], str]:
    people = [p for p in list_people() if p.voices()]
    if len(people) < 1:
        st.warning("Nenhuma pessoa tem voz ainda. Grave em **Treinar gravação**.")
        return [], ""

    example = "\n".join(
        f"{p.name}: {fala}" for p, fala in zip(
            (people * 2)[:3],
            ["Oi! Tudo bem com você?", "Tudo ótimo, e por aí? Quanto tempo!", "Pois é, vamos marcar um café."],
        )
    )
    st.caption(
        "Uma fala por linha, no formato `Nome: fala`. Linhas sem nome continuam a fala anterior. "
        "Pessoas com voz: " + ", ".join(f"**{p.name}**" for p in people)
    )
    script = st.text_area("Roteiro", height=220, key="dialogue_script", placeholder=example)
    if not script.strip():
        return [], ""

    try:
        lines = parse_script(script)
    except ValueError as exc:
        st.error(str(exc))
        return [], ""

    speakers = list(dict.fromkeys(line.speaker for line in lines))
    unknown = [s for s in speakers if match_person(s, people) is None]
    if unknown:
        st.error(
            "Sem voz cadastrada para: " + ", ".join(f"**{s}**" for s in unknown)
            + ". Use um destes nomes: " + ", ".join(p.name for p in people)
            + ", ou cadastre a pessoa na barra lateral."
        )
        return [], ""

    st.markdown("**Vozes do diálogo**")
    voice_for = {}
    cols = st.columns(min(len(speakers), 3))
    for i, speaker in enumerate(speakers):
        person = match_person(speaker, people)
        voices = person.voices()
        default = person.default_voice()
        with cols[i % len(cols)]:
            count = sum(1 for line in lines if line.speaker == speaker)
            chosen = st.selectbox(
                f"{speaker} ({count} fala{'s' if count > 1 else ''})",
                voices,
                index=voices.index(default),
                format_func=lambda v: v.name,
                key=f"dlg_voice_{person.slug}",
            )
            voice_for[speaker] = str(chosen)

    segments = [Segment(line.text, voice_for[line.speaker], line.speaker) for line in lines]
    return segments, "dialogo"


segments, prefix = single_person_segments() if mode == SINGLE else dialogue_segments()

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
    out_name = st.text_input("Nome do arquivo (opcional)", placeholder=prefix or "audio")

with st.expander("Parâmetros avançados"):
    params = render_params(engine)
    segment_pause = 0.5
    if mode == DIALOGUE:
        segment_pause = st.slider("Pausa entre falas (s)", 0.0, 2.0, 0.5, 0.1)

ready = bool(segments) and engine.available()
if st.button("Gerar áudio", type="primary", disabled=not ready):
    with st.spinner(f"Carregando {engine.label}..."):
        get_model(engine)  # carrega antes, para a barra medir só a geração
    progress, clear_progress = progress_ui()
    try:
        path, elapsed = synthesize_to_file(
            engine, segments, language, params,
            prefix=safe_name(out_name, prefix) if out_name.strip() else prefix,
            progress=progress,
            segment_pause=segment_pause,
        )
    except Exception as exc:  # mostra o erro na UI em vez de derrubar o app
        clear_progress()
        st.error(f"Falha na geração: {exc}")
        st.stop()
    clear_progress()
    st.session_state["last_output"] = str(path)
    st.session_state["last_elapsed"] = elapsed

last = st.session_state.get("last_output")
if last and Path(last).exists():
    st.success(f"Gerado em {st.session_state['last_elapsed']:.2f}s → `output/{Path(last).name}`")
    st.audio(last)
    st.download_button(
        "Baixar WAV",
        data=Path(last).read_bytes(),
        file_name=Path(last).name,
        mime="audio/wav",
    )
