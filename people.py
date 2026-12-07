"""Pessoas (perfis de voz) e roteiros de diálogo. Não depende do Streamlit.

Layout em disco:
    voices/<slug>/pessoa.json     {"name": "Dario"}
    voices/<slug>/takes/*.wav     trechos gravados do roteiro de treino
    voices/<slug>/*.wav           vozes de referência montadas ou enviadas
"""

from __future__ import annotations

import json
import re
import shutil
import unicodedata
from dataclasses import dataclass
from pathlib import Path

from engines import BASE_DIR

VOICES_DIR = BASE_DIR / "voices"
AUDIO_EXTS = {".wav", ".mp3", ".flac", ".ogg"}
PROFILE_FILE = "pessoa.json"


def slugify(name: str, fallback: str = "pessoa") -> str:
    ascii_name = unicodedata.normalize("NFKD", name).encode("ascii", "ignore").decode()
    slug = re.sub(r"[^a-z0-9]+", "_", ascii_name.lower()).strip("_")
    return slug or fallback


@dataclass(frozen=True)
class Person:
    slug: str
    name: str

    @property
    def dir(self) -> Path:
        return VOICES_DIR / self.slug

    @property
    def takes_dir(self) -> Path:
        return self.dir / "takes"

    def voices(self) -> list[Path]:
        if not self.dir.exists():
            return []
        return sorted(p for p in self.dir.iterdir() if p.is_file() and p.suffix.lower() in AUDIO_EXTS)

    def default_voice(self) -> Path | None:
        """Voz com o nome da pessoa (ex.: dario/dario.wav); senão a primeira."""
        voices = self.voices()
        for v in voices:
            if v.stem == self.slug:
                return v
        return voices[0] if voices else None


def _write_profile(slug: str, name: str):
    (VOICES_DIR / slug).mkdir(parents=True, exist_ok=True)
    (VOICES_DIR / slug / "takes").mkdir(exist_ok=True)
    (VOICES_DIR / slug / PROFILE_FILE).write_text(
        json.dumps({"name": name}, ensure_ascii=False, indent=2), encoding="utf-8"
    )


def list_people() -> list[Person]:
    migrate_legacy_layout()
    people = []
    for d in sorted(VOICES_DIR.iterdir()) if VOICES_DIR.exists() else []:
        profile = d / PROFILE_FILE
        if d.is_dir() and profile.is_file():
            try:
                name = json.loads(profile.read_text(encoding="utf-8")).get("name") or d.name
            except (json.JSONDecodeError, OSError):
                name = d.name
            people.append(Person(d.name, name))
    return sorted(people, key=lambda p: p.name.lower())


def get_person(slug: str) -> Person | None:
    return next((p for p in list_people() if p.slug == slug), None)


def create_person(name: str) -> Person:
    name = name.strip()
    if not name:
        raise ValueError("Informe um nome.")
    base = slugify(name)
    if get_person(base):
        raise ValueError(f"Já existe uma pessoa com esse nome ({base}).")
    _write_profile(base, name)
    return Person(base, name)


def rename_person(person: Person, new_name: str) -> Person:
    new_name = new_name.strip()
    if not new_name:
        raise ValueError("Informe um nome.")
    _write_profile(person.slug, new_name)  # a pasta (slug) não muda: nada se perde
    return Person(person.slug, new_name)


def delete_person(person: Person):
    shutil.rmtree(person.dir, ignore_errors=True)


def migrate_legacy_layout():
    """Move o layout antigo (voices/*.wav e voices/takes/) para voices/<pessoa>/.

    Cada voz solta vira uma pessoa com o nome do arquivo. Os takes antigos vão para essa
    pessoa se houver só uma voz solta; senão, para "pessoa_1". Nunca sobrescreve.
    """
    if not VOICES_DIR.exists():
        VOICES_DIR.mkdir(parents=True)
        return
    loose = [p for p in VOICES_DIR.iterdir() if p.is_file() and p.suffix.lower() in AUDIO_EXTS]
    legacy_takes = VOICES_DIR / "takes"
    has_takes = legacy_takes.is_dir() and not (legacy_takes / PROFILE_FILE).exists()
    if not loose and not has_takes:
        return

    for voice in loose:
        slug = slugify(voice.stem)
        if not (VOICES_DIR / slug / PROFILE_FILE).exists():
            _write_profile(slug, voice.stem.replace("_", " ").title())
        dest = VOICES_DIR / slug / voice.name
        if not dest.exists():
            shutil.move(str(voice), dest)

    if has_takes:
        owner = slugify(loose[0].stem) if len(loose) == 1 else "pessoa_1"
        if not (VOICES_DIR / owner / PROFILE_FILE).exists():
            _write_profile(owner, owner.replace("_", " ").title())
        for take in legacy_takes.iterdir():
            dest = VOICES_DIR / owner / "takes" / take.name
            if take.is_file() and not dest.exists():
                shutil.move(str(take), dest)
        if not any(legacy_takes.iterdir()):
            legacy_takes.rmdir()


# ---------------------------------------------------------------- diálogo
@dataclass
class Line:
    speaker: str   # nome como escrito no roteiro
    text: str


LINE_RE = re.compile(r"^\s*([^:\n]{1,40}?)\s*:\s*(.+)$")


def parse_script(script: str) -> list[Line]:
    """Lê linhas 'Nome: fala'. Linha sem 'Nome:' continua a fala de quem falou antes."""
    lines: list[Line] = []
    for raw in script.splitlines():
        if not raw.strip():
            continue
        m = LINE_RE.match(raw)
        if m:
            lines.append(Line(m.group(1).strip(), m.group(2).strip()))
        elif lines:
            lines[-1].text = f"{lines[-1].text} {raw.strip()}"
        else:
            raise ValueError(f"A primeira linha precisa começar com 'Nome:'. Encontrado: {raw.strip()[:60]}")
    return lines


def match_person(speaker: str, people: list[Person]) -> Person | None:
    """Casa o nome do roteiro com uma pessoa (pelo nome ou slug, sem acento/maiúscula)."""
    key = slugify(speaker)
    for p in people:
        if key in (p.slug, slugify(p.name)):
            return p
    return None
