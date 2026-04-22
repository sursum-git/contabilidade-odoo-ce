from odoo import api, fields, models
from odoo.exceptions import ValidationError


class BrAccountCalendarPeriod(models.Model):
    _name = "br.account.calendar.period"
    _description = "Periodo de Calendario Contabil BR"
    _order = "calendar_id, sequence, date_start, id"

    MSG_INVALID_DATES = "A data inicial deve ser menor ou igual a data final."
    MSG_OVERLAPPING_PERIOD = "Nao e permitido sobrepor periodos no mesmo calendario."
    MSG_CHANGE_CLOSED_PERIOD = (
        "Nao e permitido alterar datas de um periodo com competencia fechada vinculada."
    )
    MSG_DELETE_USED_PERIOD = "Nao e permitido excluir um periodo usado em competencia."

    calendar_id = fields.Many2one(
        "br.account.calendar",
        string="Calendario",
        required=True,
        ondelete="restrict",
        index=True,
    )
    code = fields.Char(string="Codigo", required=True)
    name = fields.Char(string="Nome", required=True)
    date_start = fields.Date(string="Data Inicial", required=True)
    date_end = fields.Date(string="Data Final", required=True)
    sequence = fields.Integer(string="Sequencia", required=True)
    year = fields.Integer(string="Ano", required=True)
    month = fields.Integer(string="Mes")
    quarter = fields.Integer(string="Trimestre")
    is_adjustment = fields.Boolean(string="Periodo de Ajuste", default=False)
    active = fields.Boolean(default=True)
    competence_ids = fields.One2many(
        "br.account.competence",
        "calendar_period_id",
        string="Competencias",
    )

    @api.constrains("date_start", "date_end")
    def _check_date_range(self):
        for record in self:
            if record.date_start and record.date_end and record.date_start > record.date_end:
                raise ValidationError(self.MSG_INVALID_DATES)

    @api.constrains("calendar_id", "date_start", "date_end")
    def _check_no_overlap(self):
        for record in self:
            if not record.calendar_id or not record.date_start or not record.date_end:
                continue
            overlap_domain = [
                ("id", "!=", record.id),
                ("calendar_id", "=", record.calendar_id.id),
                ("date_start", "<=", record.date_end),
                ("date_end", ">=", record.date_start),
            ]
            if self.with_context(active_test=False).search_count(overlap_domain):
                raise ValidationError(self.MSG_OVERLAPPING_PERIOD)

    def write(self, vals):
        if "date_start" in vals or "date_end" in vals:
            for record in self:
                if record.competence_ids.filtered(lambda competence: competence.state == "closed"):
                    raise ValidationError(self.MSG_CHANGE_CLOSED_PERIOD)
        return super().write(vals)

    def unlink(self):
        competence_count = self.env["br.account.competence"].search_count(
            [("calendar_period_id", "in", self.ids)]
        )
        if competence_count:
            raise ValidationError(self.MSG_DELETE_USED_PERIOD)
        return super().unlink()
