"""Síntese pela linha de comando.

Exemplos:
    python synthesize.py                                     # pergunta o texto
    python synthesize.py "Olá, mundo!" --pessoa dario
    python synthesize.py "Olá!" --engine xtts_v2 --lang pt --voice voices/dario/dario.wav
    python synthesize.py "Olá!" --pessoa dario --pessoa maria  # um áudio por perfil
    python synthesize.py "Olá!" --todas                      # todos os perfis com voz
    python synthesize.py --list-engines
    python synthesize.py --list-pessoas
"""

import argparse
import time
from pathlib import Path

import soundfile as sf

from engines import BASE_DIR, DEFAULT_ENGINE, ENGINES, get_engine
from people import Person, list_people, match_person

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


def people_with_voice() -> list[Person]:
    return [p for p in list_people() if p.voices()]


def find_person(name: str) -> Person:
    """Pessoa com voz, pelo nome ou slug."""
    people = people_with_voice()
    person = match_person(name, people)
    if person is None:
        available = ", ".join(p.name for p in people) or "nenhuma"
        raise SystemExit(f"Pessoa '{name}' não encontrada ou sem voz. Com voz: {available}")
    return person


def synthesize(text, language="pt", voice=None, engine_key=DEFAULT_ENGINE, output=None, **params):
    """Gera `text` com a voz `voice` (caminho). Sem voz, usa a da primeira pessoa cadastrada."""
    if voice is None:
        people = people_with_voice()
        if not people:
            raise FileNotFoundError("Nenhuma voz cadastrada em voices/.")
        voice = people[0].default_voice()
    if not Path(voice).exists():
        raise FileNotFoundError(f"Gravação não encontrada: {voice}")

    engine, model = load(engine_key)
    output = Path(output) if output else OUTPUT_DIR / "audio.wav"
    defaults = {p.key: p.default for p in engine.params}
    defaults.update(params)

    def report(p):
        if not p.tokens:  # o Chatterbox já mostra a barra de tokens ("Sampling") no terminal
            print(f"[parte {p.chunk + 1}/{p.total_chunks}] {p.stage} · {p.text[:60]}")

    print("Gerando áudio...")
    start = time.time()
    wav, sr = engine.synthesize(model, text, language, str(voice), progress=report, **defaults)
    sf.write(output, wav, sr, subtype="PCM_16")

    print(f"Tempo de geração: {time.time() - start:.2f}s")
    print(f"Áudio salvo em: {output}")
    return str(output)


def synthesize_people(text, people, language="pt", engine_key=DEFAULT_ENGINE, output=None, **params):
    """Gera `text` uma vez por pessoa, cada uma no seu arquivo: <output>_<pessoa>.wav."""
    base = Path(output) if output else OUTPUT_DIR / "audio.wav"
    paths = []
    for person in people:
        print(f"\n== {person.name} ==")
        paths.append(synthesize(text, language, person.default_voice(), engine_key,
                                base.with_stem(f"{base.stem}_{person.slug}"), **params))
    return paths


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
    parser.add_argument("--pessoa", action="append", default=[],
                        help="Nome da pessoa (usa a voz padrão dela). Repita para gerar um áudio por pessoa.")
    parser.add_argument("--todas", action="store_true", help="Gera um áudio para cada pessoa com voz.")
    parser.add_argument("--voice", help="Caminho de um áudio de referência (tem prioridade).")
    parser.add_argument("--output", help="Arquivo WAV de saída (com várias pessoas, vira <nome>_<pessoa>.wav).")
    parser.add_argument("--list-engines", action="store_true", help="Lista motores e status.")
    parser.add_argument("--list-pessoas", action="store_true", help="Lista pessoas e vozes.")
    args = parser.parse_args()

    if args.list_engines:
        print_engines()
    elif args.list_pessoas:
        print_people()
    elif args.voice and (args.todas or len(args.pessoa) > 1):
        parser.error("--voice vale para um áudio só; não combine com várias pessoas.")
    else:
        # dict.fromkeys: a mesma pessoa repetida gera um áudio só.
        people = people_with_voice() if args.todas else list(dict.fromkeys(map(find_person, args.pessoa)))
        if args.todas and not people:
            raise SystemExit("Nenhuma pessoa com voz cadastrada.")
        text = args.text or input("Digite o texto: ")
        if len(people) > 1:
            synthesize_people(text, people, args.lang, args.engine, args.output)
        else:
            voice = args.voice or (people[0].default_voice() if people else None)
            synthesize(text, language=args.lang, voice=voice, engine_key=args.engine, output=args.output)


if __name__ == "__main__":
    main()
