# 03 — Planos de contas, planos de centro de custo e tabelas path

## Objetivo

Modelar planos versionáveis e evitar recursividade em relatórios.

A manutenção pode usar relação pai/filho, mas os relatórios devem usar tabelas de caminho materializadas.

## Módulo

`br_account_core`

---

# 1. Plano de contas

## `br.account.account.plan`

### Tabela

`br_account_account_plan`

### Campos

| Campo | Tipo Odoo | Obrigatório | Observações |
|---|---:|---:|---|
| `code` | Char | Sim | Código do plano |
| `name` | Char | Sim | Nome |
| `company_id` | Many2one `res.company` | Não | Nulo permite plano modelo |
| `date_start` | Date | Sim | Vigência inicial |
| `date_end` | Date | Não | Vigência final |
| `active` | Boolean | Sim | Default True |
| `version` | Char | Não | Ex.: `2026.01` |
| `notes` | Text | Não | Observações |

### Regras

1. Uma empresa não pode ter dois planos de contas vigentes na mesma data.
2. Plano usado em lançamento não deve ser excluído.
3. Troca de plano deve ocorrer por nova vigência, não por alteração destrutiva.

---

## `br.account.account`

### Tabela

`br_account_account`

### Campos

| Campo | Tipo | Obrigatório | Observações |
|---|---:|---:|---|
| `plan_id` | Many2one `br.account.account.plan` | Sim | Plano |
| `code` | Char | Sim | Código da conta |
| `name` | Char | Sim | Nome |
| `parent_id` | Many2one `br.account.account` | Não | Pai lógico |
| `level` | Integer | Sim | Nível |
| `allow_posting` | Boolean | Sim | Indica conta analítica |
| `account_type` | Selection | Sim | `asset`, `liability`, `equity`, `revenue`, `expense`, `cost`, `memo` |
| `nature` | Selection | Sim | `debit`, `credit`, `both` |
| `requires_cost_center` | Boolean | Sim | Exige centro |
| `requires_item` | Boolean | Sim | Exige item contábil |
| `requires_value_class` | Boolean | Sim | Exige classe de valor |
| `allow_reconciliation` | Boolean | Não | Para recurso opcional |
| `reconciliation_required_for_closing` | Boolean | Não | Para fechamento futuro |
| `active` | Boolean | Sim | Default True |
| `company_id` | Many2one `res.company` | Não | Redundante/derivado do plano |

### Regras

1. `code` deve ser único dentro do plano.
2. Conta com filhos não pode ter `allow_posting = True`, salvo regra explícita contrária.
3. Linha contábil só pode usar conta com `allow_posting = True`.
4. Não permitir ciclo em `parent_id`.
5. Alteração de `parent_id` deve recalcular `br.account.account.path`.

---

## `br.account.account.path`

### Descrição

Tabela materializada com todas as relações ancestral/descendente.

### Tabela

`br_account_account_path`

### Campos

| Campo | Tipo | Obrigatório | Observações |
|---|---:|---:|---|
| `plan_id` | Many2one `br.account.account.plan` | Sim | Plano |
| `ancestor_account_id` | Many2one `br.account.account` | Sim | Conta ancestral |
| `descendant_account_id` | Many2one `br.account.account` | Sim | Conta descendente |
| `depth` | Integer | Sim | 0 para ela mesma, 1 para filho direto etc. |
| `is_direct` | Boolean | Sim | True quando pai direto |
| `active` | Boolean | Sim | Default True |

### Regras

1. Deve existir linha `conta -> ela mesma` com `depth = 0`.
2. Para toda relação pai/filho, materializar todos os ancestrais.
3. Não editar manualmente.
4. Reconstruir quando houver mudança estrutural no plano.
5. Relatórios sintéticos devem usar esta tabela, não recursão.

---

# 2. Plano de centro de custo

## `br.account.cost.center.plan`

### Tabela

`br_account_cost_center_plan`

### Campos

| Campo | Tipo | Obrigatório | Observações |
|---|---:|---:|---|
| `code` | Char | Sim | Código |
| `name` | Char | Sim | Nome |
| `company_id` | Many2one `res.company` | Não | Nulo permite modelo |
| `date_start` | Date | Sim | Vigência |
| `date_end` | Date | Não | Vigência |
| `active` | Boolean | Sim | Default True |
| `version` | Char | Não | Versão |

### Regras

1. Uma empresa não pode ter dois planos de centro de custo vigentes para a mesma data.
2. Centro usado em lançamento não deve ser excluído.

---

## `br.account.cost.center`

### Tabela

`br_account_cost_center`

### Campos

| Campo | Tipo | Obrigatório | Observações |
|---|---:|---:|---|
| `plan_id` | Many2one `br.account.cost.center.plan` | Sim | Plano |
| `code` | Char | Sim | Código |
| `name` | Char | Sim | Nome |
| `parent_id` | Many2one `br.account.cost.center` | Não | Pai |
| `level` | Integer | Sim | Nível |
| `allow_posting` | Boolean | Sim | Centro analítico |
| `active` | Boolean | Sim | Default True |
| `company_id` | Many2one `res.company` | Não | Derivado |

### Regras

1. `code` único dentro do plano.
2. Não permitir ciclo em `parent_id`.
3. Linha contábil só deve usar centro com `allow_posting = True`.
4. Mudança estrutural recalcula path.

---

## `br.account.cost.center.path`

### Tabela

`br_account_cost_center_path`

### Campos

| Campo | Tipo | Obrigatório | Observações |
|---|---:|---:|---|
| `plan_id` | Many2one `br.account.cost.center.plan` | Sim | Plano |
| `ancestor_cost_center_id` | Many2one `br.account.cost.center` | Sim | Ancestral |
| `descendant_cost_center_id` | Many2one `br.account.cost.center` | Sim | Descendente |
| `depth` | Integer | Sim | Profundidade |
| `is_direct` | Boolean | Sim | Pai direto |

### Regras

Mesmas regras da tabela de path de contas.

---

# 3. Plano vigente da empresa

## `br.account.company.plan`

### Descrição

Define quais planos estão vigentes para a empresa em determinado intervalo.

### Tabela

`br_account_company_plan`

### Campos

| Campo | Tipo | Obrigatório | Observações |
|---|---:|---:|---|
| `company_id` | Many2one `res.company` | Sim | Empresa |
| `account_plan_id` | Many2one `br.account.account.plan` | Sim | Plano de contas |
| `cost_center_plan_id` | Many2one `br.account.cost.center.plan` | Sim | Plano de centros |
| `date_start` | Date | Sim | Início |
| `date_end` | Date | Não | Fim |
| `active` | Boolean | Sim | Default True |

### Regras

1. Não permitir sobreposição de vigência por empresa.
2. Todo lançamento deve usar contas/centros pertencentes aos planos vigentes na data do lançamento.
3. Troca de plano não deve alterar lançamentos históricos.

## Testes obrigatórios

1. Criar plano de contas com árvore.
2. Recalcular path.
3. Somar descendentes via path sem recursividade.
4. Bloquear ciclo em plano de contas.
5. Criar plano de centro de custo com árvore.
6. Bloquear dois planos vigentes para mesma empresa/data.
7. Validar que lançamento usa plano vigente.
