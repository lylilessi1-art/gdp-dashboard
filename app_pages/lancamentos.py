from datetime import date

import pandas as pd
import streamlit as st

from prospera import db, ui
from prospera.base import (
    CATEGORIAS_DESPESA, CATEGORIAS_RECEITA, DESPESA_A_CLASSIFICAR, brl, nome_competencia, partes,
)
from prospera.importacao import ler_csv, ler_ofx

conn = ui.conexao()
cliente = ui.seletor_cliente()
comp = ui.seletor_competencia()
if not cliente:
    st.stop()

st.title(f"Lançamentos · {cliente['nome']}")
if aviso := st.session_state.pop("aviso_lancamentos", None):
    st.success(aviso)
st.caption(nome_competencia(comp))

aba_mes, aba_novo, aba_importar = st.tabs(["Lançamentos do mês", "Novo lançamento", "Importar extrato"])

with aba_mes:
    lancs = db.listar_lancamentos(conn, cliente["id"], comp, comp)
    receitas = sum(l["valor"] for l in lancs if l["tipo"] == "receita")
    despesas = sum(l["valor"] for l in lancs if l["tipo"] == "despesa")
    m1, m2, m3 = st.columns(3)
    m1.metric("Entradas", brl(receitas))
    m2.metric("Saídas", brl(despesas))
    m3.metric("Saldo do mês", brl(receitas - despesas))

    if not lancs:
        st.info("Nenhum lançamento nesta competência.")
    else:
        df = pd.DataFrame([{
            "id": l["id"], "Data": date.fromisoformat(l["data"]),
            "Tipo": "Receita" if l["tipo"] == "receita" else "Despesa",
            "Categoria": l["categoria"], "Descrição": l["descricao"] or "",
            "Valor": l["valor"], "Com NF": bool(l["com_nf"]), "Excluir": False,
        } for l in lancs])
        editado = st.data_editor(
            df, hide_index=True, width="stretch", key=f"editor-{cliente['id']}-{comp}",
            disabled=["id", "Data", "Tipo", "Valor"],
            column_config={
                "id": None,
                "Data": st.column_config.DateColumn(format="DD/MM/YYYY"),
                "Categoria": st.column_config.SelectboxColumn(
                    options=CATEGORIAS_RECEITA + CATEGORIAS_DESPESA, required=True),
                "Valor": st.column_config.NumberColumn("Valor (R$)", format="%.2f"),
                "Com NF": st.column_config.CheckboxColumn(help="Só vale para receitas."),
            },
        )
        if st.button("Salvar alterações"):
            erros = 0
            originais = df.set_index("id")
            excluir = editado.loc[editado["Excluir"], "id"].tolist()
            for _, linha in editado[~editado["Excluir"]].iterrows():
                validas = CATEGORIAS_RECEITA if linha["Tipo"] == "Receita" else CATEGORIAS_DESPESA
                if linha["Categoria"] not in validas:
                    st.error(f"“{linha['Categoria']}” não é categoria de {linha['Tipo'].lower()}: "
                             f"{linha['Descrição']}")
                    erros += 1
                    continue
                o = originais.loc[linha["id"]]
                if (o["Categoria"], o["Descrição"], o["Com NF"]) != (
                        linha["Categoria"], linha["Descrição"], linha["Com NF"]):
                    db.atualizar_lancamento(conn, int(linha["id"]), linha["Categoria"],
                                            linha["Descrição"], linha["Com NF"])
            if excluir:
                db.excluir_lancamentos(conn, [int(i) for i in excluir])
            if not erros:
                st.toast("Alterações salvas.")
                st.rerun()

with aba_novo:
    ano, mes = partes(comp)
    tipo = st.radio("Tipo", ["Receita", "Despesa"], horizontal=True)
    with st.form("novo-lancamento", clear_on_submit=True):
        c1, c2 = st.columns(2)
        data = c1.date_input("Data", date(ano, mes, 1), format="DD/MM/YYYY")
        valor = c2.number_input("Valor (R$)", min_value=0.0, step=10.0)
        categoria = st.selectbox("Categoria", CATEGORIAS_RECEITA if tipo == "Receita" else CATEGORIAS_DESPESA)
        descricao = st.text_input("Descrição")
        com_nf = st.checkbox("Emitida com nota fiscal", disabled=tipo == "Despesa")
        if st.form_submit_button("Adicionar", type="primary"):
            if valor <= 0:
                st.error("Informe um valor maior que zero.")
            else:
                db.inserir_lancamento(conn, cliente["id"], data.isoformat(), tipo.lower(), categoria,
                                      valor, descricao, com_nf and tipo == "Receita")
                st.session_state["aviso_lancamentos"] = "Lançamento adicionado."
                st.rerun()

with aba_importar:
    st.markdown("Envie o extrato em **OFX** (o banco gera) ou **CSV** com as colunas "
                "`data`, `descricao` e `valor` (saídas com valor negativo). "
                "Os lançamentos entram como *a classificar*; depois ajuste a categoria na primeira aba.")
    arquivo = st.file_uploader("Extrato", type=["ofx", "csv"])
    if arquivo:
        try:
            conteudo = arquivo.getvalue()
            linhas = ler_ofx(conteudo) if arquivo.name.lower().endswith(".ofx") else ler_csv(conteudo)
        except ValueError as erro:
            st.error(str(erro))
            linhas = []
        if linhas:
            existentes = {(l["data"], round(l["valor"], 2), l["tipo"], l["descricao"] or "")
                          for l in db.listar_lancamentos(conn, cliente["id"])}
            novos, repetidos = [], 0
            for l in linhas:
                tipo_l = "receita" if l["valor"] > 0 else "despesa"
                chave = (l["data"].isoformat(), round(abs(l["valor"]), 2), tipo_l, l["descricao"])
                if chave in existentes:
                    repetidos += 1
                else:
                    novos.append((l, tipo_l))
            st.dataframe(pd.DataFrame([{
                "Data": l["data"].strftime("%d/%m/%Y"), "Descrição": l["descricao"], "Valor": brl(l["valor"]),
            } for l, _ in novos]), hide_index=True, width="stretch")
            st.caption(f"{len(novos)} novo(s); {repetidos} já importado(s) e ignorado(s).")
            if novos and st.button(f"Importar {len(novos)} lançamento(s)", type="primary"):
                origem = "ofx" if arquivo.name.lower().endswith(".ofx") else "csv"
                for l, tipo_l in novos:
                    cat = "Receita a classificar" if tipo_l == "receita" else DESPESA_A_CLASSIFICAR
                    db.inserir_lancamento(conn, cliente["id"], l["data"].isoformat(), tipo_l, cat,
                                          l["valor"], l["descricao"], origem=origem)
                st.session_state["aviso_lancamentos"] = (
                    f"{len(novos)} lançamento(s) importado(s). Classifique-os em Lançamentos do mês.")
                st.rerun()
