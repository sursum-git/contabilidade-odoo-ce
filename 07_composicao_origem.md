# 08 — Composição e vínculo com origem

## Objetivo

Garantir rastreabilidade entre movimentos operacionais e lançamentos contábeis, principalmente para contabilização sintética.

Um campo direto `account_move_id` no movimento de origem ajuda, mas não basta. É necessário uma tabela de composição.

## Módulo

`br_account_core` ou `br_account_rule_engine`.

Recomendação prática: criar em `br_account_core`, pois é conceito estrutural.

---

## Campos padrão nos movimentos de origem

Cada bridge operacional deve adicionar ao respectivo movimento:

| Campo | Tipo | Obrigatório | Observações |
|---|---:|---:|---|
| `accounting_state` | Selection | Sim | `pending`, `processed`, `error`, `cancelled`, `reversed` |
| `account_move_id` | Many2one `br.account.move` | Não | Atalho para o lançamento principal |
| `account_rule_id` | Many2one `br.account.rule` | Não | Regra aplicada |
| `account_posting_run_id` | Many2one `br.account.posting.run` | Não | Lote |
| `accounting_date` | Date | Não | Data de contabilização |
| `accounting_error_message` | Text | Não | Erro |

## Observação

No caso sintético, vários movimentos podem apontar para o mesmo `account_move_id`.

---

## `br.account.origin.link`

### Tabela

`br_account_origin_link`

### Campos

| Campo | Tipo | Obrigatório | Observações |
|---|---:|---:|---|
| `company_id` | Many2one `res.company` | Sim | Empresa |
| `source_module` | Char | Sim | Módulo origem |
| `origin_model` | Char | Sim | Modelo origem |
| `origin_id` | Integer | Sim | ID origem |
| `origin_line_id` | Integer | Não | Linha origem |
| `posting_run_id` | Many2one `br.account.posting.run` | Não | Lote |
| `rule_id` | Many2one `br.account.rule` | Não | Regra |
| `account_move_id` | Many2one `br.account.move` | Sim | Lançamento |
| `account_move_line_id` | Many2one `br.account.move.line` | Não | Linha, se aplicável |
| `posting_mode` | Selection | Sim | `analytic`, `summary` |
| `amount` | Float | Sim | Valor apropriado |
| `debit_amount` | Float | Não | Valor débito |
| `credit_amount` | Float | Não | Valor crédito |
| `currency_id` | Many2one `res.currency` | Não | Moeda original |
| `amount_currency` | Float | Não | Valor original |
| `cost_center_id` | Many2one `br.account.cost.center` | Não | Dimensão usada |
| `item_id` | Many2one `br.account.item` | Não | Dimensão usada |
| `value_class_id` | Many2one `br.account.value.class` | Não | Dimensão usada |
| `posting_date` | Date | Sim | Data |
| `history_snapshot` | Text | Não | Histórico |

### Regras

1. Todo lançamento automático deve ter pelo menos um vínculo de origem.
2. Contabilização sintética deve gravar um vínculo para cada movimento que compôs o total.
3. Soma dos vínculos deve bater com o valor do lançamento sintético por chave de agrupamento.
4. Reprocessamento deve consultar esta tabela.
5. Estorno deve preservar os vínculos históricos e criar novos vínculos para o estorno, se aplicável.
6. Não excluir vínculos de contabilização já postada; usar cancelamento lógico ou estorno.

## Testes obrigatórios

1. Contabilização analítica cria 1 origem -> 1 lançamento.
2. Contabilização sintética cria N origens -> 1 lançamento.
3. Total dos links bate com total contábil.
4. Consulta do lançamento mostra composição.
5. Consulta da origem mostra lançamento.
