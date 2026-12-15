"""Cálculos de MEI e Simples Nacional. Funções puras, sem banco nem interface."""

from __future__ import annotations

from dataclasses import dataclass

from . import config
from .base import partes, somar_meses


# --------------------------------------------------------------------------- MEI

def limite_mei_no_ano(ano: int, abertura: str | None = None,
                      limite_anual: float = config.LIMITE_MEI_ANUAL) -> float:
    """Limite do ano; no ano de abertura é proporcional aos meses em atividade."""
    if abertura:
        ano_ab, mes_ab = partes(abertura)
        if ano_ab == ano:
            return round(limite_anual / 12 * (12 - mes_ab + 1), 2)
    return limite_anual


@dataclass
class SituacaoMEI:
    faturamento: float
    limite: float
    percentual: float
    nivel: str  # ok | atencao | critico | excedido | excedido_grave
    mensagem: str


def situacao_mei(faturamento_ano: float, limite: float) -> SituacaoMEI:
    p = faturamento_ano / limite if limite else 0.0
    if p < 0.70:
        nivel, msg = "ok", "Dentro do limite."
    elif p < 0.90:
        nivel, msg = "atencao", "Passou de 70% do limite: acompanhar de perto."
    elif p <= 1.0:
        nivel, msg = "critico", "Passou de 90% do limite: avaliar migração para ME no Simples."
    elif p <= 1.0 + config.TOLERANCIA_MEI:
        nivel = "excedido"
        msg = ("Excedeu até 20%: desenquadra a partir de 1º de janeiro do ano seguinte "
               "e paga DAS complementar sobre o excesso.")
    else:
        nivel = "excedido_grave"
        msg = ("Excedeu mais de 20%: desenquadramento retroativo a janeiro "
               "(ou à abertura). Procurar a contabilidade imediatamente.")
    return SituacaoMEI(faturamento_ano, limite, p, nivel, msg)


def das_mei(atividade: str, salario_minimo: float = config.SALARIO_MINIMO) -> float:
    """Valor mensal fixo do DAS-MEI: 5% do salário mínimo + ICMS e/ou ISS."""
    valor = salario_minimo * 0.05
    if atividade in ("Comércio", "Indústria", "Comércio e serviços"):
        valor += config.ICMS_MEI
    if atividade in ("Serviços", "Comércio e serviços"):
        valor += config.ISS_MEI
    return round(valor, 2)


# ----------------------------------------------------------------- Simples Nacional

def acumulado_12_meses(valores_mensais: dict[str, float], comp: str,
                       abertura: str | None = None) -> float:
    """Soma dos 12 meses anteriores à competência (RBT12 ou folha FS12).

    Empresa com menos de 12 meses de atividade: média dos meses anteriores
    multiplicada por 12; no primeiro mês, o valor do próprio mês vezes 12
    (LC 123/2006, art. 18, §§ 1º e 2º).
    """
    anteriores = [somar_meses(comp, -i) for i in range(1, 13)]
    if abertura:
        anteriores = [c for c in anteriores if c >= abertura]
    soma = sum(valores_mensais.get(c, 0.0) for c in anteriores)
    if abertura is None or len(anteriores) == 12:
        return round(soma, 2)
    if not anteriores:
        return round(valores_mensais.get(comp, 0.0) * 12, 2)
    return round(soma / len(anteriores) * 12, 2)


def fator_r(folha_12m: float, rbt12: float) -> float | None:
    if rbt12 <= 0:
        return None
    return folha_12m / rbt12


def anexo_aplicavel(anexo_cadastro: str, sujeito_fator_r: bool, fr: float | None) -> str:
    """Atividades sujeitas ao Fator R vão para o Anexo III se a folha for >= 28%."""
    if not sujeito_fator_r:
        return anexo_cadastro
    if fr is not None and fr >= config.FATOR_R_MINIMO:
        return "III"
    return "V"


@dataclass
class Aliquota:
    anexo: str
    faixa: int
    nominal: float
    deducao: float
    efetiva: float
    acima_sublimite: bool
    acima_limite: bool


def aliquota_efetiva(rbt12: float, anexo: str) -> Aliquota:
    """(RBT12 × alíquota nominal − parcela a deduzir) ÷ RBT12."""
    tabela = config.TABELAS_SIMPLES[anexo]
    faixa = len(tabela)
    for i, (teto, _, _) in enumerate(tabela, start=1):
        if rbt12 <= teto:
            faixa = i
            break
    _, nominal, deducao = tabela[faixa - 1]
    efetiva = nominal if rbt12 <= 0 else (rbt12 * nominal - deducao) / rbt12
    return Aliquota(
        anexo=anexo,
        faixa=faixa,
        nominal=nominal,
        deducao=deducao,
        efetiva=efetiva,
        acima_sublimite=rbt12 > config.SUBLIMITE_SIMPLES,
        acima_limite=rbt12 > config.LIMITE_SIMPLES,
    )


@dataclass
class ApuracaoSimples:
    competencia: str
    receita_mes: float
    rbt12: float
    folha_12m: float
    fator_r: float | None
    aliquota: Aliquota
    das_estimado: float


def apurar_simples(receitas: dict[str, float], folha: dict[str, float], comp: str,
                   anexo_cadastro: str, sujeito_fator_r: bool,
                   abertura: str | None = None) -> ApuracaoSimples:
    receita_mes = receitas.get(comp, 0.0)
    rbt12 = acumulado_12_meses(receitas, comp, abertura)
    folha_12m = acumulado_12_meses(folha, comp, abertura)
    fr = fator_r(folha_12m, rbt12)
    anexo = anexo_aplicavel(anexo_cadastro, sujeito_fator_r, fr)
    aliq = aliquota_efetiva(rbt12, anexo)
    return ApuracaoSimples(
        competencia=comp,
        receita_mes=receita_mes,
        rbt12=rbt12,
        folha_12m=folha_12m,
        fator_r=fr,
        aliquota=aliq,
        das_estimado=round(receita_mes * aliq.efetiva, 2),
    )
