# 05 — Mensagens parametrizadas de lançamento

## Objetivo

Criar histórico padronizado para lançamentos e linhas contábeis, com suporte à injeção de variáveis.

O template é apenas a origem. O texto final renderizado deve ser salvo no lançamento para preservar histórico.

## Módulo

`br_account_core`

---

## `br.account.message.template`

### Tabela

`br_account_message_template`

### Campos

| Campo | Tipo | Obrigatório | Observações |
|---|---:|---:|---|
| `code` | Char | Sim | Código único |
| `name` | Char | Sim | Nome |
| `module` | Selection/Char | Sim | `finance`, `stock`, `sales`, `purchase`, `allocation`, `intercompany`, `general` |
| `event_type` | Char | Sim | Ex.: `receivable_payment`, `stock_adjustment` |
| `template_text` | Text | Sim | Texto com placeholders |
| `company_id` | Many2one `res.company` | Não | Empresa |
| `date_start` | Date | Não | Vigência |
| `date_end` | Date | Não | Vigência |
| `active` | Boolean | Sim | Default True |

### Exemplos de template

```text
Recebimento do título {document_number} do cliente {partner_name} no valor de {amount}
```

```text
Rateio da despesa {account_name} do centro {source_cost_center_name} para {target_cost_center_name}
```

```text
Ajuste de estoque do produto {product_name} na competência {period}
```

### Regras

1. `code` único por empresa/módulo/evento/vigência.
2. Não permitir template sem texto.
3. Validar placeholders usados.
4. Template alterado não deve alterar lançamentos já gerados.
5. Usar vigência para troca de padrão.

---

## `br.account.message.variable`

### Tabela

`br_account_message_variable`

### Campos

| Campo | Tipo | Obrigatório | Observações |
|---|---:|---:|---|
| `code` | Char | Sim | Nome usado no placeholder sem chaves |
| `name` | Char | Sim | Descrição |
| `source_type` | Selection | Sim | `origin`, `rule`, `posting_run`, `account_move`, `account_move_line`, `company`, `system` |
| `source_path` | Char | Sim | Caminho lógico do valor |
| `data_type` | Selection | Sim | `char`, `date`, `datetime`, `float`, `monetary`, `integer` |
| `required` | Boolean | Sim | Variável obrigatória |
| `default_value` | Char | Não | Valor padrão |
| `active` | Boolean | Sim | Default True |

### Exemplos

| code | source_type | source_path |
|---|---|---|
| `document_number` | `origin` | `origin.document_number` |
| `partner_name` | `origin` | `origin.partner_id.name` |
| `amount` | `account_move_line` | `line.balance` |
| `posting_date` | `account_move` | `move.date` |
| `period` | `account_move` | `move.competence_id.name` |
| `rule_name` | `rule` | `rule.name` |

---

## `br.account.message.template.variable`

Opcional no MVP. Pode ser criado para declarar as variáveis usadas por template.

### Campos

| Campo | Tipo | Obrigatório |
|---|---:|---:|
| `template_id` | Many2one `br.account.message.template` | Sim |
| `variable_id` | Many2one `br.account.message.variable` | Sim |
| `required` | Boolean | Sim |
| `default_value` | Char | Não |

## Motor de renderização

### Entrada

- template;
- registro de origem;
- regra contábil;
- rotina;
- lançamento;
- linha.

### Saída

Texto final.

### Regras do motor

1. Placeholder usa sintaxe `{variavel}`.
2. Variável inexistente deve bloquear o cadastro do template ou a renderização.
3. Variável obrigatória sem valor deve gerar erro na contabilização.
4. Variável opcional sem valor usa default ou vazio.
5. Texto final deve ser gravado em:
   - `br.account.move.history`; e/ou
   - `br.account.move.line.history`.
6. Também gravar `message_template_id`.

## Variáveis mínimas do MVP

- `{company_name}`
- `{posting_date}`
- `{period}`
- `{move_name}`
- `{journal_name}`
- `{document_number}`
- `{partner_name}`
- `{account_code}`
- `{account_name}`
- `{cost_center_name}`
- `{item_name}`
- `{value_class_name}`
- `{amount}`
- `{currency_name}`
- `{exchange_rate}`
- `{rule_name}`

## Testes obrigatórios

1. Renderizar template com variáveis simples.
2. Bloquear template com variável inexistente.
3. Gerar lançamento com histórico final salvo.
4. Alterar template e garantir que lançamento antigo não muda.
5. Variável obrigatória sem valor deve gerar erro claro.
