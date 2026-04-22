if __name__.startswith("odoo.addons."):
    from odoo.exceptions import ValidationError
    from odoo.tests.common import TransactionCase

    from .common import BrAccountReportsTestMixin

    class TestBrAccountReportsStage8(BrAccountReportsTestMixin, TransactionCase):
        def test_trial_balance_uses_path_for_synthetic_account(self):
            ctx = self._create_reports_context()
            self._create_posted_move(
                ctx,
                name="MOVE-TB-1",
                line_vals=[
                    {
                        "sequence": 10,
                        "account_id": ctx["asset_cash"],
                        "debit": 100.0,
                        "credit": 0.0,
                    },
                    {
                        "sequence": 20,
                        "account_id": ctx["revenue"],
                        "debit": 0.0,
                        "credit": 100.0,
                    },
                ],
            )
            self._create_posted_move(
                ctx,
                name="MOVE-TB-2",
                line_vals=[
                    {
                        "sequence": 10,
                        "account_id": ctx["asset_bank"],
                        "debit": 50.0,
                        "credit": 0.0,
                    },
                    {
                        "sequence": 20,
                        "account_id": ctx["revenue"],
                        "debit": 0.0,
                        "credit": 50.0,
                    },
                ],
            )

            wizard = self.env["br.account.trial.balance.wizard"].create(
                {
                    "company_id": self.env.company.id,
                    "competence_id": ctx["competence"].id,
                    "date_start": ctx["competence"].date_start,
                    "date_end": ctx["competence"].date_end,
                    "account_plan_id": ctx["account_plan"].id,
                    "include_without_movement": True,
                }
            )
            wizard.action_load_lines()

            root_line = wizard.line_ids.filtered(
                lambda line: line.account_id == ctx["asset_root"]
            )
            self.assertEqual(root_line.debit_total, 150.0)
            self.assertEqual(root_line.ending_balance, 150.0)

        def test_unmapped_account_appears_in_unmapped_line(self):
            ctx = self._create_reports_context()
            structure = self._create_structure(ctx, code="DRE-UNMAPPED")
            mapped_line = self._add_structure_line(
                structure,
                code="ASSET",
                name="Ativo",
                sequence=10,
            )
            unmapped_line = self._add_structure_line(
                structure,
                code="UNMAPPED",
                name="Nao Classificado",
                line_type="unmapped",
                sequence=999,
            )
            self._add_mapping(structure, ctx, mapped_line, ctx["asset_cash"])
            self._create_posted_move(
                ctx,
                name="MOVE-UNMAPPED",
                line_vals=[
                    {
                        "sequence": 10,
                        "account_id": ctx["asset_cash"],
                        "debit": 100.0,
                        "credit": 0.0,
                    },
                    {
                        "sequence": 20,
                        "account_id": ctx["revenue"],
                        "debit": 0.0,
                        "credit": 100.0,
                    },
                ],
            )

            result = structure.compute_statement_lines()
            result_by_code = {line["code"]: line for line in result}
            self.assertEqual(result_by_code["ASSET"]["amount"], 100.0)
            self.assertEqual(result_by_code["UNMAPPED"]["amount"], -100.0)
            self.assertEqual(unmapped_line.code, "UNMAPPED")

        def test_more_specific_mapping_wins_over_generic(self):
            ctx = self._create_reports_context()
            structure = self._create_structure(ctx, code="DRE-SPECIFIC")
            generic_line = self._add_structure_line(
                structure,
                code="GENERIC",
                name="Generico",
                sequence=10,
            )
            specific_line = self._add_structure_line(
                structure,
                code="SPECIFIC",
                name="Especifico",
                sequence=20,
            )
            self._add_structure_line(
                structure,
                code="UNMAPPED",
                name="Nao Classificado",
                line_type="unmapped",
                sequence=999,
            )
            self._add_mapping(structure, ctx, generic_line, ctx["expense"])
            self._add_mapping(
                structure,
                ctx,
                specific_line,
                ctx["expense"],
                value_class_id=ctx["value_class"],
            )
            self._add_mapping(structure, ctx, generic_line, ctx["asset_cash"])
            self._create_posted_move(
                ctx,
                name="MOVE-SPECIFIC",
                line_vals=[
                    {
                        "sequence": 10,
                        "account_id": ctx["expense"],
                        "debit": 80.0,
                        "credit": 0.0,
                        "value_class_id": ctx["value_class"],
                    },
                    {
                        "sequence": 20,
                        "account_id": ctx["asset_cash"],
                        "debit": 0.0,
                        "credit": 80.0,
                    },
                ],
            )

            result = structure.compute_statement_lines()
            result_by_code = {line["code"]: line for line in result}
            self.assertEqual(result_by_code["SPECIFIC"]["amount"], 80.0)
            self.assertEqual(result_by_code["GENERIC"]["amount"], -80.0)

        def test_structure_does_not_publish_with_conflict(self):
            ctx = self._create_reports_context()
            structure = self._create_structure(ctx, code="DRE-CONFLICT")
            target_line = self._add_structure_line(
                structure,
                code="TARGET",
                name="Destino",
                sequence=10,
            )
            self._add_structure_line(
                structure,
                code="UNMAPPED",
                name="Nao Classificado",
                line_type="unmapped",
                sequence=999,
            )
            self._add_mapping(structure, ctx, target_line, ctx["expense"])
            self._add_mapping(structure, ctx, target_line, ctx["expense"])

            validation = structure.action_validate_structure()

            self.assertEqual(validation.state, "error")
            self.assertGreater(validation.conflict_count, 0)
            with self.assertRaises(ValidationError):
                structure.action_publish()

        def test_changing_dre_does_not_change_account_plan(self):
            ctx = self._create_reports_context()
            structure = self._create_structure(ctx, code="DRE-EDIT")
            line = self._add_structure_line(
                structure,
                code="LINE1",
                name="Linha Original",
                sequence=10,
            )
            self._add_structure_line(
                structure,
                code="UNMAPPED",
                name="Nao Classificado",
                line_type="unmapped",
                sequence=999,
            )
            original_account_code = ctx["expense"].code
            original_account_name = ctx["expense"].name

            line.write({"name": "Linha Alterada", "code": "LINE2"})
            structure.write({"name": "DRE Alterada"})

            self.assertEqual(ctx["expense"].code, original_account_code)
            self.assertEqual(ctx["expense"].name, original_account_name)
