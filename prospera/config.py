"""Parâmetros legais que mudam por lei. Revise sempre que sair norma nova.

Fontes: LC 123/2006 com redação da LC 155/2016 (tabelas do Simples) e
Resolução CGSN 140/2018 (MEI).
"""

# Limite anual de faturamento do MEI (R$). Proporcional no ano de abertura.
LIMITE_MEI_ANUAL = 81_000.00

# Tolerância de excesso do MEI: até 20% acima do limite o desenquadramento
# vale a partir de 1º de janeiro do ano seguinte; acima disso é retroativo.
TOLERANCIA_MEI = 0.20

# Salário mínimo usado no DAS-MEI (5% vai para o INSS). Confira o valor do ano.
SALARIO_MINIMO = 1_621.00
ICMS_MEI = 1.00
ISS_MEI = 5.00

# Simples Nacional
SUBLIMITE_SIMPLES = 3_600_000.00
LIMITE_SIMPLES = 4_800_000.00
FATOR_R_MINIMO = 0.28

# Cada faixa: (receita bruta 12 meses até, alíquota nominal, parcela a deduzir)
TABELAS_SIMPLES = {
    "I": [  # Comércio
        (180_000.00, 0.0400, 0.00),
        (360_000.00, 0.0730, 5_940.00),
        (720_000.00, 0.0950, 13_860.00),
        (1_800_000.00, 0.1070, 22_500.00),
        (3_600_000.00, 0.1430, 87_300.00),
        (4_800_000.00, 0.1900, 378_000.00),
    ],
    "II": [  # Indústria
        (180_000.00, 0.0450, 0.00),
        (360_000.00, 0.0780, 5_940.00),
        (720_000.00, 0.1000, 13_860.00),
        (1_800_000.00, 0.1120, 22_500.00),
        (3_600_000.00, 0.1470, 85_500.00),
        (4_800_000.00, 0.3000, 720_000.00),
    ],
    "III": [  # Serviços (inclui atividades do Fator R com folha >= 28%)
        (180_000.00, 0.0600, 0.00),
        (360_000.00, 0.1120, 9_360.00),
        (720_000.00, 0.1350, 17_640.00),
        (1_800_000.00, 0.1600, 35_640.00),
        (3_600_000.00, 0.2100, 125_640.00),
        (4_800_000.00, 0.3300, 648_000.00),
    ],
    "IV": [  # Serviços com CPP fora do DAS (construção, vigilância, limpeza, advocacia)
        (180_000.00, 0.0450, 0.00),
        (360_000.00, 0.0900, 8_100.00),
        (720_000.00, 0.1020, 12_420.00),
        (1_800_000.00, 0.1400, 39_780.00),
        (3_600_000.00, 0.2200, 183_780.00),
        (4_800_000.00, 0.3300, 828_000.00),
    ],
    "V": [  # Serviços intelectuais e técnicos com folha < 28%
        (180_000.00, 0.1550, 0.00),
        (360_000.00, 0.1800, 4_500.00),
        (720_000.00, 0.1950, 9_900.00),
        (1_800_000.00, 0.2050, 17_100.00),
        (3_600_000.00, 0.2300, 62_100.00),
        (4_800_000.00, 0.3050, 540_000.00),
    ],
}

DESCRICAO_ANEXOS = {
    "I": "Anexo I · Comércio",
    "II": "Anexo II · Indústria",
    "III": "Anexo III · Serviços",
    "IV": "Anexo IV · Serviços (CPP fora do DAS)",
    "V": "Anexo V · Serviços intelectuais",
}
