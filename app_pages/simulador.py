import pandas as pd
import streamlit as st

from prospera import config
from prospera.base import brl, pct
from prospera.tributos import aliquota_efetiva, anexo_aplicavel, fator_r

st.title("Simulador do Simples Nacional")
st.caption("Estimativa a partir das tabelas da LC 123/2006. O valor oficial sai do PGDAS-D.")

c1, c2 = st.columns(2)
rbt12 = c1.number_input("Receita bruta dos últimos 12 meses (RBT12), R$", min_value=0.0,
                        value=300_000.0, step=10_000.0)
receita_mes = c2.number_input("Receita do mês, R$", min_value=0.0, value=25_000.0, step=1_000.0)
c3, c4 = st.columns(2)
sujeito = c4.checkbox("Atividade sujeita ao Fator R", value=True)
anexo_cad = c3.selectbox("Anexo", list(config.DESCRICAO_ANEXOS), index=2,
                         format_func=config.DESCRICAO_ANEXOS.get, disabled=sujeito)
folha = None
fr = None
if sujeito:
    folha = st.number_input("Folha dos últimos 12 meses (salários, pró-labore, INSS e FGTS), R$",
                            min_value=0.0, value=80_000.0, step=5_000.0)
    fr = fator_r(folha, rbt12)

anexo = anexo_aplicavel(anexo_cad, sujeito, fr)
a = aliquota_efetiva(rbt12, anexo)

m1, m2, m3, m4 = st.columns(4)
m1.metric("Anexo aplicado", anexo)
m2.metric("Faixa", a.faixa)
m3.metric("Alíquota efetiva", pct(a.efetiva))
m4.metric("DAS estimado do mês", brl(receita_mes * a.efetiva))

if sujeito and fr is not None:
    falta = config.FATOR_R_MINIMO * rbt12 - folha
    if fr >= config.FATOR_R_MINIMO:
        st.success(f"Fator R de {pct(fr)}: atividade tributada no Anexo III.")
    else:
        st.warning(f"Fator R de {pct(fr)}: Anexo V. Faltam {brl(falta)} de folha em 12 meses "
                   "para chegar a 28% e ir para o Anexo III.")
        a3 = aliquota_efetiva(rbt12, "III")
        st.caption(f"No Anexo III a alíquota efetiva seria {pct(a3.efetiva)}, "
                   f"DAS de {brl(receita_mes * a3.efetiva)} no mês.")
if a.acima_limite:
    st.error("RBT12 acima de R$ 4,8 milhões: fora do limite do Simples Nacional.")
elif a.acima_sublimite:
    st.warning("Acima do sublimite de R$ 3,6 milhões: ICMS e ISS são recolhidos fora do DAS.")

st.subheader(f"Tabela do {config.DESCRICAO_ANEXOS[anexo]}")
anterior = 0.0
linhas = []
for i, (teto, nominal, deducao) in enumerate(config.TABELAS_SIMPLES[anexo], start=1):
    linhas.append({"Faixa": f"{i}ª{' ◀' if i == a.faixa else ''}",
                   "Receita em 12 meses": f"{brl(anterior + (0.01 if anterior else 0))} a {brl(teto)}",
                   "Alíquota nominal": pct(nominal), "Parcela a deduzir": brl(deducao)})
    anterior = teto
st.dataframe(pd.DataFrame(linhas), hide_index=True, width="stretch")
