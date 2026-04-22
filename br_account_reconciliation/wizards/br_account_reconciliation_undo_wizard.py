from odoo import fields, models
from odoo.exceptions import ValidationError


class BrAccountReconciliationUndoWizard(models.TransientModel):
    _name = "br.account.reconciliation.undo.wizard"
    _description = "Assistente de Desfazimento de Conciliacao Contabil BR"

    reconciliation_id = fields.Many2one(
        "br.account.reconciliation",
        string="Conciliacao",
        required=True,
        ondelete="cascade",
    )
    reason = fields.Text(string="Motivo", required=True)

    def action_confirm(self):
        self.ensure_one()
        reconciliation = self.reconciliation_id
        if reconciliation.state != "reconciled":
            raise ValidationError(reconciliation.MSG_UNDO_ONLY_RECONCILED)
        now = fields.Datetime.now()
        reconciliation_model = self.env["br.account.reconciliation"]
        for line in reconciliation.line_ids.filtered(lambda item: item.reconciled_amount > 0.0):
            move_line = line.move_line_id
            new_reconciled_amount = move_line.reconciled_amount - line.reconciled_amount
            if new_reconciled_amount < 0.0:
                new_reconciled_amount = 0.0
            last_active_reconciliation = reconciliation_model.search(
                [
                    ("state", "=", "reconciled"),
                    ("id", "!=", reconciliation.id),
                    ("line_ids.move_line_id", "=", move_line.id),
                ],
                order="date desc, id desc",
                limit=1,
            )
            move_line.write(
                {
                    "reconciled_amount": new_reconciled_amount,
                    "last_reconciliation_id": (
                        last_active_reconciliation.id if last_active_reconciliation else False
                    ),
                }
            )
            line.write({"difference_amount": abs(line.balance)})
        reconciliation.write(
            {
                "state": "cancelled",
                "cancelled_at": now,
                "cancelled_by": self.env.user.id,
                "cancel_reason": self.reason,
                "notes": (
                    ((reconciliation.notes or "").rstrip() + "\n") if reconciliation.notes else ""
                )
                + f"[UNDO] {self.reason}",
            }
        )
        return {"type": "ir.actions.act_window_close"}
