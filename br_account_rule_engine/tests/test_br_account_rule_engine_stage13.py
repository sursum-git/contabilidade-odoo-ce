if __name__.startswith("odoo.addons."):
    from odoo.tests.common import TransactionCase

    from .common import BrAccountRuleEngineTestMixin

    class TestBrAccountRuleEngineStage13(BrAccountRuleEngineTestMixin, TransactionCase):
        def test_posting_run_keeps_summary_and_detailed_logs(self):
            ctx = self._create_rule_engine_context()
            self._create_rule(ctx, code="RULE-STAGE13")
            origin_one = self._create_origin(name="ORG-STAGE13-1", gross_value=90.0)
            origin_two = self._create_origin(name="ORG-STAGE13-2", gross_value=10.0)
            posting_run = self._create_posting_run(ctx, name="RUN-STAGE13")

            posting_run.action_run()

            self.assertEqual(posting_run.state, "done")
            self.assertIn("Processados 2 de 2", posting_run.log)
            self.assertEqual(len(posting_run.log_ids), 2)
            self.assertEqual(set(posting_run.log_ids.mapped("status")), {"success"})
            self.assertEqual(
                set(posting_run.log_ids.mapped("origin_id")),
                {origin_one.id, origin_two.id},
            )

        def test_automatic_move_generated_by_rule_keeps_origin_reference(self):
            ctx = self._create_rule_engine_context()
            self._create_rule(ctx, code="RULE-ORIGIN-13")
            origin = self._create_origin(name="ORG-ORIGIN-13", gross_value=55.0)
            posting_run = self._create_posting_run(ctx, name="RUN-ORIGIN-13")

            posting_run.action_run()

            move = origin.account_move_id
            self.assertTrue(move.is_automatic)
            self.assertEqual(move.origin_model, origin._name)
            self.assertEqual(move.origin_id, origin.id)
            self.assertTrue(move.origin_link_ids)

        def test_recommended_indexes_exist_on_origin_link(self):
            self._assert_indexes_exist(
                "br_account_origin_link",
                {
                    "br_aol_origin_idx",
                    "br_aol_move_idx",
                    "br_aol_posting_run_idx",
                    "br_aol_rule_idx",
                },
            )
