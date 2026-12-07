import shutil
import threading
import time

import streamlit as st
from tqdm.std import tqdm

from common import dir_size, get_model, human_size, load_model, remove_local_models
from engines import ENGINES, Engine

st.header("💾 Modelos offline")
st.write(
    "Copia os pesos de cada motor para `models/<motor>/` dentro do projeto. Com a cópia "
    "completa, o app carrega o modelo **sem acessar a internet**."
)


def make_progress_tqdm(bar, label: str):
    """Classe tqdm que espelha o progresso do download numa barra do Streamlit."""
    try:
        from streamlit.runtime.scriptrunner import add_script_run_ctx, get_script_run_ctx

        ctx = get_script_run_ctx()
    except Exception:  # API interna: se mudar, a barra só não atualiza
        ctx = None

    class StreamlitTqdm(tqdm):
        def __init__(self, *args, **kwargs):
            kwargs["disable"] = False
            super().__init__(*args, **kwargs)
            self._last_pct = -1.0

        def update(self, n=1):
            result = super().update(n)
            if self.total:
                pct = min(self.n / self.total, 1.0)
                if pct - self._last_pct >= 0.005 or pct >= 1.0:
                    self._last_pct = pct
                    try:
                        if ctx is not None:
                            add_script_run_ctx(threading.current_thread(), ctx)
                        bar.progress(pct, text=f"{label}: {human_size(self.n)} / {human_size(self.total)}")
                    except Exception:
                        pass
            return result

    return StreamlitTqdm


def fetch_file(engine: Engine, name: str, force: bool, status, required: bool) -> bool:
    """Copia do cache do HF se existir; senão baixa. Retorna True se o arquivo ficou pronto."""
    from huggingface_hub import hf_hub_download, try_to_load_from_cache

    dest = engine.local_dir / name
    if dest.exists() and dest.stat().st_size > 0 and not force:
        status.write(f"✅ `{name}` já existe")
        return True

    cached = None if force else try_to_load_from_cache(engine.repo_id, name)
    try:
        if isinstance(cached, str):
            status.write(f"📋 Copiando `{name}` do cache local...")
            shutil.copy2(cached, dest)
        else:
            bar = status.progress(0.0, text=f"{name}: iniciando")
            hf_hub_download(
                engine.repo_id,
                name,
                local_dir=engine.local_dir,
                force_download=force,
                tqdm_class=make_progress_tqdm(bar, name),
            )
            bar.progress(1.0, text=f"{name}: concluído")
    except Exception as exc:
        if required:
            raise
        status.write(f"➖ `{name}` (opcional) não baixado: {exc}")
        return False
    status.write(f"✅ `{name}` pronto ({human_size(dest.stat().st_size)})")
    return True


def download_engine(engine: Engine, force: bool):
    engine.local_dir.mkdir(parents=True, exist_ok=True)
    status = st.status(f"Preparando {engine.label}...", expanded=True)
    overall = status.progress(0.0, text="Total")
    all_files = [(f, True) for f in engine.files] + [(f, False) for f in engine.optional_files]
    started = time.time()
    try:
        for i, (name, required) in enumerate(all_files):
            fetch_file(engine, name, force, status, required)
            overall.progress((i + 1) / len(all_files), text=f"Total: {i + 1}/{len(all_files)} arquivos")
        if warning := engine.after_download():
            status.write(f"⚠️ {warning}")
        load_model.clear()  # o próximo uso carrega a cópia local
        status.update(label=f"{engine.label} pronto em {time.time() - started:.0f}s", state="complete")
        return True
    except Exception as exc:
        status.update(label=f"Falha ao preparar {engine.label}", state="error")
        st.error(f"Erro: {exc}. Verifique a conexão e tente de novo; os arquivos prontos são mantidos.")
        return False


def engine_section(engine: Engine):
    st.markdown(f"**{engine.label}** — {engine.description}")
    st.caption(
        f"Repositório: `{engine.repo_id}` · Tamanho: {engine.size_hint} · "
        f"Licença: [{engine.license_name}]({engine.license_url}). {engine.license_summary}"
    )

    ready = engine.local_ready()
    if ready:
        st.success(f"Pronto para uso offline ({human_size(dir_size(engine.local_dir))}).")
    elif engine.hub_fallback:
        st.warning("Sem cópia local: o modelo é carregado do cache do Hugging Face e pode precisar de internet.")
    else:
        st.warning("Não baixado: este motor só funciona depois do download.")

    files_table(engine)
    download_controls(engine, ready)
    manage_controls(engine, ready)


def files_table(engine: Engine):
    rows = []
    for name in engine.files + engine.optional_files:
        path = engine.local_dir / name
        required = name in engine.files
        ok = path.is_file() and path.stat().st_size > 0
        if ok:
            status = "✅"
        else:
            status = "❌" if required else "➖"
        rows.append({
            "Arquivo": name if required else f"{name} (opcional)",
            "Status": status,
            "Tamanho": human_size(path.stat().st_size) if ok else "—",
        })
    st.dataframe(rows, hide_index=True, width="stretch")


def download_controls(engine: Engine, ready: bool):
    accepted = True
    if engine.license_required:
        accepted = st.checkbox(
            f"Li e aceito a {engine.license_name}. {engine.license_summary}",
            key=f"license_{engine.key}",
        )

    c1, c2 = st.columns([2, 1])
    force = c2.checkbox("Baixar de novo", key=f"force_{engine.key}")
    if c1.button(
        f"Baixar {engine.label} para uso offline",
        type="primary",
        disabled=(ready and not force) or not accepted,
        key=f"dl_{engine.key}",
    ) and download_engine(engine, force):
        st.rerun()


def manage_controls(engine: Engine, ready: bool):
    c1, c2 = st.columns(2)
    with c1:
        if st.button("Testar carregamento offline", disabled=not ready, key=f"test_{engine.key}"):
            load_model.clear()
            start = time.time()
            try:
                get_model(engine)
                st.success(f"Carregado sem internet em {time.time() - start:.1f}s ({engine.device().upper()}).")
            except Exception as exc:
                st.error(f"Falha ao carregar a cópia local: {exc}")
    with c2:
        has_files = engine.local_dir.exists() and any(engine.local_dir.iterdir())
        confirm = st.checkbox("Confirmo que quero apagar a cópia local", disabled=not has_files,
                              key=f"confirm_rm_{engine.key}")
        if st.button("Apagar cópia local", disabled=not confirm, key=f"rm_{engine.key}"):
            remove_local_models(engine)
            load_model.clear()
            st.rerun()


tabs = st.tabs([("✅ " if e.local_ready() else "") + e.label for e in ENGINES.values()])
for tab, engine in zip(tabs, ENGINES.values()):
    with tab:
        engine_section(engine)

with st.expander("Como funciona o modo offline"):
    st.markdown(
        """
- Cada motor fica em `models/<motor>/` (`models/chatterbox/`, `models/xtts_v2/`).
- Se o arquivo já estiver no cache do Hugging Face (`~/.cache/huggingface`), ele é copiado
  sem internet; senão é baixado.
- Com a cópia completa, o modelo é carregado com o `huggingface_hub` em modo offline:
  nenhuma requisição de rede é feita.
- O `synthesize.py` (linha de comando) usa as mesmas cópias locais.
- Para levar a outra máquina: copie a pasta do projeto inteira, incluindo `models/` e `.venv`
  (o `.venv` só funciona em máquina com mesmo sistema e arquitetura).
"""
    )
