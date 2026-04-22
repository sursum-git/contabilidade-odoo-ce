if __name__.startswith("odoo.addons."):
    from odoo.exceptions import ValidationError
    from odoo.tests.common import TransactionCase

    from .common import BrAccountCoreTestMixin

    class TestBrAccountCoreMoves(BrAccountCoreTestMixin, TransactionCase):
        def _set_company_currency(self, code):
            currency = self._get_currency(code)
            self.env.company.write({"currency_id": currency.id})
            return currency

        def _create_move_context(
            self,
            *,
            requires_cost_center=False,
            requires_item=False,
            requires_value_class=False,
        ):
            calendar = self._create_calendar(code="ACC")
            period = self._create_period(
                calendar,
                code="2026-08",
                name="Agosto/2026",
                date_start="2026-08-01",
                date_end="2026-08-31",
                sequence=80,
                month=8,
                quarter=3,
            )
            competence = self._create_competence(
                period,
                code="COMP-2026-08",
                name="Competencia Agosto",
            )
            competence.action_open()

            account_plan = self._create_account_plan(
                code="PMOV",
                date_start="2026-01-01",
                date_end="2026-12-31",
            )
            main_account = self._create_account(
                account_plan,
                code="6.1",
                name="Conta Principal",
                allow_posting=True,
                requires_cost_center=requires_cost_center,
                requires_item=requires_item,
                requires_value_class=requires_value_class,
            )
            offset_account = self._create_account(
                account_plan,
                code="6.9",
                name="Contrapartida",
                allow_posting=True,
                account_type="liability",
                nature="credit",
            )

            cost_center_plan = self._create_cost_center_plan(
                code="CMOV",
                date_start="2026-01-01",
                date_end="2026-12-31",
            )
            cost_center = self._create_cost_center(
                cost_center_plan,
                code="CC.01",
                name="Centro Principal",
                allow_posting=True,
            )
            self._create_company_plan(account_plan, cost_center_plan)
            journal = self._create_journal(code="JMOV")

            values = {
                "competence": competence,
                "journal": journal,
                "main_account": main_account,
                "offset_account": offset_account,
                "cost_center": cost_center,
            }
            if requires_item:
                values["item"] = self._create_item(code="ITEM1")
            if requires_value_class:
                values["value_class"] = self._create_value_class(code="VC1")
            return values

        def test_manual_entry_in_brl(self):
            brl = self._set_company_currency("BRL")
            ctx = self._create_move_context(requires_cost_center=True)
            move = self._create_move(
                ctx["competence"],
                ctx["journal"],
                name="MOV-BRL",
                posting_currency=brl,
                line_vals=[
                    {
                        "sequence": 10,
                        "account_id": ctx["main_account"],
                        "debit": 100.0,
                        "credit": 0.0,
                        "cost_center_id": ctx["cost_center"],
                    },
                    {
                        "sequence": 20,
                        "account_id": ctx["offset_account"],
                        "debit": 0.0,
                        "credit": 100.0,
                    },
                ],
            )
            move.action_post()
            self.assertEqual(move.state, "posted")
            self.assertEqual(move.total_debit, 100.0)
            self.assertEqual(move.posting_currency_id, brl)

        def test_entry_in_usd_converted_to_brl(self):
            brl = self._set_company_currency("BRL")
            usd = self._get_currency("USD")
            ctx = self._create_move_context(requires_cost_center=True)
            rate_type = self._create_exchange_rate_type(code="COMERCIAL", name="Comercial")
            self._create_exchange_rate(
                currency_id=usd,
                rate_type_id=rate_type,
                date="2026-08-01",
                rate=5.5,
            )
            move = self._create_move(
                ctx["competence"],
                ctx["journal"],
                name="MOV-USD",
                posting_currency=brl,
                transaction_currency=usd,
                exchange_rate_date="2026-08-01",
                exchange_rate_type=rate_type,
                line_vals=[
                    {
                        "sequence": 10,
                        "account_id": ctx["main_account"],
                        "debit": 550.0,
                        "credit": 0.0,
                        "cost_center_id": ctx["cost_center"],
                        "transaction_currency_id": usd,
                        "amount_currency": 100.0,
                    },
                    {
                        "sequence": 20,
                        "account_id": ctx["offset_account"],
                        "debit": 0.0,
                        "credit": 550.0,
                        "transaction_currency_id": usd,
                        "amount_currency": -100.0,
                    },
                ],
            )
            move.action_post()
            self.assertEqual(move.state, "posted")
            self.assertEqual(move.line_ids[0].exchange_rate, 5.5)
            self.assertEqual(move.posting_currency_id, brl)

        def test_block_line_with_debit_and_credit_simultaneously(self):
            ctx = self._create_move_context()
            with self.assertRaises(ValidationError):
                self._create_move(
                    ctx["competence"],
                    ctx["journal"],
                    name="MOV-INVALIDO-LINHA",
                    line_vals=[
                        {
                            "sequence": 10,
                            "account_id": ctx["main_account"],
                            "debit": 10.0,
                            "credit": 10.0,
                        },
                        {
                            "sequence": 20,
                            "account_id": ctx["offset_account"],
                            "debit": 0.0,
                            "credit": 20.0,
                        },
                    ],
                )

        def test_block_synthetic_account(self):
            ctx = self._create_move_context(requires_cost_center=True)
            synthetic_account = self._create_account(
                ctx["main_account"].plan_id,
                code="6.0",
                name="Conta Sintetica",
                allow_posting=False,
            )
            self._create_account(
                ctx["main_account"].plan_id,
                code="6.0.1",
                name="Filha",
                parent_id=synthetic_account,
                allow_posting=True,
            )
            with self.assertRaises(ValidationError):
                self._create_move(
                    ctx["competence"],
                    ctx["journal"],
                    name="MOV-SINTETICA",
                    line_vals=[
                        {
                            "sequence": 10,
                            "account_id": synthetic_account,
                            "debit": 50.0,
                            "credit": 0.0,
                            "cost_center_id": ctx["cost_center"],
                        },
                        {
                            "sequence": 20,
                            "account_id": ctx["offset_account"],
                            "debit": 0.0,
                            "credit": 50.0,
                        },
                    ],
                )

        def test_block_cost_center_outside_effective_plan(self):
            ctx = self._create_move_context(requires_cost_center=True)
            invalid_cost_plan = self._create_cost_center_plan(
                code="CFUT",
                date_start="2027-01-01",
            )
            invalid_center = self._create_cost_center(
                invalid_cost_plan,
                code="CC.FUT",
                name="Centro Futuro",
                allow_posting=True,
            )
            with self.assertRaises(ValidationError):
                self._create_move(
                    ctx["competence"],
                    ctx["journal"],
                    name="MOV-CC-INVALIDO",
                    line_vals=[
                        {
                            "sequence": 10,
                            "account_id": ctx["main_account"],
                            "debit": 80.0,
                            "credit": 0.0,
                            "cost_center_id": invalid_center,
                        },
                        {
                            "sequence": 20,
                            "account_id": ctx["offset_account"],
                            "debit": 0.0,
                            "credit": 80.0,
                        },
                    ],
                )

        def test_validate_required_dimensions_by_account(self):
            ctx = self._create_move_context(
                requires_cost_center=True,
                requires_item=True,
                requires_value_class=True,
            )
            with self.assertRaises(ValidationError):
                self._create_move(
                    ctx["competence"],
                    ctx["journal"],
                    name="MOV-DIMENSOES",
                    line_vals=[
                        {
                            "sequence": 10,
                            "account_id": ctx["main_account"],
                            "debit": 60.0,
                            "credit": 0.0,
                            "cost_center_id": ctx["cost_center"],
                        },
                        {
                            "sequence": 20,
                            "account_id": ctx["offset_account"],
                            "debit": 0.0,
                            "credit": 60.0,
                        },
                    ],
                )

        def test_validate_total_debit_equals_total_credit(self):
            ctx = self._create_move_context(requires_cost_center=True)
            move = self._create_move(
                ctx["competence"],
                ctx["journal"],
                name="MOV-DESBAL",
                line_vals=[
                    {
                        "sequence": 10,
                        "account_id": ctx["main_account"],
                        "debit": 100.0,
                        "credit": 0.0,
                        "cost_center_id": ctx["cost_center"],
                    },
                    {
                        "sequence": 20,
                        "account_id": ctx["offset_account"],
                        "debit": 0.0,
                        "credit": 90.0,
                    },
                ],
            )
            with self.assertRaises(ValidationError):
                move.action_post()
