from odoo import api, fields, models
from odoo.exceptions import ValidationError


class BrAccountJournal(models.Model):
    _name = "br.account.journal"
    _description = "Diario Contabil BR"
    _order = "code, id"

    MSG_DUPLICATE_CODE = "O codigo do diario deve ser unico por empresa."
    MSG_DEFAULT_DEBIT_COMPANY = (
        "A conta padrao de debito deve pertencer a mesma empresa do diario."
    )
    MSG_DEFAULT_CREDIT_COMPANY = (
        "A conta padrao de credito deve pertencer a mesma empresa do diario."
    )

    _journal_code_uniq = models.Constraint(
        "unique(company_id, code)",
        MSG_DUPLICATE_CODE,
    )

    code = fields.Char(string="Codigo", required=True)
    name = fields.Char(string="Nome", required=True)
    type = fields.Selection(
        [
            ("general", "Geral"),
            ("bank", "Banco"),
            ("cash", "Caixa"),
            ("sales", "Vendas"),
            ("purchase", "Compras"),
            ("stock", "Estoque"),
            ("adjustment", "Ajuste"),
            ("closing", "Fechamento"),
        ],
        string="Tipo",
        required=True,
    )
    company_id = fields.Many2one(
        "res.company",
        string="Empresa",
        required=True,
        default=lambda self: self.env.company,
        index=True,
    )
    default_debit_account_id = fields.Many2one(
        "br.account.account",
        string="Conta Padrao Debito",
        ondelete="restrict",
    )
    default_credit_account_id = fields.Many2one(
        "br.account.account",
        string="Conta Padrao Credito",
        ondelete="restrict",
    )
    allow_manual_entries = fields.Boolean(
        string="Permite Lancamentos Manuais",
        default=True,
    )
    allow_reconciliation = fields.Boolean(
        string="Permite Conciliacao",
        default=False,
    )
    active = fields.Boolean(default=True)

    @api.constrains("company_id", "default_debit_account_id")
    def _check_default_debit_company(self):
        for record in self:
            if (
                record.default_debit_account_id
                and record.default_debit_account_id.company_id
                and record.default_debit_account_id.company_id != record.company_id
            ):
                raise ValidationError(self.MSG_DEFAULT_DEBIT_COMPANY)

    @api.constrains("company_id", "default_credit_account_id")
    def _check_default_credit_company(self):
        for record in self:
            if (
                record.default_credit_account_id
                and record.default_credit_account_id.company_id
                and record.default_credit_account_id.company_id != record.company_id
            ):
                raise ValidationError(self.MSG_DEFAULT_CREDIT_COMPANY)
