if __name__.startswith("odoo.addons."):
    from odoo.tests.common import TransactionCase

    from .common import BrAccountReportsTestMixin

    class TestBrAccountReportsStage13(BrAccountReportsTestMixin, TransactionCase):
        def test_ledger_matches_posted_lines(self):
            ctx = self._create_reports_context()
            self._create_posted_move(
                ctx,
                name="MOVE-LEDGER-1",
                line_vals=[
                    {
                        "sequence": 10,
                        "account_id": ctx["asset_cash"],
                        "debit": 120.0,
                        "credit": 0.0,
                    },
                    {
                        "sequence": 20,
                        "account_id": ctx["revenue"],
                        "debit": 0.0,
                        "credit": 120.0,
                    },
                ],
                date="2026-12-05",
            )
            self._create_posted_move(
                ctx,
                name="MOVE-LEDGER-2",
                line_vals=[
                    {
                        "sequence": 10,
                        "account_id": ctx["expense"],
                        "debit": 20.0,
                        "credit": 0.0,
                    },
                    {
                        "sequence": 20,
                        "account_id": ctx["asset_cash"],
                        "debit": 0.0,
                        "credit": 20.0,
                    },
                ],
                date="2026-12-20",
            )
            wizard = self.env["br.account.ledger.report.wizard"].create(
                {
                    "company_id": self.env.company.id,
                    "account_id": ctx["asset_cash"].id,
                    "date_start": ctx["competence"].date_start,
                    "date_end": ctx["competence"].date_end,
                }
            )

            wizard.action_load_lines()

            source_lines = self.env["br.account.move.line"].search(
                [
                    ("company_id", "=", self.env.company.id),
                    ("move_id.state", "=", "posted"),
                    ("account_id", "=", ctx["asset_cash"].id),
                    ("date", ">=", ctx["competence"].date_start),
                    ("date", "<=", ctx["competence"].date_end),
                ],
                order="date, move_id, sequence, id",
            )
            self.assertEqual(len(wizard.line_ids), len(source_lines))
            self.assertEqual(sum(wizard.line_ids.mapped("debit")), sum(source_lines.mapped("debit")))
            self.assertEqual(sum(wizard.line_ids.mapped("credit")), sum(source_lines.mapped("credit")))
            self.assertEqual(wizard.closing_balance, sum(source_lines.mapped("balance")))

        def test_trial_balance_closes_with_posted_moves(self):
            ctx = self._create_reports_context()
            self._create_posted_move(
                ctx,
                name="MOVE-TB-13-1",
                line_vals=[
                    {
                        "sequence": 10,
                        "account_id": ctx["asset_cash"],
                        "debit": 80.0,
                        "credit": 0.0,
                    },
                    {
                        "sequence": 20,
                        "account_id": ctx["revenue"],
                        "debit": 0.0,
                        "credit": 80.0,
                    },
                ],
            )
            self._create_posted_move(
                ctx,
                name="MOVE-TB-13-2",
                line_vals=[
                    {
                        "sequence": 10,
                        "account_id": ctx["expense"],
                        "debit": 35.0,
                        "credit": 0.0,
                    },
                    {
                        "sequence": 20,
                        "account_id": ctx["asset_bank"],
                        "debit": 0.0,
                        "credit": 35.0,
                    },
                ],
            )
            wizard = self.env["br.account.trial.balance.wizard"].create(
                {
                    "company_id": self.env.company.id,
                    "competence_id": ctx["competence"].id,
                    "date_start": ctx["competence"].date_start,
                    "date_end": ctx["competence"].date_end,
                    "account_plan_id": ctx["account_plan"].id,
                    "level": 1,
                    "include_without_movement": False,
                }
            )

            wizard.action_load_lines()

            self.assertEqual(
                sum(wizard.line_ids.mapped("debit_total")),
                sum(wizard.line_ids.mapped("credit_total")),
            )
