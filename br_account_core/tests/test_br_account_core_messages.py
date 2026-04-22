if __name__.startswith("odoo.addons."):
    from odoo.exceptions import ValidationError
    from odoo.tests.common import TransactionCase

    from .common import BrAccountCoreTestMixin

    class TestBrAccountCoreMessages(BrAccountCoreTestMixin, TransactionCase):
        def _create_message_context(self):
            calendar = self._create_calendar(code="CALMSG")
            period = self._create_period(
                calendar,
                code="2026-09",
                name="Setembro/2026",
                date_start="2026-09-01",
                date_end="2026-09-30",
                sequence=90,
                month=9,
                quarter=3,
            )
            competence = self._create_competence(
                period,
                code="COMP-2026-09",
                name="Competencia Setembro",
            )
            competence.action_open()

            account_plan = self._create_account_plan(
                code="PMSG",
                date_start="2026-01-01",
                date_end="2026-12-31",
            )
            main_account = self._create_account(
                account_plan,
                code="7.1",
                name="Conta Mensagem",
                allow_posting=True,
                requires_cost_center=True,
            )
            offset_account = self._create_account(
                account_plan,
                code="7.9",
                name="Contrapartida Mensagem",
                allow_posting=True,
                account_type="liability",
                nature="credit",
            )

            cost_center_plan = self._create_cost_center_plan(
                code="CMSG",
                date_start="2026-01-01",
                date_end="2026-12-31",
            )
            cost_center = self._create_cost_center(
                cost_center_plan,
                code="CC.MSG",
                name="Centro Mensagem",
                allow_posting=True,
            )

            self._create_company_plan(account_plan, cost_center_plan)
            journal = self._create_journal(code="JMSG", name="Diario Mensagem")
            return {
                "competence": competence,
                "journal": journal,
                "main_account": main_account,
                "offset_account": offset_account,
                "cost_center": cost_center,
            }

        def _create_move_for_messages(self, *, move_template=False, line_template=False):
            ctx = self._create_message_context()
            move = self._create_move(
                ctx["competence"],
                ctx["journal"],
                name="MOV-MSG",
                message_template=move_template,
                line_vals=[
                    {
                        "sequence": 10,
                        "account_id": ctx["main_account"],
                        "debit": 100.0,
                        "credit": 0.0,
                        "cost_center_id": ctx["cost_center"],
                        "message_template_id": line_template,
                    },
                    {
                        "sequence": 20,
                        "account_id": ctx["offset_account"],
                        "debit": 0.0,
                        "credit": 100.0,
                    },
                ],
            )
            return move, ctx

        def test_render_template_with_simple_variables(self):
            move, _ctx = self._create_move_for_messages()
            template = self._create_message_template(
                code="TPLSIMPLE",
                template_text="Empresa {company_name} lancamento {move_name} em {posting_date}",
            )
            rendered = template.render_message(move=move)
            self.assertEqual(
                rendered,
                f"Empresa {move.company_id.name} lancamento {move.name} em {move.date}",
            )

        def test_block_template_with_unknown_variable(self):
            with self.assertRaises(ValidationError):
                self._create_message_template(
                    code="TPLUNKNOWN",
                    template_text="Mensagem {variavel_inexistente}",
                )

        def test_generate_move_with_final_history_saved(self):
            move_template = self._create_message_template(
                code="TPLMOVE",
                template_text="Lancamento {move_name} em {posting_date} no diario {journal_name}",
            )
            line_template = self._create_message_template(
                code="TPLLINE",
                template_text="Conta {account_code} valor {amount} centro {cost_center_name}",
            )
            move, ctx = self._create_move_for_messages(
                move_template=move_template,
                line_template=line_template,
            )
            move.action_post()
            self.assertEqual(
                move.history,
                f"Lancamento {move.name} em {move.date} no diario {move.journal_id.name}",
            )
            self.assertEqual(
                move.line_ids.sorted("sequence")[0].history,
                f"Conta {ctx['main_account'].code} valor 100.0 centro {ctx['cost_center'].name}",
            )

        def test_change_template_does_not_change_existing_move_history(self):
            move_template = self._create_message_template(
                code="TPLIMMUT",
                template_text="Historico original {move_name}",
            )
            move, _ctx = self._create_move_for_messages(move_template=move_template)
            move.action_post()
            original_history = move.history
            move_template.write({"template_text": "Historico alterado {move_name}"})
            self.assertEqual(move.history, original_history)

        def test_required_variable_without_value_raises_clear_error(self):
            self._create_message_variable(
                code="mandatory_partner_name",
                name="Parceiro Obrigatorio",
                source_type="account_move_line",
                source_path="line.partner_id.name",
                data_type="char",
                required=True,
            )
            line_template = self._create_message_template(
                code="TPLREQ",
                template_text="Parceiro {mandatory_partner_name}",
            )
            move, _ctx = self._create_move_for_messages(line_template=line_template)
            with self.assertRaisesRegex(ValidationError, "mandatory_partner_name"):
                move.action_post()
