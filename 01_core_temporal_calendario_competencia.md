# 02 — Calendário e competência

## Objetivo

Criar a estrutura temporal do módulo contábil.

Calendário e competência não são a mesma coisa.

- Calendário define a malha de datas.
- Competência controla se determinado período pode receber lançamento, conciliação e fechamento.

## Módulo

`br_account_core`

## Models

---

## `br.account.calendar`

### Descrição

Cadastro de calendários. Deve permitir vários tipos: contábil, comercial, fiscal, gerencial etc.

### Tabela sugerida

`br_account_calendar`

### Campos

| Campo | Tipo Odoo | Obrigatório | Observações |
|---|---:|---:|---|
| `code` | Char | Sim | Código único por empresa/tipo |
| `name` | Char | Sim | Nome do calendário |
| `type` | Selection | Sim | `accounting`, `commercial`, `fiscal`, `managerial`, `custom` |
| `company_id` | Many2one `res.company` | Não | Nulo permite calendário global |
| `active` | Boolean | Sim | Default True |

### Restrições

1. `code` deve ser único por `company_id` e `type`.
2. Não permitir exclusão se houver períodos vinculados.
3. Permitir arquivamento via `active = False`.

---

## `br.account.calendar.period`

### Descrição

Representa os períodos de um calendário.

### Tabela sugerida

`br_account_calendar_period`

### Campos

| Campo | Tipo Odoo | Obrigatório | Observações |
|---|---:|---:|---|
| `calendar_id` | Many2one `br.account.calendar` | Sim | Calendário dono |
| `code` | Char | Sim | Ex.: `2026-01` |
| `name` | Char | Sim | Ex.: `Janeiro/2026` |
| `date_start` | Date | Sim | Data inicial |
| `date_end` | Date | Sim | Data final |
| `sequence` | Integer | Sim | Ordenação |
| `year` | Integer | Sim | Ano |
| `month` | Integer | Não | Mês, quando aplicável |
| `quarter` | Integer | Não | Trimestre, quando aplicável |
| `is_adjustment` | Boolean | Sim | Período de ajuste |
| `active` | Boolean | Sim | Default True |

### Regras

1. `date_start` deve ser menor ou igual a `date_end`.
2. Períodos do mesmo calendário não podem se sobrepor.
3. Não permitir alterar datas se houver competência fechada vinculada.
4. Não permitir excluir período usado em competência.

---

## `br.account.competence`

### Descrição

Instância de uso de um período por empresa. Controla abertura, conciliação e fechamento.

### Tabela sugerida

`br_account_competence`

### Campos

| Campo | Tipo Odoo | Obrigatório | Observações |
|---|---:|---:|---|
| `company_id` | Many2one `res.company` | Sim | Empresa |
| `calendar_id` | Many2one `br.account.calendar` | Sim | Redundante para consulta |
| `calendar_period_id` | Many2one `br.account.calendar.period` | Sim | Período |
| `code` | Char | Sim | Ex.: `EMP01-2026-01` |
| `name` | Char | Sim | Descrição |
| `date_start` | Date | Sim | Copiado do período |
| `date_end` | Date | Sim | Copiado do período |
| `state` | Selection | Sim | `draft`, `open`, `conciliation`, `closed`, `blocked` |
| `allow_posting` | Boolean | Sim | Controla lançamento normal |
| `allow_adjustment_entries` | Boolean | Sim | Ajustes em conciliação |
| `requires_reconciliation_check` | Boolean | Não | Para módulo futuro |
| `closed_at` | Datetime | Não | Data de fechamento |
| `closed_by` | Many2one `res.users` | Não | Usuário que fechou |
| `reopened_at` | Datetime | Não | Data de reabertura |
| `reopened_by` | Many2one `res.users` | Não | Usuário que reabriu |

### Estados

| Estado | Significado |
|---|---|
| `draft` | Criada, mas não liberada |
| `open` | Aceita lançamentos normais |
| `conciliation` | Aceita conciliações e ajustes autorizados |
| `closed` | Bloqueada para lançamentos |
| `blocked` | Bloqueio administrativo/técnico |

### Regras

1. Uma empresa só pode ter uma competência para o mesmo calendário/período.
2. Competência fechada não aceita lançamento.
3. Competência em `conciliation` só aceita lançamento se:
   - for ajuste; ou
   - usuário tiver grupo de supervisor; ou
   - `allow_adjustment_entries = True`.
4. Competência aberta deve ter `allow_posting = True`.
5. Ao fechar, preencher `closed_at` e `closed_by`.
6. Ao reabrir, registrar `reopened_at` e `reopened_by`.
7. Fechamento deve validar:
   - lançamentos postados equilibrados;
   - rotinas pendentes;
   - opcionalmente conciliações pendentes, se recurso estiver ativo.

## Alterações em `br.account.move`

Adicionar:

| Campo | Tipo | Obrigatório | Observações |
|---|---:|---:|---|
| `competence_id` | Many2one `br.account.competence` | Sim | Competência do lançamento |
| `calendar_period_id` | Many2one `br.account.calendar.period` | Sim | Para consulta |
| `is_adjustment_entry` | Boolean | Não | Ajuste de competência |

## Testes obrigatórios

1. Criar calendário mensal sem sobreposição.
2. Bloquear criação de período sobreposto.
3. Criar competência para empresa/período.
4. Bloquear duplicidade de competência.
5. Bloquear lançamento em competência fechada.
6. Permitir lançamento em competência aberta.
7. Controlar ajuste em competência em conciliação.
