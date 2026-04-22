if __name__.startswith("odoo.addons."):
    from odoo.exceptions import ValidationError
    from odoo.tests.common import TransactionCase

    from .common import BrAccountCoreTestMixin

    class TestBrAccountCoreTemporal(BrAccountCoreTestMixin, TransactionCase):
        def _create_postable_move(self, competence, *, adjustment=False):
            account_plan = self.env["br.account.account.plan"].search(
                [
                    ("company_id", "=", competence.company_id.id),
                    ("code", "=", f"APT{competence.code}"),
                ],
                limit=1,
            ) or self._create_account_plan(
                code=f"APT{competence.code}",
                date_start="2026-01-01",
                date_end="2026-12-31",
            )
            main_account = self.env["br.account.account"].search(
                [
                    ("plan_id", "=", account_plan.id),
                    ("code", "=", f"{competence.code}.D"),
                ],
                limit=1,
            ) or self._create_account(
                account_plan,
                code=f"{competence.code}.D",
                name="Conta Principal",
                allow_posting=True,
                requires_cost_center=True,
            )
            offset_account = self.env["br.account.account"].search(
                [
                    ("plan_id", "=", account_plan.id),
                    ("code", "=", f"{competence.code}.C"),
                ],
                limit=1,
            ) or self._create_account(
                account_plan,
                code=f"{competence.code}.C",
                name="Conta Contrapartida",
                allow_posting=True,
                account_type="liability",
                nature="credit",
            )
            cost_center_plan = self.env["br.account.cost.center.plan"].search(
                [
                    ("company_id", "=", competence.company_id.id),
                    ("code", "=", f"CCT{competence.code}"),
                ],
                limit=1,
            ) or self._create_cost_center_plan(
                code=f"CCT{competence.code}",
                date_start="2026-01-01",
                date_end="2026-12-31",
            )
            cost_center = self.env["br.account.cost.center"].search(
                [
                    ("plan_id", "=", cost_center_plan.id),
                    ("code", "=", f"CC{competence.code}"),
                ],
                limit=1,
            ) or self._create_cost_center(
                cost_center_plan,
                code=f"CC{competence.code}",
                name="Centro",
                allow_posting=True,
            )
            company_plan = self.env["br.account.company.plan"].search(
                [
                    ("company_id", "=", competence.company_id.id),
                    ("account_plan_id", "=", account_plan.id),
                    ("cost_center_plan_id", "=", cost_center_plan.id),
                    ("date_start", "=", "2026-01-01"),
                    ("date_end", "=", "2026-12-31"),
                ],
                limit=1,
            )
            if not company_plan:
                self._create_company_plan(
                    account_plan,
                    cost_center_plan,
                    date_start="2026-01-01",
                    date_end="2026-12-31",
                )
            journal = self.env["br.account.journal"].search(
                [
                    ("company_id", "=", competence.company_id.id),
                    ("code", "=", f"J{competence.code}"),
                ],
                limit=1,
            ) or self._create_journal(code=f"J{competence.code}")
            return self._create_move(
                competence,
                journal,
                name=f"MOVE-{competence.code}-{'ADJ' if adjustment else 'REG'}",
                is_adjustment_entry=adjustment,
                line_vals=[
                    {
                        "sequence": 10,
                        "account_id": main_account,
                        "debit": 100.0,
                        "credit": 0.0,
                        "cost_center_id": cost_center,
                    },
                    {
                        "sequence": 20,
                        "account_id": offset_account,
                        "debit": 0.0,
                        "credit": 100.0,
                    },
                ],
            )

        def test_create_monthly_calendar_without_overlap(self):
            calendar = self._create_calendar(code="ACC")
            january = self._create_period(
                calendar,
                code="2026-01",
                name="Janeiro/2026",
                date_start="2026-01-01",
                date_end="2026-01-31",
                sequence=10,
                month=1,
                quarter=1,
            )
            february = self._create_period(
                calendar,
                code="2026-02",
                name="Fevereiro/2026",
                date_start="2026-02-01",
                date_end="2026-02-28",
                sequence=20,
                month=2,
                quarter=1,
            )
            self.assertEqual(january.calendar_id, calendar)
            self.assertEqual(february.calendar_id, calendar)

        def test_block_overlapping_period_creation(self):
            calendar = self._create_calendar(code="ACC")
            self._create_period(
                calendar,
                code="2026-01",
                name="Janeiro/2026",
                date_start="2026-01-01",
                date_end="2026-01-31",
                sequence=10,
                month=1,
                quarter=1,
            )
            with self.assertRaises(ValidationError):
                self._create_period(
                    calendar,
                    code="2026-01A",
                    name="Ajuste Janeiro/2026",
                    date_start="2026-01-15",
                    date_end="2026-02-05",
                    sequence=15,
                    quarter=1,
                    is_adjustment=False,
                )

        def test_create_company_competence_for_period(self):
            calendar = self._create_calendar(code="ACC")
            period = self._create_period(
                calendar,
                code="2026-03",
                name="Marco/2026",
                date_start="2026-03-01",
                date_end="2026-03-31",
                sequence=30,
                month=3,
                quarter=1,
            )
            competence = self._create_competence(
                period,
                code="EMP01-2026-03",
                name="Competencia Marco",
            )
            self.assertEqual(competence.company_id, self.env.company)
            self.assertEqual(competence.calendar_id, calendar)
            self.assertEqual(str(competence.date_start), "2026-03-01")
            self.assertEqual(str(competence.date_end), "2026-03-31")

        def test_block_duplicate_competence(self):
            calendar = self._create_calendar(code="ACC")
            period = self._create_period(
                calendar,
                code="2026-04",
                name="Abril/2026",
                date_start="2026-04-01",
                date_end="2026-04-30",
                sequence=40,
                month=4,
                quarter=2,
            )
            self._create_competence(period, code="EMP01-2026-04", name="Competencia Abril")
            with self.assertRaises(ValidationError):
                self._create_competence(
                    period,
                    code="EMP01-2026-04-B",
                    name="Competencia Abril Duplicada",
                )

        def test_block_posting_in_closed_competence(self):
            calendar = self._create_calendar(code="ACC")
            period = self._create_period(
                calendar,
                code="2026-05",
                name="Maio/2026",
                date_start="2026-05-01",
                date_end="2026-05-31",
                sequence=50,
                month=5,
                quarter=2,
            )
            competence = self._create_competence(
                period,
                code="EMP01-2026-05",
                name="Competencia Maio",
            )
            competence.action_open()
            competence.action_close()
            move = self._create_postable_move(competence)
            with self.assertRaises(ValidationError):
                move.action_post()

        def test_allow_posting_in_open_competence(self):
            calendar = self._create_calendar(code="ACC")
            period = self._create_period(
                calendar,
                code="2026-06",
                name="Junho/2026",
                date_start="2026-06-01",
                date_end="2026-06-30",
                sequence=60,
                month=6,
                quarter=2,
            )
            competence = self._create_competence(
                period,
                code="EMP01-2026-06",
                name="Competencia Junho",
            )
            competence.action_open()
            move = self._create_postable_move(competence)
            move.action_post()
            self.assertEqual(move.state, "posted")

        def test_control_adjustment_posting_in_conciliation(self):
            calendar = self._create_calendar(code="ACC")
            period = self._create_period(
                calendar,
                code="2026-07",
                name="Julho/2026",
                date_start="2026-07-01",
                date_end="2026-07-31",
                sequence=70,
                month=7,
                quarter=3,
            )
            competence = self._create_competence(
                period,
                code="EMP01-2026-07",
                name="Competencia Julho",
            )
            competence.action_open()
            competence.action_start_conciliation()

            regular_move = self._create_postable_move(competence, adjustment=False)
            with self.assertRaises(ValidationError):
                regular_move.action_post()

            adjustment_move = self._create_postable_move(competence, adjustment=True)
            adjustment_move.action_post()
            self.assertEqual(adjustment_move.state, "posted")
