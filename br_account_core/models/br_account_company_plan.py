from datetime import date as dt_date

from odoo import api, fields, models
from odoo.exceptions import ValidationError


def _date_ranges_overlap(start_a, end_a, start_b, end_b):
    end_a = end_a or dt_date.max
    end_b = end_b or dt_date.max
    return start_a <= end_b and start_b <= end_a


class BrAccountCompanyPlan(models.Model):
    _name = "br.account.company.plan"
    _description = "Plano Contabil da Empresa BR"
    _order = "date_start desc, id desc"

    MSG_OVERLAPPING_COMPANY_PLAN = (
        "Nao e permitido sobrepor vigencia de planos para a mesma empresa."
    )
    MSG_INVALID_DATES = "A vigencia inicial deve ser menor ou igual a vigencia final."
    MSG_ACCOUNT_PLAN_COMPANY = (
        "O plano de contas deve ser global ou pertencer a mesma empresa."
    )
    MSG_COST_CENTER_PLAN_COMPANY = (
        "O plano de centro de custo deve ser global ou pertencer a mesma empresa."
    )

    company_id = fields.Many2one(
        "res.company",
        string="Empresa",
        required=True,
        default=lambda self: self.env.company,
        index=True,
    )
    account_plan_id = fields.Many2one(
        "br.account.account.plan",
        string="Plano de Contas",
        required=True,
        ondelete="restrict",
    )
    cost_center_plan_id = fields.Many2one(
        "br.account.cost.center.plan",
        string="Plano de Centro de Custo",
        required=True,
        ondelete="restrict",
    )
    date_start = fields.Date(string="Inicio", required=True)
    date_end = fields.Date(string="Fim")
    active = fields.Boolean(default=True)

    @api.constrains("date_start", "date_end")
    def _check_date_range(self):
        for record in self:
            if record.date_end and record.date_start > record.date_end:
                raise ValidationError(self.MSG_INVALID_DATES)

    @api.constrains("company_id", "date_start", "date_end")
    def _check_overlapping_company_plan(self):
        for record in self:
            others = self.with_context(active_test=False).search(
                [
                    ("id", "!=", record.id),
                    ("company_id", "=", record.company_id.id),
                ]
            )
            for other in others:
                if _date_ranges_overlap(
                    record.date_start,
                    record.date_end,
                    other.date_start,
                    other.date_end,
                ):
                    raise ValidationError(self.MSG_OVERLAPPING_COMPANY_PLAN)

    @api.constrains("company_id", "account_plan_id", "cost_center_plan_id")
    def _check_company_match(self):
        for record in self:
            if (
                record.account_plan_id.company_id
                and record.account_plan_id.company_id != record.company_id
            ):
                raise ValidationError(self.MSG_ACCOUNT_PLAN_COMPANY)
            if (
                record.cost_center_plan_id.company_id
                and record.cost_center_plan_id.company_id != record.company_id
            ):
                raise ValidationError(self.MSG_COST_CENTER_PLAN_COMPANY)
