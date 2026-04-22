# 11 — Conciliação opcional

## Status

Pós-MVP, mas o core deve estar preparado com campos básicos em `br.account.move.line`.

## Objetivo

Permitir conciliação contábil e financeira de forma opcional, configurável por empresa, diário e conta.

Conciliação não deve bloquear o sistema inteiro. Deve ser exigida apenas quando configurada.

## Módulo

`br_account_reconciliation`

Depende de:

- `br_account_core`

---

## Configurações no core

### Em `br.account.account`

Campos já previstos:

- `allow_reconciliation`
- `reconciliation_required_for_closing`

### Em `br.account.journal`

Campos já previstos:

- `allow_reconciliation`
- `reconciliation_type_default`

### Em `br.account.move.line`

Campos já previstos:

- `is_reconciliable`
- `reconciliation_state`
- `reconciled_amount`
- `open_amount`
- `last_reconciliation_id`

---

## `br.account.reconciliation`

### Tabela

`br_account_reconciliation`

### Campos

| Campo | Tipo | Obrigatório | Observações |
|---|---:|---:|---|
| `code` | Char | Sim | Código |
| `name` | Char | Sim | Nome |
| `company_id` | Many2one `res.company` | Sim | Empresa |
| `type` | Selection | Sim | `accounting`, `financial`, `bank`, `intercompany`, `manual` |
| `date` | Date | Sim | Data |
| `competence_id` | Many2one `br.account.competence` | Sim | Competência |
| `state` | Selection | Sim | `draft`, `in_progress`, `reconciled`, `cancelled` |
| `journal_id` | Many2one `br.account.journal` | Não | Diário |
| `account_id` | Many2one `br.account.account` | Não | Conta |
| `notes` | Text | Não | Observações |
| `reconciled_at` | Datetime | Não | Data |
| `reconciled_by` | Many2one `res.users` | Não | Usuário |

---

## `br.account.reconciliation.line`

### Tabela

`br_account_reconciliation_line`

### Campos

| Campo | Tipo | Obrigatório | Observações |
|---|---:|---:|---|
| `reconciliation_id` | Many2one `br.account.reconciliation` | Sim | Conciliação |
| `move_line_id` | Many2one `br.account.move.line` | Sim | Linha |
| `company_id` | Many2one `res.company` | Sim | Empresa |
| `account_id` | Many2one `br.account.account` | Sim | Conta |
| `partner_id` | Many2one `res.partner` | Não | Parceiro |
| `debit` | Float | Não | Débito |
| `credit` | Float | Não | Crédito |
| `balance` | Float | Sim | Saldo |
| `selected` | Boolean | Sim | Selecionado |
| `reconciled_amount` | Float | Sim | Valor conciliado |
| `difference_amount` | Float | Não | Diferença |
| `origin_model` | Char | Não | Origem |
| `origin_id` | Integer | Não | Origem |

## Regras

1. Não conciliar linha já totalmente conciliada.
2. Permitir conciliação parcial.
3. Não permitir conciliar valor acima do saldo aberto.
4. Atualizar `open_amount`.
5. Atualizar `reconciliation_state`:
   - `open`;
   - `partial`;
   - `reconciled`.
6. Permitir desfazer conciliação por wizard com log.
7. Fechamento de competência pode exigir ausência de pendências, se configurado.

## Testes obrigatórios

1. Conciliação total.
2. Conciliação parcial.
3. Bloquear valor acima do aberto.
4. Desfazer conciliação.
5. Fechamento bloqueado quando conciliação for obrigatória.
