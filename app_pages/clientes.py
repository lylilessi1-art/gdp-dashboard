from datetime import date

import pandas as pd
import streamlit as st

from prospera import db, ui
from prospera.base import (
    ATIVIDADES_MEI, REGIMES, brl, cnpj_valido, competencia_de, formatar_cnpj, partes, so_digitos,
)
from prospera.config import DESCRICAO_ANEXOS

conn = ui.conexao()
st.title("Clientes")

todos = db.listar_clientes(conn, somente_ativos=False)
if todos:
    st.dataframe(
        pd.DataFrame([{
            "Cliente": c["nome"], "CNPJ": formatar_cnpj(c["cnpj"]), "Regime": c["regime"],
            "Anexo": c["anexo"] or "", "Fator R": "Sim" if c["sujeito_fator_r"] else "",
            "Abertura": c["abertura"] or "", "Honorário": brl(c["honorario"]),
            "Ativo": bool(c["ativo"]),
        } for c in todos]),
        hide_index=True, width="stretch",
    )

st.subheader("Cadastrar ou editar")
por_id = {c["id"]: c for c in todos}
escolha = st.selectbox("Cliente", [None, *por_id],
                       format_func=lambda i: "Novo cliente" if i is None else por_id[i]["nome"])
atual = por_id.get(escolha, {})
k = f"cli-{escolha or 'novo'}"

nome = st.text_input("Nome ou razão social", atual.get("nome", ""), key=f"{k}-nome")
c1, c2 = st.columns(2)
cnpj = c1.text_input("CNPJ", formatar_cnpj(atual.get("cnpj")), key=f"{k}-cnpj")
regime = c2.radio("Regime", REGIMES, horizontal=True, key=f"{k}-regime",
                  index=REGIMES.index(atual.get("regime", "MEI")))

atividade_mei = anexo = None
sujeito_fator_r = False
if regime == "MEI":
    atividade_mei = st.selectbox("Atividade", ATIVIDADES_MEI, key=f"{k}-ativ",
                                 index=ATIVIDADES_MEI.index(atual.get("atividade_mei") or "Serviços"),
                                 help="Define o ICMS e o ISS do DAS-MEI.")
else:
    c3, c4 = st.columns(2)
    anexos = list(DESCRICAO_ANEXOS)
    sujeito_fator_r = c4.checkbox("Atividade sujeita ao Fator R", bool(atual.get("sujeito_fator_r")),
                                  key=f"{k}-fr",
                                  help="O anexo passa a ser definido pela folha: III se ≥ 28%, V se menor.")
    anexo = c3.selectbox("Anexo", anexos, format_func=DESCRICAO_ANEXOS.get, key=f"{k}-anexo",
                         index=anexos.index(atual.get("anexo") or "III"), disabled=sujeito_fator_r)
    if sujeito_fator_r:
        anexo = "V"

abertura_atual = None
if atual.get("abertura"):
    a, m = partes(atual["abertura"])
    abertura_atual = date(a, m, 1)
c5, c6 = st.columns(2)
abertura = c5.date_input("Data de abertura do CNPJ", abertura_atual, format="DD/MM/YYYY", key=f"{k}-abertura",
                         min_value=date(1990, 1, 1),
                         help="Usada no limite proporcional do MEI e no RBT12 de empresas novas.")
honorario = c6.number_input("Honorário mensal (R$)", min_value=0.0, step=50.0,
                            value=float(atual.get("honorario") or 0), key=f"{k}-hon")
c7, c8 = st.columns(2)
email = c7.text_input("E-mail", atual.get("email") or "", key=f"{k}-email")
telefone = c8.text_input("Telefone / WhatsApp", atual.get("telefone") or "", key=f"{k}-tel")
observacoes = st.text_area("Observações", atual.get("observacoes") or "", key=f"{k}-obs")
ativo = st.checkbox("Cliente ativo", bool(atual.get("ativo", 1)), key=f"{k}-ativo")

if st.button("Salvar cliente", type="primary"):
    erros = []
    if not nome.strip():
        erros.append("Informe o nome.")
    if cnpj.strip() and not cnpj_valido(cnpj):
        erros.append("CNPJ inválido.")
    for e in erros:
        st.error(e)
    if not erros:
        cid = db.salvar_cliente(conn, {
            "nome": nome.strip(), "cnpj": so_digitos(cnpj) or None, "regime": regime,
            "atividade_mei": atividade_mei, "anexo": anexo, "sujeito_fator_r": sujeito_fator_r,
            "abertura": competencia_de(abertura) if abertura else None,
            "email": email.strip() or None, "telefone": telefone.strip() or None,
            "honorario": honorario or None, "observacoes": observacoes.strip() or None,
            "ativo": ativo,
        }, escolha)
        st.session_state["cliente_id"] = cid
        st.toast("Cliente salvo.")
        st.rerun()
