# Prospera BPO Financeiro · MVP

App de controle financeiro para a carteira de clientes **MEI** e **Simples Nacional** do BPO financeiro da Prospera.
Escopo completo e fases do projeto: [documento de escopo](https://claude.ai/artifact/Daqc9mECktgPEqa6N9Tcu2).

## O que o MVP faz

| Tela | Para quê |
| --- | --- |
| Painel da carteira | Todos os clientes numa competência: faturamento, limite MEI, anexo e alíquota efetiva, DAS, checklist, alertas e vencimentos |
| Lançamentos | Receitas e despesas por categoria, edição em lote, importação de extrato OFX ou CSV sem duplicar |
| Obrigações e checklist | Checklist mensal do BPO por cliente e agenda de DAS, PGDAS-D, DASN-SIMEI e DEFIS |
| Documentos | Envio de arquivos gravados em `cliente / ano / mês / tipo` |
| Relatórios | Resumo fiscal, Relatório Mensal de Receitas Brutas (MEI, para imprimir), DRE simplificada, fluxo de caixa |
| Simulador do Simples | Alíquota efetiva, Fator R e DAS estimado para qualquer RBT12 |
| Clientes | Cadastro com regime, atividade, anexo, Fator R e data de abertura |

Regras fiscais em `prospera/tributos.py` e parâmetros legais (limites, tabelas, salário mínimo) em
`prospera/config.py`: revise esse arquivo quando a lei mudar.

## Como rodar

```bash
pip install -r requirements.txt
streamlit run streamlit_app.py
```

No primeiro acesso, o painel oferece carregar 3 clientes **fictícios** para testar.

Configuração opcional por variável de ambiente:

| Variável | Padrão | Uso |
| --- | --- | --- |
| `PROSPERA_SENHA` | (sem senha) | Pede senha para abrir o app. Também pode ir em `.streamlit/secrets.toml` como `senha = "..."` |
| `PROSPERA_DB` | `data/prospera.db` | Arquivo do banco SQLite |
| `PROSPERA_ARQUIVOS` | `data/arquivos` | Pasta dos documentos dos clientes |

O banco e os documentos ficam fora do git (`.gitignore`), porque têm dados de clientes.

## Testes

```bash
pip install pytest
python -m pytest
```

## Limites conhecidos do MVP

- DAS do Simples é **estimativa**; o valor oficial sai do PGDAS-D.
- Vencimentos adiam fins de semana, mas não feriados.
- Um único acesso para a equipe (sem login por pessoa nem portal do cliente: Fase 2).
- Atividades em mais de um anexo e ICMS/ISS acima do sublimite não são separados.
