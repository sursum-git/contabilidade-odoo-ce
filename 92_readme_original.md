# Especificação para Codex — Módulo Contábil Odoo CE

## Objetivo

Este pacote contém arquivos `.md` para orientar o Codex na implementação de um módulo contábil próprio para Odoo Community Edition, com namespace independente dos módulos padrão Enterprise.

O foco é criar uma base contábil robusta, mas fatiada por etapas, evitando transformar o MVP em um projeto grande demais desde o começo.

## Nome principal do módulo

- `br_account_core`

## Módulos previstos

### MVP / base inicial
- `br_account_core`
- `br_account_rule_engine`
- `br_account_reports` parcialmente, apenas relatórios básicos

### Pós-MVP
- `br_account_reports` avançado
- `br_account_allocation`
- `br_account_reconciliation`
- `br_account_intercompany`
- bridges operacionais:
  - `br_finance_account_bridge`
  - `br_sale_account_bridge`
  - `br_purchase_account_bridge`
  - `br_stock_account_bridge`

## Princípios de arquitetura

1. Não usar nomes técnicos iguais aos módulos contábeis padrão da Enterprise.
2. Usar namespace próprio: `br.account.*`.
3. O núcleo deve ser pequeno, consistente e estável.
4. Multimoeda deve estar no núcleo desde o início.
5. Conciliação, intercompany e rateio avançado são opcionais e devem ficar em módulos separados.
6. Relatórios não devem depender de recursividade em tempo de execução.
7. Plano de contas e plano de centro de custo devem ser versionáveis por vigência.
8. O sistema deve guardar rastreabilidade entre movimento operacional e lançamento contábil.
9. Contabilização deve ser feita por regras e rotinas de período, não por lógica espalhada nos módulos operacionais.
10. Toda regra relevante deve ter data inicial e data final.

## Ordem recomendada de execução

1. Ler `01_escopo_e_fases.md`.
2. Implementar `02_core_temporal_calendario_competencia.md`.
3. Implementar `03_planos_contas_centros_paths.md`.
4. Implementar `04_lancamentos_dimensoes_multimoeda.md`.
5. Implementar `05_mensagens_parametrizadas.md`.
6. Implementar `06_matriz_conta_centro.md`.
7. Implementar `07_rule_engine_rotinas.md`.
8. Implementar `08_composicao_origem.md`.
9. Implementar `09_relatorios_basicos_e_de_para.md`.
10. Depois do MVP, avaliar:
    - `10_rateio_matriz.md`
    - `11_conciliacao_opcional.md`
    - `12_intercompany.md`
    - `13_bridges_operacionais.md`

## Arquivo para o Codex começar

Use o arquivo:

- `99_prompts_codex_por_etapa.md`

Ele contém prompts prontos por etapa.

## Observação prática

Não mande o Codex implementar tudo de uma vez. Use uma fase por vez, rode testes, revise, depois avance.
