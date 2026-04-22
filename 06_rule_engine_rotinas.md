# 07 — Motor de regras contábeis e rotinas por período

## Objetivo

Criar uma engine centralizada de contabilização por regras, com validade por data e execução por período.

Cada módulo operacional deve gerar fatos contabilizáveis. A engine transforma esses fatos em lançamentos contábeis.

## Módulo

`br_account_rule_engine`

Depende de:

- `br_account_core`

---

# 1. Regras contábeis

## `br.account.rule`

### Tabela

`br_account_rule`

### Campos

| Campo | Tipo | Obrigatório | Observações |
|---|---:|---:|---|
| `code` | Char | Sim | Código |
| `name` | Char | Sim | Nome |
| `company_id` | Many2one `res.company` | Sim | Empresa |
| `module` | Selection/Char | Sim | `finance`, `stock`, `sales`, `purchase`, `service`, `allocation`, `intercompany`, `general` |
| `origin_model` | Char | Sim | Modelo de origem |
| `date_start` | Date | Sim | Vigência inicial |
| `date_end` | Date | Não | Vigência final |
| `priority` | Integer | Sim | Maior prioridade vence |
| `routine_type` | Selection | Sim | `daily`, `monthly`, `manual` |
| `posting_mode` | Selection | Sim | `analytic`, `summary` |
| `journal_id` | Many2one `br.account.journal` | Sim | Diário |
| `message_template_id` | Many2one `br.account.message.template` | Não | Histórico padrão |
| `active` | Boolean | Sim | Default True |
| `description` | Text | Não | Observações |

### Filtros opcionais

| Campo | Tipo | Observações |
|---|---:|---|
| `operation_type` | Char | Tipo de operação |
| `document_type` | Char | Tipo documento |
| `movement_type` | Char | Tipo movimento |
| `partner_type` | Char | Cliente/fornecedor |
| `product_type` | Char | Tipo produto |
| `stock_operation_type` | Char | Tipo estoque |
| `domain_expression` | Text | Domínio opcional controlado |

### Regras

1. Regra deve ter pelo menos uma linha de débito e uma linha de crédito.
2. Não permitir regra sem vigência inicial.
3. Se duas regras tiverem mesmo escopo, mesma vigência e mesma prioridade, deve acusar conflito.
4. A regra válida é escolhida por:
   - empresa;
   - módulo;
   - modelo de origem;
   - data de competência/movimento;
   - filtros;
   - prioridade.
5. O motor deve registrar qual regra foi aplicada.

---

## `br.account.rule.line`

### Tabela

`br_account_rule_line`

### Campos

| Campo | Tipo | Obrigatório | Observações |
|---|---:|---:|---|
| `rule_id` | Many2one `br.account.rule` | Sim | Regra |
| `sequence` | Integer | Sim | Ordem |
| `entry_type` | Selection | Sim | `debit`, `credit` |
| `account_definition_type` | Selection | Sim | `fixed`, `origin_field`, `product`, `product_group`, `partner`, `operation`, `parameter`, `expression` |
| `account_id` | Many2one `br.account.account` | Condicional | Conta fixa |
| `account_source_field` | Char | Condicional | Campo origem |
| `amount_source` | Selection/Char | Sim | `gross_value`, `net_value`, `discount_value`, `interest_value`, `penalty_value`, `tax_value`, `stock_cost`, `formula` |
| `amount_formula` | Text | Não | Fórmula simples futura |
| `cost_center_source` | Char | Não | Fonte do centro |
| `item_source` | Char | Não | Fonte do item |
| `value_class_source` | Char | Não | Fonte da classe |
| `message_template_id` | Many2one `br.account.message.template` | Não | Histórico linha |
| `currency_policy` | Selection | Sim | `origin`, `company`, `posting` |
| `rate_date_policy` | Selection | Sim | `movement_date`, `document_date`, `posting_date`, `period_end`, `manual` |

### Regras

1. Linha de regra deve resolver conta válida.
2. Linha de regra deve resolver valor positivo.
3. Se valor calculado for zero e a regra permitir, linha pode ser ignorada.
4. Dimensões resolvidas devem passar pelas validações do core.
5. Multimoeda deve sempre preservar valor original quando houver.

---

# 2. Rotina de contabilização

## `br.account.posting.run`

### Tabela

`br_account_posting_run`

### Campos

| Campo | Tipo | Obrigatório | Observações |
|---|---:|---:|---|
| `name` | Char | Sim | Nome/lote |
| `company_id` | Many2one `res.company` | Sim | Empresa |
| `module` | Selection/Char | Sim | Módulo |
| `routine_type` | Selection | Sim | `daily`, `monthly`, `manual` |
| `date_start` | Date | Sim | Data inicial |
| `date_end` | Date | Sim | Data final |
| `competence_id` | Many2one `br.account.competence` | Não | Competência |
| `calendar_id` | Many2one `br.account.calendar` | Não | Calendário |
| `calendar_period_id` | Many2one `br.account.calendar.period` | Não | Período |
| `state` | Selection | Sim | `draft`, `running`, `done`, `done_with_errors`, `cancelled` |
| `started_at` | Datetime | Não | Início |
| `finished_at` | Datetime | Não | Fim |
| `user_id` | Many2one `res.users` | Sim | Usuário |
| `total_records` | Integer | Sim | Total |
| `processed_records` | Integer | Sim | Processados |
| `success_records` | Integer | Sim | Sucesso |
| `error_records` | Integer | Sim | Erros |
| `log` | Text | Não | Resumo |

### Regras

1. Não permitir execução em competência fechada.
2. Rotina deve ser reentrante com controle de estado.
3. Erro em um registro não deve sumir. Deve gerar log.
4. Não processar novamente registro já processado, salvo reprocessamento formal.
5. Para `summary`, agrupar conforme chave definida pela regra.

---

## `br.account.posting.log`

### Tabela

`br_account_posting_log`

### Campos

| Campo | Tipo | Obrigatório | Observações |
|---|---:|---:|---|
| `posting_run_id` | Many2one `br.account.posting.run` | Sim | Execução |
| `company_id` | Many2one `res.company` | Sim | Empresa |
| `origin_model` | Char | Sim | Modelo origem |
| `origin_id` | Integer | Sim | ID origem |
| `rule_id` | Many2one `br.account.rule` | Não | Regra |
| `status` | Selection | Sim | `success`, `error`, `warning`, `skipped` |
| `message` | Text | Sim | Mensagem |
| `account_move_id` | Many2one `br.account.move` | Não | Lançamento |
| `created_at` | Datetime | Sim | Data |

## Fluxo da rotina

1. Buscar movimentos pendentes do módulo e período.
2. Para cada movimento:
   - selecionar regra válida;
   - resolver linhas;
   - montar lançamento;
   - validar;
   - postar ou deixar rascunho conforme parametrização;
   - gravar vínculo de origem;
   - gravar log.
3. Atualizar contadores.
4. Finalizar como `done` ou `done_with_errors`.

## Testes obrigatórios

1. Regra válida por vigência.
2. Troca de regra por data.
3. Conflito de regra detectado.
4. Rotina processa múltiplos registros.
5. Erro em registro gera log.
6. Contabilização sintética gera um lançamento para múltiplas origens.
7. Multimoeda preservada pela regra.
