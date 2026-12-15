"""Prospera BPO Financeiro: controle financeiro de clientes MEI e Simples Nacional.

Rode com:  streamlit run streamlit_app.py
"""

import streamlit as st

from prospera import ui

st.set_page_config(
    page_title="Prospera BPO Financeiro",
    page_icon=":material/account_balance:",
    layout="wide",
)

ui.exigir_senha()

paginas = {
    "Operação": [
        st.Page("app_pages/painel.py", title="Painel da carteira", icon=":material/dashboard:", default=True),
        st.Page("app_pages/lancamentos.py", title="Lançamentos", icon=":material/receipt_long:"),
        st.Page("app_pages/obrigacoes.py", title="Obrigações e checklist", icon=":material/event:"),
        st.Page("app_pages/documentos.py", title="Documentos", icon=":material/folder:"),
    ],
    "Análise": [
        st.Page("app_pages/relatorios.py", title="Relatórios", icon=":material/summarize:"),
        st.Page("app_pages/simulador.py", title="Simulador do Simples", icon=":material/calculate:"),
    ],
    "Cadastro": [
        st.Page("app_pages/clientes.py", title="Clientes", icon=":material/group:"),
    ],
}

st.sidebar.markdown("**Prospera BPO Financeiro**")
st.navigation(paginas).run()
