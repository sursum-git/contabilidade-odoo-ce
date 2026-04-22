from odoo import fields, models


class BrAccountReconciliation(models.Model):
    # Minimal shell required by stage 3 future-facing fields; full module is post-MVP.
    _name = "br.account.reconciliation"
    _description = "Conciliacao Contabil BR"
    _order = "id desc"

    name = fields.Char(string="Nome", required=True)
    company_id = fields.Many2one("res.company", string="Empresa")
