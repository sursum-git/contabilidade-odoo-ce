if __name__.startswith("odoo.addons."):
    from odoo.tests.common import TransactionCase

    from .common import BrSaleAccountBridgeTestMixin

    class TestBrSaleAccountBridgeStage12(
        BrSaleAccountBridgeTestMixin,
        TransactionCase,
    ):
        def test_sale_event_becomes_accounting_pending(self):
            ctx = self._create_sale_bridge_context()
            event = self._create_sale_event(ctx)

            self.assertEqual(event.accounting_state, "pending")
            self.assertFalse(event.account_move_id)
            self.assertFalse(event.account_rule_id)

        def test_sale_posting_run_processes_pending_event(self):
            ctx = self._create_sale_bridge_context()
            rule = self._create_sale_rule(ctx, sale_event_type="goods_invoice")
            event = self._create_sale_event(
                ctx,
                sale_event_type="goods_invoice",
                gross_value=190.0,
                net_value=190.0,
            )
            posting_run = self._create_posting_run(ctx, module="sales")

            posting_run.action_run()

            event.invalidate_recordset()
            self.assertEqual(event.accounting_state, "processed")
            self.assertEqual(event.account_rule_id, rule)
            self.assertTrue(event.account_move_id)

        def test_sale_correct_rule_is_applied(self):
            ctx = self._create_sale_bridge_context()
            other_rule = self._create_sale_rule(ctx, sale_event_type="service_invoice")
            expected_rule = self._create_sale_rule(
                ctx,
                sale_event_type="freight",
                line_vals=self._sale_rule_lines(
                    ctx,
                    debit_account=ctx["alt_debit_account"],
                ),
            )
            event = self._create_sale_event(
                ctx,
                sale_event_type="freight",
                gross_value=60.0,
                net_value=60.0,
            )
            posting_run = self._create_posting_run(ctx, module="sales")

            posting_run.action_run()

            event.invalidate_recordset()
            self.assertEqual(event.account_rule_id, expected_rule)
            self.assertNotEqual(event.account_rule_id, other_rule)
            self.assertEqual(
                event.account_move_id.line_ids.filtered(
                    lambda line: line.account_id == ctx["alt_debit_account"]
                ).debit,
                60.0,
            )

        def test_sale_error_is_stored_on_event(self):
            ctx = self._create_sale_bridge_context()
            self._create_sale_rule(ctx, sale_event_type="goods_invoice")
            event = self._create_sale_event(ctx, sale_event_type="discount")
            posting_run = self._create_posting_run(ctx, module="sales")

            posting_run.action_run()

            event.invalidate_recordset()
            self.assertEqual(event.accounting_state, "error")
            self.assertFalse(event.account_move_id)
            self.assertIn("Nenhuma regra", event.accounting_error_message)

        def test_sale_reprocessing_respects_existing_link(self):
            ctx = self._create_sale_bridge_context()
            self._create_sale_rule(ctx, sale_event_type="return")
            event = self._create_sale_event(
                ctx,
                sale_event_type="return",
                gross_value=140.0,
                net_value=140.0,
            )
            first_run = self._create_posting_run(ctx, module="sales", name="RUN-SAL-1")

            first_run.action_run()

            event.invalidate_recordset()
            move_count = self.env["br.account.move"].search_count(
                [
                    ("origin_model", "=", event._name),
                    ("origin_id", "=", event.id),
                ]
            )
            second_run = self._create_posting_run(ctx, module="sales", name="RUN-SAL-2")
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

        def test_sale_summary_posting_preserves_composition(self):
            ctx = self._create_sale_bridge_context()
            self._create_sale_rule(
                ctx,
                sale_event_type="tax",
                posting_mode="summary",
            )
            event_one = self._create_sale_event(
                ctx,
                name="Venda 1",
                sale_event_type="tax",
                gross_value=75.0,
                net_value=75.0,
            )
            event_two = self._create_sale_event(
                ctx,
                name="Venda 2",
                sale_event_type="tax",
                gross_value=25.0,
                net_value=25.0,
            )
            posting_run = self._create_posting_run(ctx, module="sales")

            posting_run.action_run()

            event_one.invalidate_recordset()
            event_two.invalidate_recordset()
            self.assertEqual(event_one.accounting_state, "processed")
            self.assertEqual(event_two.accounting_state, "processed")
            self.assertEqual(event_one.account_move_id, event_two.account_move_id)
            links = self.env["br.account.origin.link"].search(
                [
                    ("origin_model", "=", "br.sale.account.event"),
                    ("origin_id", "in", [event_one.id, event_two.id]),
                ]
            )
            self.assertEqual(len(links), 4)
            self.assertEqual(set(links.mapped("posting_mode")), {"summary"})
            self.assertEqual(len(links.mapped("account_move_id")), 1)
