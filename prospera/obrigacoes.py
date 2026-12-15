"""Agenda de obrigações e checklist mensal do BPO."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, timedelta

from .base import competencia, somar_meses

CHECKLIST_MENSAL = [
    "Documentos do cliente recebidos",
    "Lançamentos classificados",
    "Conciliação bancária feita",
    "DAS emitido e enviado ao cliente",
    "DAS pago",
    "Relatório do mês enviado ao cliente",
]


@dataclass
class Obrigacao:
    nome: str
    vencimento: date
    referencia: str
    descricao: str


def proximo_dia_util(d: date) -> date:
    """Adia sábado e domingo. Feriados ainda não são considerados."""
    while d.weekday() >= 5:
        d += timedelta(days=1)
    return d


def obrigacoes_que_vencem_em(regime: str, ano: int, mes: int) -> list[Obrigacao]:
    """Obrigações com vencimento no mês informado."""
    comp_anterior = somar_meses(competencia(ano, mes), -1)
    das = proximo_dia_util(date(ano, mes, 20))
    itens: list[Obrigacao] = []
    if regime == "MEI":
        itens.append(Obrigacao("DAS-MEI", das, comp_anterior,
                               "Guia mensal de valor fixo"))
        if mes == 5:
            itens.append(Obrigacao("DASN-SIMEI", date(ano, 5, 31), str(ano - 1),
                                   "Declaração anual do MEI"))
    else:
        itens.append(Obrigacao("PGDAS-D e DAS", das, comp_anterior,
                               "Apuração mensal e guia do Simples"))
        if mes == 3:
            itens.append(Obrigacao("DEFIS", date(ano, 3, 31), str(ano - 1),
                                   "Declaração anual do Simples"))
    return itens
