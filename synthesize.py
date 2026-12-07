"""Síntese pela linha de comando.

Exemplos:
    python synthesize.py                                     # pergunta o texto
    python synthesize.py "Olá, mundo!" --pessoa dario
    python synthesize.py "Olá!" --engine xtts_v2 --lang pt --voice voices/dario/dario.wav
    python synthesize.py --dialogo roteiro.txt               # linhas "Nome: fala"
    python synthesize.py --list-engines
    python synthesize.py --list-pessoas
"""

import argparse
import time
from pathlib import Path

import soundfile as sf

from engines import BASE_DIR, DEFAULT_ENGINE, ENGINES, Segment, get_engine
from people import list_people, match_person, parse_script

OUTPUT_DIR = BASE_DIR / "output"
OUTPUT_DIR.mkdir(exist_ok=True)

_models = {}


def load(engine_key=DEFAULT_ENGINE):
    engine = get_engine(engine_key)
    if engine_key not in _models:
        source = "cópia local (offline)" if engine.local_ready() else "Hugging Face"
        print(f"Carregando {engine.label} em {engine.device()} a partir de {source}...")
        _models[engine_key] = engine.load(engine.device())
        print("Modelo carregado com sucesso!")
    return engine, _models[engine_key]


def voice_of(name: str) -> str:
    """Voz padrão da pessoa (pelo nome ou slug)."""
    people = [p for p in list_people() if p.voices()]
    person = match_person(name, people)
    if person is None:
        available = ", ".join(p.name for p in people) or "nenhuma"
        raise SystemExit(f"Pessoa '{name}' não encontrada ou sem voz. Com voz: {available}")
    return str(person.default_voice())


def synthesize_segments(segments, language="pt", engine_key=DEFAULT_ENGINE, output=None,
                        segment_pause=0.5, **params):
    """Gera vários trechos (cada um com sua voz) num WAV só."""
    for seg in segments:
        if not Path(seg.voice_path).exists():
            raise FileNotFoundError(f"Gravação não encontrada: {seg.voice_path}")

    engine, model = load(engine_key)
    output = Path(output) if output else OUTPUT_DIR / "audio.wav"
    defaults = {p.key: p.default for p in engine.params}
    defaults.update(params)

    def report(p):
        if not p.tokens:  # o Chatterbox já mostra a barra de tokens ("Sampling") no terminal
            who = f"{p.speaker}: " if p.speaker else ""
            print(f"[parte {p.chunk + 1}/{p.total_chunks}] {p.stage} · {who}{p.text[:60]}")

    print("Gerando áudio...")
    start = time.time()
    wav, sr = engine.synthesize_segments(model, segments, language, progress=report,
                                         segment_pause=segment_pause, **defaults)
    sf.write(output, wav, sr, subtype="PCM_16")

    print(f"Tempo de geração: {time.time() - start:.2f}s")
    print(f"Áudio salvo em: {output}")
    return str(output)


def synthesize(text, language="pt", voice=None, engine_key=DEFAULT_ENGINE, output=None, **params):
    """Gera `text` com a voz `voice` (caminho). Sem voz, usa a da primeira pessoa cadastrada."""
    if voice is None:
        people = [p for p in list_people() if p.voices()]
        if not people:
            raise FileNotFoundError("Nenhuma voz cadastrada em voices/.")
        voice = people[0].default_voice()
    return synthesize_segments([Segment(text, str(voice))], language, engine_key, output, **params)


def print_engines():
    for key, e in ENGINES.items():
        if e.local_ready():
            status = "offline"
        elif e.available():
            status = "online"
        else:
            status = "não baixado"
        print(f"{key:12} {e.label:28} {status:12} idiomas: {', '.join(e.languages)}")


def print_people():
    for p in list_people():
        voices = ", ".join(v.name for v in p.voices()) or "(sem voz)"
        print(f"{p.slug:16} {p.name:20} {voices}")


def main():
    parser = argparse.ArgumentParser(description="LocalVoice: texto para fala com voz clonada.")
    parser.add_argument("text", nargs="?", help="Texto a falar (se omitido, é perguntado).")
    parser.add_argument("--engine", default=DEFAULT_ENGINE, choices=list(ENGINES), help="Motor de voz.")
    parser.add_argument("--lang", default="pt", help="Código do idioma (ex.: pt, en, es).")
    parser.add_argument("--pessoa", help="Nome da pessoa (usa a voz padrão dela).")
    parser.add_argument("--voice", help="Caminho de um áudio de referência (tem prioridade).")
    parser.add_argument("--dialogo", help="Arquivo de roteiro com linhas 'Nome: fala'.")
    parser.add_argument("--pausa", type=float, default=0.5, help="Pausa entre falas no diálogo (s).")
    parser.add_argument("--output", help="Arquivo WAV de saída.")
    parser.add_argument("--list-engines", action="store_true", help="Lista motores e status.")
    parser.add_argument("--list-pessoas", action="store_true", help="Lista pessoas e vozes.")
    args = parser.parse_args()

    if args.list_engines:
        print_engines()
    elif args.list_pessoas:
        print_people()
    elif args.dialogo:
        lines = parse_script(Path(args.dialogo).read_text(encoding="utf-8"))
        segments = [Segment(line.text, voice_of(line.speaker), line.speaker) for line in lines]
        synthesize_segments(segments, args.lang, args.engine, args.output, segment_pause=args.pausa)
    else:
        text = args.text or input("Digite o texto: ")
        voice = args.voice or (voice_of(args.pessoa) if args.pessoa else None)
        synthesize(text, language=args.lang, voice=voice, engine_key=args.engine, output=args.output)


if __name__ == "__main__":
    main()
