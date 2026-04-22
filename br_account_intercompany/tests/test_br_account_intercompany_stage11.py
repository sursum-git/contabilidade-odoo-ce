if __name__.startswith("odoo.addons."):
    from odoo.tests.common import TransactionCase

    from .common import BrAccountIntercompanyTestMixin

    class TestBrAccountIntercompanyStage11(
        BrAccountIntercompanyTestMixin,
        TransactionCase,
    ):
        def test_holding_allocates_expense_to_subsidiary(self):
            ctx = self._create_intercompany_context()
            transaction = self._create_transaction(
                ctx,
                code="IC-001",
                transaction_type="expense_allocation",
                amount=150.0,
            )

            transaction.action_process()

            self.assertEqual(transaction.state, "processed")
            self.assertEqual(transaction.source_move_id.company_id, ctx["holding"]["company"])
            self.assertEqual(
                transaction.target_move_id.company_id,
                ctx["subsidiary"]["company"],
            )
            self.assertEqual(
                transaction.source_move_id.line_ids.filtered(
                    lambda line: line.account_id == ctx["holding_receivable"]
                ).debit,
                150.0,
            )
            self.assertEqual(
                transaction.target_move_id.line_ids.filtered(
                    lambda line: line.account_id == ctx["subsidiary_payable"]
                ).credit,
                150.0,
            )

        def test_loan_between_companies(self):
            ctx = self._create_intercompany_context()
            transaction = self._create_transaction(
                ctx,
                code="IC-002",
                transaction_type="loan",
                amount=220.0,
            )

            transaction.action_process()

            self.assertEqual(transaction.state, "processed")
            self.assertEqual(
                transaction.source_move_id.line_ids.filtered(
                    lambda line: line.account_id == ctx["holding_cash"]
                ).credit,
                220.0,
            )
            self.assertEqual(
                transaction.target_move_id.line_ids.filtered(
                    lambda line: line.account_id == ctx["subsidiary_cash"]
                ).debit,
                220.0,
            )

        def test_failure_on_one_side_marks_transaction_as_error(self):
            ctx = self._create_intercompany_context()
            bad_target_account = self._create_account(
                ctx["subsidiary"]["account_plan"],
                code="9.9.9",
                name="Conta Invalida Destino",
                allow_posting=False,
                account_type="expense",
                nature="debit",
            )
            self.env["br.account.intercompany.rule"].create(
                {
                    "code": "IC-MAN",
                    "name": "Regra Manual Invalida",
                    "transaction_type": "manual",
                    "company_source_id": ctx["holding"]["company"].id,
                    "company_target_id": ctx["subsidiary"]["company"].id,
                    "date_start": "2026-01-01",
                    "date_end": "2026-12-31",
                    "source_journal_id": ctx["holding"]["journal"].id,
                    "target_journal_id": ctx["subsidiary"]["journal"].id,
                    "source_account_id": ctx["holding_expense_recovery"].id,
                    "target_account_id": bad_target_account.id,
                    "active": True,
                }
            )
            transaction = self._create_transaction(
                ctx,
                code="IC-003",
                transaction_type="manual",
                amount=175.0,
            )

            transaction.action_process()

            transaction.invalidate_recordset()
            self.assertEqual(transaction.state, "error")
            self.assertIn("[ERROR]", transaction.history)
            self.assertFalse(transaction.source_move_id)
            self.assertFalse(transaction.target_move_id)

        def test_reverse_reverts_both_sides(self):
            ctx = self._create_intercompany_context()
            transaction = self._create_transaction(
                ctx,
                code="IC-004",
                transaction_type="loan",
                amount=90.0,
            )
            transaction.action_process()

            transaction.action_reverse()

            self.assertEqual(transaction.state, "reversed")
            self.assertEqual(transaction.source_move_id.state, "reversed")
            self.assertEqual(transaction.target_move_id.state, "reversed")
            self.assertTrue(transaction.source_move_id.reversal_move_id)
            self.assertTrue(transaction.target_move_id.reversal_move_id)
            self.assertEqual(
                transaction.source_move_id.reversal_move_id.related_account_move_id,
                transaction.target_move_id.reversal_move_id,
            )
            self.assertEqual(
                transaction.target_move_id.reversal_move_id.related_account_move_id,
                transaction.source_move_id.reversal_move_id,
            )

        def test_each_move_points_to_the_other(self):
            ctx = self._create_intercompany_context()
            transaction = self._create_transaction(
                ctx,
                code="IC-005",
                transaction_type="expense_allocation",
                amount=130.0,
            )

            transaction.action_process()

            self.assertEqual(
                transaction.source_move_id.related_account_move_id,
                transaction.target_move_id,
            )
            self.assertEqual(
                transaction.target_move_id.related_account_move_id,
                transaction.source_move_id,
            )
            self.assertEqual(
                transaction.source_move_id.related_company_id,
                ctx["subsidiary"]["company"],
            )
            self.assertEqual(
                transaction.target_move_id.related_company_id,
                ctx["holding"]["company"],
            )
