from odoo import api, fields, models
from odoo.exceptions import ValidationError

from .common import INTERCOMPANY_TRANSACTION_TYPES


class BrAccountIntercompanyRule(models.Model):
    _name = "br.account.intercompany.rule"
    _description = "Regra de Intercompanhia Contabil BR"
    _order = "date_start desc, code, id desc"

    MSG_INVALID_DATE_RANGE = "A vigencia inicial da regra deve ser menor ou igual a final."
    MSG_SAME_COMPANY = "Empresa origem e destino devem ser diferentes."
    MSG_SOURCE_JOURNAL_COMPANY = "O diario origem deve pertencer a empresa origem."
    MSG_TARGET_JOURNAL_COMPANY = "O diario destino deve pertencer a empresa destino."
    MSG_SOURCE_ACCOUNT_COMPANY = "A conta origem deve pertencer a empresa origem."
    MSG_TARGET_ACCOUNT_COMPANY = "A conta destino deve pertencer a empresa destino."
    MSG_SOURCE_DIMENSION_COMPANY = (
        "Centro, item e classe de valor da origem devem pertencer a empresa origem."
    )
    MSG_TARGET_DIMENSION_COMPANY = (
        "Centro, item e classe de valor do destino devem pertencer a empresa destino."
    )
    MSG_MULTIPLE_ACTIVE = (
        "Existe mais de uma regra intercompany ativa para a mesma relacao, tipo e vigencia."
    )

    code = fields.Char(string="Codigo", required=True)
    name = fields.Char(string="Nome", required=True)
    transaction_type = fields.Selection(
        INTERCOMPANY_TRANSACTION_TYPES,
        string="Tipo de Transacao",
        required=True,
        default="manual",
        index=True,
    )
    company_source_id = fields.Many2one(
        "res.company",
        string="Empresa Origem",
        required=True,
        default=lambda self: self.env.company,
        ondelete="restrict",
        index=True,
    )
    company_target_id = fields.Many2one(
        "res.company",
        string="Empresa Destino",
        required=True,
        ondelete="restrict",
        index=True,
    )
    date_start = fields.Date(string="Vigencia Inicial", required=True, index=True)
    date_end = fields.Date(string="Vigencia Final", index=True)
    source_journal_id = fields.Many2one(
        "br.account.journal",
        string="Diario Origem",
        required=True,
        ondelete="restrict",
    )
    target_journal_id = fields.Many2one(
        "br.account.journal",
        string="Diario Destino",
        required=True,
        ondelete="restrict",
    )
    source_account_id = fields.Many2one(
        "br.account.account",
        string="Conta Origem",
        required=True,
        ondelete="restrict",
    )
    target_account_id = fields.Many2one(
        "br.account.account",
        string="Conta Destino",
        required=True,
        ondelete="restrict",
    )
    source_cost_center_id = fields.Many2one(
        "br.account.cost.center",
        string="Centro Origem",
        ondelete="restrict",
    )
    target_cost_center_id = fields.Many2one(
        "br.account.cost.center",
        string="Centro Destino",
        ondelete="restrict",
    )
    source_item_id = fields.Many2one(
        "br.account.item",
        string="Item Origem",
        ondelete="restrict",
    )
    target_item_id = fields.Many2one(
        "br.account.item",
        string="Item Destino",
        ondelete="restrict",
    )
    source_value_class_id = fields.Many2one(
        "br.account.value.class",
        string="Classe Origem",
        ondelete="restrict",
    )
    target_value_class_id = fields.Many2one(
        "br.account.value.class",
        string="Classe Destino",
        ondelete="restrict",
    )
    active = fields.Boolean(default=True)

    @api.constrains("date_start", "date_end")
    def _check_date_range(self):
        for record in self:
            if record.date_end and record.date_start > record.date_end:
                raise ValidationError(record.MSG_INVALID_DATE_RANGE)

    @api.constrains(
        "company_source_id",
        "company_target_id",
        "source_journal_id",
        "target_journal_id",
        "source_account_id",
        "target_account_id",
        "source_cost_center_id",
        "target_cost_center_id",
        "source_item_id",
        "target_item_id",
        "source_value_class_id",
        "target_value_class_id",
    )
    def _check_scope(self):
        for record in self:
            if record.company_source_id == record.company_target_id:
                raise ValidationError(record.MSG_SAME_COMPANY)
            if record.source_journal_id.company_id != record.company_source_id:
                raise ValidationError(record.MSG_SOURCE_JOURNAL_COMPANY)
            if record.target_journal_id.company_id != record.company_target_id:
                raise ValidationError(record.MSG_TARGET_JOURNAL_COMPANY)
            if (
                record.source_account_id.company_id
                and record.source_account_id.company_id != record.company_source_id
            ):
                raise ValidationError(record.MSG_SOURCE_ACCOUNT_COMPANY)
            if (
                record.target_account_id.company_id
                and record.target_account_id.company_id != record.company_target_id
            ):
                raise ValidationError(record.MSG_TARGET_ACCOUNT_COMPANY)
            for field_name in (
                "source_cost_center_id",
                "source_item_id",
                "source_value_class_id",
            ):
                dimension = record[field_name]
                if dimension.company_id and dimension.company_id != record.company_source_id:
                    raise ValidationError(record.MSG_SOURCE_DIMENSION_COMPANY)
            for field_name in (
                "target_cost_center_id",
                "target_item_id",
                "target_value_class_id",
            ):
                dimension = record[field_name]
                if dimension.company_id and dimension.company_id != record.company_target_id:
                    raise ValidationError(record.MSG_TARGET_DIMENSION_COMPANY)

    @api.model
    def get_active_rule(self, *, company_source, company_target, transaction_type, on_date):
        rules = self.search(
            [
                ("company_source_id", "=", company_source.id),
                ("company_target_id", "=", company_target.id),
                ("transaction_type", "=", transaction_type),
                ("active", "=", True),
                ("date_start", "<=", on_date),
                "|",
                ("date_end", "=", False),
                ("date_end", ">=", on_date),
            ],
            order="date_start desc, id desc",
            limit=2,
        )
        if len(rules) > 1:
            raise ValidationError(self.MSG_MULTIPLE_ACTIVE)
        return rules[:1]
