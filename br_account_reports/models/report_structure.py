from collections import defaultdict
from datetime import date as dt_date

from odoo import api, fields, models
from odoo.exceptions import ValidationError
from odoo.tools.safe_eval import safe_eval


def _date_ranges_overlap(start_a, end_a, start_b, end_b):
    end_a = end_a or dt_date.max
    end_b = end_b or dt_date.max
    return start_a <= end_b and start_b <= end_a


class BrAccountReportStructure(models.Model):
    _name = "br.account.report.structure"
    _description = "Estrutura de Relatorio Contabil BR"
    _order = "date_start desc, code, id"

    MSG_INVALID_DATE_RANGE = "A vigencia inicial da estrutura deve ser menor ou igual a final."
    MSG_NO_COMPANY = "A estrutura precisa de empresa para validar e publicar."
    MSG_NO_ACCOUNT_PLAN = "Nao existe plano de contas vigente para a estrutura na data inicial."
    MSG_NO_UNMAPPED = "A estrutura precisa de uma linha tecnica UNMAPPED ativa."
    MSG_PUBLISH_REQUIRES_VALIDATION = (
        "A estrutura so pode ser publicada apos validacao sem erro critico."
    )

    code = fields.Char(string="Codigo", required=True)
    name = fields.Char(string="Nome", required=True)
    type = fields.Selection(
        [
            ("dre", "DRE"),
            ("balance", "Balance"),
            ("cash_flow", "Cash Flow"),
            ("managerial", "Managerial"),
            ("index", "Index"),
        ],
        string="Tipo",
        required=True,
    )
    company_id = fields.Many2one(
        "res.company",
        string="Empresa",
        ondelete="restrict",
        index=True,
    )
    date_start = fields.Date(string="Vigencia Inicial", required=True, index=True)
    date_end = fields.Date(string="Vigencia Final")
    active = fields.Boolean(default=True)
    published = fields.Boolean(default=False)
    line_ids = fields.One2many(
        "br.account.report.line",
        "structure_id",
        string="Linhas",
    )
    mapping_ids = fields.One2many(
        "br.account.report.mapping",
        "structure_id",
        string="Mapeamentos",
    )
    validation_ids = fields.One2many(
        "br.account.report.mapping.validation",
        "structure_id",
        string="Validacoes",
    )

    @api.constrains("date_start", "date_end")
    def _check_date_range(self):
        for record in self:
            if record.date_end and record.date_start > record.date_end:
                raise ValidationError(record.MSG_INVALID_DATE_RANGE)

    def _get_validation_context(self):
        self.ensure_one()
        company = self.company_id
        if not company:
            raise ValidationError(self.MSG_NO_COMPANY)
        company_plan = self.env["br.account.company.plan"].search(
            [
                ("company_id", "=", company.id),
                ("date_start", "<=", self.date_start),
                "|",
                ("date_end", "=", False),
                ("date_end", ">=", self.date_start),
            ],
            limit=1,
        )
        if not company_plan:
            raise ValidationError(self.MSG_NO_ACCOUNT_PLAN)
        return {
            "company": company,
            "account_plan": company_plan.account_plan_id,
            "date_start": self.date_start,
            "date_end": self.date_end or self.date_start,
        }

    def _get_unmapped_line(self):
        self.ensure_one()
        return self.line_ids.filtered(
            lambda line: line.active and line.line_type == "unmapped"
        )[:1]

    def _get_active_mappings(self, company, account_plan, *, on_date):
        self.ensure_one()
        return self.mapping_ids.filtered(
            lambda mapping: (
                mapping.active
                and mapping.company_id == company
                and mapping.account_plan_id == account_plan
                and mapping.date_start <= on_date
                and (not mapping.date_end or mapping.date_end >= on_date)
                and mapping.report_line_id.active
            )
        )

    def _mapping_covers_account(self, mapping, account):
        self.ensure_one()
        if mapping.account_id == account:
            return True
        return bool(
            self.env["br.account.account.path"].search_count(
                [
                    ("plan_id", "=", mapping.account_plan_id.id),
                    ("ancestor_account_id", "=", mapping.account_id.id),
                    ("descendant_account_id", "=", account.id),
                ]
            )
        )

    def _mapping_account_depth(self, mapping, account):
        self.ensure_one()
        if mapping.account_id == account:
            return 0
        path = self.env["br.account.account.path"].search(
            [
                ("plan_id", "=", mapping.account_plan_id.id),
                ("ancestor_account_id", "=", mapping.account_id.id),
                ("descendant_account_id", "=", account.id),
            ],
            limit=1,
        )
        return path.depth if path else 999

    def _mapping_matches_line(self, mapping, move_line):
        self.ensure_one()
        if not self._mapping_covers_account(mapping, move_line.account_id):
            return False
        if mapping.cost_center_id and mapping.cost_center_id != move_line.cost_center_id:
            return False
        if mapping.item_id and mapping.item_id != move_line.item_id:
            return False
        if mapping.value_class_id and mapping.value_class_id != move_line.value_class_id:
            return False
        return True

    def _mapping_specificity_key(self, mapping, move_line):
        self.ensure_one()
        depth = self._mapping_account_depth(mapping, move_line.account_id)
        return (
            int(bool(mapping.cost_center_id)) + int(bool(mapping.item_id)) + int(bool(mapping.value_class_id)),
            int(bool(mapping.cost_center_id)),
            int(bool(mapping.item_id)),
            int(bool(mapping.value_class_id)),
            -depth,
            mapping.date_start or dt_date.min,
            mapping.id,
        )

    def _resolve_mapping_for_move_line(self, move_line):
        self.ensure_one()
        candidates = self._get_active_mappings(
            move_line.company_id,
            move_line.account_id.plan_id,
            on_date=move_line.date,
        ).filtered(lambda mapping: self._mapping_matches_line(mapping, move_line))
        if not candidates:
            return False
        return candidates.sorted(
            key=lambda mapping: self._mapping_specificity_key(mapping, move_line),
            reverse=True,
        )[:1]

    def _compute_formula_amount(self, line, amount_by_code):
        self.ensure_one()
        if not line.formula_expression:
            raise ValidationError(
                f"Linha de formula {line.code} exige formula_expression."
            )
        return float(
            safe_eval(
                line.formula_expression,
                dict(amount_by_code),
                mode="eval",
            )
            or 0.0
        )

    def compute_statement_lines(self, *, date_start=False, date_end=False):
        self.ensure_one()
        ctx = self._get_validation_context()
        company = ctx["company"]
        date_start = date_start or ctx["date_start"]
        date_end = date_end or ctx["date_end"]
        unmapped_line = self._get_unmapped_line()
        if not unmapped_line:
            raise ValidationError(self.MSG_NO_UNMAPPED)

        move_lines = self.env["br.account.move.line"].search(
            [
                ("company_id", "=", company.id),
                ("date", ">=", date_start),
                ("date", "<=", date_end),
                ("move_id.state", "=", "posted"),
                ("account_id.plan_id", "=", ctx["account_plan"].id),
            ],
            order="date, move_id, sequence, id",
        )

        amount_by_line = defaultdict(float)
        for move_line in move_lines:
            mapping = self._resolve_mapping_for_move_line(move_line)
            report_line = mapping.report_line_id if mapping else unmapped_line
            amount = move_line.balance
            if mapping and mapping.sign == "invert":
                amount *= -1
            if report_line.sign == "negative":
                amount *= -1
            amount_by_line[report_line.id] += amount

        amount_by_code = {}
        active_lines = self.line_ids.filtered("active").sorted(
            key=lambda line: (line.sequence, line.id)
        )
        for line in active_lines.filtered(lambda item: item.line_type == "formula"):
            amount_by_line[line.id] = self._compute_formula_amount(line, amount_by_code)
            amount_by_code[line.code] = amount_by_line[line.id]

        for line in active_lines.filtered(lambda item: item.line_type != "formula"):
            amount_by_code.setdefault(line.code, amount_by_line[line.id])

        for line in active_lines.sorted(key=lambda item: (item.level, item.sequence, item.id), reverse=True):
            if line.parent_id:
                amount_by_line[line.parent_id.id] += amount_by_line[line.id]
                amount_by_code[line.parent_id.code] = amount_by_line[line.parent_id.id]

        return [
            {
                "line_id": line.id,
                "code": line.code,
                "name": line.name,
                "line_type": line.line_type,
                "level": line.level,
                "amount": amount_by_line[line.id],
            }
            for line in active_lines
        ]

    def _count_mapping_conflicts(self, company, account_plan):
        self.ensure_one()
        mappings = self.mapping_ids.filtered(
            lambda mapping: (
                mapping.active
                and mapping.company_id == company
                and mapping.account_plan_id == account_plan
            )
        )
        conflict_count = 0
        for index, mapping in enumerate(mappings):
            for other in mappings[index + 1 :]:
                same_scope = (
                    mapping.account_id == other.account_id
                    and mapping.cost_center_id == other.cost_center_id
                    and mapping.item_id == other.item_id
                    and mapping.value_class_id == other.value_class_id
                )
                if same_scope and _date_ranges_overlap(
                    mapping.date_start,
                    mapping.date_end,
                    other.date_start,
                    other.date_end,
                ):
                    conflict_count += 1
        return conflict_count

    def action_validate_structure(self):
        validations = self.env["br.account.report.mapping.validation"]
        for structure in self:
            ctx = structure._get_validation_context()
            company = ctx["company"]
            account_plan = ctx["account_plan"]
            errors = []
            warnings = []
            unmapped_line = structure._get_unmapped_line()
            if not unmapped_line:
                errors.append(structure.MSG_NO_UNMAPPED)

            formula_lines = structure.line_ids.filtered(
                lambda line: line.active and line.line_type == "formula"
            )
            dummy_context = {
                line.code: 0.0 for line in structure.line_ids.filtered("active")
            }
            for line in formula_lines:
                try:
                    structure._compute_formula_amount(line, dummy_context)
                except Exception as exc:  # noqa: BLE001
                    errors.append(str(exc))

            conflict_count = structure._count_mapping_conflicts(company, account_plan)
            if conflict_count:
                errors.append("Existem mapeamentos conflitantes na mesma vigencia.")

            unmapped_count = 0
            active_accounts = account_plan.account_ids.filtered(
                lambda account: account.active and account.allow_posting
            )
            active_mappings = structure._get_active_mappings(
                company,
                account_plan,
                on_date=ctx["date_end"],
            )
            for account in active_accounts:
                if not active_mappings.filtered(
                    lambda mapping: structure._mapping_covers_account(mapping, account)
                ):
                    unmapped_count += 1
            if unmapped_count:
                warnings.append(
                    "Existem contas sem mapeamento explicito; elas cairao em UNMAPPED."
                )

            state = "error" if errors else "warning" if warnings else "ok"
            message_parts = errors + warnings
            validations |= self.env["br.account.report.mapping.validation"].create(
                {
                    "structure_id": structure.id,
                    "company_id": company.id,
                    "account_plan_id": account_plan.id,
                    "date_start": ctx["date_start"],
                    "date_end": ctx["date_end"],
                    "state": state,
                    "unmapped_count": unmapped_count,
                    "conflict_count": conflict_count,
                    "message": "\n".join(message_parts) if message_parts else "Validacao sem ressalvas.",
                    "validated_at": fields.Datetime.now(),
                    "validated_by": self.env.user.id,
                }
            )
        return validations

    def action_publish(self):
        for structure in self:
            latest_validation = structure.validation_ids.sorted(
                key=lambda validation: (
                    validation.validated_at or fields.Datetime.now(),
                    validation.id,
                ),
                reverse=True,
            )[:1]
            if not latest_validation or latest_validation.state == "error":
                raise ValidationError(structure.MSG_PUBLISH_REQUIRES_VALIDATION)
            structure.published = True
        return True

    def action_unpublish(self):
        self.write({"published": False})
        return True


class BrAccountReportLine(models.Model):
    _name = "br.account.report.line"
    _description = "Linha de Relatorio Contabil BR"
    _order = "structure_id, sequence, id"

    MSG_PARENT_STRUCTURE = "A linha pai precisa pertencer a mesma estrutura."

    _report_line_code_uniq = models.Constraint(
        "unique(structure_id, code)",
        "O codigo da linha deve ser unico na estrutura.",
    )

    structure_id = fields.Many2one(
        "br.account.report.structure",
        string="Estrutura",
        required=True,
        ondelete="cascade",
        index=True,
    )
    code = fields.Char(string="Codigo", required=True)
    name = fields.Char(string="Nome", required=True)
    parent_id = fields.Many2one(
        "br.account.report.line",
        string="Pai",
        ondelete="restrict",
        index=True,
    )
    child_ids = fields.One2many(
        "br.account.report.line",
        "parent_id",
        string="Filhos",
    )
    sequence = fields.Integer(string="Sequencia", required=True, default=10)
    level = fields.Integer(
        string="Nivel",
        compute="_compute_level",
        store=True,
        recursive=True,
    )
    line_type = fields.Selection(
        [
            ("group", "Grupo"),
            ("mapping", "Mapeamento"),
            ("formula", "Formula"),
            ("unmapped", "Nao Mapeado"),
        ],
        string="Tipo de Linha",
        required=True,
        default="mapping",
    )
    sign = fields.Selection(
        [
            ("positive", "Positivo"),
            ("negative", "Negativo"),
        ],
        string="Sinal",
        required=True,
        default="positive",
    )
    formula_expression = fields.Text(string="Expressao")
    active = fields.Boolean(default=True)

    @api.depends("parent_id", "parent_id.level")
    def _compute_level(self):
        for record in self:
            record.level = (record.parent_id.level or 0) + 1 if record.parent_id else 1

    @api.constrains("parent_id", "structure_id")
    def _check_parent_structure(self):
        for record in self:
            if record.parent_id and record.parent_id.structure_id != record.structure_id:
                raise ValidationError(record.MSG_PARENT_STRUCTURE)


class BrAccountReportMapping(models.Model):
    _name = "br.account.report.mapping"
    _description = "Mapeamento de Relatorio Contabil BR"
    _order = "structure_id, report_line_id, account_id, id"

    MSG_INVALID_DATE_RANGE = "A vigencia inicial do mapeamento deve ser menor ou igual a final."
    MSG_LINE_STRUCTURE = "A linha destino do mapeamento precisa pertencer a mesma estrutura."
    MSG_COMPANY_ACCOUNT_PLAN = "O plano do mapeamento deve pertencer a empresa informada ou ser global."
    MSG_INVALID_TARGET_LINE = "O mapeamento deve apontar para linha de tipo mapping ou unmapped."

    structure_id = fields.Many2one(
        "br.account.report.structure",
        string="Estrutura",
        required=True,
        ondelete="cascade",
        index=True,
    )
    report_line_id = fields.Many2one(
        "br.account.report.line",
        string="Linha do Relatorio",
        required=True,
        ondelete="restrict",
        index=True,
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
        string="Plano",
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
        ondelete="restrict",
    )
    item_id = fields.Many2one(
        "br.account.item",
        string="Item",
        ondelete="restrict",
    )
    value_class_id = fields.Many2one(
        "br.account.value.class",
        string="Classe de Valor",
        ondelete="restrict",
    )
    date_start = fields.Date(string="Vigencia Inicial", required=True)
    date_end = fields.Date(string="Vigencia Final")
    sign = fields.Selection(
        [
            ("normal", "Normal"),
            ("invert", "Invertido"),
        ],
        string="Sinal",
        required=True,
        default="normal",
    )
    active = fields.Boolean(default=True)

    @api.constrains("date_start", "date_end")
    def _check_date_range(self):
        for record in self:
            if record.date_end and record.date_start > record.date_end:
                raise ValidationError(record.MSG_INVALID_DATE_RANGE)

    @api.constrains("report_line_id", "structure_id")
    def _check_line_structure(self):
        for record in self:
            if record.report_line_id.structure_id != record.structure_id:
                raise ValidationError(record.MSG_LINE_STRUCTURE)
            if record.report_line_id.line_type not in ("mapping", "unmapped"):
                raise ValidationError(record.MSG_INVALID_TARGET_LINE)

    @api.constrains("company_id", "account_plan_id")
    def _check_company_plan(self):
        for record in self:
            if (
                record.account_plan_id.company_id
                and record.account_plan_id.company_id != record.company_id
            ):
                raise ValidationError(record.MSG_COMPANY_ACCOUNT_PLAN)


class BrAccountReportMappingValidation(models.Model):
    _name = "br.account.report.mapping.validation"
    _description = "Validacao de Mapeamento de Relatorio Contabil BR"
    _order = "validated_at desc, id desc"

    structure_id = fields.Many2one(
        "br.account.report.structure",
        string="Estrutura",
        required=True,
        ondelete="cascade",
        index=True,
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
        string="Plano",
        required=True,
        ondelete="restrict",
        index=True,
    )
    date_start = fields.Date(string="Data Inicial", required=True)
    date_end = fields.Date(string="Data Final", required=True)
    state = fields.Selection(
        [
            ("ok", "OK"),
            ("warning", "Aviso"),
            ("error", "Erro"),
        ],
        string="Estado",
        required=True,
        default="ok",
        index=True,
    )
    unmapped_count = fields.Integer(string="Qtd. Nao Mapeado", required=True, default=0)
    conflict_count = fields.Integer(string="Qtd. Conflitos", required=True, default=0)
    message = fields.Text(string="Mensagem")
    validated_at = fields.Datetime(string="Validado Em")
    validated_by = fields.Many2one(
        "res.users",
        string="Validado Por",
        ondelete="restrict",
    )
