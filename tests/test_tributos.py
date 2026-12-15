from datetime import date

import pytest

from prospera import config
from prospera.base import brl, somar_meses
from prospera.obrigacoes import obrigacoes_que_vencem_em, proximo_dia_util
from prospera.tributos import (
    acumulado_12_meses, aliquota_efetiva, anexo_aplicavel, apurar_simples, das_mei,
    limite_mei_no_ano, situacao_mei,
)


def test_somar_meses_vira_o_ano():
    assert somar_meses("2026-01", -1) == "2025-12"
    assert somar_meses("2025-12", 1) == "2026-01"
    assert somar_meses("2026-03", -14) == "2025-01"


def test_brl():
    assert brl(1234.5) == "R$ 1.234,50"
    assert brl(-80) == "-R$ 80,00"


def test_limite_mei_proporcional_no_ano_de_abertura():
    assert limite_mei_no_ano(2026, "2026-07") == pytest.approx(6750 * 6)
    assert limite_mei_no_ano(2026, "2024-03") == config.LIMITE_MEI_ANUAL


@pytest.mark.parametrize("fat,nivel", [
    (50_000, "ok"), (60_000, "atencao"), (75_000, "critico"), (81_000, "critico"),
    (90_000, "excedido"), (97_200, "excedido"), (97_300, "excedido_grave"),
])
def test_situacao_mei(fat, nivel):
    assert situacao_mei(fat, 81_000).nivel == nivel


def test_das_mei_por_atividade():
    sm = 1_000.00
    assert das_mei("Comércio", sm) == 51.00
    assert das_mei("Serviços", sm) == 55.00
    assert das_mei("Comércio e serviços", sm) == 56.00


def test_aliquota_efetiva_anexo_iii():
    a = aliquota_efetiva(500_000, "III")
    assert a.faixa == 3
    assert a.efetiva == pytest.approx((500_000 * 0.135 - 17_640) / 500_000)


def test_aliquota_primeira_faixa_e_limite_da_faixa():
    assert aliquota_efetiva(180_000, "I").efetiva == pytest.approx(0.04)
    assert aliquota_efetiva(180_000.01, "I").faixa == 2
    assert aliquota_efetiva(0, "V").efetiva == pytest.approx(0.155)


def test_sublimite_e_limite():
    assert aliquota_efetiva(3_700_000, "I").acima_sublimite
    assert not aliquota_efetiva(3_700_000, "I").acima_limite
    assert aliquota_efetiva(4_900_000, "I").acima_limite


def test_rbt12_empresa_madura_soma_12_meses_anteriores():
    receitas = {somar_meses("2026-12", -i): 10_000 for i in range(0, 14)}
    assert acumulado_12_meses(receitas, "2026-12") == 120_000


def test_rbt12_inicio_de_atividade():
    receitas = {"2026-10": 20_000, "2026-11": 40_000, "2026-12": 30_000}
    # primeiro mês: receita do próprio mês × 12
    assert acumulado_12_meses(receitas, "2026-10", abertura="2026-10") == 240_000
    # depois: média dos meses anteriores × 12
    assert acumulado_12_meses(receitas, "2026-12", abertura="2026-10") == 360_000


def test_fator_r_define_anexo():
    assert anexo_aplicavel("V", True, 0.30) == "III"
    assert anexo_aplicavel("V", True, 0.10) == "V"
    assert anexo_aplicavel("V", True, None) == "V"
    assert anexo_aplicavel("I", False, 0.50) == "I"


def test_apuracao_simples_com_fator_r():
    receitas = {somar_meses("2026-12", -i): 25_000 for i in range(0, 13)}
    folha = {somar_meses("2026-12", -i): 8_000 for i in range(0, 13)}
    ap = apurar_simples(receitas, folha, "2026-12", "V", True)
    assert ap.rbt12 == 300_000
    assert ap.fator_r == pytest.approx(96_000 / 300_000)
    assert ap.aliquota.anexo == "III"
    esperado = (300_000 * 0.112 - 9_360) / 300_000
    assert ap.das_estimado == pytest.approx(round(25_000 * esperado, 2))


def test_das_vence_dia_20_ou_proximo_dia_util():
    assert proximo_dia_util(date(2026, 12, 20)) == date(2026, 12, 21)  # domingo
    itens = obrigacoes_que_vencem_em("MEI", 2026, 12)
    assert itens[0].nome == "DAS-MEI"
    assert itens[0].referencia == "2026-11"
    assert itens[0].vencimento == date(2026, 12, 21)


def test_declaracoes_anuais():
    assert any(o.nome == "DASN-SIMEI" for o in obrigacoes_que_vencem_em("MEI", 2027, 5))
    assert any(o.nome == "DEFIS" for o in obrigacoes_que_vencem_em("Simples Nacional", 2027, 3))
    assert len(obrigacoes_que_vencem_em("Simples Nacional", 2027, 4)) == 1


def test_cnpj():
    from prospera.base import cnpj_valido, formatar_cnpj
    assert cnpj_valido("11.222.333/0001-81")
    assert not cnpj_valido("11.222.333/0001-82")
    assert not cnpj_valido("00000000000000")
    assert formatar_cnpj("11222333000181") == "11.222.333/0001-81"
