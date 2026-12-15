from pathlib import Path

import pandas as pd
import streamlit as st

from prospera import arquivos, db, ui
from prospera.base import TIPOS_DOCUMENTO, nome_competencia

conn = ui.conexao()
cliente = ui.seletor_cliente()
comp = ui.seletor_competencia()
if not cliente:
    st.stop()

st.title(f"Documentos · {cliente['nome']}")
st.caption("Cada arquivo é guardado em cliente / ano / mês / tipo, com nome padronizado.")

with st.form("envio", clear_on_submit=True):
    tipo = st.selectbox("Tipo de documento", TIPOS_DOCUMENTO)
    enviados = st.file_uploader(
        f"Arquivos de {nome_competencia(comp)}", accept_multiple_files=True,
        type=[e.lstrip(".") for e in sorted(arquivos.EXTENSOES_PERMITIDAS)],
    )
    if st.form_submit_button("Enviar", type="primary") and enviados:
        for f in enviados:
            conteudo = f.getvalue()
            erro = arquivos.validar(f.name, len(conteudo))
            if erro:
                st.error(erro)
                continue
            destino = arquivos.salvar(ui.PASTA_ARQUIVOS, cliente["id"], cliente["nome"], comp, tipo,
                                      f.name, conteudo)
            db.registrar_documento(conn, cliente["id"], comp, tipo, f.name,
                                   str(destino.relative_to(ui.PASTA_ARQUIVOS)), len(conteudo))
        st.toast("Envio concluído.")

so_mes = st.toggle(f"Só {nome_competencia(comp)}", value=True)
docs = db.listar_documentos(conn, cliente["id"], comp if so_mes else None)
if not docs:
    st.info("Nenhum documento enviado ainda.")
else:
    st.dataframe(pd.DataFrame([{
        "Competência": nome_competencia(d["competencia"]), "Tipo": d["tipo"],
        "Arquivo": d["nome_original"], "Tamanho (KB)": round(d["tamanho"] / 1024, 1),
        "Enviado em": d["enviado_em"].replace("T", " "),
    } for d in docs]), hide_index=True, width="stretch")

    st.subheader("Baixar")
    for d in docs:
        caminho = ui.PASTA_ARQUIVOS / d["caminho"]
        if caminho.exists():
            st.download_button(f"{d['tipo']} · {d['nome_original']}", caminho.read_bytes(),
                               file_name=Path(d["caminho"]).name, key=f"doc-{d['id']}")
