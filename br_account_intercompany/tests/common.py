if __name__.startswith("odoo.addons."):
    from odoo.addons.br_account_rule_engine.tests.common import BrAccountRuleEngineTestMixin

    class BrAccountIntercompanyTestMixin(BrAccountRuleEngineTestMixin):
        def _create_company(self, *, name):
            currency = self._get_currency("BRL")
            return self.env["res.company"].create(
                {
                    "name": name,
                    "currency_id": currency.id,
                }
            )

        def _create_company_context(self, company, *, prefix, period_code):
            calendar = self._create_calendar(
                code=f"CAL{prefix}",
                name=f"Calendario {prefix}",
                company_id=company,
            )
            period = self._create_period(
                calendar,
                code=period_code,
                name=f"Periodo {prefix}",
                date_start="2026-11-01",
                date_end="2026-11-30",
                sequence=110,
                month=11,
                quarter=4,
            )
            competence = self.env["br.account.competence"].create(
                {
                    "company_id": company.id,
                    "calendar_period_id": period.id,
                    "code": f"COMP-{prefix}",
                    "name": f"Competencia {prefix}",
                }
            )
            competence.action_open()

            account_plan = self._create_account_plan(
                code=f"AP{prefix}",
                name=f"Plano {prefix}",
                company_id=company,
                date_start="2026-01-01",
                date_end="2026-12-31",
            )
            cost_center_plan = self._create_cost_center_plan(
                code=f"CP{prefix}",
                name=f"Plano CC {prefix}",
                company_id=company,
                date_start="2026-01-01",
                date_end="2026-12-31",
            )
            self.env["br.account.company.plan"].create(
                {
                    "company_id": company.id,
                    "account_plan_id": account_plan.id,
                    "cost_center_plan_id": cost_center_plan.id,
                    "date_start": "2026-01-01",
                    "date_end": "2026-12-31",
                }
            )
            journal = self._create_journal(
                code=f"J{prefix}",
                name=f"Diario {prefix}",
                company_id=company,
                type="general",
            )
            return {
                "company": company,
                "calendar": calendar,
                "period": period,
                "competence": competence,
                "account_plan": account_plan,
                "cost_center_plan": cost_center_plan,
                "journal": journal,
            }

        def _create_intercompany_context(self):
            holding = self._create_company(name="Holding SA")
            subsidiary = self._create_company(name="Controlada Ltda")
            holding_ctx = self._create_company_context(
                holding,
                prefix="HLD",
                period_code="2026-11-HLD",
            )
            subsidiary_ctx = self._create_company_context(
                subsidiary,
                prefix="SUB",
                period_code="2026-11-SUB",
            )

            holding_receivable = self._create_account(
                holding_ctx["account_plan"],
                code="1.1.8",
                name="Intercompany a Receber HLD",
                allow_posting=True,
                account_type="asset",
                nature="debit",
                allow_reconciliation=True,
            )
            holding_payable = self._create_account(
                holding_ctx["account_plan"],
                code="2.1.8",
                name="Intercompany a Pagar HLD",
                allow_posting=True,
                account_type="liability",
                nature="credit",
                allow_reconciliation=True,
            )
            subsidiary_receivable = self._create_account(
                subsidiary_ctx["account_plan"],
                code="1.1.8",
                name="Intercompany a Receber SUB",
                allow_posting=True,
                account_type="asset",
                nature="debit",
                allow_reconciliation=True,
            )
            subsidiary_payable = self._create_account(
                subsidiary_ctx["account_plan"],
                code="2.1.8",
                name="Intercompany a Pagar SUB",
                allow_posting=True,
                account_type="liability",
                nature="credit",
                allow_reconciliation=True,
            )

            holding_expense_recovery = self._create_account(
                holding_ctx["account_plan"],
                code="7.1",
                name="Recuperacao de Despesa HLD",
                allow_posting=True,
                account_type="revenue",
                nature="credit",
            )
            subsidiary_expense = self._create_account(
                subsidiary_ctx["account_plan"],
                code="6.1",
                name="Despesa Compartilhada SUB",
                allow_posting=True,
                account_type="expense",
                nature="debit",
            )
            holding_cash = self._create_account(
                holding_ctx["account_plan"],
                code="1.1.1",
                name="Caixa HLD",
                allow_posting=True,
                account_type="asset",
                nature="debit",
            )
            subsidiary_cash = self._create_account(
                subsidiary_ctx["account_plan"],
                code="1.1.1",
                name="Caixa SUB",
                allow_posting=True,
                account_type="asset",
                nature="debit",
            )

            source_profile = self.env["br.account.intercompany.profile"].create(
                {
                    "company_id": holding.id,
                    "related_company_id": subsidiary.id,
                    "receivable_account_id": holding_receivable.id,
                    "payable_account_id": holding_payable.id,
                    "default_journal_id": holding_ctx["journal"].id,
                    "date_start": "2026-01-01",
                    "date_end": "2026-12-31",
                    "active": True,
                }
            )
            target_profile = self.env["br.account.intercompany.profile"].create(
                {
                    "company_id": subsidiary.id,
                    "related_company_id": holding.id,
                    "receivable_account_id": subsidiary_receivable.id,
                    "payable_account_id": subsidiary_payable.id,
                    "default_journal_id": subsidiary_ctx["journal"].id,
                    "date_start": "2026-01-01",
                    "date_end": "2026-12-31",
                    "active": True,
                }
            )

            expense_rule = self.env["br.account.intercompany.rule"].create(
                {
                    "code": "IC-EXP",
                    "name": "Rateio de Despesa",
                    "transaction_type": "expense_allocation",
                    "company_source_id": holding.id,
                    "company_target_id": subsidiary.id,
                    "date_start": "2026-01-01",
                    "date_end": "2026-12-31",
                    "source_journal_id": holding_ctx["journal"].id,
                    "target_journal_id": subsidiary_ctx["journal"].id,
                    "source_account_id": holding_expense_recovery.id,
                    "target_account_id": subsidiary_expense.id,
                    "active": True,
                }
            )
            loan_rule = self.env["br.account.intercompany.rule"].create(
                {
                    "code": "IC-LOAN",
                    "name": "Mutuo Intercompany",
                    "transaction_type": "loan",
                    "company_source_id": holding.id,
                    "company_target_id": subsidiary.id,
                    "date_start": "2026-01-01",
                    "date_end": "2026-12-31",
                    "source_journal_id": holding_ctx["journal"].id,
                    "target_journal_id": subsidiary_ctx["journal"].id,
                    "source_account_id": holding_cash.id,
                    "target_account_id": subsidiary_cash.id,
                    "active": True,
                }
            )

            return {
                "holding": holding_ctx,
                "subsidiary": subsidiary_ctx,
                "source_profile": source_profile,
                "target_profile": target_profile,
                "expense_rule": expense_rule,
                "loan_rule": loan_rule,
                "holding_receivable": holding_receivable,
                "holding_payable": holding_payable,
                "subsidiary_receivable": subsidiary_receivable,
                "subsidiary_payable": subsidiary_payable,
                "holding_expense_recovery": holding_expense_recovery,
                "subsidiary_expense": subsidiary_expense,
                "holding_cash": holding_cash,
                "subsidiary_cash": subsidiary_cash,
            }

        def _create_transaction(
            self,
            ctx,
            *,
            code,
            transaction_type,
            amount=100.0,
            history=False,
        ):
            return self.env["br.account.intercompany.transaction"].create(
                {
                    "code": code,
                    "name": f"Transacao {code}",
                    "company_source_id": ctx["holding"]["company"].id,
                    "company_target_id": ctx["subsidiary"]["company"].id,
                    "transaction_type": transaction_type,
                    "date": "2026-11-15",
                    "competence_date": "2026-11-15",
                    "amount": amount,
                    "currency_id": self._get_currency("BRL").id,
                    "history": history or f"Historico {code}",
                }
            )
