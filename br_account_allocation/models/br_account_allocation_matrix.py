from datetime import date as dt_date

from odoo import api, fields, models
from odoo.exceptions import ValidationError
from odoo.tools.float_utils import float_compare, float_is_zero


def _date_in_range(value, date_start, date_end):
    date_end = date_end or dt_date.max
    return date_start <= value <= date_end


class BrAccountAllocationMatrix(models.Model):
    _name = "br.account.allocation.matrix"
    _description = "Matriz de Rateio Contabil BR"
    _order = "date_start desc, code, id"

    MSG_INVALID_DATE_RANGE = "A vigencia inicial da matriz deve ser menor ou igual a final."
    MSG_PERCENT_TOTAL = (
        "Matriz percentual precisa fechar 100 por cento na soma das linhas."
    )
    MSG_ACTIVE_WITHOUT_LINES = "Nao e permitido manter matriz ativa sem linhas."
    MSG_DELETE_USED = "Matriz usada em rateio postado nao pode ser excluida."
    MSG_MATRIX_INACTIVE = "A matriz precisa estar ativa para distribuir valores."
    MSG_MATRIX_OUT_OF_RANGE = "A matriz nao esta vigente para a data informada."
    MSG_FIXED_AMOUNT_TOTAL = (
        "Matriz de valor fixo precisa totalizar exatamente o valor base distribuido."
    )
    MSG_WEIGHT_TOTAL = "Matriz por peso exige peso total positivo."
    MSG_DRIVER_TOTAL = "Matriz por driver exige driver total positivo."
    MSG_MIXED_TOTAL = "Matriz mista nao conseguiu distribuir integralmente o valor base."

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
    date_start = fields.Date(string="Vigencia Inicial", required=True, index=True)
    date_end = fields.Date(string="Vigencia Final", index=True)
    allocation_basis_type = fields.Selection(
        [
            ("fixed_percent", "Percentual Fixo"),
            ("fixed_amount", "Valor Fixo"),
            ("weight", "Peso"),
            ("driver", "Driver"),
            ("mixed", "Misto"),
        ],
        string="Base de Rateio",
        required=True,
        default="fixed_percent",
    )
    total_percentage = fields.Float(
        string="Percentual Total",
        compute="_compute_total_percentage",
        store=True,
    )
    active = fields.Boolean(default=True)
    notes = fields.Text(string="Observacoes")
    line_ids = fields.One2many(
        "br.account.allocation.matrix.line",
        "matrix_id",
        string="Linhas",
    )

    @api.depends("line_ids.percentage")
    def _compute_total_percentage(self):
        for record in self:
            record.total_percentage = sum(record.line_ids.mapped("percentage"))

    @api.constrains("date_start", "date_end")
    def _check_date_range(self):
        for record in self:
            if record.date_end and record.date_start > record.date_end:
                raise ValidationError(record.MSG_INVALID_DATE_RANGE)

    @api.constrains(
        "allocation_basis_type",
        "active",
        "line_ids",
        "total_percentage",
    )
    def _check_structure(self):
        for record in self:
            if record.active and not record.line_ids:
                raise ValidationError(record.MSG_ACTIVE_WITHOUT_LINES)
            if (
                record.line_ids
                and record.allocation_basis_type == "fixed_percent"
                and float_compare(
                    record.total_percentage,
                    100.0,
                    precision_digits=6,
                )
                != 0
            ):
                raise ValidationError(record.MSG_PERCENT_TOTAL)

    def unlink(self):
        move_line_model = self.env["br.account.move.line"].with_context(active_test=False)
        for record in self:
            if move_line_model.search_count(
                [
                    ("allocation_matrix_id", "=", record.id),
                    ("move_id.state", "=", "posted"),
                ]
            ):
                raise ValidationError(record.MSG_DELETE_USED)
        return super().unlink()

    def _ensure_ready_for_distribution(self, posting_date):
        self.ensure_one()
        posting_date = fields.Date.to_date(posting_date)
        if not self.active:
            raise ValidationError(self.MSG_MATRIX_INACTIVE)
        if not self.line_ids:
            raise ValidationError(self.MSG_ACTIVE_WITHOUT_LINES)
        if not _date_in_range(posting_date, self.date_start, self.date_end):
            raise ValidationError(self.MSG_MATRIX_OUT_OF_RANGE)

    def _round_amount(self, amount, currency):
        if currency:
            return currency.round(amount)
        return round(amount, 2)

    def _allocate_by_factor(self, base_amount, lines, factor_getter, currency, zero_message):
        total_factor = sum(float(factor_getter(line) or 0.0) for line in lines)
        if total_factor <= 0.0:
            raise ValidationError(zero_message)
        remainder = base_amount
        distributions = []
        ordered_lines = lines.sorted("sequence")
        for index, line in enumerate(ordered_lines):
            if index == len(ordered_lines) - 1:
                amount = remainder
            else:
                raw_amount = base_amount * float(factor_getter(line) or 0.0) / total_factor
                amount = self._round_amount(raw_amount, currency)
                remainder -= amount
            distributions.append({"matrix_line": line, "amount": amount})
        return distributions

    def compute_distribution(self, base_amount, *, posting_date, currency):
        self.ensure_one()
        self._ensure_ready_for_distribution(posting_date)
        base_amount = float(base_amount or 0.0)
        if float_is_zero(
            base_amount,
            precision_rounding=(currency.rounding if currency else 0.01),
        ):
            return []

        lines = self.line_ids.sorted("sequence")
        basis_type = self.allocation_basis_type
        if basis_type == "fixed_percent":
            distributions = self._allocate_by_factor(
                base_amount,
                lines,
                lambda line: line.percentage,
                currency,
                self.MSG_PERCENT_TOTAL,
            )
        elif basis_type == "fixed_amount":
            expected_total = sum(lines.mapped("fixed_amount"))
            if (
                float_compare(
                    expected_total,
                    base_amount,
                    precision_rounding=(currency.rounding if currency else 0.01),
                )
                != 0
            ):
                raise ValidationError(self.MSG_FIXED_AMOUNT_TOTAL)
            distributions = [
                {
                    "matrix_line": line,
                    "amount": self._round_amount(line.fixed_amount, currency),
                }
                for line in lines
            ]
        elif basis_type == "weight":
            distributions = self._allocate_by_factor(
                base_amount,
                lines,
                lambda line: line.weight,
                currency,
                self.MSG_WEIGHT_TOTAL,
            )
        elif basis_type == "driver":
            distributions = self._allocate_by_factor(
                base_amount,
                lines,
                lambda line: line.driver_value,
                currency,
                self.MSG_DRIVER_TOTAL,
            )
        else:
            distributions = []
            remainder = base_amount
            weighted_lines = self.env["br.account.allocation.matrix.line"]
            for line in lines:
                if line.fixed_amount:
                    amount = self._round_amount(line.fixed_amount, currency)
                    distributions.append({"matrix_line": line, "amount": amount})
                    remainder -= amount
                    continue
                if line.percentage:
                    amount = self._round_amount(base_amount * line.percentage / 100.0, currency)
                    distributions.append({"matrix_line": line, "amount": amount})
                    remainder -= amount
                    continue
                weighted_lines |= line
            if remainder < 0 and not float_is_zero(
                remainder,
                precision_rounding=(currency.rounding if currency else 0.01),
            ):
                raise ValidationError(self.MSG_MIXED_TOTAL)
            if weighted_lines:
                factor_distributions = self._allocate_by_factor(
                    remainder,
                    weighted_lines,
                    lambda line: line.weight or line.driver_value,
                    currency,
                    self.MSG_MIXED_TOTAL,
                )
                distributions.extend(factor_distributions)
            elif not float_is_zero(
                remainder,
                precision_rounding=(currency.rounding if currency else 0.01),
            ):
                raise ValidationError(self.MSG_MIXED_TOTAL)

        total_amount = sum(item["amount"] for item in distributions)
        if (
            float_compare(
                total_amount,
                base_amount,
                precision_rounding=(currency.rounding if currency else 0.01),
            )
            != 0
        ):
            raise ValidationError(self.MSG_MIXED_TOTAL)
        return distributions


class BrAccountAllocationMatrixLine(models.Model):
    _name = "br.account.allocation.matrix.line"
    _description = "Linha da Matriz de Rateio Contabil BR"
    _order = "matrix_id, sequence, id"

    MSG_MISSING_TARGET = "Linha da matriz deve informar ao menos um destino."
    MSG_PERCENT_REQUIRED = "Matriz percentual exige percentual positivo em todas as linhas."
    MSG_FIXED_AMOUNT_REQUIRED = "Matriz de valor fixo exige valor fixo positivo."
    MSG_WEIGHT_REQUIRED = "Matriz por peso exige peso positivo."
    MSG_DRIVER_REQUIRED = "Matriz por driver exige driver positivo."
    MSG_MIXED_REQUIRED = (
        "Matriz mista exige percentual, valor fixo, peso ou driver positivo."
    )
    MSG_DELETE_USED = "Linha de matriz usada em rateio postado nao pode ser excluida."
    MSG_TARGET_COMPANY = (
        "Conta, centro, item e classe destino devem pertencer a empresa da matriz ou ser globais."
    )

    matrix_id = fields.Many2one(
        "br.account.allocation.matrix",
        string="Matriz",
        required=True,
        ondelete="cascade",
        index=True,
    )
    sequence = fields.Integer(string="Sequencia", required=True, default=10)
    target_company_id = fields.Many2one(
        "res.company",
        string="Empresa Destino",
        ondelete="restrict",
    )
    target_account_id = fields.Many2one(
        "br.account.account",
        string="Conta Destino",
        ondelete="restrict",
        index=True,
    )
    target_cost_center_id = fields.Many2one(
        "br.account.cost.center",
        string="Centro Destino",
        ondelete="restrict",
        index=True,
    )
    target_item_id = fields.Many2one(
        "br.account.item",
        string="Item Destino",
        ondelete="restrict",
    )
    target_value_class_id = fields.Many2one(
        "br.account.value.class",
        string="Classe Destino",
        ondelete="restrict",
    )
    percentage = fields.Float(string="Percentual")
    fixed_amount = fields.Float(string="Valor Fixo")
    weight = fields.Float(string="Peso")
    driver_value = fields.Float(string="Valor Driver")
    notes = fields.Text(string="Observacoes")
    company_id = fields.Many2one(
        "res.company",
        string="Empresa",
        related="matrix_id.company_id",
        store=True,
        readonly=True,
    )

    @api.constrains(
        "target_company_id",
        "target_account_id",
        "target_cost_center_id",
        "target_item_id",
        "target_value_class_id",
    )
    def _check_targets(self):
        for record in self:
            if not any(
                [
                    record.target_company_id,
                    record.target_account_id,
                    record.target_cost_center_id,
                    record.target_item_id,
                    record.target_value_class_id,
                ]
            ):
                raise ValidationError(record.MSG_MISSING_TARGET)
            target_records = [
                record.target_account_id,
                record.target_cost_center_id,
                record.target_item_id,
                record.target_value_class_id,
            ]
            for target in target_records:
                if target and target.company_id and target.company_id != record.matrix_id.company_id:
                    raise ValidationError(record.MSG_TARGET_COMPANY)
            if record.target_company_id and record.target_company_id != record.matrix_id.company_id:
                raise ValidationError(record.MSG_TARGET_COMPANY)

    @api.constrains(
        "matrix_id",
        "percentage",
        "fixed_amount",
        "weight",
        "driver_value",
    )
    def _check_basis_requirements(self):
        for record in self:
            basis_type = record.matrix_id.allocation_basis_type
            if basis_type == "fixed_percent" and record.percentage <= 0.0:
                raise ValidationError(record.MSG_PERCENT_REQUIRED)
            if basis_type == "fixed_amount" and record.fixed_amount <= 0.0:
                raise ValidationError(record.MSG_FIXED_AMOUNT_REQUIRED)
            if basis_type == "weight" and record.weight <= 0.0:
                raise ValidationError(record.MSG_WEIGHT_REQUIRED)
            if basis_type == "driver" and record.driver_value <= 0.0:
                raise ValidationError(record.MSG_DRIVER_REQUIRED)
            if (
                basis_type == "mixed"
                and record.percentage <= 0.0
                and record.fixed_amount <= 0.0
                and record.weight <= 0.0
                and record.driver_value <= 0.0
            ):
                raise ValidationError(record.MSG_MIXED_REQUIRED)

    def unlink(self):
        move_line_model = self.env["br.account.move.line"].with_context(active_test=False)
        for record in self:
            if move_line_model.search_count(
                [
                    ("allocation_matrix_line_id", "=", record.id),
                    ("move_id.state", "=", "posted"),
                ]
            ):
                raise ValidationError(record.MSG_DELETE_USED)
        return super().unlink()
