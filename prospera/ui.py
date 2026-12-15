"""Peças de interface compartilhadas pelas telas do Streamlit."""

from __future__ import annotations

import hmac
import os
from datetime import date
from pathlib import Path

import streamlit as st

from . import db
from .base import competencia_de, nome_competencia, somar_meses

RAIZ = Path(__file__).resolve().parent.parent
CAMINHO_BANCO = Path(os.environ.get("PROSPERA_DB", RAIZ / "data" / "prospera.db"))
PASTA_ARQUIVOS = Path(os.environ.get("PROSPERA_ARQUIVOS", RAIZ / "data" / "arquivos"))


@st.cache_resource
def conexao():
    return db.conectar(CAMINHO_BANCO)


def _senha_configurada() -> str | None:
    if os.environ.get("PROSPERA_SENHA"):
        return os.environ["PROSPERA_SENHA"]
    try:
        return st.secrets.get("senha")
    except Exception:
        return None


def exigir_senha() -> None:
    """Bloqueia o app se houver senha configurada (variável PROSPERA_SENHA ou secrets)."""
    senha = _senha_configurada()
    if not senha or st.session_state.get("autenticado"):
        return
    st.title("Prospera BPO Financeiro")
    digitada = st.text_input("Senha de acesso", type="password")
    if digitada:
        if hmac.compare_digest(digitada, senha):
            st.session_state["autenticado"] = True
            st.rerun()
        st.error("Senha incorreta.")
    st.stop()


def competencia_atual() -> str:
    return competencia_de(date.today())


def seletor_competencia(rotulo: str = "Competência") -> str:
    """Seleciona a competência (padrão: mês anterior, o que o BPO está fechando)."""
    atual = competencia_atual()
    opcoes = [somar_meses(atual, -i) for i in range(0, 25)]
    if st.session_state.get("competencia") not in opcoes:
        st.session_state["competencia"] = somar_meses(atual, -1)
    return st.sidebar.selectbox(rotulo, opcoes, key="competencia", format_func=nome_competencia)


def seletor_cliente() -> dict | None:
    clientes = db.listar_clientes(conexao())
    if not clientes:
        st.info("Nenhum cliente cadastrado. Cadastre o primeiro em **Clientes**.")
        st.page_link("app_pages/clientes.py", label="Ir para Clientes", icon=":material/group:")
        return None
    ids = [c["id"] for c in clientes]
    if st.session_state.get("cliente_id") not in ids:
        st.session_state["cliente_id"] = ids[0]
    por_id = {c["id"]: c for c in clientes}
    escolhido = st.sidebar.selectbox(
        "Cliente", ids, key="cliente_id",
        format_func=lambda i: f"{por_id[i]['nome']} · {por_id[i]['regime']}",
    )
    return por_id[escolhido]


def em_reais(df, colunas):
    """Converte colunas numéricas em texto 'R$ 1.234,56' para exibição."""
    from .base import brl
    df = df.copy()
    for c in colunas:
        df[c] = df[c].map(brl)
    return df
