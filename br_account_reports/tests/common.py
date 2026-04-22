if __name__.startswith("odoo.addons."):
    from odoo.addons.br_account_core.tests.common import BrAccountCoreTestMixin

    class BrAccountReportsTestMixin(BrAccountCoreTestMixin):
        def _create_reports_context(self):
            calendar = self._create_calendar(code="CALRP")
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
            asset_root = self._create_account(
                account_plan,
                code="1",
                name="Ativo",
                account_type="asset",
                nature="debit",
                allow_posting=False,
            )
            asset_cash = self._create_account(
                account_plan,
                code="1.1",
                name="Caixa",
                account_type="asset",
                nature="debit",
                allow_posting=True,
                parent_id=asset_root,
            )
            asset_bank = self._create_account(
                account_plan,
                code="1.2",
                name="Banco",
                account_type="asset",
                nature="debit",
                allow_posting=True,
                parent_id=asset_root,
            )
            revenue = self._create_account(
                account_plan,
                code="3.1",
                name="Receita",
                account_type="revenue",
                nature="credit",
                allow_posting=True,
            )
            expense = self._create_account(
                account_plan,
                code="4.1",
                name="Despesa",
                account_type="expense",
                nature="debit",
                allow_posting=True,
            )

            cost_center_plan = self._create_cost_center_plan(
                code="CCR",
                date_start="2026-01-01",
                date_end="2026-12-31",
            )
            cost_center = self._create_cost_center(
                cost_center_plan,
                code="CC.RP",
                name="Centro Relatorio",
                allow_posting=True,
            )
            value_class = self._create_value_class(
                code="VCRP",
                name="Classe Relatorio",
            )
            item = self._create_item(code="ITRP", name="Item Relatorio")
            self._create_company_plan(account_plan, cost_center_plan)
            journal = self._create_journal(code="JRP", name="Diario Relatorio")

            return {
                "calendar": calendar,
                "period": period,
                "competence": competence,
                "account_plan": account_plan,
                "asset_root": asset_root,
                "asset_cash": asset_cash,
                "asset_bank": asset_bank,
                "revenue": revenue,
                "expense": expense,
                "cost_center": cost_center,
                "value_class": value_class,
                "item": item,
                "journal": journal,
            }

        def _create_posted_move(self, ctx, *, name, line_vals, date="2026-12-10"):
            move = self._create_move(
                ctx["competence"],
                ctx["journal"],
                name=name,
                date=date,
                line_vals=line_vals,
                is_automatic=False,
            )
            move.action_post()
            return move

        def _create_structure(self, ctx, *, code="DRE1", name="DRE", report_type="dre"):
            structure = self.env["br.account.report.structure"].create(
                {
                    "code": code,
                    "name": name,
                    "type": report_type,
                    "company_id": self.env.company.id,
                    "date_start": ctx["competence"].date_start,
                    "date_end": ctx["competence"].date_end,
                }
            )
            return structure

        def _add_structure_line(
            self,
            structure,
            *,
            code,
            name,
            line_type="mapping",
            sign="positive",
            parent=False,
            sequence=10,
            formula_expression=False,
        ):
            return self.env["br.account.report.line"].create(
                {
                    "structure_id": structure.id,
                    "code": code,
                    "name": name,
                    "parent_id": parent.id if parent else False,
                    "sequence": sequence,
                    "line_type": line_type,
                    "sign": sign,
                    "formula_expression": formula_expression,
                }
            )

        def _add_mapping(
            self,
            structure,
            ctx,
            report_line,
            account,
            **extra_vals,
        ):
            values = {
                "structure_id": structure.id,
                "report_line_id": report_line.id,
                "company_id": self.env.company.id,
                "account_plan_id": ctx["account_plan"].id,
                "account_id": account.id,
                "date_start": ctx["competence"].date_start,
                "date_end": ctx["competence"].date_end,
                "sign": "normal",
                "active": True,
            }
            values.update(self._serialize_vals(extra_vals))
            return self.env["br.account.report.mapping"].create(values)
