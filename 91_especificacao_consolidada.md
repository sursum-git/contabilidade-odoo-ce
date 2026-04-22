# Arquivo: 00_README.md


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


---

# Arquivo: 01_escopo_e_fases.md


# 01 — Escopo, fases e corte de complexidade

## Objetivo

Definir o escopo do módulo contábil para Odoo CE e separar o que entra no MVP do que fica para fases posteriores.

## Contexto

A proposta é criar uma estrutura contábil própria, sem conflitar com módulos padrão do Odoo Enterprise. O módulo será construído sobre namespace próprio `br.account.*`.

## O que entra no MVP

O MVP deve permitir:

1. criar planos de contas;
2. criar planos de centro de custo;
3. vincular plano de contas e plano de centro de custo à empresa por vigência;
4. criar calendário e competência;
5. criar lançamentos contábeis manuais;
6. validar débito e crédito;
7. validar competência aberta;
8. usar dimensões gerenciais básicas:
   - centro de custo;
   - item contábil;
   - classe de valor;
9. suportar multimoeda desde o início;
10. usar mensagens parametrizadas com variáveis;
11. criar regras contábeis com vigência;
12. rodar contabilização por período;
13. gravar vínculo com origem;
14. gerar diário, razão e balancete simples;
15. evitar recursividade em relatórios por meio de tabelas de caminho.

## O que fica para pós-MVP

1. DRE e Balanço avançados com fórmulas;
2. validação completa de cobertura de mapeamentos;
3. matriz de rateio avançada;
4. conciliação opcional;
5. intercompany;
6. reavaliação cambial;
7. bridges com estoque, financeiro, vendas e compras;
8. consolidação;
9. índices financeiros como liquidez seca, liquidez corrente, EBITDA etc.

## Módulos

### `br_account_core`

Responsável por:

- calendários;
- competências;
- planos;
- contas;
- centros de custo;
- paths de hierarquia;
- matriz conta x centro;
- diários;
- lançamentos;
- linhas;
- dimensões;
- multimoeda estrutural;
- mensagens;
- vínculos básicos com origem.

### `br_account_rule_engine`

Responsável por:

- regras contábeis;
- linhas de regra;
- rotina de contabilização;
- logs;
- seleção de regra válida;
- geração de lançamentos.

### `br_account_reports`

Responsável por:

- diário;
- razão;
- balancete;
- estrutura de DRE/Balanço;
- mapeamentos de relatório;
- validação de cobertura.

### `br_account_allocation`

Pós-MVP.

Responsável por:

- matriz de rateio;
- regra de rateio;
- aplicação de rateio;
- geração de lançamentos de distribuição.

### `br_account_reconciliation`

Pós-MVP.

Responsável por:

- conciliação contábil;
- conciliação financeira;
- controle parcial/total;
- pendências de fechamento.

### `br_account_intercompany`

Pós-MVP.

Responsável por:

- perfil entre empresas;
- regras intercompany;
- transações entre empresas;
- lançamentos espelhados;
- vínculo cruzado.

## Regras gerais de consistência

1. Não permitir lançamento desequilibrado.
2. Não permitir lançamento em competência fechada.
3. Não permitir conta sintética em linha contábil.
4. Não permitir edição de lançamento postado, salvo por estorno/reversão controlada.
5. Não permitir planos sobrepostos para a mesma empresa e tipo no mesmo intervalo.
6. Não permitir períodos sobrepostos dentro do mesmo calendário.
7. Não permitir mais de uma competência ativa para mesma empresa, calendário e período.
8. Sempre armazenar moeda original, moeda de contabilização e moeda da empresa nos lançamentos.
9. Sempre gravar texto final de histórico, mesmo quando gerado por template.
10. Sempre gravar regra aplicada e rotina usada quando lançamento for automático.


---

# Arquivo: 02_core_temporal_calendario_competencia.md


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


---

# Arquivo: 03_planos_contas_centros_paths.md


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


---

# Arquivo: 04_lancamentos_dimensoes_multimoeda.md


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


---

# Arquivo: 05_mensagens_parametrizadas.md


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


---

# Arquivo: 06_matriz_conta_centro.md


# 06 — Matriz conta contábil x centro de custo

## Objetivo

Controlar quais contas aceitam centro de custo e quais centros podem ser usados em cada conta.

Este controle evita que o usuário lance qualquer centro em qualquer conta, mantendo consistência gerencial.

## Módulo

`br_account_core`

---

## `br.account.account.cost.center.matrix`

### Tabela

`br_account_account_cost_center_matrix`

### Campos

| Campo | Tipo | Obrigatório | Observações |
|---|---:|---:|---|
| `company_id` | Many2one `res.company` | Sim | Empresa |
| `account_plan_id` | Many2one `br.account.account.plan` | Sim | Plano de contas |
| `cost_center_plan_id` | Many2one `br.account.cost.center.plan` | Sim | Plano de centros |
| `account_id` | Many2one `br.account.account` | Sim | Conta |
| `cost_center_id` | Many2one `br.account.cost.center` | Sim | Centro |
| `allowed` | Boolean | Sim | Se combinação é permitida |
| `required` | Boolean | Sim | Se centro é obrigatório para a conta |
| `date_start` | Date | Sim | Vigência |
| `date_end` | Date | Não | Vigência final |
| `active` | Boolean | Sim | Default True |
| `notes` | Text | Não | Observações |

## Regras

1. A matriz deve respeitar vigência.
2. Não permitir registros duplicados para mesma empresa, conta, centro e período.
3. Se existir matriz ativa para a conta, o centro informado deve estar permitido.
4. Se a conta tiver `requires_cost_center = True`, a linha deve informar centro.
5. Se a matriz marcar `required = True`, a linha deve informar centro.
6. Conta e centro devem pertencer aos planos vigentes da empresa.
7. Centro sintético não deve ser aceito em linha.
8. Conta sintética não deve ser aceita em linha.

## Estratégia de validação no lançamento

Na validação de `br.account.move.line`:

1. Obter data do lançamento.
2. Identificar plano de contas vigente.
3. Identificar plano de centro vigente.
4. Validar que `account_id.plan_id` é o plano vigente.
5. Se `cost_center_id` informado, validar que pertence ao plano vigente.
6. Se `account_id.requires_cost_center`, exigir centro.
7. Consultar matriz ativa:
   - se existir registro para conta/centro e `allowed = False`, bloquear;
   - se existir matriz restritiva para a conta e centro não estiver listado como permitido, bloquear;
   - se `required = True`, exigir centro.

## Recurso opcional: regra por grupo

Para simplificar o MVP, a matriz pode ser por conta analítica e centro analítico.

Pós-MVP pode aceitar:

- conta ancestral;
- centro ancestral;
- regra herdada por path.

Nesse caso, usar `br.account.account.path` e `br.account.cost.center.path` para resolver herança sem recursão.

## Testes obrigatórios

1. Conta que exige centro bloqueia linha sem centro.
2. Matriz permite conta A + centro X.
3. Matriz bloqueia conta A + centro Y.
4. Conta e centro de planos diferentes bloqueiam.
5. Vigência da matriz é respeitada.


---

# Arquivo: 07_rule_engine_rotinas.md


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


---

# Arquivo: 08_composicao_origem.md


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


---

# Arquivo: 09_relatorios_basicos_e_de_para.md


# 09 — Relatórios básicos, DRE/Balanço e validação de cobertura

## Objetivo

Implementar relatórios básicos no MVP e preparar de/para flexível para DRE e Balanço sem depender da árvore do plano de contas.

## Módulo

`br_account_reports`

Depende de:

- `br_account_core`

---

# 1. Relatórios básicos do MVP

## Diário

Filtros mínimos:

- empresa;
- competência;
- data inicial/final;
- diário;
- estado.

Colunas:

- data;
- lançamento;
- diário;
- conta;
- histórico;
- débito;
- crédito;
- moeda;
- origem.

## Razão

Filtros mínimos:

- empresa;
- conta;
- período;
- centro;
- item;
- classe.

Colunas:

- saldo anterior;
- data;
- lançamento;
- histórico;
- débito;
- crédito;
- saldo.

## Balancete

Filtros mínimos:

- empresa;
- competência ou período;
- plano de contas;
- conta inicial/final;
- nível;
- incluir contas sem movimento.

Colunas:

- conta;
- descrição;
- saldo anterior;
- débito;
- crédito;
- saldo final.

### Regra de performance

Para contas sintéticas, usar `br.account.account.path`.

Não usar recursividade em tempo de relatório.

---

# 2. Estrutura de relatório

## `br.account.report.structure`

### Tabela

`br_account_report_structure`

### Campos

| Campo | Tipo | Obrigatório | Observações |
|---|---:|---:|---|
| `code` | Char | Sim | Código |
| `name` | Char | Sim | Nome |
| `type` | Selection | Sim | `dre`, `balance`, `cash_flow`, `managerial`, `index` |
| `company_id` | Many2one `res.company` | Não | Empresa |
| `date_start` | Date | Sim | Vigência |
| `date_end` | Date | Não | Vigência |
| `active` | Boolean | Sim | Default True |
| `published` | Boolean | Sim | Só publicado após validação |

### Regras

1. Estruturas podem ser versionadas por vigência.
2. Publicação deve exigir validação de cobertura.
3. Permitir múltiplas visões.

---

## `br.account.report.line`

### Tabela

`br_account_report_line`

### Campos

| Campo | Tipo | Obrigatório | Observações |
|---|---:|---:|---|
| `structure_id` | Many2one `br.account.report.structure` | Sim | Estrutura |
| `code` | Char | Sim | Código |
| `name` | Char | Sim | Nome |
| `parent_id` | Many2one `br.account.report.line` | Não | Hierarquia da apresentação |
| `sequence` | Integer | Sim | Ordem |
| `level` | Integer | Sim | Nível |
| `line_type` | Selection | Sim | `group`, `mapping`, `formula`, `unmapped` |
| `sign` | Selection | Sim | `positive`, `negative` |
| `formula_expression` | Text | Não | Para pós-MVP |
| `active` | Boolean | Sim | Default True |

### Linha obrigatória

Toda estrutura deve ter uma linha técnica:

- `UNMAPPED` ou `NAO_CLASSIFICADO`

### Regra

Conta não mapeada nunca deve sumir. Deve cair na linha técnica.

---

## `br.account.report.mapping`

### Tabela

`br_account_report_mapping`

### Campos

| Campo | Tipo | Obrigatório | Observações |
|---|---:|---:|---|
| `structure_id` | Many2one `br.account.report.structure` | Sim | Estrutura |
| `report_line_id` | Many2one `br.account.report.line` | Sim | Linha destino |
| `company_id` | Many2one `res.company` | Sim | Empresa |
| `account_plan_id` | Many2one `br.account.account.plan` | Sim | Plano |
| `account_id` | Many2one `br.account.account` | Sim | Conta ou grupo |
| `cost_center_id` | Many2one `br.account.cost.center` | Não | Opcional |
| `item_id` | Many2one `br.account.item` | Não | Opcional |
| `value_class_id` | Many2one `br.account.value.class` | Não | Opcional |
| `date_start` | Date | Sim | Vigência |
| `date_end` | Date | Não | Vigência |
| `sign` | Selection | Sim | `normal`, `invert` |
| `active` | Boolean | Sim | Default True |

### Regras

1. Mapear por conta e, opcionalmente, por dimensões.
2. Não permitir mapeamentos conflitantes na mesma vigência.
3. Usar o mapeamento mais específico:
   1. conta + centro + item + classe;
   2. conta + centro + classe;
   3. conta + classe;
   4. conta;
   5. linha `UNMAPPED`.
4. Conta sintética pode ser usada no mapeamento, resolvida por `account.path`.
5. Se mapeamento usar conta sintética, todas descendentes entram, salvo regra mais específica.

---

## `br.account.report.mapping.validation`

### Tabela

`br_account_report_mapping_validation`

### Campos

| Campo | Tipo | Obrigatório | Observações |
|---|---:|---:|---|
| `structure_id` | Many2one `br.account.report.structure` | Sim | Estrutura |
| `company_id` | Many2one `res.company` | Sim | Empresa |
| `account_plan_id` | Many2one `br.account.account.plan` | Sim | Plano |
| `date_start` | Date | Sim | Período validado |
| `date_end` | Date | Sim | Período validado |
| `state` | Selection | Sim | `ok`, `warning`, `error` |
| `unmapped_count` | Integer | Sim | Quantidade |
| `conflict_count` | Integer | Sim | Conflitos |
| `message` | Text | Não | Resumo |
| `validated_at` | Datetime | Não | Data |
| `validated_by` | Many2one `res.users` | Não | Usuário |

## Validações de cobertura

1. Contas ativas do plano devem estar mapeadas ou cair em `UNMAPPED`.
2. DRE não deve ignorar valores.
3. Balanço deve conferir ativo/passivo/patrimônio conforme estrutura.
4. Mapeamento duplicado com mesma especificidade deve gerar erro.
5. Linhas órfãs ou fórmulas quebradas devem gerar erro.
6. Estrutura só pode ser publicada se validação não tiver erro crítico.

## Índices futuros

A estrutura de relatório com linha tipo `formula` permitirá:

- liquidez corrente;
- liquidez seca;
- margem bruta;
- margem operacional;
- EBITDA;
- endividamento.

## Testes obrigatórios

1. Balancete usa path e soma conta sintética.
2. Conta não mapeada aparece em `UNMAPPED`.
3. Mapeamento mais específico vence genérico.
4. Estrutura não publica com conflito.
5. Alterar DRE não altera plano de contas.


---

# Arquivo: 10_rateio_matriz.md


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


---

# Arquivo: 11_conciliacao_opcional.md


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


---

# Arquivo: 12_intercompany.md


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


---

# Arquivo: 13_bridges_operacionais.md


# 13 — Bridges operacionais

## Status

Pós-MVP.

## Objetivo

Integrar módulos operacionais ao motor contábil sem acoplar lógica contábil diretamente neles.

Cada bridge deve transformar eventos operacionais em fatos contabilizáveis.

## Módulos sugeridos

- `br_finance_account_bridge`
- `br_sale_account_bridge`
- `br_purchase_account_bridge`
- `br_stock_account_bridge`

## Princípio

O módulo operacional não deve gerar lançamento diretamente.

Fluxo correto:

1. módulo operacional cria/atualiza movimento;
2. bridge marca o movimento como contabilizável;
3. rotina de contabilização busca pendências;
4. engine aplica regra;
5. lançamento é gerado;
6. origem recebe vínculo;
7. `br.account.origin.link` registra composição.

---

# Campos padrão em cada origem

Cada bridge deve adicionar:

| Campo | Tipo | Observações |
|---|---:|---|
| `accounting_state` | Selection | `pending`, `processed`, `error`, `cancelled`, `reversed` |
| `account_move_id` | Many2one `br.account.move` | Atalho |
| `account_rule_id` | Many2one `br.account.rule` | Regra |
| `account_posting_run_id` | Many2one `br.account.posting.run` | Lote |
| `accounting_date` | Date | Data |
| `accounting_error_message` | Text | Erro |

---

# Financeiro

## Módulo

`br_finance_account_bridge`

## Eventos

- baixa de contas a receber;
- baixa de contas a pagar;
- juros;
- multa;
- desconto;
- tarifa bancária;
- adiantamento;
- estorno.

## Dimensões típicas

- item contábil: cliente/fornecedor;
- classe de valor: principal, juros, multa, desconto, tarifa;
- parceiro: `partner_id`.

---

# Faturamento

## Módulo

`br_sale_account_bridge`

## Eventos

- faturamento de mercadoria;
- faturamento de serviço;
- frete;
- desconto;
- imposto;
- devolução;
- cancelamento.

## Dimensões típicas

- item contábil: cliente, produto ou grupo;
- classe de valor: mercadoria, serviço, frete, desconto, imposto;
- parceiro e produto.

---

# Compras

## Módulo

`br_purchase_account_bridge`

## Eventos

- compra de mercadoria;
- compra de uso e consumo;
- compra de ativo;
- serviço tomado;
- frete de compra;
- despesa acessória.

## Dimensões típicas

- item contábil: fornecedor, produto, grupo;
- classe de valor: insumo, serviço, frete, despesa acessória.

---

# Estoque

## Módulo

`br_stock_account_bridge`

## Eventos

- entrada;
- saída;
- ajuste positivo;
- ajuste negativo;
- perda;
- consumo interno;
- transferência;
- inventário.

## Dimensões típicas

- item contábil: produto ou grupo de estoque;
- classe de valor: estoque, ajuste, perda, consumo, transferência;
- produto, grupo de estoque, local.

## Observação

Estoque deve ser implementado depois do motor estar sólido, pois costuma gerar maior volume e maior complexidade.

---

# Testes obrigatórios para cada bridge

1. Evento operacional vira pendência contábil.
2. Rotina processa pendência.
3. Regra correta é aplicada.
4. Erro fica gravado no movimento.
5. Reprocessamento respeita vínculos.
6. Contabilização sintética preserva composição.


---

# Arquivo: 14_regras_consistencia_testes.md


# 14 — Regras de consistência e testes obrigatórios

## Objetivo

Definir as regras globais que devem proteger a integridade do módulo contábil.

## Regras contábeis obrigatórias

1. Lançamento postado deve estar equilibrado.
2. Soma dos débitos deve ser igual à soma dos créditos na moeda de contabilização.
3. Linha não pode ter débito e crédito positivos ao mesmo tempo.
4. Linha não pode ter débito e crédito zerados.
5. Conta sintética não pode receber lançamento.
6. Competência fechada não pode receber lançamento normal.
7. Lançamento postado não pode ser editado livremente.
8. Estorno deve criar novo lançamento, não apagar o antigo.
9. Todo lançamento automático deve guardar origem.
10. Toda rotina deve guardar log.

## Regras de plano

1. Plano de contas vigente por empresa não pode sobrepor outro.
2. Plano de centro vigente por empresa não pode sobrepor outro.
3. Conta usada em lançamento não pode ser excluída.
4. Centro usado em lançamento não pode ser excluído.
5. Alteração de hierarquia deve recalcular tabela path.
6. Relatórios devem usar tabela path.

## Regras de competência

1. Períodos do mesmo calendário não podem se sobrepor.
2. Competência é única por empresa/calendário/período.
3. Competência `open` aceita lançamento.
4. Competência `conciliation` aceita somente ajustes permitidos.
5. Competência `closed` bloqueia.
6. Fechamento deve registrar usuário e data.

## Regras de multimoeda

1. Toda linha deve ter moeda da empresa.
2. Toda linha deve ter moeda de contabilização.
3. Se houver moeda original diferente, deve guardar `amount_currency`.
4. Se houver conversão, deve guardar taxa e data.
5. Taxa não pode ser zero ou negativa.
6. Reavaliação cambial não entra no MVP, mas os dados devem permitir implementação futura.

## Regras de mensagens

1. Template deve validar variáveis.
2. Variável inexistente não pode passar silenciosamente.
3. Texto final deve ser persistido.
4. Alteração do template não altera histórico antigo.

## Regras de matriz conta x centro

1. Conta que exige centro bloqueia linha sem centro.
2. Centro informado deve pertencer ao plano vigente.
3. Conta informada deve pertencer ao plano vigente.
4. Combinação não permitida deve bloquear.
5. Vigência da matriz deve ser respeitada.

## Regras de relatórios

1. Conta sem mapeamento não pode sumir.
2. Usar linha `UNMAPPED`.
3. Mapeamento duplicado conflitante deve gerar erro.
4. DRE/Balanço publicados devem ter validação de cobertura.
5. Balancete deve fechar com razão.

## Testes mínimos automatizados

### Core

- criar calendário;
- bloquear período sobreposto;
- criar competência;
- bloquear competência duplicada;
- abrir e fechar competência;
- bloquear lançamento em competência fechada.

### Planos

- criar plano de contas;
- criar árvore;
- recalcular path;
- validar soma via path;
- bloquear ciclo;
- criar plano de centro;
- validar plano vigente.

### Lançamento

- criar lançamento balanceado;
- bloquear lançamento desequilibrado;
- bloquear conta sintética;
- bloquear débito e crédito na mesma linha;
- validar dimensões obrigatórias;
- validar matriz conta x centro.

### Multimoeda

- lançamento em moeda da empresa;
- lançamento em moeda estrangeira;
- guardar valor original e convertido;
- bloquear taxa inválida.

### Mensagens

- renderizar placeholder;
- bloquear variável inválida;
- salvar texto final.

### Regras

- selecionar regra por vigência;
- detectar conflito;
- gerar lançamento;
- gerar log;
- contabilização analítica;
- contabilização sintética.

### Relatórios

- razão bate com lançamentos;
- balancete fecha;
- conta sintética usa path;
- unmapped aparece.

## Índices recomendados

### `br_account_move_line`

- `(company_id, date)`
- `(company_id, account_id, date)`
- `(company_id, competence_id)`
- `(account_id, cost_center_id)`
- `(item_id, value_class_id)`
- `(source_module, document_model, document_id)`

### `br_account_origin_link`

- `(origin_model, origin_id)`
- `(account_move_id)`
- `(posting_run_id)`
- `(rule_id)`

### `br_account_account_path`

- `(plan_id, ancestor_account_id)`
- `(plan_id, descendant_account_id)`

### `br_account_cost_center_path`

- `(plan_id, ancestor_cost_center_id)`
- `(plan_id, descendant_cost_center_id)`

## Grupos de segurança

### `br_account_core.group_br_account_user`

Pode:

- consultar;
- criar rascunhos;
- editar rascunhos.

### `br_account_core.group_br_account_manager`

Pode:

- postar;
- fechar competência;
- reabrir competência;
- executar rotinas;
- estornar.

### `br_account_core.group_br_account_admin`

Pode:

- parametrizar planos;
- parametrizar regras;
- alterar matrizes;
- publicar relatórios.


---

# Arquivo: 99_prompts_codex_por_etapa.md


# 99 — Prompts para Codex por etapa

## Como usar

Cole uma etapa por vez no Codex.

Sempre peça para ele:

1. criar/alterar models;
2. criar security;
3. criar views;
4. criar dados demo mínimos;
5. criar testes automatizados;
6. rodar testes;
7. explicar decisões.

---

# Etapa 1 — Estrutura inicial dos módulos

```text
Implemente a estrutura inicial dos addons Odoo para o projeto contábil.

Módulos:
- br_account_core
- br_account_rule_engine
- br_account_reports

Regras:
- usar namespace br.account.*
- não depender do módulo account Enterprise
- criar manifests, init, security, menus vazios e README
- todos os módulos devem instalar sem erro
- criar pasta tests em cada módulo

Critério de aceite:
- addons são carregáveis
- módulos instalam
- testes vazios rodam
```

---

# Etapa 2 — Calendário e competência

```text
Implemente no módulo br_account_core os models de calendário e competência conforme o arquivo 02_core_temporal_calendario_competencia.md.

Models:
- br.account.calendar
- br.account.calendar.period
- br.account.competence

Inclua:
- constraints de sobreposição de períodos
- unicidade de competência por empresa/calendário/período
- estados draft/open/conciliation/closed/blocked
- views tree/form/search
- menus
- testes automatizados

Não avance para lançamentos ainda.
```

---

# Etapa 3 — Planos, contas, centros e paths

```text
Implemente no br_account_core os models de plano de contas, conta, plano de centro, centro e tabelas path conforme 03_planos_contas_centros_paths.md.

Models:
- br.account.account.plan
- br.account.account
- br.account.account.path
- br.account.cost.center.plan
- br.account.cost.center
- br.account.cost.center.path
- br.account.company.plan

Regras:
- bloquear ciclo
- recalcular path
- validar plano vigente
- não permitir sobreposição de vigência por empresa
- criar testes cobrindo path sem recursividade
```

---

# Etapa 4 — Diários, dimensões, multimoeda e lançamentos

```text
Implemente no br_account_core os lançamentos contábeis conforme 04_lancamentos_dimensoes_multimoeda.md.

Models:
- br.account.journal
- br.account.item
- br.account.value.class
- br.account.exchange.rate.type
- br.account.exchange.rate
- br.account.move
- br.account.move.line

Regras:
- débito = crédito
- competência aberta
- conta analítica
- dimensões obrigatórias por conta
- suporte multimoeda estrutural desde o início
- bloqueio de edição em posted

Inclua testes completos.
```

---

# Etapa 5 — Mensagens parametrizadas

```text
Implemente mensagens parametrizadas conforme 05_mensagens_parametrizadas.md.

Models:
- br.account.message.template
- br.account.message.variable
- opcional: br.account.message.template.variable

Crie motor de renderização:
- sintaxe {variavel}
- validar variável inexistente
- resolver contexto
- gravar texto final no move/line

Inclua testes:
- renderização correta
- variável inexistente bloqueia
- alteração de template não muda histórico já salvo
```

---

# Etapa 6 — Matriz conta x centro

```text
Implemente matriz conta contábil x centro de custo conforme 06_matriz_conta_centro.md.

Model:
- br.account.account.cost.center.matrix

Integre a validação em br.account.move.line.

Regras:
- conta que exige centro bloqueia linha sem centro
- combinação não permitida bloqueia
- vigência deve ser respeitada
- planos vigentes devem ser conferidos

Inclua testes.
```

---

# Etapa 7 — Engine de regras contábeis

```text
Implemente o módulo br_account_rule_engine conforme 07_rule_engine_rotinas.md.

Models:
- br.account.rule
- br.account.rule.line
- br.account.posting.run
- br.account.posting.log

Crie serviço/engine para:
- selecionar regra válida
- detectar conflito
- montar lançamento candidato
- aplicar template de histórico
- respeitar multimoeda
- gerar logs

Inclua testes de regra por vigência e conflito.
```

---

# Etapa 8 — Composição com origem

```text
Implemente composição e vínculo com origem conforme 08_composicao_origem.md.

Model:
- br.account.origin.link

Crie helpers para bridges futuras:
- set_accounting_processed
- set_accounting_error
- create_origin_link

Suportar:
- contabilização analítica
- contabilização sintética

Inclua testes:
- N origens para 1 lançamento
- soma dos links bate com lançamento
```

---

# Etapa 9 — Relatórios básicos e de/para

```text
Implemente br_account_reports conforme 09_relatorios_basicos_e_de_para.md.

Primeiro entregue:
- diário
- razão
- balancete usando account.path

Depois implemente:
- br.account.report.structure
- br.account.report.line
- br.account.report.mapping
- br.account.report.mapping.validation

Regras:
- conta não mapeada cai em UNMAPPED
- não usar recursividade em tempo de relatório
- mapeamento mais específico vence

Inclua testes.
```

---

# Etapa 10 — Pós-MVP: rateio

```text
Implemente br_account_allocation conforme 10_rateio_matriz.md.

Models:
- br.account.allocation.matrix
- br.account.allocation.matrix.line
- br.account.allocation.rule

Regras:
- percentual fecha 100%
- gerar lançamento equilibrado
- gravar rastreabilidade da matriz
```

---

# Etapa 11 — Pós-MVP: conciliação

```text
Implemente br_account_reconciliation conforme 11_conciliacao_opcional.md.

Models:
- br.account.reconciliation
- br.account.reconciliation.line

Regras:
- conciliação opcional por conta/diário/empresa
- parcial e total
- saldo aberto
- desfazimento com log
```

---

# Etapa 12 — Pós-MVP: intercompany

```text
Implemente br_account_intercompany conforme 12_intercompany.md.

Models:
- br.account.intercompany.profile
- br.account.intercompany.rule
- br.account.intercompany.transaction

Regras:
- gerar lançamentos nas duas empresas
- vínculo cruzado
- estorno coordenado
- preparação para eliminação futura
```

---

# Etapa 13 — Pós-MVP: bridges

```text
Implemente bridges conforme 13_bridges_operacionais.md.

Comece pelo financeiro, depois vendas, compras e estoque.

Regra principal:
- módulos operacionais não geram lançamento direto
- geram pendência contabilizável
- engine processa
- origem recebe vínculo
```
