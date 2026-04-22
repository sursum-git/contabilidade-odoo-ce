from odoo import api, fields, models
from odoo.exceptions import ValidationError
from odoo.tools.float_utils import float_compare, float_is_zero


class BrAccountMoveLine(models.Model):
    _name = "br.account.move.line"
    _description = "Linha de Lancamento Contabil BR"
    _order = "move_id, sequence, id"

    MSG_BOTH_DEBIT_CREDIT = (
        "Nao e permitido informar debito e credito positivos na mesma linha."
    )
    MSG_MISSING_DEBIT_OR_CREDIT = (
        "Cada linha deve ter exatamente um valor positivo entre debito e credito."
    )
    MSG_ACCOUNT_NOT_POSTABLE = "A conta da linha deve permitir lancamento."
    MSG_CENTER_NOT_POSTABLE = (
        "O centro de custo da linha deve permitir lancamento."
    )
    MSG_MISSING_COMPANY_PLAN = (
        "Nao existe plano vigente para a empresa na data do lancamento."
    )
    MSG_ACCOUNT_PLAN_MISMATCH = (
        "A conta da linha nao pertence ao plano de contas vigente."
    )
    MSG_COST_CENTER_PLAN_MISMATCH = (
        "O centro de custo da linha nao pertence ao plano vigente."
    )
    MSG_MISSING_COST_CENTER = (
        "A conta exige centro de custo nesta linha."
    )
    MSG_MATRIX_REQUIRED_COST_CENTER = (
        "A matriz da conta exige centro de custo nesta linha."
    )
    MSG_COST_CENTER_MATRIX_BLOCKED = (
        "O centro de custo informado nao e permitido para esta conta na vigencia ativa."
    )
    MSG_MISSING_ITEM = "A conta exige item contabil nesta linha."
    MSG_MISSING_VALUE_CLASS = "A conta exige classe de valor nesta linha."
    MSG_COMPANY_MISMATCH = (
        "Conta, centro, item e classe devem pertencer a empresa da linha ou ser globais."
    )
    MSG_INVALID_EXCHANGE_RATE = (
        "Moeda, valor em moeda e taxa precisam ser coerentes."
    )
    MSG_POSTED_MOVE_LINE = (
        "Nao e permitido editar linhas de lancamento postado."
    )
    MSG_DELETE_POSTED_MOVE_LINE = (
        "Nao e permitido excluir linhas de lancamento postado."
    )

    move_id = fields.Many2one(
        "br.account.move",
        string="Lancamento",
        required=True,
        ondelete="cascade",
        index=True,
    )
    sequence = fields.Integer(string="Sequencia", required=True, default=10)
    date = fields.Date(string="Data", required=True, default=fields.Date.context_today)
    competence_id = fields.Many2one(
        "br.account.competence",
        string="Competencia",
        related="move_id.competence_id",
        store=True,
        readonly=True,
    )
    company_id = fields.Many2one(
        "res.company",
        string="Empresa",
        related="move_id.company_id",
        store=True,
        readonly=True,
    )
    account_id = fields.Many2one(
        "br.account.account",
        string="Conta",
        required=True,
        ondelete="restrict",
        index=True,
    )
    debit = fields.Monetary(
        string="Debito",
        currency_field="posting_currency_id",
        required=True,
        default=0.0,
    )
    credit = fields.Monetary(
        string="Credito",
        currency_field="posting_currency_id",
        required=True,
        default=0.0,
    )
    balance = fields.Monetary(
        string="Saldo",
        currency_field="posting_currency_id",
        compute="_compute_balance",
        store=True,
    )
    history = fields.Text(string="Historico")
    message_template_id = fields.Many2one(
        "br.account.message.template",
        string="Modelo de Mensagem",
        ondelete="restrict",
    )
    cost_center_id = fields.Many2one(
        "br.account.cost.center",
        string="Centro de Custo",
        ondelete="restrict",
        index=True,
    )
    item_id = fields.Many2one(
        "br.account.item",
        string="Item Contabil",
        ondelete="restrict",
        index=True,
    )
    value_class_id = fields.Many2one(
        "br.account.value.class",
        string="Classe de Valor",
        ondelete="restrict",
        index=True,
    )
    partner_id = fields.Many2one("res.partner", string="Parceiro", ondelete="restrict")
    product_id = fields.Many2one("product.product", string="Produto", ondelete="restrict")
    product_group_id = fields.Char(string="Grupo de Produto")
    stock_group_id = fields.Char(string="Grupo de Estoque")
    document_model = fields.Char(string="Modelo do Documento")
    document_id = fields.Integer(string="ID do Documento")
    source_module = fields.Char(string="Modulo de Origem")
    source_ref = fields.Char(string="Referencia de Origem")
    company_currency_id = fields.Many2one(
        "res.currency",
        string="Moeda da Empresa",
        related="move_id.company_currency_id",
        store=True,
        readonly=True,
    )
    posting_currency_id = fields.Many2one(
        "res.currency",
        string="Moeda de Contabilizacao",
        related="move_id.posting_currency_id",
        store=True,
        readonly=True,
    )
    transaction_currency_id = fields.Many2one(
        "res.currency",
        string="Moeda da Transacao",
        ondelete="restrict",
    )
    amount_currency = fields.Float(string="Valor em Moeda", digits=(16, 6))
    exchange_rate = fields.Float(string="Taxa", digits=(16, 8))
    exchange_rate_date = fields.Date(string="Data da Taxa")
    exchange_rate_type_id = fields.Many2one(
        "br.account.exchange.rate.type",
        string="Tipo de Taxa",
        ondelete="restrict",
    )
    is_reconciliable = fields.Boolean(
        string="Conciliavel",
        compute="_compute_reconciliation_fields",
        store=True,
    )
    reconciliation_state = fields.Selection(
        [
            ("open", "Em Aberto"),
            ("partial", "Parcial"),
            ("reconciled", "Conciliado"),
        ],
        string="Estado de Conciliacao",
        compute="_compute_reconciliation_fields",
        store=True,
    )
    reconciled_amount = fields.Monetary(
        string="Valor Conciliado",
        currency_field="posting_currency_id",
        default=0.0,
    )
    open_amount = fields.Monetary(
        string="Valor em Aberto",
        currency_field="posting_currency_id",
        compute="_compute_reconciliation_fields",
        store=True,
    )
    last_reconciliation_id = fields.Many2one(
        "br.account.reconciliation",
        string="Ultima Conciliacao",
        ondelete="restrict",
    )

    def init(self):
        index_definitions = (
            ("br_aml_company_date_idx", "company_id, date"),
            ("br_aml_company_account_date_idx", "company_id, account_id, date"),
            ("br_aml_company_competence_idx", "company_id, competence_id"),
            ("br_aml_account_center_idx", "account_id, cost_center_id"),
            ("br_aml_item_value_class_idx", "item_id, value_class_id"),
            ("br_aml_source_document_idx", "source_module, document_model, document_id"),
        )
        for index_name, columns in index_definitions:
            self.env.cr.execute(
                f"""
                CREATE INDEX IF NOT EXISTS {index_name}
                ON {self._table} ({columns})
                """
            )

    @api.depends("debit", "credit")
    def _compute_balance(self):
        for record in self:
            record.balance = record.debit - record.credit

    @api.depends("account_id.allow_reconciliation", "balance", "reconciled_amount")
    def _compute_reconciliation_fields(self):
        for record in self:
            record.is_reconciliable = bool(record.account_id.allow_reconciliation)
            remaining = abs(record.balance) - record.reconciled_amount
            record.open_amount = remaining if remaining > 0 else 0.0
            if not record.is_reconciliable:
                record.reconciliation_state = "open"
            elif float_is_zero(
                record.open_amount,
                precision_rounding=record.posting_currency_id.rounding or 0.01,
            ):
                record.reconciliation_state = "reconciled"
            elif float_is_zero(
                record.reconciled_amount,
                precision_rounding=record.posting_currency_id.rounding or 0.01,
            ):
                record.reconciliation_state = "open"
            else:
                record.reconciliation_state = "partial"

    def _get_effective_company_plan(self):
        self.ensure_one()
        return self.move_id._get_effective_company_plan()

    def _resolve_exchange_rate(self):
        self.ensure_one()
        if not self.transaction_currency_id or self.transaction_currency_id == self.posting_currency_id:
            return 1.0
        if self.exchange_rate:
            return self.exchange_rate
        if (
            self.move_id.exchange_rate
            and self.move_id.transaction_currency_id == self.transaction_currency_id
        ):
            return self.move_id.exchange_rate
        rate_type = self.exchange_rate_type_id or self.move_id.exchange_rate_type_id
        rate_date = (
            self.exchange_rate_date
            or self.move_id.exchange_rate_date
            or self.date
            or self.move_id.date
        )
        if not rate_type or not rate_date:
            raise ValidationError(self.MSG_INVALID_EXCHANGE_RATE)
        company_specific = self.env["br.account.exchange.rate"].search(
            [
                ("currency_id", "=", self.transaction_currency_id.id),
                ("rate_type_id", "=", rate_type.id),
                ("date", "=", rate_date),
                ("company_id", "=", self.company_id.id),
            ],
            limit=1,
        )
        if company_specific:
            return company_specific.rate
        global_rate = self.env["br.account.exchange.rate"].search(
            [
                ("currency_id", "=", self.transaction_currency_id.id),
                ("rate_type_id", "=", rate_type.id),
                ("date", "=", rate_date),
                ("company_id", "=", False),
            ],
            limit=1,
        )
        if global_rate:
            return global_rate.rate
        raise ValidationError(self.MSG_INVALID_EXCHANGE_RATE)

    def _apply_header_defaults(self):
        for record in self:
            if not record.date and record.move_id:
                record.date = record.move_id.date
            if not record.transaction_currency_id and record.move_id.transaction_currency_id:
                record.transaction_currency_id = record.move_id.transaction_currency_id
            if not record.exchange_rate_date and record.move_id.exchange_rate_date:
                record.exchange_rate_date = record.move_id.exchange_rate_date
            if not record.exchange_rate_type_id and record.move_id.exchange_rate_type_id:
                record.exchange_rate_type_id = record.move_id.exchange_rate_type_id

    def _check_line_amounts(self):
        for record in self:
            if record.debit > 0 and record.credit > 0:
                raise ValidationError(self.MSG_BOTH_DEBIT_CREDIT)
            if (record.debit > 0 and record.credit == 0) or (
                record.credit > 0 and record.debit == 0
            ):
                continue
            raise ValidationError(self.MSG_MISSING_DEBIT_OR_CREDIT)

    def _check_dimensions_and_plan(self):
        for record in self:
            company_plan = record._get_effective_company_plan()
            if not company_plan:
                raise ValidationError(self.MSG_MISSING_COMPANY_PLAN)
            if not record.account_id.allow_posting:
                raise ValidationError(self.MSG_ACCOUNT_NOT_POSTABLE)
            if record.account_id.plan_id != company_plan.account_plan_id:
                raise ValidationError(self.MSG_ACCOUNT_PLAN_MISMATCH)
            if record.cost_center_id and not record.cost_center_id.allow_posting:
                raise ValidationError(self.MSG_CENTER_NOT_POSTABLE)
            if (
                record.cost_center_id
                and record.cost_center_id.plan_id != company_plan.cost_center_plan_id
            ):
                raise ValidationError(self.MSG_COST_CENTER_PLAN_MISMATCH)
            if record.account_id.requires_cost_center and not record.cost_center_id:
                raise ValidationError(self.MSG_MISSING_COST_CENTER)
            if record.account_id.requires_item and not record.item_id:
                raise ValidationError(self.MSG_MISSING_ITEM)
            if record.account_id.requires_value_class and not record.value_class_id:
                raise ValidationError(self.MSG_MISSING_VALUE_CLASS)
            if (
                record.item_id
                and record.item_id.company_id
                and record.item_id.company_id != record.company_id
            ):
                raise ValidationError(self.MSG_COMPANY_MISMATCH)
            if (
                record.value_class_id
                and record.value_class_id.company_id
                and record.value_class_id.company_id != record.company_id
            ):
                raise ValidationError(self.MSG_COMPANY_MISMATCH)
            record._check_cost_center_matrix(company_plan)

    def _check_cost_center_matrix(self, company_plan):
        self.ensure_one()
        matrix_rules = self.env["br.account.account.cost.center.matrix"]._get_active_rules(
            company=self.company_id,
            account=self.account_id,
            posting_date=self.date or self.move_id.date,
            account_plan=company_plan.account_plan_id,
            cost_center_plan=company_plan.cost_center_plan_id,
        )
        if matrix_rules.filtered("required") and not self.cost_center_id:
            raise ValidationError(self.MSG_MATRIX_REQUIRED_COST_CENTER)
        if not self.cost_center_id:
            return
        matching_rules = matrix_rules.filtered(
            lambda rule: rule.cost_center_id == self.cost_center_id
        )
        if matching_rules.filtered(lambda rule: not rule.allowed):
            raise ValidationError(self.MSG_COST_CENTER_MATRIX_BLOCKED)
        allowed_rules = matrix_rules.filtered("allowed")
        if allowed_rules and not matching_rules.filtered("allowed"):
            raise ValidationError(self.MSG_COST_CENTER_MATRIX_BLOCKED)

    def _check_exchange_consistency(self):
        for record in self:
            if not record.transaction_currency_id:
                continue
            rate = record._resolve_exchange_rate()
            if rate <= 0:
                raise ValidationError(self.MSG_INVALID_EXCHANGE_RATE)
            expected_balance = record.amount_currency * rate
            if not float_is_zero(
                record.amount_currency,
                precision_rounding=0.000001,
            ) and float_compare(
                expected_balance,
                record.balance,
                precision_rounding=record.posting_currency_id.rounding or 0.01,
            ):
                raise ValidationError(self.MSG_INVALID_EXCHANGE_RATE)

    def _check_business_rules(self):
        self._check_line_amounts()
        self._check_dimensions_and_plan()
        self._check_exchange_consistency()

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get("move_id") and not vals.get("date"):
                move = self.env["br.account.move"].browse(vals["move_id"])
                vals["date"] = move.date
                if not vals.get("transaction_currency_id") and move.transaction_currency_id:
                    vals["transaction_currency_id"] = move.transaction_currency_id.id
                if not vals.get("exchange_rate_date") and move.exchange_rate_date:
                    vals["exchange_rate_date"] = move.exchange_rate_date
                if not vals.get("exchange_rate_type_id") and move.exchange_rate_type_id:
                    vals["exchange_rate_type_id"] = move.exchange_rate_type_id.id
                if not vals.get("sequence"):
                    last_line = self.search(
                        [("move_id", "=", move.id)],
                        order="sequence desc, id desc",
                        limit=1,
                    )
                    vals["sequence"] = (last_line.sequence if last_line else 0) + 10
        records = super().create(vals_list)
        records._check_business_rules()
        return records

    def write(self, vals):
        posted_lines = self.filtered(lambda line: line.move_id.state == "posted")
        if posted_lines:
            raise ValidationError(self.MSG_POSTED_MOVE_LINE)
        result = super().write(vals)
        self._apply_header_defaults()
        self._check_business_rules()
        return result

    def unlink(self):
        if self.filtered(lambda line: line.move_id.state == "posted"):
            raise ValidationError(self.MSG_DELETE_POSTED_MOVE_LINE)
        return super().unlink()
