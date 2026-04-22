if __name__.startswith("odoo.addons."):
    from odoo.addons.br_account_rule_engine.tests.common import BrAccountRuleEngineTestMixin

    class BrAccountAllocationTestMixin(BrAccountRuleEngineTestMixin):
        def _create_allocation_context(self):
            ctx = self._create_rule_engine_context()
            source_account = self._create_account(
                ctx["debit_account"].plan_id,
                code="6.1",
                name="Despesa Rateavel",
                allow_posting=True,
                account_type="expense",
                nature="debit",
            )
            counterpart_account = self._create_account(
                ctx["credit_account"].plan_id,
                code="2.1",
                name="Passivo Operacional",
                allow_posting=True,
                account_type="liability",
                nature="credit",
            )
            source_cost_center = self._create_cost_center(
                ctx["cost_center"].plan_id,
                code="CC.ORI",
                name="Centro Origem",
                allow_posting=True,
            )
            target_cost_center_a = self._create_cost_center(
                ctx["cost_center"].plan_id,
                code="CC.A",
                name="Centro A",
                allow_posting=True,
            )
            target_cost_center_b = self._create_cost_center(
                ctx["cost_center"].plan_id,
                code="CC.B",
                name="Centro B",
                allow_posting=True,
            )
            return {
                **ctx,
                "source_account": source_account,
                "counterpart_account": counterpart_account,
                "source_cost_center": source_cost_center,
                "target_cost_center_a": target_cost_center_a,
                "target_cost_center_b": target_cost_center_b,
            }

        def _create_percent_matrix(self, ctx, *, code="MALLOC", percentages=(60.0, 40.0)):
            return self.env["br.account.allocation.matrix"].create(
                {
                    "code": code,
                    "name": "Matriz Percentual",
                    "company_id": self.env.company.id,
                    "date_start": "2026-01-01",
                    "date_end": "2026-12-31",
                    "allocation_basis_type": "fixed_percent",
                    "line_ids": [
                        (
                            0,
                            0,
                            {
                                "sequence": 10,
                                "target_cost_center_id": ctx["target_cost_center_a"].id,
                                "percentage": percentages[0],
                            },
                        ),
                        (
                            0,
                            0,
                            {
                                "sequence": 20,
                                "target_cost_center_id": ctx["target_cost_center_b"].id,
                                "percentage": percentages[1],
                            },
                        ),
                    ],
                }
            )

        def _create_allocation_rule(
            self,
            ctx,
            *,
            matrix,
            code="ALLOC-RULE",
            frequency="monthly",
            posting_mode="analytic",
            reverse_source=True,
        ):
            return self.env["br.account.allocation.rule"].create(
                {
                    "code": code,
                    "name": "Regra de Rateio",
                    "company_id": self.env.company.id,
                    "date_start": "2026-01-01",
                    "date_end": "2026-12-31",
                    "frequency": frequency,
                    "source_account_ids": [(6, 0, [ctx["source_account"].id])],
                    "source_cost_center_ids": [(6, 0, [ctx["source_cost_center"].id])],
                    "matrix_id": matrix.id,
                    "posting_mode": posting_mode,
                    "reverse_source": reverse_source,
                    "active": True,
                }
            )

        def _create_posted_source_move(self, ctx, *, name, amount, date="2026-11-10"):
            move = self._create_move(
                ctx["competence"],
                ctx["journal"],
                name=name,
                date=date,
                line_vals=[
                    {
                        "sequence": 10,
                        "date": date,
                        "account_id": ctx["source_account"],
                        "debit": amount,
                        "credit": 0.0,
                        "cost_center_id": ctx["source_cost_center"],
                    },
                    {
                        "sequence": 20,
                        "date": date,
                        "account_id": ctx["counterpart_account"],
                        "debit": 0.0,
                        "credit": amount,
                    },
                ],
            )
            move.action_post()
            return move
