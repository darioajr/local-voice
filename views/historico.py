from datetime import datetime

import streamlit as st

from common import list_outputs

st.header("📂 Áudios gerados")

outputs = list_outputs()
if not outputs:
    st.info("Nenhum áudio gerado ainda.")

for path in outputs:
    mtime = datetime.fromtimestamp(path.stat().st_mtime).strftime("%d/%m/%Y %H:%M:%S")
    with st.container(border=True):
        c1, c2, c3 = st.columns([3, 1, 1])
        c1.markdown(f"**{path.name}**  \n<small>{mtime}</small>", unsafe_allow_html=True)
        c2.download_button(
            "Baixar", data=path.read_bytes(), file_name=path.name,
            mime="audio/wav", key=f"dl_{path.name}",
        )
        if c3.button("Excluir", key=f"rm_{path.name}"):
            path.unlink(missing_ok=True)
            st.rerun()
        st.audio(str(path))
