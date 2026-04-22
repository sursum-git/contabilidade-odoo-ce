if __name__.startswith("odoo.addons."):
    from odoo.addons.br_account_core.tests.common import BrAccountCoreTestMixin

    class BrAccountRuleEngineTestMixin(BrAccountCoreTestMixin):
        def _set_company_currency(self, code):
            currency = self._get_currency(code)
            self.env.company.write({"currency_id": currency.id})
            return currency

        def _create_rule_engine_context(
            self,
            *,
            requires_cost_center=False,
        ):
            calendar = self._create_calendar(code="CALRE")
            period = self._create_period(
                calendar,
                code="2026-11",
                name="Novembro/2026",
                date_start="2026-11-01",
                date_end="2026-11-30",
                sequence=110,
                month=11,
                quarter=4,
            )
            competence = self._create_competence(
                period,
                code="COMP-2026-11",
                name="Competencia Novembro",
            )
            competence.action_open()

            account_plan = self._create_account_plan(
                code="PRE",
                date_start="2026-01-01",
                date_end="2026-12-31",
            )
            debit_account = self._create_account(
                account_plan,
                code="9.1",
                name="Conta Debito Regra",
                allow_posting=True,
                requires_cost_center=requires_cost_center,
            )
            credit_account = self._create_account(
                account_plan,
                code="9.9",
                name="Conta Credito Regra",
                allow_posting=True,
                account_type="liability",
                nature="credit",
            )

            cost_center_plan = self._create_cost_center_plan(
                code="CRE",
                date_start="2026-01-01",
                date_end="2026-12-31",
            )
            cost_center = self._create_cost_center(
                cost_center_plan,
                code="CC.RE",
                name="Centro Regra",
                allow_posting=True,
            )
            self._create_company_plan(account_plan, cost_center_plan)
            journal = self._create_journal(
                code="JRE",
                name="Diario Regra",
                type="general",
            )
            return {
                "competence": competence,
                "calendar": calendar,
                "period": period,
                "journal": journal,
                "debit_account": debit_account,
                "credit_account": credit_account,
                "cost_center": cost_center,
            }

        def _create_rule(
            self,
            ctx,
            *,
            code=False,
            name=False,
            module="finance",
            routine_type="manual",
            posting_mode="analytic",
            date_start="2026-01-01",
            date_end=False,
            priority=10,
            origin_model="br.account.rule.engine.sample.origin",
            line_vals=False,
            **extra_vals,
        ):
            if not line_vals:
                line_vals = [
                    {
                        "sequence": 10,
                        "entry_type": "debit",
                        "account_definition_type": "fixed",
                        "account_id": ctx["debit_account"],
                        "amount_source": "gross_value",
                        "currency_policy": "company",
                        "rate_date_policy": "movement_date",
                    },
                    {
                        "sequence": 20,
                        "entry_type": "credit",
                        "account_definition_type": "fixed",
                        "account_id": ctx["credit_account"],
                        "amount_source": "gross_value",
                        "currency_policy": "company",
                        "rate_date_policy": "movement_date",
                    },
                ]
            values = {
                "code": code or self._next_code("br.account.rule", "RULE"),
                "name": name or "Regra Contabil",
                "company_id": self.env.company,
                "module": module,
                "origin_model": origin_model,
                "date_start": date_start,
                "date_end": date_end,
                "priority": priority,
                "routine_type": routine_type,
                "posting_mode": posting_mode,
                "journal_id": ctx["journal"],
                "line_ids": [
                    (0, 0, self._serialize_vals(line_vals_item))
                    for line_vals_item in line_vals
                ],
            }
            values.update(extra_vals)
            return self.env["br.account.rule"].create(self._serialize_vals(values))

        def _create_posting_run(
            self,
            ctx,
            *,
            name="RUN-RE",
            module="finance",
            routine_type="manual",
            date_start="2026-11-01",
            date_end="2026-11-30",
            competence=False,
        ):
            return self.env["br.account.posting.run"].create(
                {
                    "name": name,
                    "company_id": self.env.company.id,
                    "module": module,
                    "routine_type": routine_type,
                    "date_start": date_start,
                    "date_end": date_end,
                    "competence_id": (competence or ctx["competence"]).id,
                    "calendar_id": ctx["calendar"].id,
                    "calendar_period_id": ctx["period"].id,
                    "user_id": self.env.user.id,
                }
            )

        def _create_origin(self, **extra_vals):
            values = {
                "name": extra_vals.pop("name", self._next_code("br.account.rule.engine.sample.origin", "ORG")),
                "company_id": extra_vals.pop("company_id", self.env.company),
                "movement_date": extra_vals.pop("movement_date", "2026-11-10"),
                "document_date": extra_vals.pop("document_date", "2026-11-10"),
                "accounting_state": extra_vals.pop("accounting_state", "pending"),
                "gross_value": extra_vals.pop("gross_value", 100.0),
                "net_value": extra_vals.pop("net_value", 100.0),
                "discount_value": extra_vals.pop("discount_value", 0.0),
                "interest_value": extra_vals.pop("interest_value", 0.0),
                "penalty_value": extra_vals.pop("penalty_value", 0.0),
                "tax_value": extra_vals.pop("tax_value", 0.0),
                "stock_cost": extra_vals.pop("stock_cost", 0.0),
                "transaction_currency_id": extra_vals.pop("transaction_currency_id", False),
                "amount_currency": extra_vals.pop("amount_currency", 0.0),
                "exchange_rate": extra_vals.pop("exchange_rate", 0.0),
                "exchange_rate_date": extra_vals.pop("exchange_rate_date", False),
                "account_id": extra_vals.pop("account_id", False),
                "counterpart_account_id": extra_vals.pop("counterpart_account_id", False),
                "cost_center_id": extra_vals.pop("cost_center_id", False),
                "item_id": extra_vals.pop("item_id", False),
                "value_class_id": extra_vals.pop("value_class_id", False),
            }
            values.update(extra_vals)
            return self.env["br.account.rule.engine.sample.origin"].sudo().create(
                self._serialize_vals(values)
            )
