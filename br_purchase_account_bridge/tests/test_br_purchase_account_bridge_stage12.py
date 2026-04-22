if __name__.startswith("odoo.addons."):
    from odoo.tests.common import TransactionCase

    from .common import BrPurchaseAccountBridgeTestMixin

    class TestBrPurchaseAccountBridgeStage12(
        BrPurchaseAccountBridgeTestMixin,
        TransactionCase,
    ):
        def test_purchase_event_becomes_accounting_pending(self):
            ctx = self._create_purchase_bridge_context()
            event = self._create_purchase_event(ctx)

            self.assertEqual(event.accounting_state, "pending")
            self.assertFalse(event.account_move_id)
            self.assertFalse(event.account_rule_id)

        def test_purchase_posting_run_processes_pending_event(self):
            ctx = self._create_purchase_bridge_context()
            rule = self._create_purchase_rule(ctx, purchase_event_type="goods_purchase")
            event = self._create_purchase_event(
                ctx,
                purchase_event_type="goods_purchase",
                gross_value=260.0,
                net_value=260.0,
            )
            posting_run = self._create_posting_run(ctx, module="purchase")

            posting_run.action_run()

            event.invalidate_recordset()
            self.assertEqual(event.accounting_state, "processed")
            self.assertEqual(event.account_rule_id, rule)
            self.assertTrue(event.account_move_id)

        def test_purchase_correct_rule_is_applied(self):
            ctx = self._create_purchase_bridge_context()
            other_rule = self._create_purchase_rule(ctx, purchase_event_type="asset_purchase")
            expected_rule = self._create_purchase_rule(
                ctx,
                purchase_event_type="purchase_freight",
                line_vals=self._purchase_rule_lines(
                    ctx,
                    debit_account=ctx["alt_debit_account"],
                ),
            )
            event = self._create_purchase_event(
                ctx,
                purchase_event_type="purchase_freight",
                gross_value=45.0,
                net_value=45.0,
            )
            posting_run = self._create_posting_run(ctx, module="purchase")

            posting_run.action_run()

            event.invalidate_recordset()
            self.assertEqual(event.account_rule_id, expected_rule)
            self.assertNotEqual(event.account_rule_id, other_rule)
            self.assertEqual(
                event.account_move_id.line_ids.filtered(
                    lambda line: line.account_id == ctx["alt_debit_account"]
                ).debit,
                45.0,
            )

        def test_purchase_error_is_stored_on_event(self):
            ctx = self._create_purchase_bridge_context()
            self._create_purchase_rule(ctx, purchase_event_type="goods_purchase")
            event = self._create_purchase_event(ctx, purchase_event_type="service_purchase")
            posting_run = self._create_posting_run(ctx, module="purchase")

            posting_run.action_run()

            event.invalidate_recordset()
            self.assertEqual(event.accounting_state, "error")
            self.assertFalse(event.account_move_id)
            self.assertIn("Nenhuma regra", event.accounting_error_message)

        def test_purchase_reprocessing_respects_existing_link(self):
            ctx = self._create_purchase_bridge_context()
            self._create_purchase_rule(ctx, purchase_event_type="ancillary_expense")
            event = self._create_purchase_event(
                ctx,
                purchase_event_type="ancillary_expense",
                gross_value=88.0,
                net_value=88.0,
            )
            first_run = self._create_posting_run(ctx, module="purchase", name="RUN-PUR-1")

            first_run.action_run()

            event.invalidate_recordset()
            move_count = self.env["br.account.move"].search_count(
                [
                    ("origin_model", "=", event._name),
                    ("origin_id", "=", event.id),
                ]
            )
            second_run = self._create_posting_run(ctx, module="purchase", name="RUN-PUR-2")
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

        def test_purchase_summary_posting_preserves_composition(self):
            ctx = self._create_purchase_bridge_context()
            self._create_purchase_rule(
                ctx,
                purchase_event_type="consumption_purchase",
                posting_mode="summary",
            )
            event_one = self._create_purchase_event(
                ctx,
                name="Compra 1",
                purchase_event_type="consumption_purchase",
                gross_value=90.0,
                net_value=90.0,
            )
            event_two = self._create_purchase_event(
                ctx,
                name="Compra 2",
                purchase_event_type="consumption_purchase",
                gross_value=10.0,
                net_value=10.0,
            )
            posting_run = self._create_posting_run(ctx, module="purchase")

            posting_run.action_run()

            event_one.invalidate_recordset()
            event_two.invalidate_recordset()
            self.assertEqual(event_one.accounting_state, "processed")
            self.assertEqual(event_two.accounting_state, "processed")
            self.assertEqual(event_one.account_move_id, event_two.account_move_id)
            links = self.env["br.account.origin.link"].search(
                [
                    ("origin_model", "=", "br.purchase.account.event"),
                    ("origin_id", "in", [event_one.id, event_two.id]),
                ]
            )
            self.assertEqual(len(links), 4)
            self.assertEqual(set(links.mapped("posting_mode")), {"summary"})
            self.assertEqual(len(links.mapped("account_move_id")), 1)
