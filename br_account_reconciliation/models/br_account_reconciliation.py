from odoo import api, fields, models
from odoo.exceptions import ValidationError
from odoo.tools.float_utils import float_compare, float_is_zero


class BrAccountReconciliation(models.Model):
    _inherit = "br.account.reconciliation"
    _order = "date desc, code, id desc"

    MSG_DUPLICATE_CODE = "O codigo da conciliacao deve ser unico por empresa."
    MSG_COMPETENCE_COMPANY = "A competencia da conciliacao deve pertencer a mesma empresa."
    MSG_JOURNAL_COMPANY = "O diario da conciliacao deve pertencer a mesma empresa."
    MSG_ACCOUNT_COMPANY = "A conta da conciliacao deve pertencer a mesma empresa."
    MSG_INVALID_STATE = "A conciliacao nao permite esta operacao no estado atual."
    MSG_MISSING_LINES = "A conciliacao precisa de ao menos uma linha."
    MSG_NO_SELECTED_LINES = "Selecione ao menos uma linha para conciliar."
    MSG_ALREADY_RECONCILED = "A linha contabil ja esta totalmente conciliada."
    MSG_NOT_RECONCILIABLE = "A linha contabil informada nao permite conciliacao."
    MSG_AMOUNT_REQUIRED = "O valor conciliado precisa ser positivo."
    MSG_AMOUNT_ABOVE_OPEN = "Nao e permitido conciliar valor acima do saldo aberto."
    MSG_LINE_COMPANY = "A linha da conciliacao deve pertencer a mesma empresa."
    MSG_LINE_COMPETENCE = "A linha da conciliacao deve pertencer a mesma competencia."
    MSG_LINE_ACCOUNT = "A linha da conciliacao deve pertencer a conta selecionada."
    MSG_LINE_JOURNAL = "A linha da conciliacao deve pertencer ao diario selecionado."
    MSG_CANCEL_RECONCILED = (
        "Conciliacao efetivada deve ser desfeita por wizard, nao por cancelamento direto."
    )
    MSG_UNDO_ONLY_RECONCILED = "Apenas conciliacoes efetivadas podem ser desfeitas."

    _reconciliation_code_uniq = models.Constraint(
        "unique(company_id, code)",
        MSG_DUPLICATE_CODE,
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
    type = fields.Selection(
        [
            ("accounting", "Contabil"),
            ("financial", "Financeira"),
            ("bank", "Bancaria"),
            ("intercompany", "Intercompanhia"),
            ("manual", "Manual"),
        ],
        string="Tipo",
        required=True,
        default="manual",
        index=True,
    )
    date = fields.Date(
        string="Data",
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
    state = fields.Selection(
        [
            ("draft", "Rascunho"),
            ("in_progress", "Em Andamento"),
            ("reconciled", "Conciliada"),
            ("cancelled", "Cancelada"),
        ],
        string="Estado",
        required=True,
        default="draft",
        index=True,
    )
    journal_id = fields.Many2one(
        "br.account.journal",
        string="Diario",
        ondelete="restrict",
    )
    account_id = fields.Many2one(
        "br.account.account",
        string="Conta",
        ondelete="restrict",
    )
    notes = fields.Text(string="Observacoes")
    reconciled_at = fields.Datetime(string="Conciliado Em", copy=False)
    reconciled_by = fields.Many2one(
        "res.users",
        string="Conciliado Por",
        ondelete="restrict",
        copy=False,
    )
    cancelled_at = fields.Datetime(string="Cancelado Em", copy=False)
    cancelled_by = fields.Many2one(
        "res.users",
        string="Cancelado Por",
        ondelete="restrict",
        copy=False,
    )
    cancel_reason = fields.Text(string="Motivo do Desfazimento", copy=False)
    line_ids = fields.One2many(
        "br.account.reconciliation.line",
        "reconciliation_id",
        string="Linhas",
    )

    @api.onchange("journal_id")
    def _onchange_journal_id(self):
        if self.journal_id and self.journal_id.reconciliation_type_default:
            self.type = self.journal_id.reconciliation_type_default

    @api.constrains("company_id", "competence_id")
    def _check_competence_company(self):
        for record in self:
            if record.competence_id.company_id != record.company_id:
                raise ValidationError(record.MSG_COMPETENCE_COMPANY)

    @api.constrains("company_id", "journal_id")
    def _check_journal_company(self):
        for record in self:
            if record.journal_id and record.journal_id.company_id != record.company_id:
                raise ValidationError(record.MSG_JOURNAL_COMPANY)

    @api.constrains("company_id", "account_id")
    def _check_account_company(self):
        for record in self:
            if (
                record.account_id
                and record.account_id.company_id
                and record.account_id.company_id != record.company_id
            ):
                raise ValidationError(record.MSG_ACCOUNT_COMPANY)

    def _ensure_active_state(self):
        self.ensure_one()
        if self.state not in ("draft", "in_progress"):
            raise ValidationError(self.MSG_INVALID_STATE)

    def _validate_selected_lines(self, selected_lines):
        self.ensure_one()
        if not self.line_ids:
            raise ValidationError(self.MSG_MISSING_LINES)
        if not selected_lines:
            raise ValidationError(self.MSG_NO_SELECTED_LINES)
        for line in selected_lines:
            line._validate_reconcile_ready()

    def action_start(self):
        for record in self:
            if record.state != "draft":
                raise ValidationError(record.MSG_INVALID_STATE)
            record.write({"state": "in_progress"})
        return True

    def action_reconcile(self):
        now = fields.Datetime.now()
        for record in self:
            selected_lines = record.line_ids.filtered("selected")
            record._ensure_active_state()
            record._validate_selected_lines(selected_lines)
            for line in selected_lines:
                line._apply_reconciliation(record)
            record.write(
                {
                    "state": "reconciled",
                    "reconciled_at": now,
                    "reconciled_by": self.env.user.id,
                    "cancelled_at": False,
                    "cancelled_by": False,
                    "cancel_reason": False,
                }
            )
        return True

    def action_cancel(self):
        for record in self:
            if record.state == "reconciled":
                raise ValidationError(record.MSG_CANCEL_RECONCILED)
            if record.state == "cancelled":
                continue
            record._ensure_active_state()
            record.write({"state": "cancelled"})
        return True

    def action_open_undo_wizard(self):
        self.ensure_one()
        if self.state != "reconciled":
            raise ValidationError(self.MSG_UNDO_ONLY_RECONCILED)
        return {
            "type": "ir.actions.act_window",
            "name": "Desfazer Conciliacao",
            "res_model": "br.account.reconciliation.undo.wizard",
            "view_mode": "form",
            "target": "new",
            "context": {"default_reconciliation_id": self.id},
        }


class BrAccountReconciliationLine(models.Model):
    _name = "br.account.reconciliation.line"
    _description = "Linha de Conciliacao Contabil BR"
    _order = "reconciliation_id, id"

    _reconciliation_line_unique_move_line = models.Constraint(
        "unique(reconciliation_id, move_line_id)",
        "A mesma linha contabil nao pode ser adicionada duas vezes na mesma conciliacao.",
    )

    reconciliation_id = fields.Many2one(
        "br.account.reconciliation",
        string="Conciliacao",
        required=True,
        ondelete="cascade",
        index=True,
    )
    move_line_id = fields.Many2one(
        "br.account.move.line",
        string="Linha Contabil",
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
    account_id = fields.Many2one(
        "br.account.account",
        string="Conta",
        required=True,
        ondelete="restrict",
        index=True,
    )
    partner_id = fields.Many2one(
        "res.partner",
        string="Parceiro",
        ondelete="restrict",
    )
    debit = fields.Float(string="Debito", digits=(16, 2))
    credit = fields.Float(string="Credito", digits=(16, 2))
    balance = fields.Float(string="Saldo", required=True, digits=(16, 2))
    selected = fields.Boolean(string="Selecionado", required=True, default=True)
    reconciled_amount = fields.Float(
        string="Valor Conciliado",
        required=True,
        default=0.0,
        digits=(16, 2),
    )
    difference_amount = fields.Float(
        string="Diferenca",
        digits=(16, 2),
    )
    origin_model = fields.Char(string="Origem")
    origin_id = fields.Integer(string="ID da Origem")

    @api.model_create_multi
    def create(self, vals_list):
        self._populate_move_line_snapshots(vals_list)
        return super().create(vals_list)

    @api.onchange("move_line_id")
    def _onchange_move_line_id(self):
        if not self.move_line_id:
            return
        snapshot = self._get_move_line_snapshot(self.move_line_id)
        for field_name, value in snapshot.items():
            setattr(self, field_name, value)
        if not self.reconciled_amount:
            self.reconciled_amount = self.move_line_id.open_amount
        self.difference_amount = max(
            self.move_line_id.open_amount - self.reconciled_amount,
            0.0,
        )

    @api.onchange("reconciled_amount", "move_line_id")
    def _onchange_reconciled_amount(self):
        if self.move_line_id:
            self.difference_amount = max(
                self.move_line_id.open_amount - self.reconciled_amount,
                0.0,
            )

    def _get_move_line_snapshot(self, move_line):
        return {
            "company_id": move_line.company_id.id,
            "account_id": move_line.account_id.id,
            "partner_id": move_line.partner_id.id or False,
            "debit": float(move_line.debit or 0.0),
            "credit": float(move_line.credit or 0.0),
            "balance": float(move_line.balance or 0.0),
            "origin_model": move_line.document_model or move_line.move_id.origin_model or False,
            "origin_id": move_line.document_id or move_line.move_id.origin_id or False,
        }

    def _populate_move_line_snapshots(self, vals_list):
        for vals in vals_list:
            move_line = False
            if vals.get("move_line_id"):
                move_line = self.env["br.account.move.line"].browse(vals["move_line_id"])
            if not move_line:
                continue
            snapshot = self._get_move_line_snapshot(move_line)
            for field_name, value in snapshot.items():
                vals.setdefault(field_name, value)
            vals.setdefault("reconciled_amount", move_line.open_amount)
            vals.setdefault(
                "difference_amount",
                max(move_line.open_amount - vals["reconciled_amount"], 0.0),
            )

    def _validate_reconcile_ready(self):
        self.ensure_one()
        reconciliation = self.reconciliation_id
        move_line = self.move_line_id
        if move_line.company_id != reconciliation.company_id:
            raise ValidationError(reconciliation.MSG_LINE_COMPANY)
        if move_line.competence_id != reconciliation.competence_id:
            raise ValidationError(reconciliation.MSG_LINE_COMPETENCE)
        if reconciliation.account_id and move_line.account_id != reconciliation.account_id:
            raise ValidationError(reconciliation.MSG_LINE_ACCOUNT)
        if (
            reconciliation.journal_id
            and move_line.move_id.journal_id != reconciliation.journal_id
        ):
            raise ValidationError(reconciliation.MSG_LINE_JOURNAL)
        if not move_line.is_reconciliable:
            raise ValidationError(reconciliation.MSG_NOT_RECONCILIABLE)
        if float_is_zero(
            move_line.open_amount,
            precision_rounding=move_line.posting_currency_id.rounding or 0.01,
        ):
            raise ValidationError(reconciliation.MSG_ALREADY_RECONCILED)
        if self.reconciled_amount <= 0.0:
            raise ValidationError(reconciliation.MSG_AMOUNT_REQUIRED)
        if (
            float_compare(
                self.reconciled_amount,
                move_line.open_amount,
                precision_rounding=move_line.posting_currency_id.rounding or 0.01,
            )
            > 0
        ):
            raise ValidationError(reconciliation.MSG_AMOUNT_ABOVE_OPEN)

    def _apply_reconciliation(self, reconciliation):
        self.ensure_one()
        move_line = self.move_line_id
        open_before = move_line.open_amount
        move_line.write(
            {
                "reconciled_amount": move_line.reconciled_amount + self.reconciled_amount,
                "last_reconciliation_id": reconciliation.id,
            }
        )
        self.write(
            {
                "difference_amount": max(open_before - self.reconciled_amount, 0.0),
            }
        )
