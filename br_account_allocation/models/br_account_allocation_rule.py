import calendar
from collections import defaultdict
from datetime import date as dt_date

from odoo import api, fields, models
from odoo.exceptions import ValidationError
from odoo.tools.float_utils import float_compare, float_is_zero


def _date_ranges_overlap(start_a, end_a, start_b, end_b):
    end_a = end_a or dt_date.max
    end_b = end_b or dt_date.max
    return start_a <= end_b and start_b <= end_a


class BrAccountAllocationRule(models.Model):
    _name = "br.account.allocation.rule"
    _description = "Regra de Rateio Contabil BR"
    _order = "date_start desc, code, id"

    MSG_INVALID_DATE_RANGE = "A vigencia inicial da regra deve ser menor ou igual a final."
    MSG_MATRIX_COMPANY = "A matriz da regra deve pertencer a mesma empresa."
    MSG_MATRIX_RANGE = "A vigencia da regra deve cruzar a vigencia da matriz."
    MSG_INVALID_PERIOD = "O periodo informado para aplicar o rateio e invalido."
    MSG_NO_COMPETENCE = "Nao existe competencia aberta para a data de contabilizacao."
    MSG_INTERCOMPANY_UNSUPPORTED = (
        "Destino em empresa diferente ainda nao e suportado pelo modulo de rateio."
    )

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
    frequency = fields.Selection(
        [
            ("daily", "Diaria"),
            ("monthly", "Mensal"),
            ("manual", "Manual"),
        ],
        string="Frequencia",
        required=True,
        default="manual",
    )
    source_account_ids = fields.Many2many(
        "br.account.account",
        "br_account_allocation_rule_source_account_rel",
        "rule_id",
        "account_id",
        string="Contas Origem",
    )
    source_cost_center_ids = fields.Many2many(
        "br.account.cost.center",
        "br_account_allocation_rule_source_cost_center_rel",
        "rule_id",
        "cost_center_id",
        string="Centros Origem",
    )
    source_item_ids = fields.Many2many(
        "br.account.item",
        "br_account_allocation_rule_source_item_rel",
        "rule_id",
        "item_id",
        string="Itens Origem",
    )
    source_value_class_ids = fields.Many2many(
        "br.account.value.class",
        "br_account_allocation_rule_source_value_class_rel",
        "rule_id",
        "value_class_id",
        string="Classes Origem",
    )
    matrix_id = fields.Many2one(
        "br.account.allocation.matrix",
        string="Matriz",
        required=True,
        ondelete="restrict",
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
    reverse_source = fields.Boolean(string="Estorna Origem", default=True)
    active = fields.Boolean(default=True)

    @api.constrains("date_start", "date_end")
    def _check_date_range(self):
        for record in self:
            if record.date_end and record.date_start > record.date_end:
                raise ValidationError(record.MSG_INVALID_DATE_RANGE)

    @api.constrains("matrix_id", "company_id", "date_start", "date_end")
    def _check_matrix_scope(self):
        for record in self:
            if record.matrix_id.company_id != record.company_id:
                raise ValidationError(record.MSG_MATRIX_COMPANY)
            if not _date_ranges_overlap(
                record.date_start,
                record.date_end,
                record.matrix_id.date_start,
                record.matrix_id.date_end,
            ):
                raise ValidationError(record.MSG_MATRIX_RANGE)

    def _get_period_bounds(self, date_start, date_end):
        date_start = fields.Date.to_date(date_start)
        date_end = fields.Date.to_date(date_end)
        if not date_start or not date_end or date_start > date_end:
            raise ValidationError(self.MSG_INVALID_PERIOD)
        return date_start, date_end

    def _get_effective_period(self, date_start, date_end):
        self.ensure_one()
        date_start, date_end = self._get_period_bounds(date_start, date_end)
        effective_start = max(date_start, self.date_start)
        effective_end = min(date_end, self.date_end or date_end)
        if effective_start > effective_end:
            return False, False
        return effective_start, effective_end

    def _resolve_competence(self, move_date):
        competence = self.env["br.account.competence"].search(
            [
                ("company_id", "=", self.company_id.id),
                ("date_start", "<=", move_date),
                ("date_end", ">=", move_date),
                ("state", "=", "open"),
            ],
            limit=1,
        )
        if not competence:
            raise ValidationError(self.MSG_NO_COMPETENCE)
        return competence

    def _get_source_domain(self, date_start, date_end):
        self.ensure_one()
        domain = [
            ("company_id", "=", self.company_id.id),
            ("move_id.state", "=", "posted"),
            ("move_id.allocation_rule_id", "=", False),
            ("date", ">=", date_start),
            ("date", "<=", date_end),
        ]
        if self.source_account_ids:
            domain.append(("account_id", "in", self.source_account_ids.ids))
        if self.source_cost_center_ids:
            domain.append(("cost_center_id", "in", self.source_cost_center_ids.ids))
        if self.source_item_ids:
            domain.append(("item_id", "in", self.source_item_ids.ids))
        if self.source_value_class_ids:
            domain.append(("value_class_id", "in", self.source_value_class_ids.ids))
        return domain

    def _get_already_allocated_source_line_ids(self):
        self.ensure_one()
        links = self.env["br.account.origin.link"].search(
            [
                ("source_module", "=", "allocation"),
                ("origin_model", "=", "br.account.move"),
                ("origin_line_id", "!=", False),
                ("account_move_id.allocation_rule_id", "=", self.id),
            ]
        )
        return set(links.mapped("origin_line_id"))

    def _get_source_lines(self, date_start, date_end):
        self.ensure_one()
        allocated_ids = self._get_already_allocated_source_line_ids()
        lines = self.env["br.account.move.line"].search(
            self._get_source_domain(date_start, date_end),
            order="date, move_id, sequence, id",
        )
        return lines.filtered(
            lambda line: line.id not in allocated_ids
            and not float_is_zero(
                abs(line.balance),
                precision_rounding=line.posting_currency_id.rounding or 0.01,
            )
        )

    def _line_signature(self, line_vals):
        return (
            line_vals["account_id"],
            line_vals.get("cost_center_id") or False,
            line_vals.get("item_id") or False,
            line_vals.get("value_class_id") or False,
            line_vals.get("allocation_matrix_line_id") or False,
            line_vals["debit"] > 0.0,
            line_vals["credit"] > 0.0,
        )

    def _move_line_signature(self, move_line):
        return (
            move_line.account_id.id,
            move_line.cost_center_id.id or False,
            move_line.item_id.id or False,
            move_line.value_class_id.id or False,
            move_line.allocation_matrix_line_id.id or False,
            move_line.debit > 0.0,
            move_line.credit > 0.0,
        )

    def _aggregate_summary_lines(self, payloads):
        aggregated = {}
        sequence = 10
        for payload in payloads:
            for line_vals in payload["line_vals"]:
                key = self._line_signature(line_vals)
                if key not in aggregated:
                    aggregated[key] = dict(line_vals)
                    aggregated[key]["sequence"] = sequence
                    sequence += 10
                    continue
                aggregated[key]["debit"] += line_vals["debit"]
                aggregated[key]["credit"] += line_vals["credit"]
        return [aggregated[key] for key in aggregated]

    def _prepare_source_line_vals(self, source_line, amount):
        copy_dimensions = self.reverse_source
        return {
            "account_id": source_line.account_id.id,
            "cost_center_id": source_line.cost_center_id.id if copy_dimensions else False,
            "item_id": source_line.item_id.id if copy_dimensions else False,
            "value_class_id": (
                source_line.value_class_id.id if copy_dimensions else False
            ),
            "debit": amount if source_line.credit > 0.0 else 0.0,
            "credit": amount if source_line.debit > 0.0 else 0.0,
            "history": source_line.history or source_line.move_id.history or False,
            "source_module": "allocation",
            "source_ref": f"{source_line.move_id.name}:{source_line.id}",
            "allocation_matrix_line_id": False,
        }

    def _prepare_target_line_vals(self, source_line, matrix_line, amount):
        target_company = matrix_line.target_company_id or self.company_id
        if target_company != self.company_id:
            raise ValidationError(self.MSG_INTERCOMPANY_UNSUPPORTED)
        return {
            "account_id": (matrix_line.target_account_id or source_line.account_id).id,
            "cost_center_id": (
                matrix_line.target_cost_center_id or source_line.cost_center_id
            ).id
            if (matrix_line.target_cost_center_id or source_line.cost_center_id)
            else False,
            "item_id": (matrix_line.target_item_id or source_line.item_id).id
            if (matrix_line.target_item_id or source_line.item_id)
            else False,
            "value_class_id": (
                matrix_line.target_value_class_id or source_line.value_class_id
            ).id
            if (matrix_line.target_value_class_id or source_line.value_class_id)
            else False,
            "debit": amount if source_line.debit > 0.0 else 0.0,
            "credit": amount if source_line.credit > 0.0 else 0.0,
            "history": source_line.history or source_line.move_id.history or False,
            "source_module": "allocation",
            "source_ref": f"{source_line.move_id.name}:{source_line.id}",
            "allocation_matrix_line_id": matrix_line.id,
        }

    def _build_payload_for_source_line(self, source_line, *, move_date, competence):
        self.ensure_one()
        currency = source_line.posting_currency_id or self.company_id.currency_id
        base_amount = abs(source_line.balance)
        distributions = self.matrix_id.compute_distribution(
            base_amount,
            posting_date=source_line.date,
            currency=currency,
        )
        line_vals = [self._prepare_source_line_vals(source_line, base_amount)]
        for distribution in distributions:
            line_vals.append(
                self._prepare_target_line_vals(
                    source_line,
                    distribution["matrix_line"],
                    distribution["amount"],
                )
            )
        sequence = 10
        for line_vals_item in line_vals:
            line_vals_item["sequence"] = sequence
            line_vals_item["date"] = move_date
            sequence += 10
        return {
            "source_line": source_line,
            "move_date": move_date,
            "competence": competence,
            "journal": source_line.move_id.journal_id,
            "line_vals": line_vals,
        }

    def _prepare_move_values(self, *, move_date, competence, journal, line_vals, suffix):
        return {
            "name": f"{self.code}-{suffix}",
            "company_id": self.company_id.id,
            "date": move_date,
            "competence_id": competence.id,
            "journal_id": journal.id,
            "source_module": "allocation",
            "origin_model": self._name,
            "origin_id": self.id,
            "source_ref": f"{self.code}:{move_date}",
            "is_automatic": True,
            "allocation_rule_id": self.id,
            "allocation_matrix_id": self.matrix_id.id,
            "line_ids": [(0, 0, line_vals_item) for line_vals_item in line_vals],
        }

    def _create_origin_links(self, payloads, move):
        move_line_map = defaultdict(list)
        for move_line in move.line_ids.sorted(key=lambda line: (line.sequence, line.id)):
            move_line_map[self._move_line_signature(move_line)].append(move_line)
        link_vals_list = []
        for payload in payloads:
            for line_vals in payload["line_vals"]:
                candidates = move_line_map.get(self._line_signature(line_vals), [])
                if not candidates:
                    raise ValidationError("Nao foi possivel reconciliar as linhas do rateio.")
                move_line = candidates[0] if self.posting_mode == "summary" else candidates.pop(0)
                amount = float(line_vals.get("debit") or line_vals.get("credit") or 0.0)
                link_vals_list.append(
                    {
                        "company_id": self.company_id.id,
                        "source_module": "allocation",
                        "origin_model": "br.account.move",
                        "origin_id": payload["source_line"].move_id.id,
                        "origin_line_id": payload["source_line"].id,
                        "account_move_id": move.id,
                        "account_move_line_id": move_line.id,
                        "posting_mode": self.posting_mode,
                        "amount": amount,
                        "debit_amount": float(line_vals.get("debit") or 0.0),
                        "credit_amount": float(line_vals.get("credit") or 0.0),
                        "cost_center_id": line_vals.get("cost_center_id") or False,
                        "item_id": line_vals.get("item_id") or False,
                        "value_class_id": line_vals.get("value_class_id") or False,
                        "posting_date": move.date,
                        "history_snapshot": move_line.history or move.history or False,
                    }
                )
        if link_vals_list:
            self.env["br.account.origin.link"].create(link_vals_list)

    def _create_analytic_moves(self, source_lines):
        self.ensure_one()
        created_moves = self.env["br.account.move"]
        for source_line in source_lines:
            payload = self._build_payload_for_source_line(
                source_line,
                move_date=source_line.date,
                competence=source_line.competence_id,
            )
            move = self.env["br.account.move"].create(
                self._prepare_move_values(
                    move_date=payload["move_date"],
                    competence=payload["competence"],
                    journal=payload["journal"],
                    line_vals=payload["line_vals"],
                    suffix=str(source_line.id),
                )
            )
            move.action_post()
            self._create_origin_links([payload], move)
            created_moves |= move
        return created_moves

    def _create_summary_moves(self, source_lines, period_end):
        self.ensure_one()
        grouped_payloads = defaultdict(list)
        for source_line in source_lines:
            payload = self._build_payload_for_source_line(
                source_line,
                move_date=period_end,
                competence=self._resolve_competence(period_end),
            )
            grouped_payloads[(payload["competence"].id, payload["journal"].id)].append(payload)
        created_moves = self.env["br.account.move"]
        for payloads in grouped_payloads.values():
            move = self.env["br.account.move"].create(
                self._prepare_move_values(
                    move_date=period_end,
                    competence=payloads[0]["competence"],
                    journal=payloads[0]["journal"],
                    line_vals=self._aggregate_summary_lines(payloads),
                    suffix=f"{period_end}-SUMMARY",
                )
            )
            move.action_post()
            self._create_origin_links(payloads, move)
            created_moves |= move
        return created_moves

    def apply_for_period(self, date_start, date_end):
        created_moves = self.env["br.account.move"]
        for record in self:
            effective_start, effective_end = record._get_effective_period(date_start, date_end)
            if not effective_start:
                continue
            source_lines = record._get_source_lines(effective_start, effective_end)
            if not source_lines:
                continue
            if record.posting_mode == "analytic":
                created_moves |= record._create_analytic_moves(source_lines)
            else:
                created_moves |= record._create_summary_moves(source_lines, effective_end)
        return created_moves

    def action_apply_current_month(self):
        today = fields.Date.context_today(self)
        last_day = calendar.monthrange(today.year, today.month)[1]
        date_start = today.replace(day=1)
        date_end = today.replace(day=last_day)
        self.apply_for_period(date_start, date_end)
        return True
