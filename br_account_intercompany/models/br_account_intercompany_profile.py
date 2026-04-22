from odoo import api, fields, models
from odoo.exceptions import ValidationError

from .common import date_ranges_overlap


class BrAccountIntercompanyProfile(models.Model):
    _name = "br.account.intercompany.profile"
    _description = "Perfil de Intercompanhia Contabil BR"
    _order = "date_start desc, id desc"

    MSG_INVALID_DATE_RANGE = "A vigencia inicial do perfil deve ser menor ou igual a final."
    MSG_SAME_COMPANY = "Empresa origem e relacionada devem ser diferentes."
    MSG_ACCOUNT_COMPANY = "As contas reciprocas do perfil devem pertencer a empresa origem."
    MSG_JOURNAL_COMPANY = "O diario padrao do perfil deve pertencer a empresa origem."
    MSG_OVERLAP = "Nao e permitido duplicar perfil intercompany na mesma vigencia."
    MSG_MULTIPLE_ACTIVE = (
        "Existe mais de um perfil intercompany ativo para a mesma relacao e vigencia."
    )

    company_id = fields.Many2one(
        "res.company",
        string="Empresa Origem",
        required=True,
        default=lambda self: self.env.company,
        ondelete="restrict",
        index=True,
    )
    related_company_id = fields.Many2one(
        "res.company",
        string="Empresa Relacionada",
        required=True,
        ondelete="restrict",
        index=True,
    )
    receivable_account_id = fields.Many2one(
        "br.account.account",
        string="Intercompany a Receber",
        required=True,
        ondelete="restrict",
    )
    payable_account_id = fields.Many2one(
        "br.account.account",
        string="Intercompany a Pagar",
        required=True,
        ondelete="restrict",
    )
    default_journal_id = fields.Many2one(
        "br.account.journal",
        string="Diario Padrao",
        required=True,
        ondelete="restrict",
    )
    date_start = fields.Date(string="Vigencia Inicial", required=True, index=True)
    date_end = fields.Date(string="Vigencia Final", index=True)
    active = fields.Boolean(default=True)

    @api.constrains("date_start", "date_end")
    def _check_date_range(self):
        for record in self:
            if record.date_end and record.date_start > record.date_end:
                raise ValidationError(record.MSG_INVALID_DATE_RANGE)

    @api.constrains(
        "company_id",
        "related_company_id",
        "receivable_account_id",
        "payable_account_id",
        "default_journal_id",
    )
    def _check_scope(self):
        for record in self:
            if record.company_id == record.related_company_id:
                raise ValidationError(record.MSG_SAME_COMPANY)
            for account in (
                record.receivable_account_id,
                record.payable_account_id,
            ):
                if account.company_id and account.company_id != record.company_id:
                    raise ValidationError(record.MSG_ACCOUNT_COMPANY)
            if record.default_journal_id.company_id != record.company_id:
                raise ValidationError(record.MSG_JOURNAL_COMPANY)

    @api.constrains("company_id", "related_company_id", "date_start", "date_end")
    def _check_overlapping_profiles(self):
        for record in self:
            overlapping = self.search(
                [
                    ("id", "!=", record.id),
                    ("company_id", "=", record.company_id.id),
                    ("related_company_id", "=", record.related_company_id.id),
                ]
            )
            for other in overlapping:
                if date_ranges_overlap(
                    record.date_start,
                    record.date_end,
                    other.date_start,
                    other.date_end,
                ):
                    raise ValidationError(record.MSG_OVERLAP)

    @api.model
    def get_active_profile(self, *, company, related_company, on_date):
        profiles = self.search(
            [
                ("company_id", "=", company.id),
                ("related_company_id", "=", related_company.id),
                ("active", "=", True),
                ("date_start", "<=", on_date),
                "|",
                ("date_end", "=", False),
                ("date_end", ">=", on_date),
            ],
            order="date_start desc, id desc",
            limit=2,
        )
        if len(profiles) > 1:
            raise ValidationError(self.MSG_MULTIPLE_ACTIVE)
        return profiles[:1]
