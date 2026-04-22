if __name__.startswith("odoo.addons."):
    from odoo.exceptions import ValidationError
    from odoo.tests.common import TransactionCase

    from .common import BrAccountReconciliationTestMixin

    class TestBrAccountReconciliationStage10(
        BrAccountReconciliationTestMixin,
        TransactionCase,
    ):
        def test_full_reconciliation(self):
            ctx = self._create_reconciliation_context()
            debit_move = self._create_posted_reconciliation_move(
                ctx,
                name="REC-DEBIT",
                amount=100.0,
                entry_type="debit",
            )
            credit_move = self._create_posted_reconciliation_move(
                ctx,
                name="REC-CREDIT",
                amount=100.0,
                entry_type="credit",
            )
            debit_line = debit_move.line_ids.filtered(
                lambda line: line.account_id == ctx["recon_account"]
            )
            credit_line = credit_move.line_ids.filtered(
                lambda line: line.account_id == ctx["recon_account"]
            )
            reconciliation = self._create_reconciliation(
                ctx,
                line_specs=[
                    {"move_line": debit_line, "reconciled_amount": 100.0},
                    {"move_line": credit_line, "reconciled_amount": 100.0},
                ],
            )

            reconciliation.action_reconcile()

            self.assertEqual(reconciliation.state, "reconciled")
            self.assertEqual(debit_line.open_amount, 0.0)
            self.assertEqual(credit_line.open_amount, 0.0)
            self.assertEqual(debit_line.reconciliation_state, "reconciled")
            self.assertEqual(credit_line.reconciliation_state, "reconciled")

        def test_partial_reconciliation(self):
            ctx = self._create_reconciliation_context()
            debit_move = self._create_posted_reconciliation_move(
                ctx,
                name="REC-PART-DEBIT",
                amount=100.0,
                entry_type="debit",
            )
            credit_move = self._create_posted_reconciliation_move(
                ctx,
                name="REC-PART-CREDIT",
                amount=100.0,
                entry_type="credit",
            )
            debit_line = debit_move.line_ids.filtered(
                lambda line: line.account_id == ctx["recon_account"]
            )
            credit_line = credit_move.line_ids.filtered(
                lambda line: line.account_id == ctx["recon_account"]
            )
            reconciliation = self._create_reconciliation(
                ctx,
                code="REC-002",
                line_specs=[
                    {"move_line": debit_line, "reconciled_amount": 40.0},
                    {"move_line": credit_line, "reconciled_amount": 40.0},
                ],
            )

            reconciliation.action_reconcile()

            self.assertEqual(debit_line.open_amount, 60.0)
            self.assertEqual(credit_line.open_amount, 60.0)
            self.assertEqual(debit_line.reconciliation_state, "partial")
            self.assertEqual(credit_line.reconciliation_state, "partial")

        def test_block_reconciliation_above_open_amount(self):
            ctx = self._create_reconciliation_context()
            debit_move = self._create_posted_reconciliation_move(
                ctx,
                name="REC-OVER",
                amount=100.0,
                entry_type="debit",
            )
            debit_line = debit_move.line_ids.filtered(
                lambda line: line.account_id == ctx["recon_account"]
            )
            reconciliation = self._create_reconciliation(
                ctx,
                code="REC-003",
                line_specs=[
                    {"move_line": debit_line, "reconciled_amount": 120.0},
                ],
            )

            with self.assertRaises(ValidationError):
                reconciliation.action_reconcile()

        def test_undo_reconciliation(self):
            ctx = self._create_reconciliation_context()
            debit_move = self._create_posted_reconciliation_move(
                ctx,
                name="REC-UNDO-DEBIT",
                amount=100.0,
                entry_type="debit",
            )
            credit_move = self._create_posted_reconciliation_move(
                ctx,
                name="REC-UNDO-CREDIT",
                amount=100.0,
                entry_type="credit",
            )
            debit_line = debit_move.line_ids.filtered(
                lambda line: line.account_id == ctx["recon_account"]
            )
            credit_line = credit_move.line_ids.filtered(
                lambda line: line.account_id == ctx["recon_account"]
            )
            reconciliation = self._create_reconciliation(
                ctx,
                code="REC-004",
                line_specs=[
                    {"move_line": debit_line, "reconciled_amount": 100.0},
                    {"move_line": credit_line, "reconciled_amount": 100.0},
                ],
            )
            reconciliation.action_reconcile()

            wizard = self.env["br.account.reconciliation.undo.wizard"].create(
                {
                    "reconciliation_id": reconciliation.id,
                    "reason": "Desfazendo para ajuste",
                }
            )
            wizard.action_confirm()

            self.assertEqual(reconciliation.state, "cancelled")
            self.assertEqual(debit_line.open_amount, 100.0)
            self.assertEqual(credit_line.open_amount, 100.0)
            self.assertEqual(debit_line.reconciliation_state, "open")
            self.assertEqual(credit_line.reconciliation_state, "open")
            self.assertEqual(reconciliation.cancel_reason, "Desfazendo para ajuste")

        def test_close_competence_blocks_when_reconciliation_is_required(self):
            ctx = self._create_reconciliation_context(closing_required=True)
            ctx["competence"].requires_reconciliation_check = True
            self._create_posted_reconciliation_move(
                ctx,
                name="REC-CLOSE",
                amount=100.0,
                entry_type="debit",
            )

            with self.assertRaises(ValidationError):
                ctx["competence"].action_close()
