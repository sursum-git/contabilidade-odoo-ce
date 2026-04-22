from odoo import api, fields, models
from odoo.exceptions import ValidationError


class BrAccountCalendar(models.Model):
    _name = "br.account.calendar"
    _description = "Calendario Contabil BR"
    _order = "type, code, id"

    MSG_DUPLICATE_CODE = "Ja existe um calendario com o mesmo codigo para esta empresa e tipo."
    MSG_DELETE_WITH_PERIODS = "Nao e permitido excluir um calendario com periodos vinculados."

    code = fields.Char(string="Codigo", required=True)
    name = fields.Char(string="Nome", required=True)
    type = fields.Selection(
        [
            ("accounting", "Contabil"),
            ("commercial", "Comercial"),
            ("fiscal", "Fiscal"),
            ("managerial", "Gerencial"),
            ("custom", "Personalizado"),
        ],
        string="Tipo",
        required=True,
    )
    company_id = fields.Many2one("res.company", string="Empresa")
    active = fields.Boolean(default=True)
    period_ids = fields.One2many(
        "br.account.calendar.period",
        "calendar_id",
        string="Periodos",
    )

    @api.constrains("code", "type", "company_id")
    def _check_unique_code_per_company_type(self):
        for record in self:
            if not record.code or not record.type:
                continue
            duplicate_domain = [
                ("id", "!=", record.id),
                ("code", "=", record.code),
                ("type", "=", record.type),
                ("company_id", "=", record.company_id.id or False),
            ]
            if self.with_context(active_test=False).search_count(duplicate_domain):
                raise ValidationError(self.MSG_DUPLICATE_CODE)

    def unlink(self):
        for record in self:
            period_count = self.env["br.account.calendar.period"].with_context(
                active_test=False
            ).search_count([("calendar_id", "=", record.id)])
            if period_count:
                raise ValidationError(self.MSG_DELETE_WITH_PERIODS)
        return super().unlink()
