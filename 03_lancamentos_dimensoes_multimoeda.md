# 04 — Lançamentos, dimensões gerenciais e multimoeda

## Objetivo

Implementar a estrutura central de lançamento contábil, já preparada para multimoeda e dimensões gerenciais.

## Módulo

`br_account_core`

---

# 1. Diário contábil

## `br.account.journal`

### Tabela

`br_account_journal`

### Campos

| Campo | Tipo | Obrigatório | Observações |
|---|---:|---:|---|
| `code` | Char | Sim | Código |
| `name` | Char | Sim | Nome |
| `type` | Selection | Sim | `general`, `bank`, `cash`, `sales`, `purchase`, `stock`, `adjustment`, `closing` |
| `company_id` | Many2one `res.company` | Sim | Empresa |
| `default_debit_account_id` | Many2one `br.account.account` | Não | Conta padrão |
| `default_credit_account_id` | Many2one `br.account.account` | Não | Conta padrão |
| `allow_manual_entries` | Boolean | Sim | Permite lançamento manual |
| `allow_reconciliation` | Boolean | Não | Para recurso opcional |
| `active` | Boolean | Sim | Default True |

### Regras

1. Código único por empresa.
2. Não permitir diário inativo em lançamento novo.
3. Diário deve pertencer à mesma empresa do lançamento.

---

# 2. Dimensões gerenciais

## `br.account.item`

### Tabela

`br_account_item`

### Campos

| Campo | Tipo | Obrigatório | Observações |
|---|---:|---:|---|
| `code` | Char | Sim | Código |
| `name` | Char | Sim | Nome |
| `type` | Selection | Sim | `customer`, `supplier`, `product`, `product_group`, `stock_group`, `service`, `contract`, `project`, `vehicle`, `asset`, `cost_object`, `generic` |
| `company_id` | Many2one `res.company` | Não | Empresa |
| `active` | Boolean | Sim | Default True |
| `origin_model` | Char | Não | Modelo de origem |
| `origin_id` | Integer | Não | ID de origem |

### Regras

1. Código único por empresa/tipo.
2. Pode ser criado manualmente ou por bridge operacional.

---

## `br.account.value.class`

### Tabela

`br_account_value_class`

### Campos

| Campo | Tipo | Obrigatório | Observações |
|---|---:|---:|---|
| `code` | Char | Sim | Código |
| `name` | Char | Sim | Nome |
| `nature` | Selection | Sim | `debit`, `credit`, `both` |
| `origin_scope` | Selection | Sim | `stock`, `finance`, `sales`, `purchase`, `service`, `allocation`, `intercompany`, `general` |
| `company_id` | Many2one `res.company` | Não | Empresa |
| `active` | Boolean | Sim | Default True |

### Exemplos

- `MERC` — Mercadoria
- `SERV` — Serviço
- `FRET` — Frete
- `DESC` — Desconto
- `JURO` — Juros
- `MULT` — Multa
- `IMPO` — Imposto
- `AJUS` — Ajuste
- `PERD` — Perda
- `CONS` — Consumo

---

# 3. Lançamento contábil

## `br.account.move`

### Tabela

`br_account_move`

### Campos principais

| Campo | Tipo | Obrigatório | Observações |
|---|---:|---:|---|
| `name` | Char | Sim | Número do lançamento |
| `date` | Date | Sim | Data contábil |
| `competence_id` | Many2one `br.account.competence` | Sim | Competência |
| `calendar_period_id` | Many2one `br.account.calendar.period` | Sim | Período |
| `journal_id` | Many2one `br.account.journal` | Sim | Diário |
| `company_id` | Many2one `res.company` | Sim | Empresa |
| `state` | Selection | Sim | `draft`, `posted`, `reversed`, `cancelled` |
| `ref` | Char | Não | Referência externa |
| `history` | Text | Não | Histórico final |
| `message_template_id` | Many2one `br.account.message.template` | Não | Template usado |
| `origin_model` | Char | Não | Modelo de origem |
| `origin_id` | Integer | Não | ID de origem |
| `source_module` | Char | Não | Módulo origem |
| `source_ref` | Char | Não | Chave externa |
| `is_adjustment_entry` | Boolean | Não | Ajuste |
| `is_automatic` | Boolean | Não | Gerado por rotina |

### Campos de multimoeda

| Campo | Tipo | Obrigatório | Observações |
|---|---:|---:|---|
| `company_currency_id` | Many2one `res.currency` | Sim | Moeda da empresa |
| `posting_currency_id` | Many2one `res.currency` | Sim | Moeda de contabilização |
| `transaction_currency_id` | Many2one `res.currency` | Não | Moeda original da transação |
| `exchange_rate` | Float | Não | Taxa usada |
| `exchange_rate_date` | Date | Não | Data da taxa |
| `exchange_rate_type_id` | Many2one `br.account.exchange.rate.type` | Não | Tipo de taxa |

### Regras

1. Lançamento em `posted` não pode ser editado, exceto campos técnicos permitidos por rotina.
2. Postagem deve validar:
   - competência aberta ou ajuste permitido;
   - diário ativo;
   - soma de débitos igual soma de créditos;
   - todas as linhas válidas;
   - moeda e taxa consistentes.
3. Cancelamento de lançamento postado deve ser feito por estorno, não por exclusão.
4. Lançamento manual só permitido em diário com `allow_manual_entries = True`.

---

## `br.account.move.line`

### Tabela

`br_account_move_line`

### Campos principais

| Campo | Tipo | Obrigatório | Observações |
|---|---:|---:|---|
| `move_id` | Many2one `br.account.move` | Sim | Cabeçalho |
| `sequence` | Integer | Sim | Ordem |
| `date` | Date | Sim | Data herdada ou específica |
| `competence_id` | Many2one `br.account.competence` | Sim | Redundante para busca |
| `company_id` | Many2one `res.company` | Sim | Empresa |
| `account_id` | Many2one `br.account.account` | Sim | Conta |
| `debit` | Monetary/Float | Sim | Valor de débito |
| `credit` | Monetary/Float | Sim | Valor de crédito |
| `balance` | Monetary/Float | Sim | `debit - credit` |
| `history` | Text | Não | Histórico da linha |
| `message_template_id` | Many2one `br.account.message.template` | Não | Template |

### Dimensões

| Campo | Tipo | Obrigatório | Observações |
|---|---:|---:|---|
| `cost_center_id` | Many2one `br.account.cost.center` | Condicional | Centro de custo |
| `item_id` | Many2one `br.account.item` | Condicional | Item contábil |
| `value_class_id` | Many2one `br.account.value.class` | Condicional | Classe de valor |

### Rastreabilidade

| Campo | Tipo | Obrigatório | Observações |
|---|---:|---:|---|
| `partner_id` | Many2one `res.partner` | Não | Cliente/fornecedor |
| `product_id` | Many2one `product.product` | Não | Produto |
| `product_group_id` | Many2one ou Char | Não | Grupo produto |
| `stock_group_id` | Many2one ou Char | Não | Grupo estoque |
| `document_model` | Char | Não | Modelo origem |
| `document_id` | Integer | Não | ID origem |
| `source_module` | Char | Não | Módulo origem |
| `source_ref` | Char | Não | Referência |

### Multimoeda

| Campo | Tipo | Obrigatório | Observações |
|---|---:|---:|---|
| `company_currency_id` | Many2one `res.currency` | Sim | Moeda da empresa |
| `posting_currency_id` | Many2one `res.currency` | Sim | Moeda contábil |
| `transaction_currency_id` | Many2one `res.currency` | Não | Moeda original |
| `amount_currency` | Float | Não | Valor na moeda original |
| `exchange_rate` | Float | Não | Taxa aplicada |
| `exchange_rate_date` | Date | Não | Data da taxa |
| `exchange_rate_type_id` | Many2one `br.account.exchange.rate.type` | Não | Tipo |

### Campos de conciliação futura

| Campo | Tipo | Obrigatório | Observações |
|---|---:|---:|---|
| `is_reconciliable` | Boolean | Não | Pode conciliar |
| `reconciliation_state` | Selection | Não | `open`, `partial`, `reconciled` |
| `reconciled_amount` | Float | Não | Valor conciliado |
| `open_amount` | Float | Não | Saldo aberto |
| `last_reconciliation_id` | Many2one | Não | Módulo futuro |

### Regras

1. `debit` e `credit` não podem ser positivos ao mesmo tempo.
2. Cada linha deve ter exatamente um valor relevante:
   - ou débito > 0;
   - ou crédito > 0.
3. Conta deve permitir lançamento.
4. Conta deve pertencer ao plano vigente da empresa na data.
5. Centro de custo, se informado, deve pertencer ao plano vigente de centro de custo.
6. Se a conta exigir centro, `cost_center_id` é obrigatório.
7. Se a conta exigir item, `item_id` é obrigatório.
8. Se a conta exigir classe, `value_class_id` é obrigatório.
9. Se houver matriz conta x centro ativa, validar combinação permitida.
10. Valor convertido deve ser coerente com `amount_currency` e `exchange_rate`, quando informados.
11. Linhas de empresas diferentes não são permitidas no mesmo lançamento.

---

# 4. Multimoeda

## `br.account.exchange.rate.type`

### Tabela

`br_account_exchange_rate_type`

### Campos

| Campo | Tipo | Obrigatório | Observações |
|---|---:|---:|---|
| `code` | Char | Sim | Ex.: `COMERCIAL`, `FECHAMENTO` |
| `name` | Char | Sim | Nome |
| `active` | Boolean | Sim | Default True |

---

## `br.account.exchange.rate`

### Tabela

`br_account_exchange_rate`

### Campos

| Campo | Tipo | Obrigatório | Observações |
|---|---:|---:|---|
| `currency_id` | Many2one `res.currency` | Sim | Moeda |
| `rate_type_id` | Many2one `br.account.exchange.rate.type` | Sim | Tipo |
| `date` | Date | Sim | Data |
| `company_id` | Many2one `res.company` | Não | Empresa |
| `rate` | Float | Sim | Taxa |

### Regras

1. Não permitir taxa zero ou negativa.
2. Chave única por moeda, tipo, data e empresa.
3. MVP deve apenas preservar e converter.
4. Reavaliação cambial fica fora do MVP.

## Testes obrigatórios

1. Lançamento manual em BRL.
2. Lançamento em USD com conversão para BRL.
3. Bloquear linha com débito e crédito simultâneos.
4. Bloquear conta sintética.
5. Bloquear centro fora do plano vigente.
6. Validar dimensões obrigatórias por conta.
7. Validar total débito = total crédito em moeda de contabilização.
