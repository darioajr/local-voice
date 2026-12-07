"""Motores de síntese de voz (TTS com clonagem) suportados pelo LocalVoice.

Cada motor declara os arquivos de que precisa, idiomas, parâmetros ajustáveis e
como carregar/gerar. Este módulo não depende do Streamlit, então serve tanto à
interface (app.py) quanto à linha de comando (synthesize.py).

Para adicionar um motor: crie uma subclasse de Engine e registre em ENGINES.
"""

from __future__ import annotations

import re
from collections.abc import Callable
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import torch

BASE_DIR = Path(__file__).resolve().parent
MODELS_ROOT = BASE_DIR / "models"


def detect_device() -> str:
    if torch.cuda.is_available():
        return "cuda"
    if torch.backends.mps.is_available():
        return "mps"
    return "cpu"


@contextmanager
def hf_offline():
    """Impede o huggingface_hub de acessar a rede enquanto o bloco roda."""
    from huggingface_hub import constants

    previous = constants.HF_HUB_OFFLINE
    constants.HF_HUB_OFFLINE = True
    try:
        yield
    finally:
        constants.HF_HUB_OFFLINE = previous


def split_text(text: str, max_chars: int) -> list[str]:
    """Divide em frases e agrupa até max_chars, para não estourar o limite de cada geração."""
    text = re.sub(r"\s+", " ", text).strip()
    if not text:
        return []
    pieces: list[str] = []
    for sentence in re.split(r"(?<=[.!?…;:])\s+", text):
        if len(sentence) <= max_chars:
            pieces.append(sentence)
        else:
            pieces.extend(_pack(sentence.split(" "), max_chars))
    return _pack(pieces, max_chars)


def trim_silence(wav: np.ndarray, sr: int, top_db: float = 40, pad: float = 0.05) -> np.ndarray:
    """Corta silêncio do começo e do fim (o XTTS às vezes gera segundos de silêncio nas
    pontas de falas curtas), mantendo `pad` segundos de folga para não cortar respiração."""
    import librosa

    if wav.size == 0:
        return wav
    _, (start, end) = librosa.effects.trim(wav, top_db=top_db)
    margin = int(pad * sr)
    return wav[max(start - margin, 0): min(end + margin, len(wav))]


def _pack(parts: list[str], max_chars: int) -> list[str]:
    """Junta pedaços consecutivos (separados por espaço) sem passar de max_chars."""
    packed: list[str] = []
    for part in parts:
        if packed and len(packed[-1]) + 1 + len(part) <= max_chars:
            packed[-1] = f"{packed[-1]} {part}"
        else:
            packed.append(part)
    return packed


@dataclass
class Progress:
    """Estado repassado ao callback de progresso durante a síntese."""
    chunk: int            # índice da parte atual (0-based)
    total_chunks: int
    text: str             # texto da parte atual
    tokens: int = 0       # tokens de fala gerados na parte (só motores que informam)
    max_tokens: int = 0
    stage: str = "gerando"
    speaker: str = ""     # quem fala (no modo diálogo)


@dataclass
class Segment:
    """Trecho de texto com a voz que deve falá-lo."""
    text: str
    voice_path: str
    speaker: str = ""


ProgressCallback = Callable[[Progress], None]


@contextmanager
def _watch_tqdm(module, on_step: Callable[[int, int], None]):
    """Troca o tqdm de um módulo por um que avisa on_step(passo, total) a cada iteração."""
    original = module.tqdm

    class WatchedTqdm(original):
        def __iter__(self):
            for i, item in enumerate(super().__iter__(), start=1):
                on_step(i, self.total or 0)
                yield item

    module.tqdm = WatchedTqdm
    try:
        yield
    finally:
        module.tqdm = original


@dataclass(frozen=True)
class Param:
    key: str
    label: str
    min: float
    max: float
    default: float
    step: float
    help: str = ""
    integer: bool = False


class Engine:
    key: str = ""
    label: str = ""
    description: str = ""
    repo_id: str = ""
    files: list[str] = []            # obrigatórios para carregar a cópia local
    optional_files: list[str] = []   # baixados se existirem, mas não exigidos
    size_hint: str = ""
    license_name: str = ""
    license_url: str = ""
    license_summary: str = ""
    license_required: bool = False   # exige aceite explícito antes do download
    hub_fallback: bool = False       # carrega do cache/servidor do HF sem cópia local
    languages: dict[str, str] = {}
    default_language: str = "pt"
    params: list[Param] = []

    @property
    def local_dir(self) -> Path:
        return MODELS_ROOT / self.key

    def local_ready(self) -> bool:
        return all(
            (self.local_dir / f).is_file() and (self.local_dir / f).stat().st_size > 0
            for f in self.files
        )

    def available(self) -> bool:
        return self.local_ready() or self.hub_fallback

    def device(self) -> str:
        return detect_device()

    def load(self, device: str):
        raise NotImplementedError

    max_chars: int = 250      # tamanho máximo de cada parte do texto
    pause_seconds: float = 0.25

    def prepare(self, model, voice_path: str, params: dict):
        """Analisa a voz de referência uma vez; o resultado é repassado a generate_chunk."""
        raise NotImplementedError

    def generate_chunk(self, model, cond, text: str, language: str, params: dict,
                       on_step: Callable[[int, int], None]) -> tuple[np.ndarray, int]:
        """Gera uma parte. Retorna (áudio mono float32, taxa de amostragem)."""
        raise NotImplementedError

    def synthesize(self, model, text: str, language: str, voice_path: str,
                   progress: ProgressCallback | None = None, **params) -> tuple[np.ndarray, int]:
        """Divide o texto, gera parte por parte e emenda com pausas curtas."""
        return self.synthesize_segments(model, [Segment(text, voice_path)], language,
                                        progress=progress, **params)

    def synthesize_segments(self, model, segments: list[Segment], language: str,
                            progress: ProgressCallback | None = None,
                            segment_pause: float = 0.5, **params) -> tuple[np.ndarray, int]:
        """Gera vários trechos, cada um com sua voz (ex.: diálogo), num áudio só.

        Cada voz é analisada uma única vez, mesmo que apareça em vários trechos.
        """
        jobs = [(seg, chunk) for seg in segments for chunk in split_text(seg.text, self.max_chars)]
        if not jobs:
            raise ValueError("Texto vazio.")
        notify = progress or (lambda _p: None)

        conds = {}
        for seg in segments:
            if seg.voice_path not in conds:
                notify(Progress(0, len(jobs), seg.text, speaker=seg.speaker,
                                stage=f"analisando a voz {seg.speaker or ''}".strip()))
                conds[seg.voice_path] = self.prepare(model, seg.voice_path, dict(params))

        pieces, sr = [], 24000
        for i, (seg, chunk) in enumerate(jobs):
            state = Progress(i, len(jobs), chunk, speaker=seg.speaker)
            notify(state)

            def on_step(step, total, state=state):
                state.tokens, state.max_tokens = step, total
                notify(state)

            wav, sr = self.generate_chunk(model, conds[seg.voice_path], chunk, language,
                                          dict(params), on_step)
            wav = trim_silence(wav, sr)  # as pausas entre partes ficam só as configuradas
            if pieces:
                same_segment = jobs[i - 1][0] is seg
                gap = self.pause_seconds if same_segment else segment_pause
                pieces.append(np.zeros(int(gap * sr), dtype=np.float32))
            pieces.append(wav)
        return np.concatenate(pieces), sr

    def after_download(self) -> str | None:
        """Downloads extras opcionais. Retorna aviso (str) se algo falhar."""
        return None


# ---------------------------------------------------------------- Chatterbox
class ChatterboxEngine(Engine):
    key = "chatterbox"
    label = "Chatterbox Multilingual"
    description = "Resemble AI. 23 idiomas, controle de expressividade, marca d'água inaudível (Perth)."
    repo_id = "ResembleAI/chatterbox"
    files = [
        "ve.pt",
        "t3_mtl23ls_v2.safetensors",
        "s3gen.pt",
        "grapheme_mtl_merged_expanded_v1.json",
        "conds.pt",
    ]
    size_hint = "~3,0 GB"
    license_name = "MIT"
    license_url = "https://huggingface.co/ResembleAI/chatterbox"
    license_summary = "Uso livre, inclusive comercial."
    hub_fallback = True
    # Usado só para chinês; o tokenizer busca via hf_hub_download(cache_dir=<pasta do modelo>).
    cangjie_file = "Cangjie5_TC.json"

    params = [
        Param("exaggeration", "Exaggeration (expressividade)", 0.25, 2.0, 0.5, 0.05,
              "Maior = fala mais emotiva/dramática."),
        Param("cfg_weight", "CFG weight (ritmo/aderência)", 0.0, 1.0, 0.5, 0.05,
              "Menor = fala mais lenta e deliberada."),
        Param("temperature", "Temperature", 0.05, 2.0, 0.8, 0.05),
        Param("repetition_penalty", "Repetition penalty", 1.0, 3.0, 2.0, 0.1),
    ]

    @property
    def languages(self) -> dict[str, str]:  # type: ignore[override]
        from chatterbox.mtl_tts import SUPPORTED_LANGUAGES

        return SUPPORTED_LANGUAGES

    def load(self, device: str):
        from chatterbox.mtl_tts import ChatterboxMultilingualTTS

        if self.local_ready():
            with hf_offline():
                return ChatterboxMultilingualTTS.from_local(self.local_dir, device)
        return ChatterboxMultilingualTTS.from_pretrained(device=device)

    # O modelo para em 1000 tokens (40 s) por geração, e cada token fica mais lento conforme
    # a parte cresce. Medido no M-series (MPS), texto de 541 caracteres:
    #   partes de 300 → 34 s de áudio em 306 s (e cortou falas: EOS forçado por repetição)
    #   partes de 160 → 45 s de áudio em 203 s (texto completo)
    max_chars = 160

    def prepare(self, model, voice_path, params):
        model.prepare_conditionals(voice_path, exaggeration=params.get("exaggeration", 0.5))
        return model.conds  # guardado por voz; reposto no modelo a cada parte

    def generate_chunk(self, model, cond, text, language, params, on_step):
        from chatterbox.models.t3 import t3 as t3_module

        model.conds = cond  # o Chatterbox gera com a última voz preparada
        with _watch_tqdm(t3_module, on_step):
            wav = model.generate(text, language_id=language, **params)
        return wav.squeeze(0).cpu().numpy().astype(np.float32), model.sr

    def after_download(self):
        from huggingface_hub import hf_hub_download

        try:
            hf_hub_download(self.repo_id, self.cangjie_file, cache_dir=self.local_dir)
        except Exception as exc:
            return f"{self.cangjie_file} não baixado ({exc}). Afeta só textos em chinês."
        return None


# ---------------------------------------------------------------- Coqui XTTS v2
class XTTSEngine(Engine):
    key = "xtts_v2"
    label = "Coqui XTTS v2"
    description = "Coqui (mantido pela Idiap). 17 idiomas, controle de velocidade, aceita referências longas."
    repo_id = "tts-hub/XTTS-v2"
    files = ["config.json", "model.pth", "vocab.json"]
    optional_files = ["speakers_xtts.pth", "mel_stats.pth", "LICENSE.txt"]
    size_hint = "~1,9 GB"
    license_name = "Coqui Public Model License (CPML)"
    license_url = "https://coqui.ai/cpml"
    license_summary = (
        "Somente uso NÃO comercial. O áudio gerado e o modelo não podem ser usados "
        "em produtos ou serviços pagos."
    )
    license_required = True
    hub_fallback = False
    languages = {
        "pt": "Portuguese", "en": "English", "es": "Spanish", "fr": "French",
        "de": "German", "it": "Italian", "pl": "Polish", "tr": "Turkish",
        "ru": "Russian", "nl": "Dutch", "cs": "Czech", "ar": "Arabic",
        "zh-cn": "Chinese", "hu": "Hungarian", "ko": "Korean", "ja": "Japanese",
        "hi": "Hindi",
    }
    params = [
        Param("temperature", "Temperature", 0.05, 1.5, 0.75, 0.05,
              "Maior = mais variação na entonação; menor = mais estável."),
        Param("speed", "Velocidade", 0.5, 2.0, 1.0, 0.05),
        Param("repetition_penalty", "Repetition penalty", 1.0, 20.0, 10.0, 0.5),
        Param("top_p", "Top-p", 0.1, 1.0, 0.85, 0.05),
        Param("top_k", "Top-k", 1, 100, 50, 1, integer=True),
        Param("max_ref_length", "Máx. de referência (s)", 6, 60, 30, 1,
              "Quantos segundos da gravação de referência são analisados.", integer=True),
    ]

    def device(self) -> str:
        # No Apple Silicon (MPS) o XTTS tem operações sem suporte; CPU é o caminho estável.
        return "cuda" if torch.cuda.is_available() else "cpu"

    def load(self, device: str):
        from TTS.tts.configs.xtts_config import XttsConfig
        from TTS.tts.models.xtts import Xtts

        if not self.local_ready():
            raise FileNotFoundError(
                "XTTS v2 não está baixado. Use a página 'Modelos offline' para baixá-lo."
            )
        with hf_offline():
            config = XttsConfig()
            config.load_json(str(self.local_dir / "config.json"))
            model = Xtts.init_from_config(config)
            model.load_checkpoint(config, checkpoint_dir=str(self.local_dir), use_deepspeed=False)
        model.to(device)
        model.eval()
        return model

    max_chars = 200  # o tokenizer do XTTS avisa/corta acima de ~200 caracteres em português

    def prepare(self, model, voice_path, params):
        with torch.inference_mode():
            return model.get_conditioning_latents(
                audio_path=[voice_path], max_ref_length=int(params.get("max_ref_length", 30))
            )

    def generate_chunk(self, model, cond, text, language, params, on_step):
        gpt_cond_latent, speaker_embedding = cond
        params.pop("max_ref_length", None)
        params["top_k"] = int(params.get("top_k", 50))
        with torch.inference_mode():
            out = model.inference(text, language, gpt_cond_latent, speaker_embedding, **params)
        wav = out["wav"]
        wav = wav.cpu().numpy() if torch.is_tensor(wav) else np.asarray(wav)
        return wav.astype(np.float32).reshape(-1), model.config.audio.output_sample_rate


ENGINES: dict[str, Engine] = {e.key: e for e in (ChatterboxEngine(), XTTSEngine())}
DEFAULT_ENGINE = "chatterbox"


def get_engine(key: str) -> Engine:
    return ENGINES[key]
