from datetime import date
import re
from string import Formatter

from odoo import api, fields, models
from odoo.exceptions import ValidationError


PLACEHOLDER_CODE_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")


class BrAccountMessageTemplate(models.Model):
    _name = "br.account.message.template"
    _description = "Modelo de Mensagem Contabil BR"
    _order = "module, event_type, code, id"

    MSG_INVALID_TEMPLATE_SYNTAX = (
        "O modelo deve usar placeholders simples no formato {variavel}."
    )
    MSG_EMPTY_TEMPLATE = "Nao e permitido cadastrar modelo sem texto."
    MSG_INVALID_DATE_RANGE = "A vigencia inicial nao pode ser maior que a final."
    MSG_OVERLAPPING_TEMPLATE = (
        "Ja existe modelo com o mesmo codigo, modulo e evento na mesma vigencia."
    )
    MSG_UNKNOWN_VARIABLE = "O modelo usa variavel inexistente: %s"
    MSG_REQUIRED_VARIABLE = "Variavel obrigatoria sem valor: %s"
    MSG_TEMPLATE_COMPANY_MISMATCH = (
        "O modelo deve pertencer a mesma empresa do lancamento ou ser global."
    )
    MSG_TEMPLATE_OUT_OF_RANGE = (
        "O modelo nao esta vigente para a data do lancamento."
    )

    code = fields.Char(string="Codigo", required=True)
    name = fields.Char(string="Nome", required=True)
    module = fields.Selection(
        [
            ("finance", "Financeiro"),
            ("stock", "Estoque"),
            ("sales", "Vendas"),
            ("purchase", "Compras"),
            ("allocation", "Rateio"),
            ("intercompany", "Intercompanhia"),
            ("general", "Geral"),
        ],
        string="Modulo",
        required=True,
        default="general",
    )
    event_type = fields.Char(string="Tipo de Evento", required=True)
    template_text = fields.Text(string="Texto do Modelo", required=True)
    company_id = fields.Many2one("res.company", string="Empresa")
    date_start = fields.Date(string="Inicio da Vigencia")
    date_end = fields.Date(string="Fim da Vigencia")
    active = fields.Boolean(default=True)

    @staticmethod
    def _extract_placeholder_codes(template_text):
        codes = []
        try:
            parts = Formatter().parse(template_text or "")
        except ValueError as exc:
            raise ValidationError(BrAccountMessageTemplate.MSG_INVALID_TEMPLATE_SYNTAX) from exc
        for _literal, field_name, format_spec, conversion in parts:
            if field_name is None:
                continue
            if format_spec or conversion or not PLACEHOLDER_CODE_RE.match(field_name):
                raise ValidationError(BrAccountMessageTemplate.MSG_INVALID_TEMPLATE_SYNTAX)
            codes.append(field_name)
        return sorted(set(codes))

    @staticmethod
    def _date_ranges_overlap(start_a, end_a, start_b, end_b):
        start_a = start_a or date.min
        end_a = end_a or date.max
        start_b = start_b or date.min
        end_b = end_b or date.max
        return start_a <= end_b and start_b <= end_a

    @staticmethod
    def _value_is_present(value):
        if value is False or value is None or value == "":
            return False
        return True

    def _check_template_applicability(self, move=None, line=None):
        self.ensure_one()
        company = False
        posting_date = False
        if line:
            company = line.company_id or (move.company_id if move else False)
            posting_date = line.date or (move.date if move else False)
        elif move:
            company = move.company_id
            posting_date = move.date
        if self.company_id and company and self.company_id != company:
            raise ValidationError(self.MSG_TEMPLATE_COMPANY_MISMATCH)
        if posting_date and (
            (self.date_start and posting_date < self.date_start)
            or (self.date_end and posting_date > self.date_end)
        ):
            raise ValidationError(self.MSG_TEMPLATE_OUT_OF_RANGE)

    def _get_render_context(self, move=None, line=None, origin=None, rule=None, posting_run=None):
        self.ensure_one()
        if not origin:
            for model_name, record_id in (
                (line.document_model if line else False, line.document_id if line else False),
                (move.origin_model if move else False, move.origin_id if move else False),
            ):
                if not model_name or not record_id:
                    continue
                if model_name not in self.env:
                    continue
                origin = self.env[model_name].browse(record_id).exists()
                if origin:
                    break
        if line:
            company = line.company_id or (move.company_id if move else self.env.company)
        elif move:
            company = move.company_id
        else:
            company = self.env.company
        return {
            "origin": origin,
            "rule": rule,
            "posting_run": posting_run,
            "move": move,
            "line": line,
            "company": company,
            "system": {
                "today": fields.Date.context_today(self),
                "now": fields.Datetime.now(),
                "user": self.env.user,
            },
        }

    def _resolve_variable_value(self, variable, context):
        self.ensure_one()
        root_by_source_type = {
            "origin": "origin",
            "rule": "rule",
            "posting_run": "posting_run",
            "account_move": "move",
            "account_move_line": "line",
            "company": "company",
            "system": "system",
        }
        root_name = root_by_source_type[variable.source_type]
        value = context[root_name]
        path_parts = (variable.source_path or "").split(".")
        if path_parts and path_parts[0] == root_name:
            path_parts = path_parts[1:]
        for part in path_parts:
            if value in (False, None):
                return False
            if isinstance(value, dict):
                value = value.get(part)
                continue
            if isinstance(value, models.BaseModel):
                if not value:
                    return False
                if len(value) > 1:
                    value = value[:1]
                if part not in value._fields:
                    return False
                value = value[part]
                continue
            value = getattr(value, part, False)
        if isinstance(value, models.BaseModel):
            if not value:
                return False
            if len(value) > 1:
                return ", ".join(value.mapped("display_name"))
            return value.display_name
        return value

    def _format_variable_value(self, variable, value):
        self.ensure_one()
        if not self._value_is_present(value):
            return ""
        if variable.data_type == "datetime" and hasattr(value, "strftime"):
            return value.strftime("%Y-%m-%d %H:%M:%S")
        if variable.data_type == "date" and hasattr(value, "strftime"):
            return value.strftime("%Y-%m-%d")
        return str(value)

    def _get_placeholder_variables(self):
        self.ensure_one()
        codes = self._extract_placeholder_codes(self.template_text)
        variables = self.env["br.account.message.variable"].with_context(active_test=False).search(
            [("code", "in", codes)]
        )
        variables_by_code = {variable.code: variable for variable in variables}
        missing_codes = [code for code in codes if code not in variables_by_code]
        if missing_codes:
            raise ValidationError(self.MSG_UNKNOWN_VARIABLE % missing_codes[0])
        return codes, variables_by_code

    def render_message(self, *, move=None, line=None, origin=None, rule=None, posting_run=None):
        self.ensure_one()
        self._check_template_applicability(move=move, line=line)
        codes, variables_by_code = self._get_placeholder_variables()
        context = self._get_render_context(
            move=move,
            line=line,
            origin=origin,
            rule=rule,
            posting_run=posting_run,
        )
        rendered_values = {}
        for code in codes:
            variable = variables_by_code[code]
            value = self._resolve_variable_value(variable, context)
            if not self._value_is_present(value):
                if self._value_is_present(variable.default_value):
                    value = variable.default_value
                elif variable.required:
                    raise ValidationError(self.MSG_REQUIRED_VARIABLE % variable.code)
                else:
                    value = ""
            rendered_values[code] = self._format_variable_value(variable, value)
        try:
            return (self.template_text or "").format_map(rendered_values)
        except (KeyError, ValueError) as exc:
            raise ValidationError(self.MSG_INVALID_TEMPLATE_SYNTAX) from exc

    @api.constrains("template_text")
    def _check_template_text(self):
        for record in self:
            if not (record.template_text or "").strip():
                raise ValidationError(record.MSG_EMPTY_TEMPLATE)
            record._get_placeholder_variables()

    @api.constrains("date_start", "date_end")
    def _check_date_range(self):
        for record in self:
            if record.date_start and record.date_end and record.date_start > record.date_end:
                raise ValidationError(record.MSG_INVALID_DATE_RANGE)

    @api.constrains("code", "module", "event_type", "company_id", "date_start", "date_end")
    def _check_overlapping_templates(self):
        for record in self:
            same_templates = self.with_context(active_test=False).search(
                [
                    ("id", "!=", record.id),
                    ("code", "=", record.code),
                    ("module", "=", record.module),
                    ("event_type", "=", record.event_type),
                    ("company_id", "=", record.company_id.id or False),
                ]
            )
            if any(
                self._date_ranges_overlap(
                    record.date_start,
                    record.date_end,
                    other.date_start,
                    other.date_end,
                )
                for other in same_templates
            ):
                raise ValidationError(record.MSG_OVERLAPPING_TEMPLATE)


class BrAccountMessageVariable(models.Model):
    _name = "br.account.message.variable"
    _description = "Variavel de Mensagem Contabil BR"
    _order = "code, id"

    MSG_DUPLICATE_CODE = "O codigo da variavel deve ser unico."

    _message_variable_code_uniq = models.Constraint(
        "unique(code)",
        MSG_DUPLICATE_CODE,
    )

    code = fields.Char(string="Codigo", required=True)
    name = fields.Char(string="Nome", required=True)
    source_type = fields.Selection(
        [
            ("origin", "Origem"),
            ("rule", "Regra"),
            ("posting_run", "Execucao"),
            ("account_move", "Lancamento"),
            ("account_move_line", "Linha de Lancamento"),
            ("company", "Empresa"),
            ("system", "Sistema"),
        ],
        string="Tipo de Origem",
        required=True,
    )
    source_path = fields.Char(string="Caminho da Origem", required=True)
    data_type = fields.Selection(
        [
            ("char", "Texto"),
            ("date", "Data"),
            ("datetime", "Data e Hora"),
            ("float", "Decimal"),
            ("monetary", "Monetario"),
            ("integer", "Inteiro"),
        ],
        string="Tipo de Dado",
        required=True,
    )
    required = fields.Boolean(string="Obrigatoria", required=True, default=False)
    default_value = fields.Char(string="Valor Padrao")
    active = fields.Boolean(default=True)
