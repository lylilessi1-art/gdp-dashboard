from pathlib import Path

import pytest

from prospera import arquivos, db
from prospera.importacao import ler_csv, ler_ofx
from prospera.relatorios import dre_simplificada, fluxo_de_caixa, relatorio_receitas_mei


@pytest.fixture
def conn():
    c = db.conectar(":memory:")
    yield c
    c.close()


def _cliente(conn, **extra):
    dados = {"nome": "Cliente Teste", "regime": "MEI", "atividade_mei": "Serviços", **extra}
    return db.salvar_cliente(conn, dados)


def test_cliente_e_receita_bruta_por_mes(conn):
    cid = _cliente(conn)
    db.inserir_lancamento(conn, cid, "2026-11-05", "receita", "Prestação de serviços", 1000, com_nf=True)
    db.inserir_lancamento(conn, cid, "2026-11-20", "receita", "Receita a classificar", 200)
    db.inserir_lancamento(conn, cid, "2026-11-21", "receita", "Outras receitas (rendimentos, reembolsos)", 50)
    db.inserir_lancamento(conn, cid, "2026-11-22", "despesa", "Pró-labore", 300)
    assert db.receita_bruta_por_mes(conn, cid) == {"2026-11": 1200}
    assert db.folha_por_mes(conn, cid) == {"2026-11": 300}
    assert db.pendentes_de_classificacao(conn, cid, "2026-11") == 1


def test_valor_negativo_vira_positivo(conn):
    cid = _cliente(conn)
    db.inserir_lancamento(conn, cid, "2026-11-05", "despesa", "Aluguel", -900)
    assert db.listar_lancamentos(conn, cid)[0]["valor"] == 900


def test_checklist(conn):
    cid = _cliente(conn)
    db.marcar_checklist(conn, cid, "2026-11", "DAS pago", True)
    db.marcar_checklist(conn, cid, "2026-11", "DAS pago", False)
    assert db.obter_checklist(conn, cid, "2026-11") == {"DAS pago": False}


def test_salvar_arquivo_em_pasta_padrao(tmp_path: Path):
    destino = arquivos.salvar(tmp_path, 7, "Ateliê São João", "2026-12", "Comprovantes",
                              "Conta de Luz (dez).PDF", b"x")
    assert destino.relative_to(tmp_path).as_posix() == \
        "0007-atelie-sao-joao/2026/12-Dezembro/Comprovantes/conta-de-luz-dez.pdf"
    outro = arquivos.salvar(tmp_path, 7, "Ateliê São João", "2026-12", "Comprovantes",
                            "Conta de Luz (dez).PDF", b"y")
    assert outro.name == "conta-de-luz-dez-2.pdf"


def test_validar_arquivo():
    assert arquivos.validar("nota.pdf", 1000) is None
    assert arquivos.validar("virus.exe", 1000)
    assert arquivos.validar("grande.pdf", 30 * 1024 * 1024)


def test_ler_csv_formato_brasileiro():
    conteudo = "Data;Descrição;Valor\n05/12/2026;PIX recebido;1.234,56\n06/12/2026;Tarifa;-12,90\n".encode("cp1252")
    linhas = ler_csv(conteudo)
    assert [l["valor"] for l in linhas] == [1234.56, -12.90]
    assert linhas[0]["data"].isoformat() == "2026-12-05"


def test_ler_ofx():
    ofx = b"""OFXHEADER:100
<OFX><BANKTRANLIST>
<STMTTRN><TRNTYPE>CREDIT<DTPOSTED>20261205120000[-3:BRT]<TRNAMT>150.00<MEMO>PIX CLIENTE</STMTTRN>
<STMTTRN><TRNTYPE>DEBIT<DTPOSTED>20261206<TRNAMT>-45.10<NAME>ENERGIA</STMTTRN>
</BANKTRANLIST></OFX>"""
    linhas = ler_ofx(ofx)
    assert [(l["data"].day, l["valor"], l["descricao"]) for l in linhas] == [
        (5, 150.0, "PIX CLIENTE"), (6, -45.10, "ENERGIA")]


def _l(tipo, cat, valor, nf=False, comp="2026-11"):
    return {"tipo": tipo, "categoria": cat, "valor": valor, "com_nf": nf, "competencia": comp}


def test_relatorio_receitas_mei():
    linhas = dict(relatorio_receitas_mei([
        _l("receita", "Prestação de serviços", 1000, nf=True),
        _l("receita", "Prestação de serviços", 300),
        _l("receita", "Venda de mercadorias", 200),
        _l("receita", "Outras receitas (rendimentos, reembolsos)", 999),
    ]))
    assert linhas["Prestação de serviços: com nota fiscal"] == 1000
    assert linhas["Total: prestação de serviços"] == 1300
    assert linhas["Total geral das receitas brutas no mês"] == 1500


def test_dre_e_fluxo():
    lancs = [
        _l("receita", "Prestação de serviços", 10_000),
        _l("despesa", "Impostos (DAS)", 600),
        _l("despesa", "Fornecedores e mercadorias", 2_000),
        _l("despesa", "Aluguel", 1_500),
        _l("despesa", "Retirada do sócio ou despesa pessoal", 3_000),
        _l("receita", "Prestação de serviços", 5_000, comp="2026-12"),
    ]
    dre = dict(dre_simplificada(lancs[:5]))
    assert dre["= Resultado do período"] == 10_000 - 600 - 2_000 - 1_500
    fluxo = fluxo_de_caixa(lancs)
    assert fluxo[0]["saldo_mes"] == 10_000 - 7_100
    assert fluxo[1]["saldo_acumulado"] == 2_900 + 5_000
