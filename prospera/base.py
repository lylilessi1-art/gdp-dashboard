"""Tipos básicos: competências (AAAA-MM), categorias e formatação em reais."""

from __future__ import annotations

from datetime import date

MESES = [
    "Janeiro", "Fevereiro", "Março", "Abril", "Maio", "Junho",
    "Julho", "Agosto", "Setembro", "Outubro", "Novembro", "Dezembro",
]

REGIMES = ["MEI", "Simples Nacional"]
ATIVIDADES_MEI = ["Comércio", "Indústria", "Serviços", "Comércio e serviços"]

# Receitas que formam a receita bruta (faturamento) e a atividade de cada uma,
# usada no Relatório Mensal de Receitas Brutas do MEI.
RECEITAS_OPERACIONAIS = {
    "Venda de mercadorias": "comercio",
    "Venda de produtos fabricados": "industria",
    "Prestação de serviços": "servicos",
    "Receita a classificar": "a_classificar",
}
RECEITAS_NAO_OPERACIONAIS = ["Outras receitas (rendimentos, reembolsos)"]
CATEGORIAS_RECEITA = list(RECEITAS_OPERACIONAIS) + RECEITAS_NAO_OPERACIONAIS

# Despesas que entram na folha de salários do Fator R.
DESPESAS_FOLHA = ["Folha de pagamento", "Pró-labore", "Encargos (INSS e FGTS)"]
DESPESA_CUSTO = "Fornecedores e mercadorias"
DESPESA_IMPOSTO = "Impostos (DAS)"
DESPESA_RETIRADA = "Retirada do sócio ou despesa pessoal"
DESPESA_A_CLASSIFICAR = "Despesa a classificar"
CATEGORIAS_DESPESA = [
    DESPESA_CUSTO,
    "Aluguel",
    "Energia, água e internet",
    *DESPESAS_FOLHA,
    DESPESA_IMPOSTO,
    "Tarifas bancárias",
    "Marketing",
    "Serviços de terceiros",
    "Material e escritório",
    DESPESA_RETIRADA,
    "Outras despesas",
    DESPESA_A_CLASSIFICAR,
]

TIPOS_DOCUMENTO = ["Extratos", "Notas", "Comprovantes", "Guias", "Relatorios", "Outros"]


def competencia(ano: int, mes: int) -> str:
    return f"{ano:04d}-{mes:02d}"


def partes(comp: str) -> tuple[int, int]:
    ano, mes = comp.split("-")
    return int(ano), int(mes)


def somar_meses(comp: str, n: int) -> str:
    ano, mes = partes(comp)
    total = ano * 12 + (mes - 1) + n
    return competencia(total // 12, total % 12 + 1)


def competencia_de(d: date) -> str:
    return competencia(d.year, d.month)


def nome_competencia(comp: str) -> str:
    ano, mes = partes(comp)
    return f"{MESES[mes - 1]}/{ano}"


def brl(valor: float | None) -> str:
    """Formata 1234.5 como 'R$ 1.234,50'."""
    if valor is None:
        return "—"
    sinal = "-" if valor < 0 else ""
    texto = f"{abs(valor):,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
    return f"{sinal}R$ {texto}"


def pct(valor: float | None, casas: int = 2) -> str:
    if valor is None:
        return "—"
    return f"{valor * 100:.{casas}f}%".replace(".", ",")


def so_digitos(texto: str | None) -> str:
    return "".join(c for c in (texto or "") if c.isdigit())


def cnpj_valido(cnpj: str | None) -> bool:
    d = so_digitos(cnpj)
    if len(d) != 14 or d == d[0] * 14:
        return False

    def digito(base: str, pesos: list[int]) -> str:
        resto = sum(int(n) * p for n, p in zip(base, pesos)) % 11
        return "0" if resto < 2 else str(11 - resto)

    p1 = [5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2]
    d1 = digito(d[:12], p1)
    d2 = digito(d[:12] + d1, [6] + p1)
    return d[12:] == d1 + d2


def formatar_cnpj(cnpj: str | None) -> str:
    d = so_digitos(cnpj)
    if len(d) != 14:
        return cnpj or ""
    return f"{d[:2]}.{d[2:5]}.{d[5:8]}/{d[8:12]}-{d[12:]}"
