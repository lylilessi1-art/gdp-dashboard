"""Situação de cada cliente numa competência: base do painel da carteira."""

from __future__ import annotations

import sqlite3
from dataclasses import dataclass, field

from . import config, db
from .base import competencia, partes
from .obrigacoes import CHECKLIST_MENSAL
from .tributos import (
    ApuracaoSimples, SituacaoMEI, apurar_simples, das_mei, limite_mei_no_ano, situacao_mei,
)


@dataclass
class Resumo:
    cliente: dict
    competencia: str
    receita_mes: float
    despesas_mes: float
    das_mes: float
    mei: SituacaoMEI | None = None
    simples: ApuracaoSimples | None = None
    checklist_feitos: int = 0
    checklist_total: int = len(CHECKLIST_MENSAL)
    documentos: int = 0
    a_classificar: int = 0
    alertas: list[str] = field(default_factory=list)


def resumir(conn: sqlite3.Connection, cliente: dict, comp: str) -> Resumo:
    cid = cliente["id"]
    receitas = db.receita_bruta_por_mes(conn, cid)
    lancs_mes = db.listar_lancamentos(conn, cid, comp, comp)
    despesas_mes = round(sum(l["valor"] for l in lancs_mes if l["tipo"] == "despesa"), 2)
    receita_mes = receitas.get(comp, 0.0)
    alertas: list[str] = []

    mei = simples = None
    if cliente["regime"] == "MEI":
        ano, mes = partes(comp)
        faturamento = sum(receitas.get(competencia(ano, m), 0.0) for m in range(1, mes + 1))
        limite = limite_mei_no_ano(ano, cliente.get("abertura"))
        mei = situacao_mei(faturamento, limite)
        das = das_mei(cliente.get("atividade_mei") or "Serviços")
        if mei.nivel != "ok":
            alertas.append(f"Limite MEI em {mei.percentual * 100:.0f}%: {mei.mensagem}")
    else:
        simples = apurar_simples(receitas, db.folha_por_mes(conn, cid), comp,
                                 cliente.get("anexo") or "III",
                                 bool(cliente.get("sujeito_fator_r")), cliente.get("abertura"))
        das = simples.das_estimado
        fr = simples.fator_r
        if cliente.get("sujeito_fator_r") and fr is not None and abs(fr - config.FATOR_R_MINIMO) <= 0.03:
            alertas.append(f"Fator R em {fr * 100:.1f}%, perto do corte de 28% (Anexo III × V).")
        if simples.aliquota.acima_limite:
            alertas.append("RBT12 acima de R$ 4,8 milhões: risco de exclusão do Simples.")
        elif simples.aliquota.acima_sublimite:
            alertas.append("RBT12 acima do sublimite de R$ 3,6 milhões: ICMS e ISS fora do DAS.")

    checklist = db.obter_checklist(conn, cid, comp)
    pend = db.pendentes_de_classificacao(conn, cid, comp)
    if pend:
        alertas.append(f"{pend} lançamento(s) a classificar.")
    return Resumo(
        cliente=cliente,
        competencia=comp,
        receita_mes=receita_mes,
        despesas_mes=despesas_mes,
        das_mes=das,
        mei=mei,
        simples=simples,
        checklist_feitos=sum(1 for i in CHECKLIST_MENSAL if checklist.get(i)),
        documentos=len(db.listar_documentos(conn, cid, comp)),
        a_classificar=pend,
        alertas=alertas,
    )
