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
