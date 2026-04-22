# AGENTS.md

## Objetivo do projeto

Este pacote contém a especificação de um módulo contábil próprio para Odoo Community Edition, com namespace independente dos módulos padrão Enterprise.

O objetivo é construir uma base contábil robusta, em etapas, evitando implementar tudo de uma vez.

## Regra principal

Nunca implemente tudo de uma vez.

Sempre trabalhe por etapa, nesta ordem.

## Ordem obrigatória de leitura

1. `01_core_temporal_calendario_competencia.md`
2. `02_planos_contas_centros_paths.md`
3. `03_lancamentos_dimensoes_multimoeda.md`
4. `04_mensagens_parametrizadas.md`
5. `05_matriz_conta_centro.md`
6. `06_rule_engine_rotinas.md`
7. `07_composicao_origem.md`
8. `08_relatorios_basicos_e_de_para.md`

## Arquivos pós-MVP

9. `09_rateio_matriz.md`
10. `10_conciliacao_opcional.md`
11. `11_intercompany.md`
12. `12_bridges_operacionais.md`
13. `13_regras_consistencia_testes.md`

## Arquivos de apoio

- `90_prompts_codex_por_etapa.md`
- `91_especificacao_consolidada.md`
- `92_readme_original.md`

## Módulos previstos

### MVP
- `br_account_core`
- `br_account_rule_engine`
- `br_account_reports` apenas para relatórios básicos

### Pós-MVP
- `br_account_reports` avançado
- `br_account_allocation`
- `br_account_reconciliation`
- `br_account_intercompany`
- bridges:
  - `br_finance_account_bridge`
  - `br_sale_account_bridge`
  - `br_purchase_account_bridge`
  - `br_stock_account_bridge`

## Regras de arquitetura

1. Usar namespace próprio: `br.account.*`.
2. Não usar nomes técnicos iguais aos módulos contábeis padrão da Enterprise.
3. Não espalhar lógica contábil dentro dos módulos operacionais.
4. Contabilização deve ser feita por regras com vigência e por rotinas de período.
5. Multimoeda deve existir desde o início.
6. Relatórios não devem depender de recursividade em tempo de execução.
7. Usar tabelas `path` para hierarquias de contas e centros.
8. Plano de contas e plano de centro de custo devem ser versionáveis por vigência.
9. Sempre gravar vínculo com origem.
10. Sempre criar testes para o que for implementado.

## Ordem recomendada de implementação

### Etapa 0 — estrutura inicial dos módulos
Antes de começar a regra de negócio, crie a estrutura inicial dos módulos:
- `br_account_core`
- `br_account_rule_engine`
- `br_account_reports`

Para cada módulo, criar:
- `__manifest__.py`
- `__init__.py`
- pastas:
  - `models/`
  - `views/`
  - `security/`
  - `data/`
  - `tests/`

Também criar:
- menus básicos vazios
- grupos de segurança mínimos
- testes mínimos de instalação

Não implemente regra de negócio nessa etapa.

### Etapa 1
Implementar `01_core_temporal_calendario_competencia.md`

### Etapa 2
Implementar `02_planos_contas_centros_paths.md`

### Etapa 3
Implementar `03_lancamentos_dimensoes_multimoeda.md`

### Etapa 4
Implementar `04_mensagens_parametrizadas.md`

### Etapa 5
Implementar `05_matriz_conta_centro.md`

### Etapa 6
Implementar `06_rule_engine_rotinas.md`

### Etapa 7
Implementar `07_composicao_origem.md`

### Etapa 8
Implementar `08_relatorios_basicos_e_de_para.md`

## Pós-MVP

Somente depois do MVP:
- `09_rateio_matriz.md`
- `10_conciliacao_opcional.md`
- `11_intercompany.md`
- `12_bridges_operacionais.md`

## Como trabalhar em cada etapa

Sempre:
1. ler o arquivo da etapa;
2. explicar o plano antes de codificar;
3. criar/alterar models;
4. criar security;
5. criar views;
6. criar dados demo mínimos, se necessário;
7. criar testes automatizados;
8. rodar testes;
9. mostrar resumo do que foi alterado.

## O que não fazer

- Não implementar várias etapas de uma vez.
- Não inferir funcionalidades fora da especificação.
- Não usar recursividade para relatórios se já existir tabela `path`.
- Não tratar multimoeda como recurso futuro.
- Não ignorar regras de vigência.
- Não esconder contas não mapeadas em DRE/Balanço.

## Tarefa inicial sugerida

1. Execute a etapa 0 (estrutura inicial dos módulos).
2. Depois leia e implemente apenas `01_core_temporal_calendario_competencia.md`.
