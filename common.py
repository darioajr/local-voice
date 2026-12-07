"""Caminhos, carregamento do modelo e utilidades compartilhadas pelas páginas."""

import io
import re
import shutil
import time
from datetime import datetime
from pathlib import Path

import numpy as np
import soundfile as sf
import streamlit as st

import threading

from engines import (
    BASE_DIR,
    DEFAULT_ENGINE,
    ENGINES,
    Engine,
    Progress,
    ProgressCallback,
    Segment,
    get_engine,
)
from people import VOICES_DIR, Person, get_person

OUTPUT_DIR = BASE_DIR / "output"

for _d in (VOICES_DIR, OUTPUT_DIR):
    _d.mkdir(parents=True, exist_ok=True)

RECORD_SAMPLE_RATE = 44100  # st.audio_input usa 16 kHz por padrão: perde agudos da voz


# ---------------------------------------------------------------- sessão
def current_engine() -> Engine:
    return get_engine(st.session_state.get("engine_key", DEFAULT_ENGINE))


def current_person() -> Person | None:
    slug = st.session_state.get("person_slug")
    return get_person(slug) if slug else None


@st.cache_resource
def generation_lock() -> threading.Lock:
    """Uma geração por vez no servidor: o modelo é compartilhado entre todas as sessões
    (várias pessoas usando o app ao mesmo tempo) e não suporta gerações simultâneas."""
    return threading.Lock()


@st.cache_resource(show_spinner="Carregando modelo (a primeira vez demora)...", max_entries=1)
def load_model(engine_key: str, device: str, local: bool):
    """max_entries=1: trocar de motor libera o anterior da memória.
    `local` entra na chave do cache para recarregar quando a cópia offline aparece."""
    return get_engine(engine_key).load(device)


def get_model(engine: Engine):
    return load_model(engine.key, engine.device(), engine.local_ready())


def render_params(engine: Engine) -> dict:
    """Desenha os sliders do motor (em duas colunas) e devolve {param: valor}."""
    values = {}
    cols = st.columns(2)
    for i, p in enumerate(engine.params):
        with cols[i % 2]:
            if p.integer:
                values[p.key] = st.slider(p.label, int(p.min), int(p.max), int(p.default), int(p.step),
                                          help=p.help or None, key=f"{engine.key}_{p.key}")
            else:
                values[p.key] = st.slider(p.label, float(p.min), float(p.max), float(p.default), float(p.step),
                                          help=p.help or None, key=f"{engine.key}_{p.key}")
    return values


TOKENS_PER_SECOND = 25  # tokens de fala do Chatterbox por segundo de áudio


def progress_ui():
    """Barra de progresso ao vivo. Retorna (callback, função para limpar a barra)."""
    bar = st.progress(0.0, text="Preparando...")
    detail = st.empty()
    start = time.time()
    last_draw = [0.0]

    def callback(p: Progress):
        now = time.time()
        # Redesenha no máximo 4x por segundo durante a geração de tokens.
        if p.tokens and now - last_draw[0] < 0.25:
            return
        last_draw[0] = now
        done = p.chunk + (p.tokens / p.max_tokens if p.max_tokens else 0)
        who = f"{p.speaker} · " if p.speaker else ""
        label = f"Parte {p.chunk + 1}/{p.total_chunks} · {who}{p.stage}"
        if p.tokens:
            label += f" · ~{p.tokens / TOKENS_PER_SECOND:.1f} s de áudio"
        label += f" · {now - start:.0f} s decorridos"
        bar.progress(min(done / p.total_chunks, 1.0), text=label)
        detail.caption(f"“{p.text[:200]}{'…' if len(p.text) > 200 else ''}”")

    def clear():
        bar.empty()
        detail.empty()

    return callback, clear


def synthesize_to_file(engine: Engine, segments: list[Segment] | str, language: str,
                       params: dict, voice_path: str | None = None, prefix: str = "audio",
                       progress: ProgressCallback | None = None,
                       segment_pause: float = 0.5) -> tuple[Path, float]:
    """Gera o áudio (um texto ou vários trechos com vozes diferentes), salva em output/
    e retorna (caminho, segundos gastos). Espera na fila se outra sessão estiver gerando."""
    if isinstance(segments, str):
        segments = [Segment(segments, voice_path)]
    model = get_model(engine)

    lock = generation_lock()
    if not lock.acquire(blocking=False):
        waiting = st.info("⏳ Outra geração está em andamento no servidor. Aguardando a vez...")
        lock.acquire()
        waiting.empty()
    try:
        start = time.time()
        wav, sr = engine.synthesize_segments(model, segments, language, progress=progress,
                                             segment_pause=segment_pause, **params)
    finally:
        lock.release()

    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    path = OUTPUT_DIR / f"{prefix}_{engine.key}_{stamp}.wav"
    sf.write(path, wav, sr, subtype="PCM_16")
    return path, time.time() - start


# ---------------------------------------------------------------- arquivos
def safe_name(name: str, fallback: str = "voz") -> str:
    name = re.sub(r"[^\w\-]+", "_", name.strip()).strip("_")
    return name or fallback


def list_outputs() -> list[Path]:
    return sorted(OUTPUT_DIR.glob("*.wav"), key=lambda p: p.stat().st_mtime, reverse=True)


def dir_size(path: Path) -> int:
    return sum(f.stat().st_size for f in path.rglob("*") if f.is_file())


def human_size(n: float) -> str:
    for unit in ("B", "KB", "MB", "GB"):
        if n < 1024:
            return f"{n:.1f} {unit}"
        n /= 1024
    return f"{n:.1f} TB"


def remove_local_models(engine: Engine):
    shutil.rmtree(engine.local_dir, ignore_errors=True)


# ---------------------------------------------------------------- análise de áudio
def read_audio(data: bytes) -> tuple[np.ndarray, int]:
    audio, sr = sf.read(io.BytesIO(data), dtype="float32", always_2d=True)
    return audio.mean(axis=1), sr


def analyze_audio(audio: np.ndarray, sr: int) -> dict:
    """Métricas simples de qualidade de uma gravação de referência."""
    duration = len(audio) / sr if sr else 0.0
    if len(audio) == 0:
        return {"duration": 0.0, "peak_db": -120.0, "clip_pct": 0.0, "snr_db": 0.0, "issues": ["Áudio vazio."]}

    peak = float(np.max(np.abs(audio)))
    peak_db = 20 * np.log10(max(peak, 1e-9))
    clip_pct = float(np.mean(np.abs(audio) >= 0.99) * 100)

    frame = max(int(0.025 * sr), 1)
    n = len(audio) // frame
    if n >= 4:
        rms = np.sqrt(np.mean(audio[: n * frame].reshape(n, frame) ** 2, axis=1) + 1e-12)
        rms_db = 20 * np.log10(rms)
        noise_db = float(np.percentile(rms_db, 10))
        speech_db = float(np.percentile(rms_db, 90))
        snr_db = speech_db - noise_db
    else:
        snr_db = 0.0

    issues = []
    if duration < 5:
        issues.append("Muito curto: grave pelo menos 5 s.")
    if peak_db < -20:
        issues.append("Volume baixo: aproxime-se do microfone ou aumente o ganho.")
    if clip_pct > 0.1:
        issues.append("Distorção (clipping): afaste-se ou reduza o ganho.")
    if snr_db < 20:
        issues.append("Ruído de fundo alto: procure um ambiente mais silencioso.")

    return {
        "duration": duration,
        "peak_db": peak_db,
        "clip_pct": clip_pct,
        "snr_db": snr_db,
        "issues": issues,
    }


def show_audio_metrics(metrics: dict):
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Duração", f"{metrics['duration']:.1f} s")
    c2.metric("Pico", f"{metrics['peak_db']:.1f} dBFS")
    c3.metric("Clipping", f"{metrics['clip_pct']:.2f} %")
    c4.metric("Sinal/ruído", f"{metrics['snr_db']:.0f} dB")
    if metrics["issues"]:
        for issue in metrics["issues"]:
            st.warning(issue)
    else:
        st.success("Boa gravação: volume, ruído e duração adequados.")
