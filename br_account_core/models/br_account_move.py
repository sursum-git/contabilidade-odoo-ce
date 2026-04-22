from odoo import api, fields, models
from odoo.exceptions import ValidationError
from odoo.tools.float_utils import float_compare


class BrAccountMove(models.Model):
    _name = "br.account.move"
    _description = "Lancamento Contabil BR"
    _order = "date desc, name desc, id desc"

    MSG_BALANCED_MOVE = (
        "O total de debitos deve ser igual ao total de creditos na moeda de contabilizacao."
    )
    MSG_COMPANY_MISMATCH = "A empresa do lancamento deve ser a mesma da competencia."
    MSG_DATE_OUT_OF_RANGE = "A data do lancamento deve estar dentro da competencia."
    MSG_JOURNAL_INACTIVE = "Nao e permitido usar diario inativo em novo lancamento."
    MSG_JOURNAL_COMPANY = "O diario deve pertencer a mesma empresa do lancamento."
    MSG_MANUAL_NOT_ALLOWED = (
        "Lancamento manual so e permitido em diario com allow_manual_entries."
    )
    MSG_POSTED_WRITE = (
        "Nao e permitido editar lancamento postado, exceto campos tecnicos de rotina."
    )
    MSG_DELETE_POSTED = (
        "Lancamento postado deve ser tratado por estorno, nao por exclusao."
    )
    MSG_MISSING_LINES = "Lancamento contabil deve possuir ao menos duas linhas."
    MSG_INVALID_REVERSE_STATE = "Apenas lancamentos postados podem ser estornados."
    MSG_ALREADY_REVERSED = "O lancamento ja possui estorno vinculado."

    _posted_write_allowed_fields = {
        "state",
        "reversal_move_id",
        "write_uid",
        "write_date",
    }

    name = fields.Char(string="Numero", required=True)
    date = fields.Date(
        string="Data Contabil",
        required=True,
        default=fields.Date.context_today,
        index=True,
    )
    competence_id = fields.Many2one(
        "br.account.competence",
        string="Competencia",
        required=True,
        ondelete="restrict",
        index=True,
    )
    calendar_period_id = fields.Many2one(
        "br.account.calendar.period",
        string="Periodo",
        related="competence_id.calendar_period_id",
        store=True,
        readonly=True,
    )
    journal_id = fields.Many2one(
        "br.account.journal",
        string="Diario",
        required=True,
        ondelete="restrict",
        index=True,
    )
    company_id = fields.Many2one(
        "res.company",
        string="Empresa",
        required=True,
        default=lambda self: self.env.company,
        index=True,
    )
    state = fields.Selection(
        [
            ("draft", "Rascunho"),
            ("posted", "Postado"),
            ("reversed", "Estornado"),
            ("cancelled", "Cancelado"),
        ],
        string="Estado",
        required=True,
        default="draft",
        index=True,
    )
    ref = fields.Char(string="Referencia")
    history = fields.Text(string="Historico")
    message_template_id = fields.Many2one(
        "br.account.message.template",
        string="Modelo de Mensagem",
        ondelete="restrict",
    )
    origin_model = fields.Char(string="Modelo de Origem")
    origin_id = fields.Integer(string="ID de Origem")
    source_module = fields.Char(string="Modulo de Origem")
    source_ref = fields.Char(string="Referencia Externa")
    is_adjustment_entry = fields.Boolean(string="Lancamento de Ajuste", default=False)
    is_automatic = fields.Boolean(string="Gerado Automaticamente", default=False)
    company_currency_id = fields.Many2one(
        "res.currency",
        string="Moeda da Empresa",
        required=True,
        default=lambda self: self.env.company.currency_id,
        ondelete="restrict",
    )
    posting_currency_id = fields.Many2one(
        "res.currency",
        string="Moeda de Contabilizacao",
        required=True,
        default=lambda self: self.env.company.currency_id,
        ondelete="restrict",
    )
    transaction_currency_id = fields.Many2one(
        "res.currency",
        string="Moeda da Transacao",
        ondelete="restrict",
    )
    exchange_rate = fields.Float(string="Taxa", digits=(16, 8))
    exchange_rate_date = fields.Date(string="Data da Taxa")
    exchange_rate_type_id = fields.Many2one(
        "br.account.exchange.rate.type",
        string="Tipo de Taxa",
        ondelete="restrict",
    )
    line_ids = fields.One2many(
        "br.account.move.line",
        "move_id",
        string="Linhas",
    )
    total_debit = fields.Monetary(
        string="Debito Total",
        currency_field="posting_currency_id",
        compute="_compute_totals",
        store=True,
    )
    total_credit = fields.Monetary(
        string="Credito Total",
        currency_field="posting_currency_id",
        compute="_compute_totals",
        store=True,
    )
    is_balanced = fields.Boolean(
        string="Balanceado",
        compute="_compute_totals",
        store=True,
    )
    reversal_move_id = fields.Many2one(
        "br.account.move",
        string="Lancamento de Estorno",
        ondelete="restrict",
        copy=False,
    )

    @api.depends("line_ids.debit", "line_ids.credit", "posting_currency_id")
    def _compute_totals(self):
        for record in self:
            total_debit = sum(record.line_ids.mapped("debit"))
            total_credit = sum(record.line_ids.mapped("credit"))
            record.total_debit = total_debit
            record.total_credit = total_credit
            record.is_balanced = (
                float_compare(
                    total_debit,
                    total_credit,
                    precision_rounding=record.posting_currency_id.rounding or 0.01,
                )
                == 0
            )

    def _get_effective_company_plan(self):
        self.ensure_one()
        return self.env["br.account.company.plan"].search(
            [
                ("company_id", "=", self.company_id.id),
                ("date_start", "<=", self.date),
                "|",
                ("date_end", "=", False),
                ("date_end", ">=", self.date),
            ],
            limit=1,
        )

    def _check_header_rules(self):
        for record in self:
            if record.competence_id and record.company_id != record.competence_id.company_id:
                raise ValidationError(self.MSG_COMPANY_MISMATCH)
            if (
                record.date
                and record.competence_id
                and (
                    record.date < record.competence_id.date_start
                    or record.date > record.competence_id.date_end
                )
            ):
                raise ValidationError(self.MSG_DATE_OUT_OF_RANGE)
            if not record.journal_id.active:
                raise ValidationError(self.MSG_JOURNAL_INACTIVE)
            if record.journal_id.company_id != record.company_id:
                raise ValidationError(self.MSG_JOURNAL_COMPANY)

    def _render_message_histories(self):
        for record in self:
            if record.message_template_id:
                record.write(
                    {
                        "history": record.message_template_id.render_message(move=record),
                    }
                )
            for line in record.line_ids.filtered("message_template_id"):
                line.write(
                    {
                        "history": line.message_template_id.render_message(
                            move=record,
                            line=line,
                        ),
                    }
                )

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            company = (
                self.env["res.company"].browse(vals["company_id"])
                if vals.get("company_id")
                else self.env.company
            )
            vals.setdefault("company_currency_id", company.currency_id.id)
            vals.setdefault("posting_currency_id", company.currency_id.id)
            if vals.get("journal_id"):
                journal = self.env["br.account.journal"].browse(vals["journal_id"])
                if not journal.active:
                    raise ValidationError(self.MSG_JOURNAL_INACTIVE)
        records = super().create(vals_list)
        records._check_header_rules()
        return records

    def write(self, vals):
        posted_moves = self.filtered(lambda move: move.state == "posted")
        if posted_moves:
            disallowed = set(vals) - self._posted_write_allowed_fields
            if disallowed:
                raise ValidationError(self.MSG_POSTED_WRITE)
        result = super().write(vals)
        self._check_header_rules()
        return result

    def unlink(self):
        if self.filtered(lambda move: move.state == "posted"):
            raise ValidationError(self.MSG_DELETE_POSTED)
        return super().unlink()

    def action_post(self):
        for record in self:
            record._check_header_rules()
            record.competence_id._check_move_allowed(record)
            if not record.is_automatic and not record.journal_id.allow_manual_entries:
                raise ValidationError(self.MSG_MANUAL_NOT_ALLOWED)
            if len(record.line_ids) < 2:
                raise ValidationError(self.MSG_MISSING_LINES)
            record.line_ids._apply_header_defaults()
            record.line_ids._check_business_rules()
            if not record.is_balanced:
                raise ValidationError(self.MSG_BALANCED_MOVE)
            for line in record.line_ids:
                update_vals = {}
                if line.transaction_currency_id:
                    rate = line._resolve_exchange_rate()
                    update_vals["exchange_rate"] = rate
                    if not line.exchange_rate_date:
                        update_vals["exchange_rate_date"] = (
                            line.move_id.exchange_rate_date or line.date
                        )
                    if not line.exchange_rate_type_id and line.move_id.exchange_rate_type_id:
                        update_vals["exchange_rate_type_id"] = line.move_id.exchange_rate_type_id.id
                if update_vals:
                    line.write(update_vals)
            record._render_message_histories()
            record.write({"state": "posted"})
        return True

    def _prepare_reversal_move_values(self):
        self.ensure_one()
        line_vals = []
        for sequence, line in enumerate(
            self.line_ids.sorted(key=lambda item: (item.sequence, item.id)),
            start=1,
        ):
            line_vals.append(
                {
                    "sequence": sequence * 10,
                    "date": self.date,
                    "account_id": line.account_id.id,
                    "debit": line.credit,
                    "credit": line.debit,
                    "history": line.history or self.history or f"Estorno {self.name}",
                    "cost_center_id": line.cost_center_id.id or False,
                    "item_id": line.item_id.id or False,
                    "value_class_id": line.value_class_id.id or False,
                    "partner_id": line.partner_id.id or False,
                    "product_id": line.product_id.id or False,
                    "product_group_id": line.product_group_id or False,
                    "stock_group_id": line.stock_group_id or False,
                    "document_model": self._name,
                    "document_id": self.id,
                    "source_module": self.source_module or "general",
                    "source_ref": f"{self.name}:REV",
                    "transaction_currency_id": line.transaction_currency_id.id or False,
                    "amount_currency": -line.amount_currency,
                    "exchange_rate": line.exchange_rate,
                    "exchange_rate_date": line.exchange_rate_date or False,
                    "exchange_rate_type_id": line.exchange_rate_type_id.id or False,
                }
            )
        move_vals = {
            "name": f"{self.name}-REV",
            "company_id": self.company_id.id,
            "date": self.date,
            "competence_id": self.competence_id.id,
            "journal_id": self.journal_id.id,
            "ref": f"ESTORNO {self.name}",
            "history": self.history or f"Estorno do lancamento {self.name}",
            "origin_model": self._name,
            "origin_id": self.id,
            "source_module": self.source_module or "general",
            "source_ref": f"{self.name}:REV",
            "is_adjustment_entry": self.is_adjustment_entry,
            "is_automatic": True,
            "company_currency_id": self.company_currency_id.id,
            "posting_currency_id": self.posting_currency_id.id,
            "transaction_currency_id": self.transaction_currency_id.id or False,
            "exchange_rate": self.exchange_rate,
            "exchange_rate_date": self.exchange_rate_date or False,
            "exchange_rate_type_id": self.exchange_rate_type_id.id or False,
            "line_ids": [(0, 0, vals) for vals in line_vals],
        }
        return move_vals

    def action_reverse(self):
        reversal_model = self.env["br.account.move"]
        for record in self:
            if record.state != "posted":
                raise ValidationError(record.MSG_INVALID_REVERSE_STATE)
            if record.reversal_move_id:
                raise ValidationError(record.MSG_ALREADY_REVERSED)
            reversal_move = reversal_model.create(record._prepare_reversal_move_values())
            reversal_move.action_post()
            record.write(
                {
                    "state": "reversed",
                    "reversal_move_id": reversal_move.id,
                }
            )
        return True
