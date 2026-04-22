if __name__.startswith("odoo.addons."):
    from odoo.exceptions import ValidationError
    from odoo.tests.common import TransactionCase

    from .common import BrAccountCoreTestMixin

    class TestBrAccountCorePlans(BrAccountCoreTestMixin, TransactionCase):
        def test_create_account_plan_with_tree(self):
            plan = self._create_account_plan(code="PC2026")
            root = self._create_account(
                plan,
                code="1",
                name="Ativo",
                account_type="asset",
                nature="debit",
            )
            group = self._create_account(
                plan,
                code="1.1",
                name="Circulante",
                parent_id=root,
                account_type="asset",
                nature="debit",
            )
            leaf = self._create_account(
                plan,
                code="1.1.01",
                name="Caixa",
                parent_id=group,
                allow_posting=True,
                account_type="asset",
                nature="debit",
            )
            self.assertEqual(root.level, 1)
            self.assertEqual(group.level, 2)
            self.assertEqual(leaf.level, 3)
            self.assertEqual(leaf.company_id, self.env.company)

        def test_recalculate_account_path(self):
            plan = self._create_account_plan(code="PCPATH")
            root = self._create_account(
                plan,
                code="2",
                name="Passivo",
                account_type="liability",
                nature="credit",
            )
            first_branch = self._create_account(
                plan,
                code="2.1",
                name="Fornecedores",
                parent_id=root,
                account_type="liability",
                nature="credit",
            )
            second_branch = self._create_account(
                plan,
                code="2.2",
                name="Emprestimos",
                parent_id=root,
                account_type="liability",
                nature="credit",
            )
            leaf = self._create_account(
                plan,
                code="2.1.01",
                name="Fornecedor A",
                parent_id=first_branch,
                allow_posting=True,
                account_type="liability",
                nature="credit",
            )
            leaf.write({"parent_id": second_branch.id})
            path = self.env["br.account.account.path"].search(
                [
                    ("ancestor_account_id", "=", second_branch.id),
                    ("descendant_account_id", "=", leaf.id),
                ],
                limit=1,
            )
            old_path = self.env["br.account.account.path"].search_count(
                [
                    ("ancestor_account_id", "=", first_branch.id),
                    ("descendant_account_id", "=", leaf.id),
                ]
            )
            self.assertTrue(path)
            self.assertEqual(path.depth, 1)
            self.assertEqual(old_path, 0)

        def test_sum_descendants_via_path_without_recursion(self):
            calendar = self._create_calendar(code="ACC")
            period = self._create_period(
                calendar,
                code="2026-01",
                name="Janeiro/2026",
                date_start="2026-01-01",
                date_end="2026-01-31",
                sequence=10,
                month=1,
                quarter=1,
            )
            competence = self._create_competence(
                period,
                code="COMP-2026-01",
                name="Competencia Janeiro",
            )
            competence.action_open()

            account_plan = self._create_account_plan(code="PCSOMA")
            root = self._create_account(
                account_plan,
                code="3",
                name="Receitas",
                account_type="revenue",
                nature="credit",
            )
            leaf_a = self._create_account(
                account_plan,
                code="3.1",
                name="Receita A",
                parent_id=root,
                allow_posting=True,
                account_type="revenue",
                nature="credit",
                requires_cost_center=True,
            )
            leaf_b = self._create_account(
                account_plan,
                code="3.2",
                name="Receita B",
                parent_id=root,
                allow_posting=True,
                account_type="revenue",
                nature="credit",
                requires_cost_center=True,
            )
            offset_account = self._create_account(
                account_plan,
                code="9.9",
                name="Contrapartida",
                allow_posting=True,
                account_type="asset",
                nature="debit",
            )

            cost_center_plan = self._create_cost_center_plan(code="CCSOMA")
            center_root = self._create_cost_center(
                cost_center_plan,
                code="ADM",
                name="Administrativo",
            )
            center_leaf = self._create_cost_center(
                cost_center_plan,
                code="ADM.01",
                name="Administrativo Matriz",
                parent_id=center_root,
                allow_posting=True,
            )

            self._create_company_plan(account_plan, cost_center_plan)
            journal = self._create_journal(code="JSOMA")

            move_a = self._create_move(
                competence,
                journal,
                name="Receita A",
                line_vals=[
                    {
                        "sequence": 10,
                        "account_id": offset_account,
                        "debit": 100.0,
                        "credit": 0.0,
                    },
                    {
                        "sequence": 20,
                        "account_id": leaf_a,
                        "debit": 0.0,
                        "credit": 100.0,
                        "cost_center_id": center_leaf,
                    },
                ],
            )
            move_b = self._create_move(
                competence,
                journal,
                name="Receita B",
                line_vals=[
                    {
                        "sequence": 10,
                        "account_id": offset_account,
                        "debit": 250.0,
                        "credit": 0.0,
                    },
                    {
                        "sequence": 20,
                        "account_id": leaf_b,
                        "debit": 0.0,
                        "credit": 250.0,
                        "cost_center_id": center_leaf,
                    },
                ],
            )
            move_a.action_post()
            move_b.action_post()

            descendant_ids = self.env["br.account.account.path"].search(
                [
                    ("ancestor_account_id", "=", root.id),
                    ("depth", ">", 0),
                ]
            ).mapped("descendant_account_id").ids
            lines = self.env["br.account.move.line"].search([("account_id", "in", descendant_ids)])
            self.assertEqual(sum(lines.mapped("credit")), 350.0)

        def test_block_cycle_in_account_plan(self):
            plan = self._create_account_plan(code="PCCYCLE")
            root = self._create_account(
                plan,
                code="4",
                name="Despesas",
                account_type="expense",
                nature="debit",
            )
            child = self._create_account(
                plan,
                code="4.1",
                name="Operacional",
                parent_id=root,
                account_type="expense",
                nature="debit",
            )
            with self.assertRaises(ValidationError):
                root.write({"parent_id": child.id})

        def test_create_cost_center_plan_with_tree(self):
            plan = self._create_cost_center_plan(code="CC2026")
            root = self._create_cost_center(plan, code="OP", name="Operacoes")
            leaf = self._create_cost_center(
                plan,
                code="OP.01",
                name="Operacoes SP",
                parent_id=root,
                allow_posting=True,
            )
            path = self.env["br.account.cost.center.path"].search(
                [
                    ("ancestor_cost_center_id", "=", root.id),
                    ("descendant_cost_center_id", "=", leaf.id),
                ],
                limit=1,
            )
            self.assertEqual(root.level, 1)
            self.assertEqual(leaf.level, 2)
            self.assertTrue(path)

        def test_block_two_company_plans_on_same_date(self):
            account_plan_a = self._create_account_plan(
                code="PCA",
                date_start="2026-01-01",
                date_end="2026-12-31",
            )
            account_plan_b = self._create_account_plan(code="PCB", date_start="2027-01-01")
            cost_plan_a = self._create_cost_center_plan(
                code="CCA",
                date_start="2026-01-01",
                date_end="2026-12-31",
            )
            cost_plan_b = self._create_cost_center_plan(code="CCB", date_start="2027-01-01")
            self._create_company_plan(
                account_plan_a,
                cost_plan_a,
                date_start="2026-01-01",
                date_end="2026-12-31",
            )
            with self.assertRaises(ValidationError):
                self._create_company_plan(
                    account_plan_b,
                    cost_plan_b,
                    date_start="2026-06-01",
                    date_end="2026-12-31",
                )

        def test_validate_move_uses_effective_plan(self):
            calendar = self._create_calendar(code="ACC")
            period = self._create_period(
                calendar,
                code="2026-02",
                name="Fevereiro/2026",
                date_start="2026-02-01",
                date_end="2026-02-28",
                sequence=20,
                month=2,
                quarter=1,
            )
            competence = self._create_competence(
                period,
                code="COMP-2026-02",
                name="Competencia Fevereiro",
            )
            competence.action_open()

            valid_account_plan = self._create_account_plan(
                code="PCVAL",
                date_start="2026-01-01",
                date_end="2026-12-31",
            )
            invalid_account_plan = self._create_account_plan(
                code="PCALT",
                date_start="2027-01-01",
            )
            valid_cost_plan = self._create_cost_center_plan(
                code="CCVAL",
                date_start="2026-01-01",
                date_end="2026-12-31",
            )
            invalid_cost_plan = self._create_cost_center_plan(
                code="CCALT",
                date_start="2027-01-01",
            )

            valid_account = self._create_account(
                valid_account_plan,
                code="5.1",
                name="Despesa Valida",
                allow_posting=True,
                requires_cost_center=True,
            )
            offset_account = self._create_account(
                valid_account_plan,
                code="5.9",
                name="Contrapartida Valida",
                allow_posting=True,
                account_type="liability",
                nature="credit",
            )
            invalid_account = self._create_account(
                invalid_account_plan,
                code="5.2",
                name="Despesa Invalida",
                allow_posting=True,
                requires_cost_center=True,
            )
            valid_center = self._create_cost_center(
                valid_cost_plan,
                code="CC.01",
                name="Centro Valido",
                allow_posting=True,
            )
            invalid_center = self._create_cost_center(
                invalid_cost_plan,
                code="CC.02",
                name="Centro Invalido",
                allow_posting=True,
            )

            self._create_company_plan(valid_account_plan, valid_cost_plan)
            journal = self._create_journal(code="JVAL")

            with self.assertRaises(ValidationError):
                self._create_move(
                    competence,
                    journal,
                    name="Lancamento Invalido",
                    line_vals=[
                        {
                            "sequence": 10,
                            "account_id": invalid_account,
                            "debit": 90.0,
                            "credit": 0.0,
                            "cost_center_id": invalid_center,
                        },
                        {
                            "sequence": 20,
                            "account_id": offset_account,
                            "debit": 0.0,
                            "credit": 90.0,
                        },
                    ],
                )

            valid_move = self._create_move(
                competence,
                journal,
                name="Lancamento Valido",
                line_vals=[
                    {
                        "sequence": 10,
                        "account_id": valid_account,
                        "debit": 120.0,
                        "credit": 0.0,
                        "cost_center_id": valid_center,
                    },
                    {
                        "sequence": 20,
                        "account_id": offset_account,
                        "debit": 0.0,
                        "credit": 120.0,
                    },
                ],
            )
            valid_move.action_post()
            self.assertEqual(valid_move.state, "posted")
