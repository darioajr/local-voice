from pathlib import Path

import librosa
import numpy as np
import soundfile as sf
import streamlit as st

from common import (
    RECORD_SAMPLE_RATE,
    analyze_audio,
    current_engine,
    get_model,
    progress_ui,
    read_audio,
    safe_name,
    show_audio_metrics,
    synthesize_to_file,
)
from people import list_people
from training_texts import PASSAGES, PHONEME_CHECKLIST

st.header("🎤 Treinar gravação")

people = {p.slug: p for p in list_people()}
if not people:
    st.info("Nenhum perfil cadastrado ainda. Cadastre em **Perfis de voz**.")
    st.page_link("views/perfis.py", label="Cadastrar perfil de voz", icon="👥")
    st.stop()
if st.session_state.get("person_slug") not in people:
    st.session_state["person_slug"] = next(iter(people))
person = people[st.selectbox("Quem vai gravar", list(people), format_func=lambda s: people[s].name,
                             key="person_slug")]
st.caption(f"Gravações salvas em `voices/{person.slug}/`.")
st.write(
    "Leia cada trecho em voz alta e grave. Os trechos cobrem todos os sons do português "
    "(vogais, nasais, ditongos, consoantes, encontros) e vários tons de fala. "
    "No fim, junte os melhores takes numa **voz de referência**."
)

with st.expander("ℹ️ Como a clonagem usa sua gravação"):
    st.markdown(
        """
- Os motores (Chatterbox e XTTS v2) clonam voz **sem treinar o modelo** (zero-shot): eles
  analisam o áudio de referência toda vez que geram uma fala. Gravar mais não altera o
  modelo; muda só a referência.
- **Chatterbox** usa principalmente os **primeiros ~10 segundos** para timbre, ritmo e
  estilo, e o áudio inteiro para a "impressão digital" do falante.
- **XTTS v2** analisa até os primeiros **30 s** (ajustável em *Máx. de referência*).
- Por isso: coloque o take mais limpo e natural no começo (o trecho *Apresentação* foi
  feito para isso) e mantenha a referência entre 20 e 60 s com sons variados.

**Dicas de gravação**
1. Ambiente silencioso, sem eco (quarto com cortinas/roupas ajuda).
2. Microfone a 15–20 cm da boca, sempre na mesma distância.
3. Fale no seu tom natural, sem forçar. Respeite pontuação e pausas.
4. Deixe ~1 s de silêncio antes e depois de falar. Errou? Grave o trecho de novo.
"""
    )

with st.expander("🔤 Sons cobertos pelo roteiro"):
    st.table({"Grupo": list(PHONEME_CHECKLIST), "Exemplos no texto": list(PHONEME_CHECKLIST.values())})


def take_path(passage_id: str) -> Path:
    return person.takes_dir / f"{passage_id}.wav"


done = [p for p in PASSAGES if take_path(p["id"]).exists()]
st.progress(len(done) / len(PASSAGES), text=f"{len(done)} de {len(PASSAGES)} trechos gravados")

# ---------------------------------------------------------------- trechos
tabs = st.tabs([("✅ " if p in done else "") + p["title"] for p in PASSAGES])
for tab, passage in zip(tabs, PASSAGES):
    with tab:
        st.caption(f"**Estilo:** {passage['style']}  \n**Objetivo:** {passage['goal']}")
        st.markdown(
            f"<div style='font-size:1.45rem;line-height:1.8;padding:1rem 1.25rem;"
            f"border-left:4px solid #ff4b4b;background:rgba(127,127,127,.08);"
            f"border-radius:.5rem'>{passage['text'].format(nome=person.name)}</div>",
            unsafe_allow_html=True,
        )
        st.caption("Sons: " + " · ".join(passage["covers"]))

        recording = st.audio_input(
            "Gravar este trecho",
            sample_rate=RECORD_SAMPLE_RATE,
            key=f"rec_{person.slug}_{passage['id']}",
        )
        target = take_path(passage["id"])

        if recording is not None:
            audio, sr = read_audio(recording.getvalue())
            show_audio_metrics(analyze_audio(audio, sr))
            if st.button("Salvar take", type="primary", key=f"save_{person.slug}_{passage['id']}"):
                sf.write(target, audio, sr, subtype="PCM_16")
                st.rerun()
        elif target.exists():
            st.success("Take salvo.")
            st.audio(str(target))
            audio, sr = sf.read(target, dtype="float32")
            show_audio_metrics(analyze_audio(audio, sr))
            if st.button("Apagar take", key=f"del_{person.slug}_{passage['id']}"):
                target.unlink(missing_ok=True)
                st.rerun()

# ---------------------------------------------------------------- montar referência
st.divider()
st.subheader("🧩 Montar voz de referência")

saved = [p for p in PASSAGES if take_path(p["id"]).exists()]
if not saved:
    st.info("Grave e salve pelo menos um trecho para montar a voz.")
else:
    titles = {p["id"]: p["title"] for p in saved}
    chosen = st.multiselect(
        "Takes, na ordem em que entram (o primeiro define o estilo)",
        list(titles),
        default=list(titles),
        format_func=titles.get,
    )
    c1, c2, c3 = st.columns(3)
    voice_name = c1.text_input("Nome da voz", value=person.slug, key=f"voice_name_{person.slug}")
    gap = c2.slider("Pausa entre takes (s)", 0.0, 1.5, 0.4, 0.1)
    trim_db = c3.slider(
        "Corte de silêncio (dB)", 20, 60, 35, 5,
        help="Remove silêncio no início/fim de cada take. Menor = corta mais.",
    )

    target_voice = person.dir / f"{safe_name(voice_name)}.wav"
    if target_voice.exists():
        st.warning(f"`voices/{person.slug}/{target_voice.name}` já existe e será sobrescrito.")

    if st.button("Montar e salvar voz", type="primary", disabled=not chosen):
        pieces = []
        for pid in chosen:
            audio, sr = sf.read(take_path(pid), dtype="float32", always_2d=True)
            audio = audio.mean(axis=1)
            if sr != RECORD_SAMPLE_RATE:
                audio = librosa.resample(audio, orig_sr=sr, target_sr=RECORD_SAMPLE_RATE)
            audio, _ = librosa.effects.trim(audio, top_db=trim_db)
            pieces.append(audio)
            pieces.append(np.zeros(int(gap * RECORD_SAMPLE_RATE), dtype=np.float32))
        combined = np.concatenate(pieces[:-1]) if pieces else np.zeros(0, dtype=np.float32)
        peak = float(np.max(np.abs(combined))) if combined.size else 0.0
        if peak > 0:
            combined = combined * (10 ** (-1 / 20) / peak)  # normaliza pico em -1 dBFS
        sf.write(target_voice, combined, RECORD_SAMPLE_RATE, subtype="PCM_16")
        st.session_state["built_voice"] = str(target_voice)
        st.rerun()

    built = st.session_state.get("built_voice")
    if built and Path(built).exists() and Path(built).parent == person.dir:
        st.success(f"Voz salva em `voices/{person.slug}/{Path(built).name}`. Já pode ser usada em **Sintetizar**.")
        st.audio(built)
        audio, sr = sf.read(built, dtype="float32")
        show_audio_metrics(analyze_audio(audio, sr))

        test_text = st.text_input(
            "Frase de teste",
            value="Agora estou ouvindo a minha própria voz gerada pelo computador. Ficou parecida?",
        )
        engine = current_engine()
        if st.button(f"Ouvir teste com esta voz ({engine.label})", disabled=not engine.available()):
            defaults = {p.key: p.default for p in engine.params}
            with st.spinner(f"Carregando {engine.label}..."):
                get_model(engine)
            progress, clear_progress = progress_ui()
            try:
                out, _ = synthesize_to_file(engine, test_text, "pt", defaults, voice_path=built,
                                            prefix=f"teste_{person.slug}", progress=progress)
                clear_progress()
                st.audio(str(out))
            except Exception as exc:
                clear_progress()
                st.error(f"Falha na geração: {exc}")

# ---------------------------------------------------------------- gravação livre
st.divider()
with st.expander("🎙️ Gravação livre ou envio de arquivo"):
    st.write("Para usar um áudio próprio (10–60 s, limpo) como referência, sem o roteiro.")
    free_name = st.text_input("Nome da voz", value=f"{person.slug}_livre", key=f"free_name_{person.slug}")
    c1, c2 = st.columns(2)
    recorded = c1.audio_input("Gravar", sample_rate=RECORD_SAMPLE_RATE, key=f"free_rec_{person.slug}")
    uploaded = c2.file_uploader("Enviar arquivo", type=["wav", "mp3", "flac", "ogg"],
                                key=f"free_up_{person.slug}")
    source = recorded or uploaded
    if source is not None:
        try:
            audio, sr = read_audio(source.getvalue())
            show_audio_metrics(analyze_audio(audio, sr))
        except Exception:
            st.caption("Não foi possível analisar este formato; ele ainda pode ser salvo.")
        ext = Path(source.name).suffix.lower() or ".wav"
        target = person.dir / f"{safe_name(free_name)}{ext}"
        if target.exists():
            st.warning(f"`voices/{person.slug}/{target.name}` já existe e será sobrescrito.")
        if st.button("Salvar voz", type="primary", key=f"free_save_{person.slug}"):
            target.write_bytes(source.getvalue())
            st.success(f"Voz salva em `voices/{person.slug}/{target.name}`.")
            st.rerun()
