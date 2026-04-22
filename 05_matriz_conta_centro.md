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
