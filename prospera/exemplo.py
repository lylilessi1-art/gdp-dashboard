"""Clientes e lançamentos fictícios para demonstração. Nenhum dado real."""

from __future__ import annotations

import sqlite3

from . import db
from .base import partes, somar_meses
from .obrigacoes import CHECKLIST_MENSAL


def _variacao(i: int) -> float:
    """Oscilação fixa entre -10% e +10%, sem aleatoriedade."""
    return 1 + ((i * 7) % 5 - 2) * 0.05


def carregar(conn: sqlite3.Connection, comp_atual: str, meses: int = 14) -> None:
    atelie = db.salvar_cliente(conn, {
        "nome": "Ateliê Exemplo (fictício)", "regime": "MEI",
        "atividade_mei": "Comércio e serviços", "abertura": "2024-03",
        "honorario": 250.0, "email": "atelie@exemplo.com",
    })
    estudio = db.salvar_cliente(conn, {
        "nome": "Estúdio Exemplo Design Ltda (fictício)", "regime": "Simples Nacional",
        "anexo": "V", "sujeito_fator_r": True, "abertura": "2022-08",
        "honorario": 900.0, "email": "estudio@exemplo.com",
    })
    mercado = db.salvar_cliente(conn, {
        "nome": "Mercadinho Exemplo Ltda (fictício)", "regime": "Simples Nacional",
        "anexo": "I", "sujeito_fator_r": False, "abertura": "2019-05",
        "honorario": 1_400.0, "email": "mercadinho@exemplo.com",
    })

    for n in range(meses, 0, -1):
        comp = somar_meses(comp_atual, -n)
        ano, mes = partes(comp)
        v = _variacao(n)

        def lanc(cid, dia, tipo, cat, valor, desc, nf=False):
            db.inserir_lancamento(conn, cid, f"{ano:04d}-{mes:02d}-{dia:02d}", tipo, cat,
                                  round(valor, 2), desc, nf, origem="exemplo")

        # Ateliê (MEI): vende peças e faz consertos
        lanc(atelie, 8, "receita", "Venda de mercadorias", 3_900 * v, "Vendas da loja", True)
        lanc(atelie, 18, "receita", "Prestação de serviços", 2_300 * v, "Consertos e ajustes")
        lanc(atelie, 5, "despesa", "Fornecedores e mercadorias", 1_700 * v, "Tecidos e aviamentos")
        lanc(atelie, 20, "despesa", "Impostos (DAS)", 86.05, "DAS-MEI")
        lanc(atelie, 25, "despesa", "Retirada do sócio ou despesa pessoal", 2_500, "Retirada")

        # Estúdio (Simples, Fator R): serviços de design
        lanc(estudio, 10, "receita", "Prestação de serviços", 28_000 * v, "Projetos do mês", True)
        lanc(estudio, 5, "despesa", "Pró-labore", 6_500, "Pró-labore dos sócios")
        lanc(estudio, 5, "despesa", "Encargos (INSS e FGTS)", 1_300, "INSS sobre pró-labore")
        lanc(estudio, 7, "despesa", "Aluguel", 3_200, "Aluguel da sala")
        lanc(estudio, 12, "despesa", "Serviços de terceiros", 4_000 * v, "Freelancers")
        lanc(estudio, 20, "despesa", "Impostos (DAS)", 4_100 * v, "DAS do Simples")

        # Mercadinho (Simples, Anexo I): comércio
        lanc(mercado, 15, "receita", "Venda de mercadorias", 95_000 * v, "Vendas do mês", True)
        lanc(mercado, 6, "despesa", "Fornecedores e mercadorias", 61_000 * v, "Compras de mercadorias")
        lanc(mercado, 5, "despesa", "Folha de pagamento", 9_800, "Salários")
        lanc(mercado, 7, "despesa", "Aluguel", 6_500, "Aluguel do ponto")
        lanc(mercado, 9, "despesa", "Energia, água e internet", 2_100 * v, "Contas de consumo")
        lanc(mercado, 20, "despesa", "Impostos (DAS)", 7_900 * v, "DAS do Simples")

        if n > 1:
            for cid in (atelie, estudio, mercado):
                for item in CHECKLIST_MENSAL:
                    db.marcar_checklist(conn, cid, comp, item, True)

    # Competência anterior em andamento: itens importados ainda sem categoria
    anterior = somar_meses(comp_atual, -1)
    ano, mes = partes(anterior)
    db.inserir_lancamento(conn, mercado, f"{ano:04d}-{mes:02d}-27", "despesa",
                          "Despesa a classificar", 1_250.00, "PIX ENVIADO 27/11", origem="exemplo")
    db.inserir_lancamento(conn, atelie, f"{ano:04d}-{mes:02d}-28", "receita",
                          "Receita a classificar", 480.00, "PIX RECEBIDO", origem="exemplo")
    for cid in (atelie, estudio, mercado):
        for item in CHECKLIST_MENSAL[:2]:
            db.marcar_checklist(conn, cid, anterior, item, True)
