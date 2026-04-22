# 12 — Intercompany / holding

## Status

Pós-MVP.

## Objetivo

Permitir lançamentos entre empresas do mesmo grupo, com geração coordenada de lançamentos nos dois lados e rastreabilidade cruzada.

## Módulo

`br_account_intercompany`

Depende de:

- `br_account_core`
- `br_account_rule_engine`

---

## `br.account.intercompany.profile`

### Tabela

`br_account_intercompany_profile`

### Campos

| Campo | Tipo | Obrigatório | Observações |
|---|---:|---:|---|
| `company_id` | Many2one `res.company` | Sim | Empresa origem |
| `related_company_id` | Many2one `res.company` | Sim | Empresa relacionada |
| `receivable_account_id` | Many2one `br.account.account` | Sim | Intercompany a receber |
| `payable_account_id` | Many2one `br.account.account` | Sim | Intercompany a pagar |
| `default_journal_id` | Many2one `br.account.journal` | Sim | Diário |
| `date_start` | Date | Sim | Vigência |
| `date_end` | Date | Não | Vigência |
| `active` | Boolean | Sim | Default True |

### Regras

1. Não permitir perfil sem contas recíprocas.
2. Vigência deve ser respeitada.
3. Não permitir relacionamento duplicado na mesma vigência.

---

## `br.account.intercompany.transaction`

### Tabela

`br_account_intercompany_transaction`

### Campos

| Campo | Tipo | Obrigatório | Observações |
|---|---:|---:|---|
| `code` | Char | Sim | Código |
| `name` | Char | Sim | Nome |
| `company_source_id` | Many2one `res.company` | Sim | Origem |
| `company_target_id` | Many2one `res.company` | Sim | Destino |
| `transaction_type` | Selection | Sim | `expense_allocation`, `service_charge`, `cost_sharing`, `reimbursement`, `loan`, `advance`, `cash_transfer`, `manual` |
| `date` | Date | Sim | Data |
| `competence_date` | Date | Sim | Data de competência |
| `amount` | Float | Sim | Valor |
| `currency_id` | Many2one `res.currency` | Sim | Moeda |
| `state` | Selection | Sim | `draft`, `ready`, `processing`, `processed`, `error`, `reversed` |
| `history` | Text | Não | Histórico |
| `origin_model` | Char | Não | Origem |
| `origin_id` | Integer | Não | Origem |
| `posting_run_id` | Many2one `br.account.posting.run` | Não | Lote |
| `source_move_id` | Many2one `br.account.move` | Não | Lançamento origem |
| `target_move_id` | Many2one `br.account.move` | Não | Lançamento destino |
| `elimination_group` | Char | Não | Consolidação futura |
| `elimination_type` | Char | Não | Tipo eliminação |
| `consolidation_flag` | Boolean | Não | Marcação |

---

## `br.account.intercompany.rule`

### Tabela

`br_account_intercompany_rule`

### Campos

| Campo | Tipo | Obrigatório |
|---|---:|---:|
| `code` | Char | Sim |
| `name` | Char | Sim |
| `transaction_type` | Selection | Sim |
| `company_source_id` | Many2one `res.company` | Sim |
| `company_target_id` | Many2one `res.company` | Sim |
| `date_start` | Date | Sim |
| `date_end` | Date | Não |
| `source_journal_id` | Many2one `br.account.journal` | Sim |
| `target_journal_id` | Many2one `br.account.journal` | Sim |
| `source_account_id` | Many2one `br.account.account` | Sim |
| `target_account_id` | Many2one `br.account.account` | Sim |
| `source_cost_center_id` | Many2one `br.account.cost.center` | Não |
| `target_cost_center_id` | Many2one `br.account.cost.center` | Não |
| `source_item_id` | Many2one `br.account.item` | Não |
| `target_item_id` | Many2one `br.account.item` | Não |
| `source_value_class_id` | Many2one `br.account.value.class` | Não |
| `target_value_class_id` | Many2one `br.account.value.class` | Não |
| `active` | Boolean | Sim |

## Alterações em `br.account.move`

Adicionar:

| Campo | Tipo |
|---|---:|
| `is_intercompany` | Boolean |
| `intercompany_transaction_id` | Many2one `br.account.intercompany.transaction` |
| `related_company_id` | Many2one `res.company` |
| `related_account_move_id` | Many2one `br.account.move` |

## Regras

1. Transação intercompany deve gerar lançamentos nos dois lados.
2. Se um lado falhar, não processar silenciosamente.
3. Valores dos dois lados devem ser coerentes.
4. Estorno deve ser coordenado.
5. Guardar vínculo cruzado entre lançamentos.
6. Preparar marcação para eliminação em consolidação.

## Testes obrigatórios

1. Holding rateia despesa para controlada.
2. Mútuo entre empresas.
3. Falha em um lado gera erro na transação.
4. Estorno reverte ambos os lados.
5. Cada lançamento aponta para o outro.
