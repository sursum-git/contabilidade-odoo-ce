from odoo import api, fields, models
from odoo.exceptions import ValidationError


ACCOUNTING_STATE_SELECTION = [
    ("pending", "Pendente"),
    ("processed", "Processado"),
    ("error", "Erro"),
    ("cancelled", "Cancelado"),
    ("reversed", "Estornado"),
]

STOCK_EVENT_TYPES = [
    ("incoming", "Entrada"),
    ("outgoing", "Saida"),
    ("positive_adjustment", "Ajuste Positivo"),
    ("negative_adjustment", "Ajuste Negativo"),
    ("loss", "Perda"),
    ("internal_consumption", "Consumo Interno"),
    ("transfer", "Transferencia"),
    ("inventory", "Inventario"),
]


class BrStockAccountEvent(models.Model):
    _name = "br.stock.account.event"
    _description = "Evento de Estoque Contabil BR"
    _order = "movement_date desc, id desc"

    MSG_REQUEUE_PROCESSED = (
        "Nao e permitido recolocar em pendencia um evento de estoque ja contabilizado."
    )

    name = fields.Char(string="Nome", required=True)
    company_id = fields.Many2one(
        "res.company",
        string="Empresa",
        required=True,
        default=lambda self: self.env.company,
        ondelete="restrict",
        index=True,
    )
    stock_event_type = fields.Selection(
        STOCK_EVENT_TYPES,
        string="Evento de Estoque",
        required=True,
        default="incoming",
        index=True,
    )
    source_ref = fields.Char(string="Referencia de Origem")
    movement_date = fields.Date(
        string="Data do Movimento",
        required=True,
        default=fields.Date.context_today,
        index=True,
    )
    document_date = fields.Date(
        string="Data do Documento",
        default=fields.Date.context_today,
    )
    partner_id = fields.Many2one(
        "res.partner",
        string="Parceiro",
        ondelete="restrict",
    )
    product_id = fields.Many2one(
        "product.product",
        string="Produto",
        ondelete="restrict",
    )
    operation_type = fields.Char(string="Tipo de Operacao")
    document_type = fields.Char(string="Tipo de Documento")
    movement_type = fields.Char(string="Tipo de Movimento", index=True)
    partner_type = fields.Char(string="Tipo de Parceiro")
    product_type = fields.Char(string="Tipo de Produto")
    stock_operation_type = fields.Char(string="Tipo de Operacao de Estoque", index=True)
    gross_value = fields.Float(string="Valor Bruto", required=True, default=0.0)
    net_value = fields.Float(string="Valor Liquido", default=0.0)
    discount_value = fields.Float(string="Valor de Desconto", default=0.0)
    interest_value = fields.Float(string="Valor de Juros", default=0.0)
    penalty_value = fields.Float(string="Valor de Multa", default=0.0)
    tax_value = fields.Float(string="Valor de Imposto", default=0.0)
    stock_cost = fields.Float(string="Custo de Estoque", default=0.0)
    transaction_currency_id = fields.Many2one(
        "res.currency",
        string="Moeda da Transacao",
        ondelete="restrict",
    )
    amount_currency = fields.Float(string="Valor em Moeda", digits=(16, 6))
    exchange_rate = fields.Float(string="Taxa de Cambio", digits=(16, 6))
    exchange_rate_date = fields.Date(string="Data da Taxa")
    account_id = fields.Many2one(
        "br.account.account",
        string="Conta",
        ondelete="restrict",
    )
    counterpart_account_id = fields.Many2one(
        "br.account.account",
        string="Conta de Contrapartida",
        ondelete="restrict",
    )
    cost_center_id = fields.Many2one(
        "br.account.cost.center",
        string="Centro de Custo",
        ondelete="restrict",
    )
    item_id = fields.Many2one(
        "br.account.item",
        string="Item Contabil",
        ondelete="restrict",
    )
    value_class_id = fields.Many2one(
        "br.account.value.class",
        string="Classe de Valor",
        ondelete="restrict",
    )
    accounting_state = fields.Selection(
        ACCOUNTING_STATE_SELECTION,
        string="Estado Contabil",
        required=True,
        default="pending",
        index=True,
    )
    account_move_id = fields.Many2one(
        "br.account.move",
        string="Lancamento",
        ondelete="restrict",
    )
    account_rule_id = fields.Many2one(
        "br.account.rule",
        string="Regra",
        ondelete="restrict",
    )
    account_posting_run_id = fields.Many2one(
        "br.account.posting.run",
        string="Lote",
        ondelete="restrict",
    )
    accounting_date = fields.Date(string="Data da Contabilizacao")
    accounting_error_message = fields.Text(string="Erro Contabil")

    @api.model
    def _apply_bridge_defaults(self, vals):
        event_type = vals.get("stock_event_type")
        if event_type:
            vals["movement_type"] = event_type
            vals["stock_operation_type"] = event_type
            vals.setdefault("operation_type", event_type)
        return vals

    @api.model_create_multi
    def create(self, vals_list):
        prepared_vals_list = []
        for values in vals_list:
            prepared = dict(values)
            prepared.setdefault("stock_event_type", "incoming")
            prepared = self._apply_bridge_defaults(prepared)
            if "gross_value" in prepared and "net_value" not in prepared:
                prepared["net_value"] = prepared["gross_value"]
            prepared_vals_list.append(prepared)
        return super().create(prepared_vals_list)

    def write(self, vals):
        return super().write(self._apply_bridge_defaults(dict(vals)))

    def action_requeue_accounting(self):
        for record in self:
            if record.account_move_id:
                raise ValidationError(record.MSG_REQUEUE_PROCESSED)
            record.write(
                {
                    "accounting_state": "pending",
                    "account_rule_id": False,
                    "account_posting_run_id": False,
                    "accounting_date": False,
                    "accounting_error_message": False,
                }
            )
        return True

    def action_cancel(self):
        self.write({"accounting_state": "cancelled"})
        return True
