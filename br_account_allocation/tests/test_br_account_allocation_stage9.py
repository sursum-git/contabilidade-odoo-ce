if __name__.startswith("odoo.addons."):
    from odoo.exceptions import ValidationError
    from odoo.tests.common import TransactionCase

    from .common import BrAccountAllocationTestMixin

    class TestBrAccountAllocationStage9(BrAccountAllocationTestMixin, TransactionCase):
        def test_matrix_percentage_closes_100(self):
            ctx = self._create_allocation_context()
            matrix = self._create_percent_matrix(ctx, percentages=(60.0, 40.0))

            self.assertEqual(matrix.total_percentage, 100.0)

        def test_matrix_percentage_different_from_100_is_blocked(self):
            ctx = self._create_allocation_context()

            with self.assertRaises(ValidationError):
                self._create_percent_matrix(ctx, percentages=(70.0, 20.0))

        def test_apply_monthly_allocation(self):
            ctx = self._create_allocation_context()
            matrix = self._create_percent_matrix(ctx)
            rule = self._create_allocation_rule(
                ctx,
                matrix=matrix,
                posting_mode="summary",
                frequency="monthly",
            )
            self._create_posted_source_move(ctx, name="SRC-001", amount=100.0, date="2026-11-10")
            self._create_posted_source_move(ctx, name="SRC-002", amount=50.0, date="2026-11-18")

            moves = rule.apply_for_period("2026-11-01", "2026-11-30")

            self.assertEqual(len(moves), 1)
            self.assertEqual(moves.date, ctx["competence"].date_end)
            self.assertEqual(moves.total_debit, 150.0)
            self.assertEqual(moves.total_credit, 150.0)

        def test_allocation_tracks_matrix_and_line(self):
            ctx = self._create_allocation_context()
            matrix = self._create_percent_matrix(ctx)
            rule = self._create_allocation_rule(
                ctx,
                matrix=matrix,
                posting_mode="analytic",
                frequency="manual",
            )
            source_move = self._create_posted_source_move(
                ctx,
                name="SRC-TRACE",
                amount=100.0,
            )

            moves = rule.apply_for_period("2026-11-01", "2026-11-30")

            self.assertEqual(len(moves), 1)
            move = moves
            target_lines = move.line_ids.filtered("allocation_matrix_line_id")
            self.assertEqual(move.allocation_rule_id, rule)
            self.assertEqual(move.allocation_matrix_id, matrix)
            self.assertEqual(
                set(target_lines.mapped("allocation_matrix_line_id").ids),
                set(matrix.line_ids.ids),
            )
            self.assertTrue(
                self.env["br.account.origin.link"].search_count(
                    [
                        ("account_move_id", "=", move.id),
                        ("origin_line_id", "=", source_move.line_ids.filtered(lambda line: line.debit > 0).id),
                    ]
                )
            )

        def test_allocation_generates_balanced_move(self):
            ctx = self._create_allocation_context()
            matrix = self._create_percent_matrix(ctx)
            rule = self._create_allocation_rule(
                ctx,
                matrix=matrix,
                posting_mode="analytic",
            )
            self._create_posted_source_move(ctx, name="SRC-BAL", amount=100.0)

            move = rule.apply_for_period("2026-11-01", "2026-11-30")

            self.assertEqual(len(move), 1)
            self.assertTrue(move.is_balanced)
            self.assertEqual(move.total_debit, move.total_credit)
