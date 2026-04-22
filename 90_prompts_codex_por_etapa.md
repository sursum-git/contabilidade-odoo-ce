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
