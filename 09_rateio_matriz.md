# 10 — Matriz de rateio

## Status

Pós-MVP.

## Objetivo

Permitir distribuição de custos entre centros, contas, itens, classes de valor e, futuramente, empresas.

A regra define o que será rateado. A matriz define como distribuir.

## Módulo

`br_account_allocation`

Depende de:

- `br_account_core`
- `br_account_rule_engine`

---

## `br.account.allocation.matrix`

### Tabela

`br_account_allocation_matrix`

### Campos

| Campo | Tipo | Obrigatório | Observações |
|---|---:|---:|---|
| `code` | Char | Sim | Código |
| `name` | Char | Sim | Nome |
| `company_id` | Many2one `res.company` | Sim | Empresa |
| `date_start` | Date | Sim | Vigência |
| `date_end` | Date | Não | Vigência |
| `allocation_basis_type` | Selection | Sim | `fixed_percent`, `fixed_amount`, `weight`, `driver`, `mixed` |
| `total_percentage` | Float | Não | Soma das linhas |
| `active` | Boolean | Sim | Default True |
| `notes` | Text | Não | Observações |

### Regras

1. Se tipo for percentual, soma das linhas deve fechar 100%.
2. Não permitir matriz ativa sem linhas.
3. Vigência deve ser respeitada.
4. Matriz usada em rateio postado não deve ser excluída.

---

## `br.account.allocation.matrix.line`

### Tabela

`br_account_allocation_matrix_line`

### Campos

| Campo | Tipo | Obrigatório | Observações |
|---|---:|---:|---|
| `matrix_id` | Many2one `br.account.allocation.matrix` | Sim | Matriz |
| `sequence` | Integer | Sim | Ordem |
| `target_company_id` | Many2one `res.company` | Não | Futuro/intercompany |
| `target_account_id` | Many2one `br.account.account` | Não | Conta destino |
| `target_cost_center_id` | Many2one `br.account.cost.center` | Não | Centro destino |
| `target_item_id` | Many2one `br.account.item` | Não | Item destino |
| `target_value_class_id` | Many2one `br.account.value.class` | Não | Classe destino |
| `percentage` | Float | Não | Percentual |
| `fixed_amount` | Float | Não | Valor fixo |
| `weight` | Float | Não | Peso |
| `driver_value` | Float | Não | Valor driver |
| `notes` | Text | Não | Observações |

### Regras

1. Linha deve ter pelo menos um destino.
2. Tipo percentual exige percentual.
3. Tipo valor fixo exige valor.
4. Tipo peso exige peso positivo.

---

## `br.account.allocation.rule`

### Tabela

`br_account_allocation_rule`

### Campos

| Campo | Tipo | Obrigatório | Observações |
|---|---:|---:|---|
| `code` | Char | Sim | Código |
| `name` | Char | Sim | Nome |
| `company_id` | Many2one `res.company` | Sim | Empresa |
| `date_start` | Date | Sim | Vigência |
| `date_end` | Date | Não | Vigência |
| `frequency` | Selection | Sim | `daily`, `monthly`, `manual` |
| `source_account_ids` | Many2many `br.account.account` | Não | Contas origem |
| `source_cost_center_ids` | Many2many `br.account.cost.center` | Não | Centros origem |
| `source_item_ids` | Many2many `br.account.item` | Não | Itens origem |
| `source_value_class_ids` | Many2many `br.account.value.class` | Não | Classes origem |
| `matrix_id` | Many2one `br.account.allocation.matrix` | Sim | Matriz |
| `posting_mode` | Selection | Sim | `analytic`, `summary` |
| `reverse_source` | Boolean | Sim | Estorna origem |
| `active` | Boolean | Sim | Default True |

## Regras de lançamento

1. Se `reverse_source = True`, gerar linha para reduzir origem.
2. Gerar linhas de destino conforme matriz.
3. Lançamento deve ficar equilibrado.
4. Gravar `allocation_rule_id`, `allocation_matrix_id` e `allocation_matrix_line_id`.
5. Rateio não deve alterar lançamento original; deve gerar novo lançamento.

## Testes obrigatórios

1. Matriz percentual 100%.
2. Bloquear matriz percentual diferente de 100%.
3. Aplicar rateio mensal.
4. Rastrear matriz e linha usada.
5. Gerar lançamento equilibrado.
