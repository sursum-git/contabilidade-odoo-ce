from odoo import fields, models


class BrAccountMove(models.Model):
    _inherit = "br.account.move"

    account_rule_id = fields.Many2one(
        "br.account.rule",
        string="Regra Contabil",
        ondelete="restrict",
    )
    account_posting_run_id = fields.Many2one(
        "br.account.posting.run",
        string="Lote de Contabilizacao",
        ondelete="restrict",
    )
    origin_link_ids = fields.One2many(
        "br.account.origin.link",
        "account_move_id",
        string="Composicao de Origem",
    )
    origin_link_count = fields.Integer(
        string="Qtde. Vinculos de Origem",
        compute="_compute_origin_link_count",
    )

    def _compute_origin_link_count(self):
        for record in self:
            record.origin_link_count = len(record.origin_link_ids)

    def _render_message_histories(self):
        for record in self:
            rule = record.account_rule_id
            posting_run = record.account_posting_run_id
            if record.message_template_id:
                record.write(
                    {
                        "history": record.message_template_id.render_message(
                            move=record,
                            rule=rule,
                            posting_run=posting_run,
                        ),
                    }
                )
            for line in record.line_ids.filtered("message_template_id"):
                line.write(
                    {
                        "history": line.message_template_id.render_message(
                            move=record,
                            line=line,
                            rule=rule,
                            posting_run=posting_run,
                        ),
                    }
                )


class BrAccountCompetence(models.Model):
    _inherit = "br.account.competence"

    def _has_pending_routines(self):
        self.ensure_one()
        return bool(
            self.env["br.account.posting.run"].search_count(
                [
                    ("competence_id", "=", self.id),
                    ("state", "in", ("draft", "running")),
                ]
            )
        )
