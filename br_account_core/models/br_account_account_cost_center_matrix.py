from odoo import api, fields, models
from odoo.exceptions import ValidationError


class BrAccountAccountCostCenterMatrix(models.Model):
    _name = "br.account.account.cost.center.matrix"
    _description = "Matriz Conta x Centro de Custo Contabil BR"
    _order = "company_id, account_id, cost_center_id, date_start desc, id desc"

    MSG_INVALID_DATE_RANGE = (
        "A vigencia inicial da matriz deve ser menor ou igual a vigencia final."
    )
    MSG_DUPLICATE_PERIOD = (
        "Ja existe matriz para a mesma empresa, conta, centro e vigencia."
    )
    MSG_ACCOUNT_PLAN_MISMATCH = (
        "A conta da matriz deve pertencer ao plano de contas informado."
    )
    MSG_COST_CENTER_PLAN_MISMATCH = (
        "O centro da matriz deve pertencer ao plano de centros informado."
    )
    MSG_ACCOUNT_PLAN_COMPANY = (
        "O plano de contas da matriz deve pertencer a empresa informada."
    )
    MSG_COST_CENTER_PLAN_COMPANY = (
        "O plano de centros da matriz deve pertencer a empresa informada."
    )

    company_id = fields.Many2one(
        "res.company",
        string="Empresa",
        required=True,
        ondelete="restrict",
        index=True,
    )
    account_plan_id = fields.Many2one(
        "br.account.account.plan",
        string="Plano de Contas",
        required=True,
        ondelete="restrict",
        index=True,
    )
    cost_center_plan_id = fields.Many2one(
        "br.account.cost.center.plan",
        string="Plano de Centros",
        required=True,
        ondelete="restrict",
        index=True,
    )
    account_id = fields.Many2one(
        "br.account.account",
        string="Conta",
        required=True,
        ondelete="restrict",
        index=True,
    )
    cost_center_id = fields.Many2one(
        "br.account.cost.center",
        string="Centro de Custo",
        required=True,
        ondelete="restrict",
        index=True,
    )
    allowed = fields.Boolean(string="Permitido", required=True, default=True)
    required = fields.Boolean(string="Centro Obrigatorio", required=True, default=False)
    date_start = fields.Date(string="Vigencia Inicial", required=True)
    date_end = fields.Date(string="Vigencia Final")
    active = fields.Boolean(default=True)
    notes = fields.Text(string="Observacoes")

    @staticmethod
    def _to_id(value):
        return value.id if hasattr(value, "id") else value

    @api.model
    def _get_active_rules(
        self,
        *,
        company,
        account,
        posting_date,
        account_plan=None,
        cost_center_plan=None,
    ):
        domain = [
            ("active", "=", True),
            ("company_id", "=", self._to_id(company)),
            ("account_id", "=", self._to_id(account)),
            ("date_start", "<=", posting_date),
            "|",
            ("date_end", "=", False),
            ("date_end", ">=", posting_date),
        ]
        if account_plan:
            domain.append(("account_plan_id", "=", self._to_id(account_plan)))
        if cost_center_plan:
            domain.append(("cost_center_plan_id", "=", self._to_id(cost_center_plan)))
        return self.search(domain)

    @api.constrains("date_start", "date_end")
    def _check_date_range(self):
        for record in self:
            if record.date_end and record.date_start > record.date_end:
                raise ValidationError(record.MSG_INVALID_DATE_RANGE)

    @api.constrains(
        "company_id",
        "account_plan_id",
        "cost_center_plan_id",
        "account_id",
        "cost_center_id",
    )
    def _check_plan_consistency(self):
        for record in self:
            if record.account_id.plan_id != record.account_plan_id:
                raise ValidationError(record.MSG_ACCOUNT_PLAN_MISMATCH)
            if record.cost_center_id.plan_id != record.cost_center_plan_id:
                raise ValidationError(record.MSG_COST_CENTER_PLAN_MISMATCH)
            if record.account_plan_id.company_id != record.company_id:
                raise ValidationError(record.MSG_ACCOUNT_PLAN_COMPANY)
            if record.cost_center_plan_id.company_id != record.company_id:
                raise ValidationError(record.MSG_COST_CENTER_PLAN_COMPANY)

    @api.constrains(
        "company_id",
        "account_id",
        "cost_center_id",
        "date_start",
        "date_end",
    )
    def _check_duplicate_period(self):
        for record in self:
            others = self.with_context(active_test=False).search(
                [
                    ("id", "!=", record.id),
                    ("company_id", "=", record.company_id.id),
                    ("account_id", "=", record.account_id.id),
                    ("cost_center_id", "=", record.cost_center_id.id),
                    ("date_start", "=", record.date_start),
                    ("date_end", "=", record.date_end or False),
                ],
                limit=1,
            )
            if others:
                raise ValidationError(record.MSG_DUPLICATE_PERIOD)
