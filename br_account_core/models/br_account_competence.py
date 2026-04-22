from odoo import api, fields, models
from odoo.exceptions import ValidationError


class BrAccountCompetence(models.Model):
    _name = "br.account.competence"
    _description = "Competencia Contabil BR"
    _order = "date_start desc, id desc"

    MSG_DUPLICATE_COMPETENCE = (
        "Ja existe uma competencia para a empresa e periodo informados."
    )
    MSG_OPEN_WITHOUT_POSTING = "Competencias abertas devem permitir lancamento."
    MSG_DRAFT_POSTING = "Competencia em rascunho nao aceita lancamentos."
    MSG_CLOSED_POSTING = "Competencia fechada nao aceita lancamentos."
    MSG_BLOCKED_POSTING = "Competencia bloqueada nao aceita lancamentos."
    MSG_CONCILIATION_POSTING = (
        "Competencia em conciliacao aceita apenas ajuste, supervisor ou liberacao explicita."
    )
    MSG_UNBALANCED_POSTED_MOVES = (
        "Nao e permitido fechar competencia com lancamentos postados desequilibrados."
    )
    MSG_PENDING_ROUTINES = "Nao e permitido fechar competencia com rotinas pendentes."
    MSG_PENDING_RECONCILIATION = (
        "Nao e permitido fechar competencia com conciliacoes pendentes."
    )

    company_id = fields.Many2one(
        "res.company",
        string="Empresa",
        required=True,
        default=lambda self: self.env.company,
        index=True,
    )
    calendar_period_id = fields.Many2one(
        "br.account.calendar.period",
        string="Periodo",
        required=True,
        ondelete="restrict",
        index=True,
    )
    calendar_id = fields.Many2one(
        "br.account.calendar",
        string="Calendario",
        related="calendar_period_id.calendar_id",
        store=True,
        readonly=True,
    )
    code = fields.Char(string="Codigo", required=True)
    name = fields.Char(string="Nome", required=True)
    date_start = fields.Date(
        string="Data Inicial",
        related="calendar_period_id.date_start",
        store=True,
        readonly=True,
    )
    date_end = fields.Date(
        string="Data Final",
        related="calendar_period_id.date_end",
        store=True,
        readonly=True,
    )
    state = fields.Selection(
        [
            ("draft", "Rascunho"),
            ("open", "Aberta"),
            ("conciliation", "Conciliacao"),
            ("closed", "Fechada"),
            ("blocked", "Bloqueada"),
        ],
        string="Estado",
        required=True,
        default="draft",
        index=True,
    )
    allow_posting = fields.Boolean(string="Permite Lancamento", default=False)
    allow_adjustment_entries = fields.Boolean(
        string="Permite Ajuste em Conciliacao",
        default=False,
    )
    requires_reconciliation_check = fields.Boolean(
        string="Exige Validacao de Conciliacao",
        default=False,
    )
    closed_at = fields.Datetime(string="Fechado Em", copy=False)
    closed_by = fields.Many2one("res.users", string="Fechado Por", copy=False)
    reopened_at = fields.Datetime(string="Reaberto Em", copy=False)
    reopened_by = fields.Many2one("res.users", string="Reaberto Por", copy=False)
    move_ids = fields.One2many(
        "br.account.move",
        "competence_id",
        string="Lancamentos",
    )

    @api.constrains("company_id", "calendar_period_id")
    def _check_unique_company_period(self):
        for record in self:
            if not record.company_id or not record.calendar_period_id:
                continue
            duplicate_domain = [
                ("id", "!=", record.id),
                ("company_id", "=", record.company_id.id),
                ("calendar_period_id", "=", record.calendar_period_id.id),
            ]
            if self.search_count(duplicate_domain):
                raise ValidationError(self.MSG_DUPLICATE_COMPETENCE)

    @api.constrains("state", "allow_posting")
    def _check_open_allows_posting(self):
        for record in self:
            if record.state == "open" and not record.allow_posting:
                raise ValidationError(self.MSG_OPEN_WITHOUT_POSTING)

    def _check_move_allowed(self, move):
        self.ensure_one()
        if self.state == "draft":
            raise ValidationError(self.MSG_DRAFT_POSTING)
        if self.state == "closed":
            raise ValidationError(self.MSG_CLOSED_POSTING)
        if self.state == "blocked":
            raise ValidationError(self.MSG_BLOCKED_POSTING)
        if self.state == "open":
            if not self.allow_posting:
                raise ValidationError(self.MSG_OPEN_WITHOUT_POSTING)
            return True
        if self.state == "conciliation":
            if move.is_adjustment_entry:
                return True
            if self.env.user.has_group("br_account_core.group_br_account_core_supervisor"):
                return True
            if self.allow_adjustment_entries:
                return True
            raise ValidationError(self.MSG_CONCILIATION_POSTING)
        return True

    def _has_pending_routines(self):
        self.ensure_one()
        return False

    def _has_pending_reconciliation(self):
        self.ensure_one()
        return False

    def _check_close_ready(self):
        self.ensure_one()
        unbalanced_moves = self.move_ids.filtered(
            lambda move: move.state == "posted" and not move.is_balanced
        )
        if unbalanced_moves:
            raise ValidationError(self.MSG_UNBALANCED_POSTED_MOVES)
        if self._has_pending_routines():
            raise ValidationError(self.MSG_PENDING_ROUTINES)
        if self.requires_reconciliation_check and self._has_pending_reconciliation():
            raise ValidationError(self.MSG_PENDING_RECONCILIATION)

    def action_set_draft(self):
        self.write({"state": "draft", "allow_posting": False})
        return True

    def action_open(self):
        self.write({"state": "open", "allow_posting": True})
        return True

    def action_start_conciliation(self):
        self.write({"state": "conciliation", "allow_posting": False})
        return True

    def action_close(self):
        now = fields.Datetime.now()
        for record in self:
            record._check_close_ready()
            record.write(
                {
                    "state": "closed",
                    "allow_posting": False,
                    "closed_at": now,
                    "closed_by": self.env.user.id,
                }
            )
        return True

    def action_reopen(self):
        now = fields.Datetime.now()
        self.write(
            {
                "state": "open",
                "allow_posting": True,
                "reopened_at": now,
                "reopened_by": self.env.user.id,
            }
        )
        return True

    def action_block(self):
        self.write({"state": "blocked", "allow_posting": False})
        return True
