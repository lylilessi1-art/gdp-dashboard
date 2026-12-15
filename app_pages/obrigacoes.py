import pandas as pd
import streamlit as st

from prospera import db, ui
from prospera.base import nome_competencia, partes, somar_meses
from prospera.obrigacoes import CHECKLIST_MENSAL, obrigacoes_que_vencem_em

conn = ui.conexao()
cliente = ui.seletor_cliente()
comp = ui.seletor_competencia()
if not cliente:
    st.stop()

st.title("Obrigações e checklist")

st.subheader(f"Checklist de {nome_competencia(comp)} · {cliente['nome']}")
marcados = db.obter_checklist(conn, cliente["id"], comp)
for item in CHECKLIST_MENSAL:
    chave = f"chk-{cliente['id']}-{comp}-{item}"
    feito = st.checkbox(item, value=marcados.get(item, False), key=chave)
    if feito != marcados.get(item, False):
        db.marcar_checklist(conn, cliente["id"], comp, item, feito)
feitos = sum(1 for i in CHECKLIST_MENSAL if db.obter_checklist(conn, cliente["id"], comp).get(i))
st.progress(feitos / len(CHECKLIST_MENSAL), text=f"{feitos} de {len(CHECKLIST_MENSAL)} itens")

st.subheader("Agenda da carteira")
vence = somar_meses(comp, 1)
meses = [vence, somar_meses(vence, 1), somar_meses(vence, 2)]
linhas = []
for c in db.listar_clientes(conn):
    for m in meses:
        ano, mes = partes(m)
        for o in obrigacoes_que_vencem_em(c["regime"], ano, mes):
            linhas.append({"Vencimento": o.vencimento, "Cliente": c["nome"], "Obrigação": o.nome,
                           "Referência": o.referencia, "Descrição": o.descricao})
st.dataframe(
    pd.DataFrame(linhas).sort_values(["Vencimento", "Cliente"]),
    hide_index=True, width="stretch",
    column_config={"Vencimento": st.column_config.DateColumn(format="DD/MM/YYYY")},
)
st.caption(f"De {nome_competencia(meses[0])} a {nome_competencia(meses[-1])}. "
           "Vencimentos de fim de semana já adiados; feriados ainda não.")
