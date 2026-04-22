from odoo import fields, models


class BrAccountJournal(models.Model):
    _inherit = "br.account.journal"

    reconciliation_type_default = fields.Selection(
        [
            ("accounting", "Contabil"),
            ("financial", "Financeira"),
            ("bank", "Bancaria"),
            ("intercompany", "Intercompanhia"),
            ("manual", "Manual"),
        ],
        string="Tipo Padrao de Conciliacao",
        default="manual",
    )
