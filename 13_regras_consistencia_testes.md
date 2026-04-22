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
