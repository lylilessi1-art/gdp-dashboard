import html

import pandas as pd
import streamlit as st

from prospera import db, ui
from prospera.base import brl, formatar_cnpj, nome_competencia, partes, pct, somar_meses
from prospera.relatorios import dre_simplificada, fluxo_de_caixa, relatorio_receitas_mei
from prospera.resumo import resumir

conn = ui.conexao()
cliente = ui.seletor_cliente()
comp = ui.seletor_competencia()
if not cliente:
    st.stop()

st.title(f"Relatórios · {cliente['nome']}")


def tabela(linhas, col_nome="Item"):
    df = pd.DataFrame(linhas, columns=[col_nome, "Valor"])
    st.dataframe(ui.em_reais(df, ["Valor"]), hide_index=True, width="stretch",
                 height=35 * (len(df) + 1) + 3)
    return df


def baixar_csv(df: pd.DataFrame, nome: str):
    st.download_button("Baixar CSV", df.to_csv(index=False, sep=";", decimal=",").encode("utf-8-sig"),
                       file_name=nome, mime="text/csv")


aba_resumo, aba_mei, aba_dre, aba_fluxo = st.tabs(
    ["Resumo fiscal", "Receitas brutas (MEI)", "DRE", "Fluxo de caixa"])
ano, mes = partes(comp)

with aba_resumo:
    r = resumir(conn, cliente, comp)
    st.subheader(nome_competencia(comp))
    if r.mei:
        c1, c2, c3 = st.columns(3)
        c1.metric("Faturamento no ano", brl(r.mei.faturamento))
        c2.metric("Limite do ano", brl(r.mei.limite))
        c3.metric("Uso do limite", pct(r.mei.percentual, 1))
        st.progress(min(r.mei.percentual, 1.0))
        if r.mei.nivel == "ok":
            st.success(r.mei.mensagem)
        st.metric("DAS-MEI mensal", brl(r.das_mes))
    else:
        s = r.simples
        c1, c2, c3, c4 = st.columns(4)
        c1.metric("Receita do mês", brl(s.receita_mes))
        c2.metric("RBT12", brl(s.rbt12))
        c3.metric("Alíquota efetiva", pct(s.aliquota.efetiva))
        c4.metric("DAS estimado", brl(s.das_estimado))
        st.write(f"Anexo **{s.aliquota.anexo}**, faixa **{s.aliquota.faixa}** "
                 f"(nominal {pct(s.aliquota.nominal)}, dedução {brl(s.aliquota.deducao)}).")
        if cliente["sujeito_fator_r"]:
            st.write(f"Folha dos 12 meses: {brl(s.folha_12m)} · Fator R: **{pct(s.fator_r)}**")
    for a in r.alertas:
        st.warning(a)

with aba_mei:
    lancs = db.listar_lancamentos(conn, cliente["id"], comp, comp)
    linhas = relatorio_receitas_mei(lancs)
    st.subheader(f"Relatório Mensal de Receitas Brutas · {nome_competencia(comp)}")
    if cliente["regime"] != "MEI":
        st.caption("Obrigatório só para MEI; para o Simples serve como conferência.")
    df = tabela(linhas)
    c1, c2 = st.columns(2)
    with c1:
        baixar_csv(df, f"receitas-brutas-{comp}.csv")
    corpo = "".join(f"<tr><td>{html.escape(n)}</td><td style='text-align:right'>{brl(v)}</td></tr>"
                    for n, v in linhas)
    pagina = f"""<!DOCTYPE html><html lang="pt-BR"><meta charset="utf-8">
<title>Relatório Mensal de Receitas Brutas</title>
<style>body{{font-family:sans-serif;max-width:720px;margin:32px auto}}td{{padding:6px;border-bottom:1px solid #ccc}}
table{{width:100%;border-collapse:collapse}}</style>
<h2>Relatório Mensal de Receitas Brutas</h2>
<p>CNPJ: {formatar_cnpj(cliente['cnpj']) or '—'}<br>Empreendedor: {html.escape(cliente['nome'])}<br>
Período de apuração: {nome_competencia(comp)}</p><table>{corpo}</table>
<p style="margin-top:48px">Local e data: ____________________________</p>
<p style="margin-top:32px">Assinatura do empresário: ____________________________</p>
<p style="font-size:12px">Anexar a este relatório os documentos fiscais de compras e vendas do período.</p></html>"""
    with c2:
        st.download_button("Baixar para imprimir (HTML)", pagina.encode("utf-8"),
                           file_name=f"receitas-brutas-{comp}.html", mime="text/html")

with aba_dre:
    periodo = st.radio("Período", ["Mês", "Ano até o mês", "Últimos 12 meses"], horizontal=True)
    inicio = {"Mês": comp, "Ano até o mês": f"{ano:04d}-01",
              "Últimos 12 meses": somar_meses(comp, -11)}[periodo]
    lancs = db.listar_lancamentos(conn, cliente["id"], inicio, comp)
    st.subheader(f"DRE simplificada · {nome_competencia(inicio)} a {nome_competencia(comp)}")
    df = tabela(dre_simplificada(lancs), "Linha")
    st.caption("Regime de caixa, a partir das categorias dos lançamentos.")
    baixar_csv(df, f"dre-{inicio}-a-{comp}.csv")

with aba_fluxo:
    inicio = somar_meses(comp, -11)
    linhas = fluxo_de_caixa(db.listar_lancamentos(conn, cliente["id"], inicio, comp))
    st.subheader(f"Fluxo de caixa · {nome_competencia(inicio)} a {nome_competencia(comp)}")
    if not linhas:
        st.info("Sem lançamentos no período.")
    else:
        df = pd.DataFrame([{
            "Competência": nome_competencia(l["competencia"]), "Entradas": l["entradas"],
            "Saídas": l["saidas"], "Saldo do mês": l["saldo_mes"],
            "Saldo acumulado": l["saldo_acumulado"],
        } for l in linhas])
        st.dataframe(ui.em_reais(df, list(df.columns[1:])), hide_index=True, width="stretch")
        st.caption("Saldo acumulado a partir do primeiro mês do período, sem saldo inicial de banco.")
        baixar_csv(df, f"fluxo-{inicio}-a-{comp}.csv")
