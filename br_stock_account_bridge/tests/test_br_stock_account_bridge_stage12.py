if __name__.startswith("odoo.addons."):
    from odoo.tests.common import TransactionCase

    from .common import BrStockAccountBridgeTestMixin

    class TestBrStockAccountBridgeStage12(
        BrStockAccountBridgeTestMixin,
        TransactionCase,
    ):
        def test_stock_event_becomes_accounting_pending(self):
            ctx = self._create_stock_bridge_context()
            event = self._create_stock_event(ctx)

            self.assertEqual(event.accounting_state, "pending")
            self.assertFalse(event.account_move_id)
            self.assertFalse(event.account_rule_id)

        def test_stock_posting_run_processes_pending_event(self):
            ctx = self._create_stock_bridge_context()
            rule = self._create_stock_rule(ctx, stock_event_type="incoming")
            event = self._create_stock_event(
                ctx,
                stock_event_type="incoming",
                stock_cost=175.0,
            )
            posting_run = self._create_posting_run(ctx, module="stock")

            posting_run.action_run()

            event.invalidate_recordset()
            self.assertEqual(event.accounting_state, "processed")
            self.assertEqual(event.account_rule_id, rule)
            self.assertTrue(event.account_move_id)

        def test_stock_correct_rule_is_applied(self):
            ctx = self._create_stock_bridge_context()
            other_rule = self._create_stock_rule(ctx, stock_event_type="transfer")
            expected_rule = self._create_stock_rule(
                ctx,
                stock_event_type="loss",
                line_vals=self._stock_rule_lines(
                    ctx,
                    debit_account=ctx["alt_debit_account"],
                ),
            )
            event = self._create_stock_event(
                ctx,
                stock_event_type="loss",
                stock_cost=62.0,
            )
            posting_run = self._create_posting_run(ctx, module="stock")

            posting_run.action_run()

            event.invalidate_recordset()
            self.assertEqual(event.account_rule_id, expected_rule)
            self.assertNotEqual(event.account_rule_id, other_rule)
            self.assertEqual(
                event.account_move_id.line_ids.filtered(
                    lambda line: line.account_id == ctx["alt_debit_account"]
                ).debit,
                62.0,
            )

        def test_stock_error_is_stored_on_event(self):
            ctx = self._create_stock_bridge_context()
            self._create_stock_rule(ctx, stock_event_type="incoming")
            event = self._create_stock_event(ctx, stock_event_type="inventory")
            posting_run = self._create_posting_run(ctx, module="stock")

            posting_run.action_run()

            event.invalidate_recordset()
            self.assertEqual(event.accounting_state, "error")
            self.assertFalse(event.account_move_id)
            self.assertIn("Nenhuma regra", event.accounting_error_message)

        def test_stock_reprocessing_respects_existing_link(self):
            ctx = self._create_stock_bridge_context()
            self._create_stock_rule(ctx, stock_event_type="outgoing")
            event = self._create_stock_event(
                ctx,
                stock_event_type="outgoing",
                stock_cost=98.0,
            )
            first_run = self._create_posting_run(ctx, module="stock", name="RUN-STK-1")

            first_run.action_run()

            event.invalidate_recordset()
            move_count = self.env["br.account.move"].search_count(
                [
                    ("origin_model", "=", event._name),
                    ("origin_id", "=", event.id),
                ]
            )
            second_run = self._create_posting_run(ctx, module="stock", name="RUN-STK-2")
            second_run.action_run()

            self.assertEqual(second_run.total_records, 0)
            self.assertEqual(
                self.env["br.account.move"].search_count(
                    [
                        ("origin_model", "=", event._name),
                        ("origin_id", "=", event.id),
                    ]
                ),
                move_count,
            )

        def test_stock_summary_posting_preserves_composition(self):
            ctx = self._create_stock_bridge_context()
            self._create_stock_rule(
                ctx,
                stock_event_type="positive_adjustment",
                posting_mode="summary",
            )
            event_one = self._create_stock_event(
                ctx,
                name="Estoque 1",
                stock_event_type="positive_adjustment",
                stock_cost=65.0,
            )
            event_two = self._create_stock_event(
                ctx,
                name="Estoque 2",
                stock_event_type="positive_adjustment",
                stock_cost=35.0,
            )
            posting_run = self._create_posting_run(ctx, module="stock")

            posting_run.action_run()

            event_one.invalidate_recordset()
            event_two.invalidate_recordset()
            self.assertEqual(event_one.accounting_state, "processed")
            self.assertEqual(event_two.accounting_state, "processed")
            self.assertEqual(event_one.account_move_id, event_two.account_move_id)
            links = self.env["br.account.origin.link"].search(
                [
                    ("origin_model", "=", "br.stock.account.event"),
                    ("origin_id", "in", [event_one.id, event_two.id]),
                ]
            )
            self.assertEqual(len(links), 4)
            self.assertEqual(set(links.mapped("posting_mode")), {"summary"})
            self.assertEqual(len(links.mapped("account_move_id")), 1)
