from odoo import fields, models


class BrAccountMove(models.Model):
    _inherit = "br.account.move"

    allocation_rule_id = fields.Many2one(
        "br.account.allocation.rule",
        string="Regra de Rateio",
        ondelete="restrict",
    )
    allocation_matrix_id = fields.Many2one(
        "br.account.allocation.matrix",
        string="Matriz de Rateio",
        ondelete="restrict",
    )


class BrAccountMoveLine(models.Model):
    _inherit = "br.account.move.line"

    allocation_rule_id = fields.Many2one(
        "br.account.allocation.rule",
        string="Regra de Rateio",
        related="move_id.allocation_rule_id",
        store=True,
        readonly=True,
    )
    allocation_matrix_id = fields.Many2one(
        "br.account.allocation.matrix",
        string="Matriz de Rateio",
        related="move_id.allocation_matrix_id",
        store=True,
        readonly=True,
    )
    allocation_matrix_line_id = fields.Many2one(
        "br.account.allocation.matrix.line",
        string="Linha da Matriz",
        ondelete="restrict",
    )
