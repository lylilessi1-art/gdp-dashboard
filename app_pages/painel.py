import pandas as pd
import streamlit as st

from prospera import db, exemplo, ui
from prospera.base import brl, nome_competencia, partes, pct, somar_meses
from prospera.obrigacoes import obrigacoes_que_vencem_em
from prospera.resumo import resumir

conn = ui.conexao()
comp = ui.seletor_competencia()
st.title(f"Painel da carteira · {nome_competencia(comp)}")

clientes = db.listar_clientes(conn)
if not clientes:
    st.info("Nenhum cliente cadastrado ainda.")
    c1, c2 = st.columns(2)
    c1.page_link("app_pages/clientes.py", label="Cadastrar o primeiro cliente", icon=":material/person_add:")
    if c2.button("Carregar 3 clientes fictícios para testar"):
        exemplo.carregar(conn, ui.competencia_atual())
        st.rerun()
    st.stop()

resumos = [resumir(conn, c, comp) for c in clientes]

NIVEIS = {"ok": "Ok", "atencao": "Atenção", "critico": "Crítico",
          "excedido": "Excedido", "excedido_grave": "Excedido (+20%)"}

linhas = []
for r in resumos:
    if r.mei:
        situacao = f"{pct(r.mei.percentual, 0)} do limite · {NIVEIS[r.mei.nivel]}"
        base = r.mei.faturamento
    else:
        a = r.simples.aliquota
        situacao = f"Anexo {a.anexo} · faixa {a.faixa} · {pct(a.efetiva)}"
        base = r.simples.rbt12
    linhas.append({
        "Cliente": r.cliente["nome"],
        "Regime": r.cliente["regime"],
        "Faturamento no mês": r.receita_mes,
        "Acumulado no ano (MEI) / RBT12": base,
        "Situação fiscal": situacao,
        "DAS do mês": r.das_mes,
        "Checklist": r.checklist_feitos / r.checklist_total,
        "Documentos": r.documentos,
    })

em_alerta = sum(1 for r in resumos if r.alertas)
checklist_ok = sum(1 for r in resumos if r.checklist_feitos == r.checklist_total)
m1, m2, m3, m4 = st.columns(4)
m1.metric("Clientes ativos", len(resumos))
m2.metric("Com alerta", em_alerta)
m3.metric("Mês fechado", f"{checklist_ok} de {len(resumos)}")
m4.metric("DAS da carteira", brl(sum(r.das_mes for r in resumos)))

st.dataframe(
    ui.em_reais(pd.DataFrame(linhas), ["Faturamento no mês", "Acumulado no ano (MEI) / RBT12", "DAS do mês"]),
    hide_index=True,
    width="stretch",
    column_config={
        "DAS do mês": st.column_config.TextColumn(
            help="MEI: valor fixo. Simples: estimativa; o oficial sai do PGDAS-D."),
        "Checklist": st.column_config.ProgressColumn(min_value=0, max_value=1, format="percent"),
    },
)

col_a, col_b = st.columns(2)
with col_a:
    st.subheader("Alertas")
    alertas = [(r.cliente["nome"], a) for r in resumos for a in r.alertas]
    if not alertas:
        st.success("Nenhum alerta nesta competência.")
    for nome, texto in alertas:
        st.warning(f"**{nome}:** {texto}")

with col_b:
    vence = somar_meses(comp, 1)
    st.subheader(f"Vencimentos em {nome_competencia(vence)}")
    ano, mes = partes(vence)
    agenda = []
    for c in clientes:
        for o in obrigacoes_que_vencem_em(c["regime"], ano, mes):
            agenda.append({"Vencimento": o.vencimento.strftime("%d/%m"), "Cliente": c["nome"],
                           "Obrigação": o.nome})
    st.dataframe(pd.DataFrame(agenda), hide_index=True, width="stretch")
    st.caption("Vencimentos de fim de semana já foram adiados; feriados ainda não.")
