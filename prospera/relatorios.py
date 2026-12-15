"""Relatórios a partir da lista de lançamentos (dicts vindos do banco)."""

from __future__ import annotations

from collections import defaultdict

from .base import (
    DESPESA_CUSTO, DESPESA_IMPOSTO, DESPESA_RETIRADA, RECEITAS_NAO_OPERACIONAIS,
    RECEITAS_OPERACIONAIS,
)


def relatorio_receitas_mei(lancamentos: list[dict]) -> list[tuple[str, float]]:
    """Linhas do Relatório Mensal de Receitas Brutas do MEI (modelo da Resolução CGSN 140)."""
    soma: dict[tuple[str, bool], float] = defaultdict(float)
    for l in lancamentos:
        if l["tipo"] != "receita":
            continue
        atividade = RECEITAS_OPERACIONAIS.get(l["categoria"])
        if atividade is None:
            continue
        soma[(atividade, bool(l["com_nf"]))] += l["valor"]

    linhas: list[tuple[str, float]] = []
    blocos = [
        ("comercio", "Revenda de mercadorias (comércio)"),
        ("industria", "Venda de produtos industrializados (indústria)"),
        ("servicos", "Prestação de serviços"),
    ]
    for chave, titulo in blocos:
        sem = round(soma[(chave, False)], 2)
        com = round(soma[(chave, True)], 2)
        linhas.append((f"{titulo}: sem nota fiscal", sem))
        linhas.append((f"{titulo}: com nota fiscal", com))
        linhas.append((f"Total: {titulo.lower()}", round(sem + com, 2)))
    pendente = round(soma[("a_classificar", False)] + soma[("a_classificar", True)], 2)
    if pendente:
        linhas.append(("Receitas ainda não classificadas", pendente))
    total = round(sum(soma.values()), 2)
    linhas.append(("Total geral das receitas brutas no mês", total))
    return linhas


def dre_simplificada(lancamentos: list[dict]) -> list[tuple[str, float]]:
    """DRE em regime de caixa, a partir das categorias."""
    receita_bruta = sum(l["valor"] for l in lancamentos
                        if l["tipo"] == "receita" and l["categoria"] in RECEITAS_OPERACIONAIS)
    outras = sum(l["valor"] for l in lancamentos
                 if l["tipo"] == "receita" and l["categoria"] in RECEITAS_NAO_OPERACIONAIS)
    desp = defaultdict(float)
    for l in lancamentos:
        if l["tipo"] == "despesa":
            desp[l["categoria"]] += l["valor"]
    impostos = desp.pop(DESPESA_IMPOSTO, 0.0)
    custos = desp.pop(DESPESA_CUSTO, 0.0)
    retiradas = desp.pop(DESPESA_RETIRADA, 0.0)
    operacionais = sum(desp.values())

    receita_liquida = receita_bruta - impostos
    lucro_bruto = receita_liquida - custos
    resultado_operacional = lucro_bruto - operacionais
    resultado = resultado_operacional + outras
    linhas = [
        ("Receita bruta", receita_bruta),
        ("(−) Impostos (DAS)", -impostos),
        ("= Receita líquida", receita_liquida),
        ("(−) Fornecedores e mercadorias", -custos),
        ("= Lucro bruto", lucro_bruto),
    ]
    for cat in sorted(desp):
        linhas.append((f"(−) {cat}", -desp[cat]))
    linhas += [
        ("= Resultado operacional", resultado_operacional),
        ("(+) Outras receitas", outras),
        ("= Resultado do período", resultado),
        ("Retiradas do sócio e despesas pessoais (fora do resultado)", -retiradas),
    ]
    return [(n, round(v, 2)) for n, v in linhas]


def fluxo_de_caixa(lancamentos: list[dict]) -> list[dict]:
    """Entradas, saídas e saldo por competência, em ordem."""
    por_mes: dict[str, dict[str, float]] = defaultdict(lambda: {"entradas": 0.0, "saidas": 0.0})
    for l in lancamentos:
        chave = "entradas" if l["tipo"] == "receita" else "saidas"
        por_mes[l["competencia"]][chave] += l["valor"]
    acumulado = 0.0
    linhas = []
    for comp in sorted(por_mes):
        e, s = por_mes[comp]["entradas"], por_mes[comp]["saidas"]
        acumulado += e - s
        linhas.append({"competencia": comp, "entradas": round(e, 2), "saidas": round(s, 2),
                       "saldo_mes": round(e - s, 2), "saldo_acumulado": round(acumulado, 2)})
    return linhas
