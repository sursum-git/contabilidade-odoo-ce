from datetime import date as dt_date
import ast

from odoo import api, fields, models
from odoo.exceptions import ValidationError
from odoo.tools.safe_eval import safe_eval


FILTER_FIELDS = (
    "operation_type",
    "document_type",
    "movement_type",
    "partner_type",
    "product_type",
    "stock_operation_type",
)


def _date_ranges_overlap(start_a, end_a, start_b, end_b):
    end_a = end_a or dt_date.max
    end_b = end_b or dt_date.max
    return start_a <= end_b and start_b <= end_a


def _resolve_path_value(record, path):
    value = record
    for part in (path or "").split("."):
        if not part:
            continue
        if value in (False, None):
            return False
        if isinstance(value, models.BaseModel):
            if not value:
                return False
            if len(value) > 1:
                value = value[:1]
            if part not in value._fields:
                return False
            value = value[part]
            continue
        if isinstance(value, dict):
            value = value.get(part)
            continue
        value = getattr(value, part, False)
    return value


class BrAccountRule(models.Model):
    _name = "br.account.rule"
    _description = "Regra Contabil BR"
    _order = "priority desc, date_start desc, code, id"

    MSG_INVALID_DATE_RANGE = "A vigencia inicial da regra deve ser menor ou igual a final."
    MSG_MISSING_LINES = "Regra contabil deve ter ao menos uma linha de debito e uma de credito."
    MSG_RULE_CONFLICT = (
        "Ja existe regra com mesmo escopo, mesma vigencia e mesma prioridade."
    )
    MSG_INVALID_ORIGIN_MODEL = "O modelo de origem da regra precisa existir no sistema."
    MSG_JOURNAL_COMPANY = "O diario da regra deve pertencer a mesma empresa."
    MSG_INVALID_DOMAIN = "A expressao de dominio da regra e invalida."

    code = fields.Char(string="Codigo", required=True)
    name = fields.Char(string="Nome", required=True)
    company_id = fields.Many2one(
        "res.company",
        string="Empresa",
        required=True,
        default=lambda self: self.env.company,
        ondelete="restrict",
        index=True,
    )
    module = fields.Selection(
        [
            ("finance", "Financeiro"),
            ("stock", "Estoque"),
            ("sales", "Vendas"),
            ("purchase", "Compras"),
            ("service", "Servico"),
            ("allocation", "Rateio"),
            ("intercompany", "Intercompanhia"),
            ("general", "Geral"),
        ],
        string="Modulo",
        required=True,
        default="general",
        index=True,
    )
    origin_model = fields.Char(string="Modelo de Origem", required=True, index=True)
    date_start = fields.Date(string="Vigencia Inicial", required=True, index=True)
    date_end = fields.Date(string="Vigencia Final")
    priority = fields.Integer(string="Prioridade", required=True, default=10, index=True)
    routine_type = fields.Selection(
        [
            ("daily", "Diaria"),
            ("monthly", "Mensal"),
            ("manual", "Manual"),
        ],
        string="Tipo de Rotina",
        required=True,
        default="manual",
        index=True,
    )
    posting_mode = fields.Selection(
        [
            ("analytic", "Analitico"),
            ("summary", "Sintetico"),
        ],
        string="Modo de Contabilizacao",
        required=True,
        default="analytic",
    )
    journal_id = fields.Many2one(
        "br.account.journal",
        string="Diario",
        required=True,
        ondelete="restrict",
        index=True,
    )
    message_template_id = fields.Many2one(
        "br.account.message.template",
        string="Modelo de Mensagem",
        ondelete="restrict",
    )
    active = fields.Boolean(default=True)
    description = fields.Text(string="Descricao")
    operation_type = fields.Char(string="Tipo de Operacao")
    document_type = fields.Char(string="Tipo de Documento")
    movement_type = fields.Char(string="Tipo de Movimento")
    partner_type = fields.Char(string="Tipo de Parceiro")
    product_type = fields.Char(string="Tipo de Produto")
    stock_operation_type = fields.Char(string="Tipo de Operacao de Estoque")
    domain_expression = fields.Text(string="Dominio Opcional")
    line_ids = fields.One2many(
        "br.account.rule.line",
        "rule_id",
        string="Linhas",
    )

    @api.constrains("date_start", "date_end")
    def _check_date_range(self):
        for record in self:
            if record.date_end and record.date_start > record.date_end:
                raise ValidationError(record.MSG_INVALID_DATE_RANGE)

    @api.constrains("origin_model")
    def _check_origin_model(self):
        for record in self:
            if record.origin_model not in self.env:
                raise ValidationError(record.MSG_INVALID_ORIGIN_MODEL)

    @api.constrains("journal_id", "company_id")
    def _check_journal_company(self):
        for record in self:
            if record.journal_id.company_id != record.company_id:
                raise ValidationError(record.MSG_JOURNAL_COMPANY)

    @api.constrains("line_ids")
    def _check_required_lines(self):
        for record in self:
            entry_types = set(record.line_ids.mapped("entry_type"))
            if "debit" not in entry_types or "credit" not in entry_types:
                raise ValidationError(record.MSG_MISSING_LINES)

    @api.constrains(
        "company_id",
        "module",
        "origin_model",
        "date_start",
        "date_end",
        "priority",
        "routine_type",
        "operation_type",
        "document_type",
        "movement_type",
        "partner_type",
        "product_type",
        "stock_operation_type",
        "domain_expression",
    )
    def _check_scope_conflict(self):
        for record in self:
            others = self.with_context(active_test=False).search(
                [
                    ("id", "!=", record.id),
                    ("company_id", "=", record.company_id.id),
                    ("module", "=", record.module),
                    ("origin_model", "=", record.origin_model),
                    ("priority", "=", record.priority),
                    ("routine_type", "=", record.routine_type),
                    ("operation_type", "=", record.operation_type or False),
                    ("document_type", "=", record.document_type or False),
                    ("movement_type", "=", record.movement_type or False),
                    ("partner_type", "=", record.partner_type or False),
                    ("product_type", "=", record.product_type or False),
                    ("stock_operation_type", "=", record.stock_operation_type or False),
                    ("domain_expression", "=", record.domain_expression or False),
                    ("date_start", "=", record.date_start),
                    ("date_end", "=", record.date_end or False),
                ],
                limit=1,
            )
            if others:
                raise ValidationError(record.MSG_RULE_CONFLICT)

    @api.model
    def _get_origin_date(self, origin):
        for field_name in ("movement_date", "date", "document_date", "accounting_date"):
            if field_name in origin._fields and origin[field_name]:
                return origin[field_name]
        return False

    def _match_optional_filters(self, origin):
        self.ensure_one()
        for field_name in FILTER_FIELDS:
            expected_value = self[field_name]
            if not expected_value:
                continue
            if field_name not in origin._fields or origin[field_name] != expected_value:
                return False
        if not self.domain_expression:
            return True
        try:
            domain = ast.literal_eval(self.domain_expression)
        except (SyntaxError, ValueError) as exc:
            raise ValidationError(self.MSG_INVALID_DOMAIN) from exc
        if not isinstance(domain, list):
            raise ValidationError(self.MSG_INVALID_DOMAIN)
        return bool(origin.sudo().search_count([("id", "=", origin.id)] + domain))

    @api.model
    def select_rule_for_origin(
        self,
        origin,
        *,
        module=None,
        routine_type=None,
        company=None,
        posting_date=None,
    ):
        posting_date = posting_date or self._get_origin_date(origin)
        company = company or origin.company_id or self.env.company
        if not posting_date or not module or not routine_type:
            return False
        candidates = self.search(
            [
                ("active", "=", True),
                ("company_id", "=", company.id),
                ("module", "=", module),
                ("origin_model", "=", origin._name),
                ("routine_type", "=", routine_type),
                ("date_start", "<=", posting_date),
                "|",
                ("date_end", "=", False),
                ("date_end", ">=", posting_date),
            ]
        )
        matched = candidates.filtered(lambda rule: rule._match_optional_filters(origin))
        if not matched:
            return False
        return matched.sorted(
            key=lambda rule: (
                rule.priority,
                rule.date_start or dt_date.min,
                rule.id,
            ),
            reverse=True,
        )[:1]


class BrAccountRuleLine(models.Model):
    _name = "br.account.rule.line"
    _description = "Linha de Regra Contabil BR"
    _order = "rule_id, sequence, id"

    MSG_FIXED_ACCOUNT_REQUIRED = "Linha de regra fixa exige conta contabil."
    MSG_ACCOUNT_SOURCE_REQUIRED = (
        "Linha de regra sem conta fixa exige campo de origem para resolver a conta."
    )
    MSG_FORMULA_REQUIRED = "Linha com fonte de valor formula exige a formula."
    MSG_INVALID_ACCOUNT = "A linha da regra nao conseguiu resolver uma conta contabil valida."
    MSG_INVALID_AMOUNT_SOURCE = "A linha da regra nao conseguiu resolver a fonte de valor."
    MSG_NEGATIVE_AMOUNT = "A linha da regra deve resolver valor positivo."

    rule_id = fields.Many2one(
        "br.account.rule",
        string="Regra",
        required=True,
        ondelete="cascade",
        index=True,
    )
    sequence = fields.Integer(string="Sequencia", required=True, default=10)
    entry_type = fields.Selection(
        [
            ("debit", "Debito"),
            ("credit", "Credito"),
        ],
        string="Tipo de Lancamento",
        required=True,
    )
    account_definition_type = fields.Selection(
        [
            ("fixed", "Fixa"),
            ("origin_field", "Campo de Origem"),
            ("product", "Produto"),
            ("product_group", "Grupo de Produto"),
            ("partner", "Parceiro"),
            ("operation", "Operacao"),
            ("parameter", "Parametro"),
            ("expression", "Expressao"),
        ],
        string="Tipo de Definicao da Conta",
        required=True,
        default="fixed",
    )
    account_id = fields.Many2one(
        "br.account.account",
        string="Conta Fixa",
        ondelete="restrict",
    )
    account_source_field = fields.Char(string="Campo de Origem da Conta")
    amount_source = fields.Selection(
        [
            ("gross_value", "Valor Bruto"),
            ("net_value", "Valor Liquido"),
            ("discount_value", "Valor de Desconto"),
            ("interest_value", "Valor de Juros"),
            ("penalty_value", "Valor de Multa"),
            ("tax_value", "Valor de Impostos"),
            ("stock_cost", "Custo de Estoque"),
            ("formula", "Formula"),
        ],
        string="Fonte do Valor",
        required=True,
        default="gross_value",
    )
    amount_formula = fields.Text(string="Formula de Valor")
    cost_center_source = fields.Char(string="Fonte do Centro de Custo")
    item_source = fields.Char(string="Fonte do Item")
    value_class_source = fields.Char(string="Fonte da Classe de Valor")
    message_template_id = fields.Many2one(
        "br.account.message.template",
        string="Modelo de Mensagem",
        ondelete="restrict",
    )
    currency_policy = fields.Selection(
        [
            ("origin", "Origem"),
            ("company", "Empresa"),
            ("posting", "Contabilizacao"),
        ],
        string="Politica de Moeda",
        required=True,
        default="company",
    )
    rate_date_policy = fields.Selection(
        [
            ("movement_date", "Data do Movimento"),
            ("document_date", "Data do Documento"),
            ("posting_date", "Data de Contabilizacao"),
            ("period_end", "Fim do Periodo"),
            ("manual", "Manual"),
        ],
        string="Politica da Data da Taxa",
        required=True,
        default="movement_date",
    )

    @api.constrains(
        "account_definition_type",
        "account_id",
        "account_source_field",
        "amount_source",
        "amount_formula",
    )
    def _check_configuration(self):
        for record in self:
            if record.account_definition_type == "fixed" and not record.account_id:
                raise ValidationError(record.MSG_FIXED_ACCOUNT_REQUIRED)
            if (
                record.account_definition_type != "fixed"
                and not record.account_source_field
            ):
                raise ValidationError(record.MSG_ACCOUNT_SOURCE_REQUIRED)
            if record.amount_source == "formula" and not record.amount_formula:
                raise ValidationError(record.MSG_FORMULA_REQUIRED)

    def resolve_account(self, origin):
        self.ensure_one()
        if self.account_definition_type == "fixed":
            account = self.account_id
        else:
            account = _resolve_path_value(origin, self.account_source_field)
            if isinstance(account, models.BaseModel):
                account = account[:1]
            elif account:
                account = self.env["br.account.account"].browse(account)
            else:
                account = False
        if not account or account._name != "br.account.account":
            raise ValidationError(self.MSG_INVALID_ACCOUNT)
        return account

    def resolve_amount(self, origin, *, posting_run=None):
        self.ensure_one()
        if self.amount_source == "formula":
            amount = safe_eval(
                self.amount_formula,
                {
                    "origin": origin,
                    "rule": self.rule_id,
                    "posting_run": posting_run,
                },
                mode="eval",
            )
        else:
            if self.amount_source not in origin._fields:
                raise ValidationError(self.MSG_INVALID_AMOUNT_SOURCE)
            amount = origin[self.amount_source]
        amount = float(amount or 0.0)
        if amount < 0:
            raise ValidationError(self.MSG_NEGATIVE_AMOUNT)
        return amount

    def resolve_dimension(self, origin, source_field, model_name):
        self.ensure_one()
        source_path = self[source_field]
        if not source_path:
            return False
        value = _resolve_path_value(origin, source_path)
        if isinstance(value, models.BaseModel):
            return value[:1]
        if value:
            return self.env[model_name].browse(value)
        return False

    def resolve_rate_date(self, origin, posting_run):
        self.ensure_one()
        if self.rate_date_policy == "movement_date":
            return self.rule_id._get_origin_date(origin)
        if self.rate_date_policy == "document_date" and "document_date" in origin._fields:
            return origin.document_date
        if self.rate_date_policy == "posting_date":
            return posting_run.date_end
        if self.rate_date_policy == "period_end":
            return posting_run.calendar_period_id.date_end or posting_run.date_end
        if self.rate_date_policy == "manual" and "exchange_rate_date" in origin._fields:
            return origin.exchange_rate_date
        return posting_run.date_end
