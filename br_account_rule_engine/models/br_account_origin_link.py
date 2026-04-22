from odoo import api, fields, models
from odoo.exceptions import ValidationError


class BrAccountOriginLink(models.Model):
    _name = "br.account.origin.link"
    _description = "Vinculo de Origem Contabil BR"
    _order = "posting_date desc, id desc"

    MSG_MOVE_COMPANY = "O vinculo de origem deve pertencer a mesma empresa do lancamento."
    MSG_MOVE_LINE_MISMATCH = (
        "A linha contabil do vinculo precisa pertencer ao mesmo lancamento informado."
    )
    MSG_NEGATIVE_AMOUNT = "Os valores do vinculo de origem devem ser nao negativos."

    company_id = fields.Many2one(
        "res.company",
        string="Empresa",
        required=True,
        ondelete="restrict",
        index=True,
    )
    source_module = fields.Char(string="Modulo de Origem", required=True, index=True)
    origin_model = fields.Char(string="Modelo de Origem", required=True, index=True)
    origin_id = fields.Integer(string="ID da Origem", required=True, index=True)
    origin_line_id = fields.Integer(string="ID da Linha de Origem")
    posting_run_id = fields.Many2one(
        "br.account.posting.run",
        string="Execucao",
        ondelete="restrict",
        index=True,
    )
    rule_id = fields.Many2one(
        "br.account.rule",
        string="Regra",
        ondelete="restrict",
        index=True,
    )
    account_move_id = fields.Many2one(
        "br.account.move",
        string="Lancamento",
        required=True,
        ondelete="restrict",
        index=True,
    )
    account_move_line_id = fields.Many2one(
        "br.account.move.line",
        string="Linha Contabil",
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
        index=True,
    )
    amount = fields.Float(string="Valor", required=True, default=0.0)
    debit_amount = fields.Float(string="Valor Debito", default=0.0)
    credit_amount = fields.Float(string="Valor Credito", default=0.0)
    currency_id = fields.Many2one(
        "res.currency",
        string="Moeda Original",
        ondelete="restrict",
    )
    amount_currency = fields.Float(string="Valor em Moeda", digits=(16, 6))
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
    posting_date = fields.Date(string="Data de Contabilizacao", required=True, index=True)
    history_snapshot = fields.Text(string="Historico Congelado")

    def init(self):
        index_definitions = (
            ("br_aol_origin_idx", "origin_model, origin_id"),
            ("br_aol_move_idx", "account_move_id"),
            ("br_aol_posting_run_idx", "posting_run_id"),
            ("br_aol_rule_idx", "rule_id"),
        )
        for index_name, columns in index_definitions:
            self.env.cr.execute(
                f"""
                CREATE INDEX IF NOT EXISTS {index_name}
                ON {self._table} ({columns})
                """
            )

    @api.constrains("company_id", "account_move_id")
    def _check_move_company(self):
        for record in self:
            if record.account_move_id.company_id != record.company_id:
                raise ValidationError(record.MSG_MOVE_COMPANY)

    @api.constrains("account_move_id", "account_move_line_id")
    def _check_move_line_belongs_to_move(self):
        for record in self:
            if (
                record.account_move_line_id
                and record.account_move_line_id.move_id != record.account_move_id
            ):
                raise ValidationError(record.MSG_MOVE_LINE_MISMATCH)

    @api.constrains("amount", "debit_amount", "credit_amount")
    def _check_amounts(self):
        for record in self:
            if (
                record.amount < 0
                or record.debit_amount < 0
                or record.credit_amount < 0
            ):
                raise ValidationError(record.MSG_NEGATIVE_AMOUNT)
