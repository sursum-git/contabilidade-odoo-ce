from odoo import api, models
from odoo.exceptions import ValidationError
from odoo.tools.float_utils import float_is_zero


class BrAccountMoveLine(models.Model):
    _inherit = "br.account.move.line"

    _posted_reconciliation_allowed_fields = {
        "reconciled_amount",
        "last_reconciliation_id",
        "write_uid",
        "write_date",
    }

    @api.depends(
        "account_id.allow_reconciliation",
        "move_id.journal_id.allow_reconciliation",
        "balance",
        "reconciled_amount",
    )
    def _compute_reconciliation_fields(self):
        for record in self:
            journal_allows = bool(record.move_id.journal_id.allow_reconciliation)
            record.is_reconciliable = bool(
                record.account_id.allow_reconciliation and journal_allows
            )
            remaining = abs(record.balance) - record.reconciled_amount
            record.open_amount = remaining if remaining > 0 else 0.0
            if not record.is_reconciliable:
                record.reconciliation_state = "open"
            elif float_is_zero(
                record.open_amount,
                precision_rounding=record.posting_currency_id.rounding or 0.01,
            ):
                record.reconciliation_state = "reconciled"
            elif float_is_zero(
                record.reconciled_amount,
                precision_rounding=record.posting_currency_id.rounding or 0.01,
            ):
                record.reconciliation_state = "open"
            else:
                record.reconciliation_state = "partial"

    def write(self, vals):
        posted_lines = self.filtered(lambda line: line.move_id.state == "posted")
        if posted_lines:
            disallowed = set(vals) - self._posted_reconciliation_allowed_fields
            if disallowed:
                raise ValidationError(self.MSG_POSTED_MOVE_LINE)
            draft_lines = self - posted_lines
            if draft_lines:
                super(BrAccountMoveLine, draft_lines).write(vals)
            models.Model.write(posted_lines, vals)
            return True
        result = super().write(vals)
        self._apply_header_defaults()
        self._check_business_rules()
        return result


class BrAccountCompetence(models.Model):
    _inherit = "br.account.competence"

    def _has_pending_reconciliation(self):
        self.ensure_one()
        return bool(
            self.env["br.account.move.line"].search_count(
                [
                    ("competence_id", "=", self.id),
                    ("move_id.state", "=", "posted"),
                    ("is_reconciliable", "=", True),
                    ("account_id.reconciliation_required_for_closing", "=", True),
                    ("open_amount", ">", 0),
                ]
            )
        )
