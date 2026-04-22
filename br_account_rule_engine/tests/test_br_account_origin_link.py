if __name__.startswith("odoo.addons."):
    from odoo.tests.common import TransactionCase

    from .common import BrAccountRuleEngineTestMixin

    class TestBrAccountOriginLink(BrAccountRuleEngineTestMixin, TransactionCase):
        def test_analytic_posting_creates_origin_links(self):
            ctx = self._create_rule_engine_context()
            self._create_rule(
                ctx,
                code="RULE-LINK-AN",
                posting_mode="analytic",
            )
            origin = self._create_origin(name="ORG-LINK-AN", gross_value=140.0)
            posting_run = self._create_posting_run(ctx, name="RUN-LINK-AN")

            posting_run.action_run()

            move = origin.account_move_id
            links = self.env["br.account.origin.link"].search(
                [("account_move_id", "=", move.id)]
            )
            self.assertEqual(posting_run.state, "done")
            self.assertTrue(move)
            self.assertEqual(len(links), 2)
            self.assertEqual(set(links.mapped("origin_id")), {origin.id})
            self.assertEqual(set(links.mapped("posting_mode")), {"analytic"})

        def test_summary_posting_creates_links_for_all_origins(self):
            ctx = self._create_rule_engine_context()
            self._create_rule(
                ctx,
                code="RULE-LINK-SUM",
                posting_mode="summary",
            )
            origin_one = self._create_origin(name="ORG-LINK-SUM-1", gross_value=120.0)
            origin_two = self._create_origin(name="ORG-LINK-SUM-2", gross_value=180.0)
            posting_run = self._create_posting_run(ctx, name="RUN-LINK-SUM")

            posting_run.action_run()

            move = origin_one.account_move_id
            links = self.env["br.account.origin.link"].search(
                [("account_move_id", "=", move.id)]
            )
            self.assertEqual(move, origin_two.account_move_id)
            self.assertEqual(len(links), 4)
            self.assertEqual(set(links.mapped("origin_id")), {origin_one.id, origin_two.id})
            self.assertEqual(set(links.mapped("posting_mode")), {"summary"})

        def test_origin_link_totals_match_accounting_totals(self):
            ctx = self._create_rule_engine_context()
            self._create_rule(
                ctx,
                code="RULE-LINK-TOTAL",
                posting_mode="summary",
            )
            self._create_origin(name="ORG-LINK-TOTAL-1", gross_value=75.0)
            origin_two = self._create_origin(name="ORG-LINK-TOTAL-2", gross_value=225.0)
            posting_run = self._create_posting_run(ctx, name="RUN-LINK-TOTAL")

            posting_run.action_run()

            move = origin_two.account_move_id
            links = move.origin_link_ids
            self.assertEqual(sum(links.mapped("debit_amount")), move.total_debit)
            self.assertEqual(sum(links.mapped("credit_amount")), move.total_credit)

        def test_move_shows_origin_composition(self):
            ctx = self._create_rule_engine_context()
            self._create_rule(ctx, code="RULE-LINK-VIEW", posting_mode="summary")
            origin_one = self._create_origin(name="ORG-LINK-VIEW-1", gross_value=90.0)
            origin_two = self._create_origin(name="ORG-LINK-VIEW-2", gross_value=60.0)
            posting_run = self._create_posting_run(ctx, name="RUN-LINK-VIEW")

            posting_run.action_run()

            move = origin_one.account_move_id
            self.assertIn("origin_link_ids", move._fields)
            self.assertEqual(move.origin_link_count, 4)
            self.assertEqual(
                set(move.origin_link_ids.mapped("origin_id")),
                {origin_one.id, origin_two.id},
            )

        def test_origin_shows_account_move(self):
            ctx = self._create_rule_engine_context()
            self._create_rule(ctx, code="RULE-LINK-ORIGIN", posting_mode="analytic")
            origin = self._create_origin(name="ORG-LINK-ORIGIN", gross_value=155.0)
            posting_run = self._create_posting_run(ctx, name="RUN-LINK-ORIGIN")

            posting_run.action_run()

            self.assertTrue(origin.account_move_id)
            self.assertEqual(origin.accounting_state, "processed")
            self.assertEqual(
                self.env["br.account.origin.link"].search_count(
                    [
                        ("origin_model", "=", origin._name),
                        ("origin_id", "=", origin.id),
                        ("account_move_id", "=", origin.account_move_id.id),
                    ]
                ),
                2,
            )
