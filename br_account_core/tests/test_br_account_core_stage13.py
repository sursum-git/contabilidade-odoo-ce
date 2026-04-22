if __name__.startswith("odoo.addons."):
    from odoo.exceptions import ValidationError
    from odoo.tests.common import TransactionCase

    from .common import BrAccountCoreTestMixin

    class TestBrAccountCoreStage13(BrAccountCoreTestMixin, TransactionCase):
        def _create_posted_move_fixture(self):
            calendar = self._create_calendar(code=self._next_code("br.account.calendar", "CAL13"))
            period = self._create_period(
                calendar,
                code=self._next_code("br.account.calendar.period", "2026-13-"),
                name="Periodo Etapa 13",
                date_start="2026-09-01",
                date_end="2026-09-30",
                sequence=130,
                month=9,
                quarter=3,
            )
            competence = self._create_competence(
                period,
                code=self._next_code("br.account.competence", "COMP13"),
                name="Competencia Etapa 13",
            )
            competence.action_open()

            account_plan = self._create_account_plan(
                code=self._next_code("br.account.account.plan", "AP13"),
                date_start="2026-01-01",
                date_end="2026-12-31",
            )
            main_account = self._create_account(
                account_plan,
                code=self._next_code("br.account.account", "A13D"),
                name="Conta Debito Etapa 13",
                allow_posting=True,
                requires_cost_center=True,
            )
            offset_account = self._create_account(
                account_plan,
                code=self._next_code("br.account.account", "A13C"),
                name="Conta Credito Etapa 13",
                allow_posting=True,
                account_type="liability",
                nature="credit",
            )

            cost_center_plan = self._create_cost_center_plan(
                code=self._next_code("br.account.cost.center.plan", "CCP13"),
                date_start="2026-01-01",
                date_end="2026-12-31",
            )
            cost_center = self._create_cost_center(
                cost_center_plan,
                code=self._next_code("br.account.cost.center", "CC13"),
                name="Centro Etapa 13",
                allow_posting=True,
            )
            self._create_company_plan(account_plan, cost_center_plan)
            journal = self._create_journal(code=self._next_code("br.account.journal", "J13"))
            move = self._create_move(
                competence,
                journal,
                name=self._next_code("br.account.move", "MOVE13"),
                line_vals=[
                    {
                        "sequence": 10,
                        "account_id": main_account,
                        "debit": 100.0,
                        "credit": 0.0,
                        "cost_center_id": cost_center,
                    },
                    {
                        "sequence": 20,
                        "account_id": offset_account,
                        "debit": 0.0,
                        "credit": 100.0,
                    },
                ],
            )
            move.action_post()
            return {
                "competence": competence,
                "account_plan": account_plan,
                "cost_center_plan": cost_center_plan,
                "main_account": main_account,
                "cost_center": cost_center,
                "move": move,
            }

        def test_close_competence_records_user_and_date(self):
            calendar = self._create_calendar(code=self._next_code("br.account.calendar", "CALC"))
            period = self._create_period(
                calendar,
                code=self._next_code("br.account.calendar.period", "2026-C-"),
                name="Periodo Fechamento",
                date_start="2026-10-01",
                date_end="2026-10-31",
                sequence=140,
                month=10,
                quarter=4,
            )
            competence = self._create_competence(
                period,
                code=self._next_code("br.account.competence", "COMPC"),
                name="Competencia Fechamento",
            )

            competence.action_open()
            competence.action_close()

            self.assertEqual(competence.state, "closed")
            self.assertFalse(competence.allow_posting)
            self.assertEqual(competence.closed_by, self.env.user)
            self.assertTrue(competence.closed_at)

        def test_posted_move_cannot_be_deleted(self):
            fixture = self._create_posted_move_fixture()

            with self.assertRaises(ValidationError):
                fixture["move"].unlink()

        def test_reverse_creates_new_move_without_removing_original(self):
            fixture = self._create_posted_move_fixture()
            move = fixture["move"]

            move.action_reverse()

            reversal_move = move.reversal_move_id
            self.assertTrue(reversal_move)
            self.assertEqual(move.state, "reversed")
            self.assertEqual(reversal_move.state, "posted")
            self.assertEqual(reversal_move.origin_model, "br.account.move")
            self.assertEqual(reversal_move.origin_id, move.id)
            self.assertEqual(reversal_move.total_debit, move.total_credit)
            self.assertEqual(reversal_move.total_credit, move.total_debit)
            self.assertEqual(
                self.env["br.account.move"].search_count([("id", "in", [move.id, reversal_move.id])]),
                2,
            )

        def test_block_deleting_used_account(self):
            fixture = self._create_posted_move_fixture()

            with self.assertRaises(ValidationError):
                fixture["main_account"].unlink()

        def test_block_deleting_used_cost_center(self):
            fixture = self._create_posted_move_fixture()

            with self.assertRaises(ValidationError):
                fixture["cost_center"].unlink()

        def test_block_deleting_used_plans(self):
            fixture = self._create_posted_move_fixture()

            with self.assertRaises(ValidationError):
                fixture["account_plan"].unlink()
            with self.assertRaises(ValidationError):
                fixture["cost_center_plan"].unlink()

        def test_recommended_indexes_exist_on_core_tables(self):
            self._assert_indexes_exist(
                "br_account_move_line",
                {
                    "br_aml_company_date_idx",
                    "br_aml_company_account_date_idx",
                    "br_aml_company_competence_idx",
                    "br_aml_account_center_idx",
                    "br_aml_item_value_class_idx",
                    "br_aml_source_document_idx",
                },
            )
            self._assert_indexes_exist(
                "br_account_account_path",
                {
                    "br_aap_plan_ancestor_idx",
                    "br_aap_plan_descendant_idx",
                },
            )
            self._assert_indexes_exist(
                "br_account_cost_center_path",
                {
                    "br_accp_plan_ancestor_idx",
                    "br_accp_plan_descendant_idx",
                },
            )

        def test_canonical_security_groups_exist(self):
            self.assertTrue(self.env.ref("br_account_core.group_br_account_user"))
            self.assertTrue(self.env.ref("br_account_core.group_br_account_manager"))
            self.assertTrue(self.env.ref("br_account_core.group_br_account_admin"))
