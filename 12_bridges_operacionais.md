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
