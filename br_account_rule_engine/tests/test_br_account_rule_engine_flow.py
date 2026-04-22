if __name__.startswith("odoo.addons."):
    from odoo.exceptions import ValidationError
    from odoo.tests.common import TransactionCase

    from .common import BrAccountRuleEngineTestMixin

    class TestBrAccountRuleEngineFlow(BrAccountRuleEngineTestMixin, TransactionCase):
        def test_rule_valid_by_date_range(self):
            ctx = self._create_rule_engine_context()
            rule = self._create_rule(
                ctx,
                code="RULE-VALID",
                date_start="2026-01-01",
                date_end="2026-12-31",
            )
            origin = self._create_origin(movement_date="2026-11-10")

            selected = self.env["br.account.rule"].select_rule_for_origin(
                origin,
                module="finance",
                routine_type="manual",
                company=self.env.company,
            )

            self.assertEqual(selected, rule)

        def test_rule_switches_by_date(self):
            ctx = self._create_rule_engine_context()
            first_rule = self._create_rule(
                ctx,
                code="RULE-FIRST",
                date_start="2026-01-01",
                date_end="2026-11-15",
            )
            second_rule = self._create_rule(
                ctx,
                code="RULE-SECOND",
                date_start="2026-11-16",
                date_end="2026-12-31",
            )
            early_origin = self._create_origin(name="ORG-EARLY", movement_date="2026-11-10")
            late_origin = self._create_origin(name="ORG-LATE", movement_date="2026-11-20")

            self.assertEqual(
                self.env["br.account.rule"].select_rule_for_origin(
                    early_origin,
                    module="finance",
                    routine_type="manual",
                    company=self.env.company,
                ),
                first_rule,
            )
            self.assertEqual(
                self.env["br.account.rule"].select_rule_for_origin(
                    late_origin,
                    module="finance",
                    routine_type="manual",
                    company=self.env.company,
                ),
                second_rule,
            )

        def test_rule_conflict_is_detected(self):
            ctx = self._create_rule_engine_context()
            self._create_rule(ctx, code="RULE-CONFLICT-A")

            with self.assertRaises(ValidationError):
                self._create_rule(ctx, code="RULE-CONFLICT-B")

        def test_posting_run_processes_multiple_records(self):
            ctx = self._create_rule_engine_context()
            rule = self._create_rule(
                ctx,
                code="RULE-ANALYTIC",
                posting_mode="analytic",
            )
            origin_one = self._create_origin(name="ORG-001", gross_value=100.0)
            origin_two = self._create_origin(name="ORG-002", gross_value=250.0)
            posting_run = self._create_posting_run(ctx, name="RUN-ANALYTIC")

            posting_run.action_run()

            self.assertEqual(posting_run.state, "done")
            self.assertEqual(posting_run.total_records, 2)
            self.assertEqual(posting_run.processed_records, 2)
            self.assertEqual(posting_run.success_records, 2)
            self.assertEqual(posting_run.error_records, 0)
            self.assertEqual(
                self.env["br.account.move"].search_count(
                    [("account_posting_run_id", "=", posting_run.id)]
                ),
                2,
            )
            self.assertEqual(origin_one.accounting_state, "processed")
            self.assertEqual(origin_two.accounting_state, "processed")
            self.assertEqual(origin_one.account_rule_id, rule)

        def test_error_in_origin_generates_log(self):
            ctx = self._create_rule_engine_context(requires_cost_center=True)
            self._create_rule(
                ctx,
                code="RULE-COST",
                line_vals=[
                    {
                        "sequence": 10,
                        "entry_type": "debit",
                        "account_definition_type": "fixed",
                        "account_id": ctx["debit_account"],
                        "amount_source": "gross_value",
                        "cost_center_source": "cost_center_id",
                        "currency_policy": "company",
                        "rate_date_policy": "movement_date",
                    },
                    {
                        "sequence": 20,
                        "entry_type": "credit",
                        "account_definition_type": "fixed",
                        "account_id": ctx["credit_account"],
                        "amount_source": "gross_value",
                        "currency_policy": "company",
                        "rate_date_policy": "movement_date",
                    },
                ],
            )
            success_origin = self._create_origin(
                name="ORG-SUCCESS",
                gross_value=100.0,
                cost_center_id=ctx["cost_center"],
            )
            error_origin = self._create_origin(
                name="ORG-ERROR",
                gross_value=80.0,
            )
            posting_run = self._create_posting_run(ctx, name="RUN-ERROR")

            posting_run.action_run()

            self.assertEqual(posting_run.state, "done_with_errors")
            self.assertEqual(posting_run.success_records, 1)
            self.assertEqual(posting_run.error_records, 1)
            self.assertEqual(
                self.env["br.account.posting.log"].search_count(
                    [
                        ("posting_run_id", "=", posting_run.id),
                        ("status", "=", "error"),
                        ("origin_id", "=", error_origin.id),
                    ]
                ),
                1,
            )
            self.assertEqual(success_origin.accounting_state, "processed")
            self.assertEqual(error_origin.accounting_state, "error")

        def test_summary_posting_creates_single_move_for_multiple_origins(self):
            ctx = self._create_rule_engine_context()
            self._create_rule(
                ctx,
                code="RULE-SUM",
                posting_mode="summary",
            )
            origin_one = self._create_origin(name="ORG-SUM-1", gross_value=120.0)
            origin_two = self._create_origin(name="ORG-SUM-2", gross_value=180.0)
            posting_run = self._create_posting_run(ctx, name="RUN-SUM")

            posting_run.action_run()

            moves = self.env["br.account.move"].search(
                [("account_posting_run_id", "=", posting_run.id)]
            )
            self.assertEqual(len(moves), 1)
            self.assertEqual(origin_one.account_move_id, moves)
            self.assertEqual(origin_two.account_move_id, moves)
            self.assertEqual(moves.total_debit, 300.0)
            self.assertEqual(moves.total_credit, 300.0)

        def test_rule_preserves_foreign_currency(self):
            brl = self._set_company_currency("BRL")
            usd = self._get_currency("USD")
            ctx = self._create_rule_engine_context()
            self._create_rule(
                ctx,
                code="RULE-FX",
                line_vals=[
                    {
                        "sequence": 10,
                        "entry_type": "debit",
                        "account_definition_type": "fixed",
                        "account_id": ctx["debit_account"],
                        "amount_source": "gross_value",
                        "currency_policy": "origin",
                        "rate_date_policy": "movement_date",
                    },
                    {
                        "sequence": 20,
                        "entry_type": "credit",
                        "account_definition_type": "fixed",
                        "account_id": ctx["credit_account"],
                        "amount_source": "gross_value",
                        "currency_policy": "origin",
                        "rate_date_policy": "movement_date",
                    },
                ],
            )
            origin = self._create_origin(
                name="ORG-FX",
                gross_value=550.0,
                net_value=550.0,
                transaction_currency_id=usd,
                amount_currency=100.0,
                exchange_rate=5.5,
                exchange_rate_date="2026-11-10",
            )
            posting_run = self._create_posting_run(ctx, name="RUN-FX")

            posting_run.action_run()

            move = origin.account_move_id
            debit_line = move.line_ids.filtered(lambda line: line.debit > 0)
            credit_line = move.line_ids.filtered(lambda line: line.credit > 0)
            self.assertEqual(move.posting_currency_id, brl)
            self.assertEqual(debit_line.transaction_currency_id, usd)
            self.assertEqual(credit_line.transaction_currency_id, usd)
            self.assertEqual(debit_line.amount_currency, 100.0)
            self.assertEqual(credit_line.amount_currency, -100.0)
            self.assertEqual(debit_line.exchange_rate, 5.5)
            self.assertEqual(credit_line.exchange_rate, 5.5)
