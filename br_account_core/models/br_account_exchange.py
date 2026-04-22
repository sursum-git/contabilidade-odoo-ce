from odoo import api, fields, models
from odoo.exceptions import ValidationError


class BrAccountExchangeRateType(models.Model):
    _name = "br.account.exchange.rate.type"
    _description = "Tipo de Taxa Cambial Contabil BR"
    _order = "code, id"

    code = fields.Char(string="Codigo", required=True)
    name = fields.Char(string="Nome", required=True)
    active = fields.Boolean(default=True)


class BrAccountExchangeRate(models.Model):
    _name = "br.account.exchange.rate"
    _description = "Taxa Cambial Contabil BR"
    _order = "date desc, id desc"

    MSG_DUPLICATE_RATE = (
        "Ja existe taxa para a mesma moeda, tipo, data e empresa."
    )
    MSG_INVALID_RATE = "Nao e permitido cadastrar taxa zero ou negativa."

    _exchange_rate_uniq = models.Constraint(
        "unique(currency_id, rate_type_id, date, company_id)",
        MSG_DUPLICATE_RATE,
    )

    currency_id = fields.Many2one(
        "res.currency",
        string="Moeda",
        required=True,
        ondelete="restrict",
        index=True,
    )
    rate_type_id = fields.Many2one(
        "br.account.exchange.rate.type",
        string="Tipo de Taxa",
        required=True,
        ondelete="restrict",
        index=True,
    )
    date = fields.Date(string="Data", required=True, index=True)
    company_id = fields.Many2one("res.company", string="Empresa", index=True)
    rate = fields.Float(string="Taxa", required=True, digits=(16, 8))

    @api.constrains("rate")
    def _check_rate(self):
        for record in self:
            if record.rate <= 0:
                raise ValidationError(self.MSG_INVALID_RATE)
