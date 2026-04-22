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
