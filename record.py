"""Gravação simples pelo terminal.

    python record.py                 # pergunta o nome; 30 s
    python record.py "Maria" 45      # cria a pessoa se não existir; grava 45 s

Salva em voices/<pessoa>/<pessoa>.wav (voz padrão da pessoa).
A página "Treinar gravação" da interface faz isso com roteiro e análise de qualidade.
"""

import sys

import sounddevice as sd
import soundfile as sf

from people import create_person, list_people, match_person

SAMPLE_RATE = 44100

name = sys.argv[1] if len(sys.argv) > 1 else input("Nome da pessoa: ").strip() or "Pessoa"
duration = int(sys.argv[2]) if len(sys.argv) > 2 else 30

person = match_person(name, list_people()) or create_person(name)
target = person.dir / f"{person.slug}.wav"

print(f"Pessoa: {person.name} → {target}")
if target.exists():
    print("Atenção: a gravação existente será substituída.")
input(f"Pressione ENTER para gravar {duration} s.")

print("Gravando sua voz...")
audio = sd.rec(int(duration * SAMPLE_RATE), samplerate=SAMPLE_RATE, channels=1, dtype="float32")
sd.wait()

sf.write(target, audio, SAMPLE_RATE, subtype="PCM_16")
print("Gravação concluída!")
