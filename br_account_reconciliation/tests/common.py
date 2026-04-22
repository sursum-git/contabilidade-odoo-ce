if __name__.startswith("odoo.addons."):
    from odoo.addons.br_account_core.tests.common import BrAccountCoreTestMixin

    class BrAccountReconciliationTestMixin(BrAccountCoreTestMixin):
        def _create_reconciliation_context(self, *, closing_required=False):
            calendar = self._create_calendar(code="CALRC")
            period = self._create_period(
                calendar,
                code="2026-12",
                name="Dezembro/2026",
                date_start="2026-12-01",
                date_end="2026-12-31",
                sequence=120,
                month=12,
                quarter=4,
            )
            competence = self._create_competence(
                period,
                code="COMP-2026-12",
                name="Competencia Dezembro",
            )
            competence.action_open()
            account_plan = self._create_account_plan(
                code="APR",
                date_start="2026-01-01",
                date_end="2026-12-31",
            )
            recon_account = self._create_account(
                account_plan,
                code="1.1.01",
                name="Conta Conciliavel",
                allow_posting=True,
                allow_reconciliation=True,
                reconciliation_required_for_closing=closing_required,
                account_type="asset",
                nature="debit",
            )
            counterpart_account = self._create_account(
                account_plan,
                code="2.1.01",
                name="Conta Contrapartida",
                allow_posting=True,
                account_type="liability",
                nature="credit",
            )
            cost_center_plan = self._create_cost_center_plan(
                code="CCR",
                date_start="2026-01-01",
                date_end="2026-12-31",
            )
            self._create_company_plan(account_plan, cost_center_plan)
            journal = self._create_journal(
                code="JRC",
                name="Diario de Conciliacao",
                type="bank",
                allow_reconciliation=True,
            )
            return {
                "calendar": calendar,
                "period": period,
                "competence": competence,
                "journal": journal,
                "recon_account": recon_account,
                "counterpart_account": counterpart_account,
            }

        def _create_posted_reconciliation_move(
            self,
            ctx,
            *,
            name,
            amount,
            entry_type="debit",
            date="2026-12-10",
        ):
            if entry_type == "debit":
                line_vals = [
                    {
                        "sequence": 10,
                        "date": date,
                        "account_id": ctx["recon_account"],
                        "debit": amount,
                        "credit": 0.0,
                    },
                    {
                        "sequence": 20,
                        "date": date,
                        "account_id": ctx["counterpart_account"],
                        "debit": 0.0,
                        "credit": amount,
                    },
                ]
            else:
                line_vals = [
                    {
                        "sequence": 10,
                        "date": date,
                        "account_id": ctx["counterpart_account"],
                        "debit": amount,
                        "credit": 0.0,
                    },
                    {
                        "sequence": 20,
                        "date": date,
                        "account_id": ctx["recon_account"],
                        "debit": 0.0,
                        "credit": amount,
                    },
                ]
            move = self._create_move(
                ctx["competence"],
                ctx["journal"],
                name=name,
                date=date,
                line_vals=line_vals,
            )
            move.action_post()
            return move

        def _create_reconciliation(
            self,
            ctx,
            *,
            code="REC-001",
            line_specs=None,
            reconciliation_type="manual",
        ):
            return self.env["br.account.reconciliation"].create(
                {
                    "code": code,
                    "name": "Conciliacao",
                    "company_id": self.env.company.id,
                    "type": reconciliation_type,
                    "date": "2026-12-15",
                    "competence_id": ctx["competence"].id,
                    "journal_id": ctx["journal"].id,
                    "account_id": ctx["recon_account"].id,
                    "line_ids": [
                        (
                            0,
                            0,
                            {
                                "move_line_id": line_spec["move_line"].id,
                                "selected": line_spec.get("selected", True),
                                "reconciled_amount": line_spec.get(
                                    "reconciled_amount",
                                    line_spec["move_line"].open_amount,
                                ),
                            },
                        )
                        for line_spec in (line_specs or [])
                    ],
                }
            )
