from collections import defaultdict

from odoo import api, fields, models
from odoo.tools.float_utils import float_is_zero


class BrAccountJournalReportWizard(models.TransientModel):
    _name = "br.account.journal.report.wizard"
    _description = "Assistente de Relatorio de Diario Contabil BR"

    name = fields.Char(default="Diario")
    company_id = fields.Many2one(
        "res.company",
        string="Empresa",
        required=True,
        default=lambda self: self.env.company,
    )
    competence_id = fields.Many2one(
        "br.account.competence",
        string="Competencia",
        ondelete="restrict",
    )
    date_start = fields.Date(string="Data Inicial")
    date_end = fields.Date(string="Data Final")
    journal_id = fields.Many2one(
        "br.account.journal",
        string="Diario",
        ondelete="restrict",
    )
    state = fields.Selection(
        [
            ("all", "Todos"),
            ("draft", "Rascunho"),
            ("posted", "Postado"),
            ("reversed", "Estornado"),
            ("cancelled", "Cancelado"),
        ],
        string="Estado",
        required=True,
        default="posted",
    )
    line_ids = fields.One2many(
        "br.account.journal.report.line",
        "wizard_id",
        string="Linhas",
    )

    @api.onchange("competence_id")
    def _onchange_competence(self):
        if self.competence_id:
            self.date_start = self.competence_id.date_start
            self.date_end = self.competence_id.date_end

    def action_load_lines(self):
        for wizard in self:
            domain = [("company_id", "=", wizard.company_id.id)]
            if wizard.competence_id:
                domain.append(("competence_id", "=", wizard.competence_id.id))
            if wizard.date_start:
                domain.append(("date", ">=", wizard.date_start))
            if wizard.date_end:
                domain.append(("date", "<=", wizard.date_end))
            if wizard.journal_id:
                domain.append(("move_id.journal_id", "=", wizard.journal_id.id))
            if wizard.state != "all":
                domain.append(("move_id.state", "=", wizard.state))
            move_lines = self.env["br.account.move.line"].search(
                domain,
                order="date, move_id, sequence, id",
            )
            wizard.write({"line_ids": [(5, 0, 0)]})
            wizard.write(
                {
                    "line_ids": [
                        (
                            0,
                            0,
                            {
                                "date": line.date,
                                "move_name": line.move_id.name,
                                "journal_id": line.move_id.journal_id.id,
                                "account_id": line.account_id.id,
                                "history": line.history or line.move_id.history or False,
                                "debit": line.debit,
                                "credit": line.credit,
                                "currency_id": (
                                    line.transaction_currency_id.id
                                    or line.posting_currency_id.id
                                ),
                                "origin_ref": (
                                    f"{line.move_id.origin_model}:{line.move_id.origin_id}"
                                    if line.move_id.origin_model and line.move_id.origin_id
                                    else line.move_id.source_ref or False
                                ),
                            },
                        )
                        for line in move_lines
                    ]
                }
            )
        return True


class BrAccountJournalReportLine(models.TransientModel):
    _name = "br.account.journal.report.line"
    _description = "Linha do Relatorio de Diario Contabil BR"
    _order = "date, id"

    wizard_id = fields.Many2one(
        "br.account.journal.report.wizard",
        required=True,
        ondelete="cascade",
    )
    date = fields.Date(string="Data", required=True)
    move_name = fields.Char(string="Lancamento", required=True)
    journal_id = fields.Many2one("br.account.journal", string="Diario")
    account_id = fields.Many2one("br.account.account", string="Conta")
    history = fields.Text(string="Historico")
    debit = fields.Float(string="Debito")
    credit = fields.Float(string="Credito")
    currency_id = fields.Many2one("res.currency", string="Moeda")
    origin_ref = fields.Char(string="Origem")


class BrAccountLedgerReportWizard(models.TransientModel):
    _name = "br.account.ledger.report.wizard"
    _description = "Assistente de Relatorio de Razao Contabil BR"

    name = fields.Char(default="Razao")
    company_id = fields.Many2one(
        "res.company",
        string="Empresa",
        required=True,
        default=lambda self: self.env.company,
    )
    account_id = fields.Many2one(
        "br.account.account",
        string="Conta",
        required=True,
        ondelete="restrict",
    )
    date_start = fields.Date(string="Data Inicial", required=True)
    date_end = fields.Date(string="Data Final", required=True)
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
        string="Classe",
        ondelete="restrict",
    )
    opening_balance = fields.Float(string="Saldo Anterior", readonly=True)
    closing_balance = fields.Float(string="Saldo Final", readonly=True)
    line_ids = fields.One2many(
        "br.account.ledger.report.line",
        "wizard_id",
        string="Linhas",
    )

    def _get_account_ids(self):
        self.ensure_one()
        if self.account_id.allow_posting:
            return [self.account_id.id]
        return self.account_id.get_descendant_account_ids(include_self=True)

    def _get_domain(self):
        self.ensure_one()
        domain = [
            ("company_id", "=", self.company_id.id),
            ("move_id.state", "=", "posted"),
            ("account_id", "in", self._get_account_ids()),
        ]
        if self.cost_center_id:
            domain.append(("cost_center_id", "=", self.cost_center_id.id))
        if self.item_id:
            domain.append(("item_id", "=", self.item_id.id))
        if self.value_class_id:
            domain.append(("value_class_id", "=", self.value_class_id.id))
        return domain

    def action_load_lines(self):
        for wizard in self:
            base_domain = wizard._get_domain()
            previous_lines = self.env["br.account.move.line"].search(
                base_domain + [("date", "<", wizard.date_start)]
            )
            current_lines = self.env["br.account.move.line"].search(
                base_domain
                + [("date", ">=", wizard.date_start), ("date", "<=", wizard.date_end)],
                order="date, move_id, sequence, id",
            )
            balance = sum(previous_lines.mapped("balance"))
            line_commands = []
            for line in current_lines:
                balance += line.balance
                line_commands.append(
                    (
                        0,
                        0,
                        {
                            "date": line.date,
                            "move_name": line.move_id.name,
                            "history": line.history or line.move_id.history or False,
                            "debit": line.debit,
                            "credit": line.credit,
                            "running_balance": balance,
                        },
                    )
                )
            wizard.write(
                {
                    "opening_balance": sum(previous_lines.mapped("balance")),
                    "closing_balance": balance,
                    "line_ids": [(5, 0, 0)] + line_commands,
                }
            )
        return True


class BrAccountLedgerReportLine(models.TransientModel):
    _name = "br.account.ledger.report.line"
    _description = "Linha do Relatorio de Razao Contabil BR"
    _order = "date, id"

    wizard_id = fields.Many2one(
        "br.account.ledger.report.wizard",
        required=True,
        ondelete="cascade",
    )
    date = fields.Date(string="Data", required=True)
    move_name = fields.Char(string="Lancamento", required=True)
    history = fields.Text(string="Historico")
    debit = fields.Float(string="Debito")
    credit = fields.Float(string="Credito")
    running_balance = fields.Float(string="Saldo")


class BrAccountTrialBalanceWizard(models.TransientModel):
    _name = "br.account.trial.balance.wizard"
    _description = "Assistente de Relatorio de Balancete Contabil BR"

    name = fields.Char(default="Balancete")
    company_id = fields.Many2one(
        "res.company",
        string="Empresa",
        required=True,
        default=lambda self: self.env.company,
    )
    competence_id = fields.Many2one(
        "br.account.competence",
        string="Competencia",
        ondelete="restrict",
    )
    date_start = fields.Date(string="Data Inicial")
    date_end = fields.Date(string="Data Final")
    account_plan_id = fields.Many2one(
        "br.account.account.plan",
        string="Plano",
        required=True,
        ondelete="restrict",
    )
    account_code_start = fields.Char(string="Conta Inicial")
    account_code_end = fields.Char(string="Conta Final")
    level = fields.Integer(string="Nivel")
    include_without_movement = fields.Boolean(
        string="Incluir sem Movimento",
        default=False,
    )
    line_ids = fields.One2many(
        "br.account.trial.balance.line",
        "wizard_id",
        string="Linhas",
    )

    @api.onchange("competence_id")
    def _onchange_competence(self):
        if self.competence_id:
            self.date_start = self.competence_id.date_start
            self.date_end = self.competence_id.date_end

    def _get_target_accounts(self):
        self.ensure_one()
        accounts = self.account_plan_id.account_ids.filtered("active").sorted(
            key=lambda account: (account.code, account.id)
        )
        if self.account_code_start:
            accounts = accounts.filtered(lambda account: account.code >= self.account_code_start)
        if self.account_code_end:
            accounts = accounts.filtered(lambda account: account.code <= self.account_code_end)
        if self.level:
            accounts = accounts.filtered(lambda account: account.level <= self.level)
        return accounts

    def action_load_lines(self):
        for wizard in self:
            target_accounts = wizard._get_target_accounts()
            if not target_accounts:
                wizard.write({"line_ids": [(5, 0, 0)]})
                continue
            account_ids = target_accounts.ids
            path_records = self.env["br.account.account.path"].search(
                [
                    ("plan_id", "=", wizard.account_plan_id.id),
                    ("ancestor_account_id", "in", account_ids),
                ]
            )
            descendants_by_account = defaultdict(set)
            for path in path_records:
                descendants_by_account[path.ancestor_account_id.id].add(
                    path.descendant_account_id.id
                )

            base_domain = [
                ("company_id", "=", wizard.company_id.id),
                ("move_id.state", "=", "posted"),
                ("account_id.plan_id", "=", wizard.account_plan_id.id),
            ]
            previous_groups = self.env["br.account.move.line"]._read_group(
                base_domain + [("date", "<", wizard.date_start)],
                groupby=["account_id"],
                aggregates=["debit:sum", "credit:sum"],
            )
            period_groups = self.env["br.account.move.line"]._read_group(
                base_domain
                + [("date", ">=", wizard.date_start), ("date", "<=", wizard.date_end)],
                groupby=["account_id"],
                aggregates=["debit:sum", "credit:sum"],
            )
            previous_map = {
                account.id: {
                    "debit": debit,
                    "credit": credit,
                }
                for account, debit, credit in previous_groups
                if account
            }
            period_map = {
                account.id: {
                    "debit": debit,
                    "credit": credit,
                }
                for account, debit, credit in period_groups
                if account
            }

            line_commands = []
            for account in target_accounts:
                descendant_ids = descendants_by_account.get(account.id, {account.id})
                opening_balance = sum(
                    previous_map.get(desc_id, {}).get("debit", 0.0)
                    - previous_map.get(desc_id, {}).get("credit", 0.0)
                    for desc_id in descendant_ids
                )
                debit_total = sum(
                    period_map.get(desc_id, {}).get("debit", 0.0)
                    for desc_id in descendant_ids
                )
                credit_total = sum(
                    period_map.get(desc_id, {}).get("credit", 0.0)
                    for desc_id in descendant_ids
                )
                ending_balance = opening_balance + debit_total - credit_total
                if not wizard.include_without_movement and all(
                    float_is_zero(
                        value,
                        precision_rounding=wizard.company_id.currency_id.rounding or 0.01,
                    )
                    for value in (
                        opening_balance,
                        debit_total,
                        credit_total,
                        ending_balance,
                    )
                ):
                    continue
                line_commands.append(
                    (
                        0,
                        0,
                        {
                            "account_id": account.id,
                            "code": account.code,
                            "name": account.name,
                            "level": account.level,
                            "opening_balance": opening_balance,
                            "debit_total": debit_total,
                            "credit_total": credit_total,
                            "ending_balance": ending_balance,
                        },
                    )
                )
            wizard.write({"line_ids": [(5, 0, 0)] + line_commands})
        return True


class BrAccountTrialBalanceLine(models.TransientModel):
    _name = "br.account.trial.balance.line"
    _description = "Linha do Relatorio de Balancete Contabil BR"
    _order = "code, id"

    wizard_id = fields.Many2one(
        "br.account.trial.balance.wizard",
        required=True,
        ondelete="cascade",
    )
    account_id = fields.Many2one("br.account.account", string="Conta")
    code = fields.Char(string="Codigo", required=True)
    name = fields.Char(string="Descricao", required=True)
    level = fields.Integer(string="Nivel")
    opening_balance = fields.Float(string="Saldo Anterior")
    debit_total = fields.Float(string="Debito")
    credit_total = fields.Float(string="Credito")
    ending_balance = fields.Float(string="Saldo Final")
