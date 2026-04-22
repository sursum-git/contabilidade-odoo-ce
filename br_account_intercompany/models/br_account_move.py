from odoo import fields, models


class BrAccountMove(models.Model):
    _inherit = "br.account.move"

    is_intercompany = fields.Boolean(string="Intercompanhia", default=False)
    intercompany_transaction_id = fields.Many2one(
        "br.account.intercompany.transaction",
        string="Transacao Intercompany",
        ondelete="restrict",
    )
    related_company_id = fields.Many2one(
        "res.company",
        string="Empresa Relacionada",
        ondelete="restrict",
    )
    related_account_move_id = fields.Many2one(
        "br.account.move",
        string="Lancamento Relacionado",
        ondelete="restrict",
    )
