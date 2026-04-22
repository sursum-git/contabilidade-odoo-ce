if __name__.startswith("odoo.addons."):
    from odoo.exceptions import ValidationError
    from odoo.tests.common import TransactionCase

    from .common import BrAccountCoreTestMixin

    class TestBrAccountCoreMatrix(BrAccountCoreTestMixin, TransactionCase):
        def _create_matrix_context(self, *, requires_cost_center=False):
            calendar = self._create_calendar(code="CALMAT")
            period = self._create_period(
                calendar,
                code="2026-10",
                name="Outubro/2026",
                date_start="2026-10-01",
                date_end="2026-10-31",
                sequence=100,
                month=10,
                quarter=4,
            )
            competence = self._create_competence(
                period,
                code="COMP-2026-10",
                name="Competencia Outubro",
            )
            competence.action_open()

            account_plan = self._create_account_plan(
                code="PMAT",
                date_start="2026-01-01",
                date_end="2026-12-31",
            )
            main_account = self._create_account(
                account_plan,
                code="8.1",
                name="Conta Matriz",
                allow_posting=True,
                requires_cost_center=requires_cost_center,
            )
            offset_account = self._create_account(
                account_plan,
                code="8.9",
                name="Contrapartida Matriz",
                allow_posting=True,
                account_type="liability",
                nature="credit",
            )

            cost_center_plan = self._create_cost_center_plan(
                code="CMAT",
                date_start="2026-01-01",
                date_end="2026-12-31",
            )
            center_x = self._create_cost_center(
                cost_center_plan,
                code="CC.X",
                name="Centro X",
                allow_posting=True,
            )
            center_y = self._create_cost_center(
                cost_center_plan,
                code="CC.Y",
                name="Centro Y",
                allow_posting=True,
            )

            self._create_company_plan(account_plan, cost_center_plan)
            journal = self._create_journal(code="JMAT", name="Diario Matriz")
            return {
                "competence": competence,
                "journal": journal,
                "account_plan": account_plan,
                "main_account": main_account,
                "offset_account": offset_account,
                "cost_center_plan": cost_center_plan,
                "center_x": center_x,
                "center_y": center_y,
            }

        def _create_matrix_move(self, ctx, *, name, cost_center=False, date="2026-10-10"):
            line_vals = [
                {
                    "sequence": 10,
                    "account_id": ctx["main_account"],
                    "debit": 100.0,
                    "credit": 0.0,
                },
                {
                    "sequence": 20,
                    "account_id": ctx["offset_account"],
                    "debit": 0.0,
                    "credit": 100.0,
                },
            ]
            if cost_center:
                line_vals[0]["cost_center_id"] = cost_center
            return self._create_move(
                ctx["competence"],
                ctx["journal"],
                name=name,
                date=date,
                line_vals=line_vals,
            )

        def test_account_that_requires_center_blocks_line_without_center(self):
            ctx = self._create_matrix_context(requires_cost_center=True)
            with self.assertRaisesRegex(ValidationError, "centro de custo"):
                self._create_matrix_move(
                    ctx,
                    name="MOV-MAT-REQ-ACCOUNT",
                    cost_center=False,
                )

        def test_matrix_allows_account_and_cost_center(self):
            ctx = self._create_matrix_context()
            self._create_account_cost_center_matrix(
                ctx["main_account"],
                ctx["center_x"],
                allowed=True,
                required=True,
                date_start="2026-10-01",
            )
            move = self._create_matrix_move(
                ctx,
                name="MOV-MAT-ALLOW",
                cost_center=ctx["center_x"],
            )
            move.action_post()
            self.assertEqual(move.state, "posted")

        def test_matrix_blocks_account_and_cost_center(self):
            ctx = self._create_matrix_context()
            self._create_account_cost_center_matrix(
                ctx["main_account"],
                ctx["center_x"],
                allowed=True,
                date_start="2026-10-01",
            )
            with self.assertRaisesRegex(ValidationError, "na vigencia ativa"):
                self._create_matrix_move(
                    ctx,
                    name="MOV-MAT-BLOCK",
                    cost_center=ctx["center_y"],
                )

        def test_account_and_center_from_different_plans_block(self):
            ctx = self._create_matrix_context()
            other_cost_center_plan = self._create_cost_center_plan(
                code="CMAT2",
                date_start="2027-01-01",
                date_end=False,
            )
            invalid_center = self._create_cost_center(
                other_cost_center_plan,
                code="CC.OUT",
                name="Centro Outro Plano",
                allow_posting=True,
            )
            with self.assertRaisesRegex(ValidationError, "plano vigente"):
                self._create_matrix_move(
                    ctx,
                    name="MOV-MAT-PLAN",
                    cost_center=invalid_center,
                )

        def test_matrix_validity_is_respected(self):
            ctx = self._create_matrix_context()
            self._create_account_cost_center_matrix(
                ctx["main_account"],
                ctx["center_x"],
                allowed=True,
                date_start="2026-10-01",
                date_end="2026-10-15",
            )
            self._create_account_cost_center_matrix(
                ctx["main_account"],
                ctx["center_y"],
                allowed=True,
                date_start="2026-10-16",
            )

            early_move = self._create_matrix_move(
                ctx,
                name="MOV-MAT-EARLY",
                cost_center=ctx["center_x"],
                date="2026-10-10",
            )
            early_move.action_post()
            self.assertEqual(early_move.state, "posted")

            late_move = self._create_matrix_move(
                ctx,
                name="MOV-MAT-LATE",
                cost_center=ctx["center_y"],
                date="2026-10-20",
            )
            late_move.action_post()
            self.assertEqual(late_move.state, "posted")

            with self.assertRaisesRegex(ValidationError, "na vigencia ativa"):
                self._create_matrix_move(
                    ctx,
                    name="MOV-MAT-LATE-INVALID",
                    cost_center=ctx["center_x"],
                    date="2026-10-20",
                )

        def test_matrix_required_blocks_line_without_center(self):
            ctx = self._create_matrix_context()
            self._create_account_cost_center_matrix(
                ctx["main_account"],
                ctx["center_x"],
                allowed=True,
                required=True,
                date_start="2026-10-01",
            )
            with self.assertRaisesRegex(ValidationError, "matriz da conta exige centro"):
                self._create_matrix_move(
                    ctx,
                    name="MOV-MAT-REQ-MATRIX",
                    cost_center=False,
                )
