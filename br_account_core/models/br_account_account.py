from datetime import date as dt_date

from odoo import api, fields, models
from odoo.exceptions import ValidationError


def _date_ranges_overlap(start_a, end_a, start_b, end_b):
    end_a = end_a or dt_date.max
    end_b = end_b or dt_date.max
    return start_a <= end_b and start_b <= end_a


class BrAccountAccountPlan(models.Model):
    _name = "br.account.account.plan"
    _description = "Plano de Contas Contabil BR"
    _order = "date_start desc, code, id"

    MSG_OVERLAPPING_PLAN = (
        "A empresa nao pode ter dois planos de contas vigentes na mesma data."
    )
    MSG_INVALID_DATES = "A vigencia inicial deve ser menor ou igual a vigencia final."
    MSG_DELETE_USED_PLAN = "Nao e permitido excluir plano de contas usado em lancamento."

    code = fields.Char(string="Codigo", required=True)
    name = fields.Char(string="Nome", required=True)
    company_id = fields.Many2one("res.company", string="Empresa")
    date_start = fields.Date(string="Vigencia Inicial", required=True)
    date_end = fields.Date(string="Vigencia Final")
    active = fields.Boolean(default=True)
    version = fields.Char(string="Versao")
    notes = fields.Text(string="Observacoes")
    account_ids = fields.One2many("br.account.account", "plan_id", string="Contas")
    path_ids = fields.One2many(
        "br.account.account.path",
        "plan_id",
        string="Paths de Conta",
    )

    @api.constrains("date_start", "date_end")
    def _check_date_range(self):
        for record in self:
            if record.date_end and record.date_start > record.date_end:
                raise ValidationError(self.MSG_INVALID_DATES)

    @api.constrains("company_id", "date_start", "date_end")
    def _check_overlapping_company_plan(self):
        for record in self:
            if not record.company_id or not record.date_start:
                continue
            others = self.with_context(active_test=False).search(
                [
                    ("id", "!=", record.id),
                    ("company_id", "=", record.company_id.id),
                ]
            )
            for other in others:
                if _date_ranges_overlap(
                    record.date_start,
                    record.date_end,
                    other.date_start,
                    other.date_end,
                ):
                    raise ValidationError(self.MSG_OVERLAPPING_PLAN)

    def _rebuild_account_paths(self):
        path_model = (
            self.env["br.account.account.path"]
            .sudo()
            .with_context(allow_path_write=True, active_test=False)
        )
        account_model = self.env["br.account.account"].with_context(active_test=False)
        for plan in self:
            existing_paths = path_model.search([("plan_id", "=", plan.id)])
            if existing_paths:
                existing_paths.unlink()
            accounts = account_model.search([("plan_id", "=", plan.id)])
            vals_list = []
            for account in accounts:
                ancestor = account
                depth = 0
                while ancestor:
                    vals_list.append(
                        {
                            "plan_id": plan.id,
                            "ancestor_account_id": ancestor.id,
                            "descendant_account_id": account.id,
                            "depth": depth,
                            "is_direct": depth == 1,
                            "active": ancestor.active and account.active,
                        }
                    )
                    ancestor = ancestor.parent_id
                    depth += 1
            if vals_list:
                path_model.create(vals_list)

    def unlink(self):
        move_count = self.env["br.account.move.line"].with_context(active_test=False).search_count(
            [("account_id.plan_id", "in", self.ids)]
        )
        if move_count:
            raise ValidationError(self.MSG_DELETE_USED_PLAN)
        return super().unlink()


class BrAccountAccount(models.Model):
    _name = "br.account.account"
    _description = "Conta Contabil BR"
    _order = "plan_id, code, id"

    MSG_DUPLICATE_CODE = "O codigo da conta deve ser unico dentro do plano."
    MSG_POSTING_WITH_CHILDREN = (
        "Conta com filhos nao pode permitir lancamento."
    )
    MSG_PARENT_CYCLE = "Nao e permitido criar ciclo na hierarquia de contas."
    MSG_PARENT_PLAN_MISMATCH = "A conta pai deve pertencer ao mesmo plano."
    MSG_DELETE_USED_ACCOUNT = "Nao e permitido excluir conta usada em lancamento."

    _account_code_uniq = models.Constraint(
        "unique(plan_id, code)",
        MSG_DUPLICATE_CODE,
    )

    plan_id = fields.Many2one(
        "br.account.account.plan",
        string="Plano",
        required=True,
        ondelete="restrict",
        index=True,
    )
    code = fields.Char(string="Codigo", required=True)
    name = fields.Char(string="Nome", required=True)
    parent_id = fields.Many2one(
        "br.account.account",
        string="Pai",
        ondelete="restrict",
        index=True,
    )
    child_ids = fields.One2many("br.account.account", "parent_id", string="Filhos")
    level = fields.Integer(
        string="Nivel",
        compute="_compute_level",
        store=True,
        recursive=True,
    )
    allow_posting = fields.Boolean(string="Permite Lancamento", default=False)
    account_type = fields.Selection(
        [
            ("asset", "Ativo"),
            ("liability", "Passivo"),
            ("equity", "Patrimonio Liquido"),
            ("revenue", "Receita"),
            ("expense", "Despesa"),
            ("cost", "Custo"),
            ("memo", "Memorando"),
        ],
        string="Tipo de Conta",
        required=True,
    )
    nature = fields.Selection(
        [
            ("debit", "Debito"),
            ("credit", "Credito"),
            ("both", "Ambos"),
        ],
        string="Natureza",
        required=True,
    )
    requires_cost_center = fields.Boolean(
        string="Exige Centro de Custo",
        default=False,
    )
    requires_item = fields.Boolean(string="Exige Item Contabil", default=False)
    requires_value_class = fields.Boolean(
        string="Exige Classe de Valor",
        default=False,
    )
    allow_reconciliation = fields.Boolean(string="Permite Conciliacao", default=False)
    reconciliation_required_for_closing = fields.Boolean(
        string="Exige Conciliacao para Fechamento",
        default=False,
    )
    active = fields.Boolean(default=True)
    company_id = fields.Many2one(
        "res.company",
        string="Empresa",
        related="plan_id.company_id",
        store=True,
        readonly=True,
    )

    @api.depends("parent_id", "parent_id.level")
    def _compute_level(self):
        for record in self:
            record.level = (record.parent_id.level or 0) + 1 if record.parent_id else 1

    def _check_parent_rules(self):
        for record in self:
            ancestor = record.parent_id
            while ancestor:
                if ancestor == record:
                    raise ValidationError(self.MSG_PARENT_CYCLE)
                ancestor = ancestor.parent_id
            if record.parent_id and record.parent_id.plan_id != record.plan_id:
                raise ValidationError(self.MSG_PARENT_PLAN_MISMATCH)

    def _check_posting_leaf_rule(self):
        for record in self:
            if record.allow_posting and record.child_ids:
                raise ValidationError(self.MSG_POSTING_WITH_CHILDREN)

    def get_descendant_account_ids(self, include_self=True):
        self.ensure_one()
        path_domain = [("ancestor_account_id", "=", self.id)]
        if not include_self:
            path_domain.append(("depth", ">", 0))
        paths = self.env["br.account.account.path"].with_context(active_test=False).search(
            path_domain
        )
        return paths.mapped("descendant_account_id").ids

    @api.constrains("parent_id", "plan_id")
    def _constrain_parent_rules(self):
        self._check_parent_rules()

    @api.model_create_multi
    def create(self, vals_list):
        records = super().create(vals_list)
        affected_accounts = records | records.mapped("parent_id")
        affected_accounts._check_parent_rules()
        affected_accounts._check_posting_leaf_rule()
        records.mapped("plan_id")._rebuild_account_paths()
        return records

    def write(self, vals):
        old_plans = self.mapped("plan_id")
        old_parents = self.mapped("parent_id")
        result = super().write(vals)
        affected_accounts = self | self.mapped("parent_id") | old_parents
        affected_accounts._check_parent_rules()
        affected_accounts._check_posting_leaf_rule()
        (old_plans | self.mapped("plan_id"))._rebuild_account_paths()
        return result

    def unlink(self):
        line_count = self.env["br.account.move.line"].with_context(active_test=False).search_count(
            [("account_id", "in", self.ids)]
        )
        if line_count:
            raise ValidationError(self.MSG_DELETE_USED_ACCOUNT)
        plans = self.mapped("plan_id")
        result = super().unlink()
        plans._rebuild_account_paths()
        return result


class BrAccountAccountPath(models.Model):
    _name = "br.account.account.path"
    _description = "Caminho de Conta Contabil BR"
    _order = "plan_id, ancestor_account_id, depth, descendant_account_id"

    MSG_MANUAL_WRITE = "A tabela de caminhos de contas nao pode ser editada manualmente."

    _account_path_uniq = models.Constraint(
        "unique(plan_id, ancestor_account_id, descendant_account_id)",
        "Caminho de conta duplicado para o mesmo plano.",
    )

    plan_id = fields.Many2one(
        "br.account.account.plan",
        string="Plano",
        required=True,
        ondelete="cascade",
        index=True,
    )
    ancestor_account_id = fields.Many2one(
        "br.account.account",
        string="Conta Ancestral",
        required=True,
        ondelete="cascade",
        index=True,
    )
    descendant_account_id = fields.Many2one(
        "br.account.account",
        string="Conta Descendente",
        required=True,
        ondelete="cascade",
        index=True,
    )
    depth = fields.Integer(string="Profundidade", required=True)
    is_direct = fields.Boolean(string="Pai Direto", required=True, default=False)
    active = fields.Boolean(default=True)

    def init(self):
        index_definitions = (
            ("br_aap_plan_ancestor_idx", "plan_id, ancestor_account_id"),
            ("br_aap_plan_descendant_idx", "plan_id, descendant_account_id"),
        )
        for index_name, columns in index_definitions:
            self.env.cr.execute(
                f"""
                CREATE INDEX IF NOT EXISTS {index_name}
                ON {self._table} ({columns})
                """
            )

    @api.model_create_multi
    def create(self, vals_list):
        if not self.env.context.get("allow_path_write"):
            raise ValidationError(self.MSG_MANUAL_WRITE)
        return super().create(vals_list)

    def write(self, vals):
        if not self.env.context.get("allow_path_write"):
            raise ValidationError(self.MSG_MANUAL_WRITE)
        return super().write(vals)

    def unlink(self):
        if not self.env.context.get("allow_path_write"):
            raise ValidationError(self.MSG_MANUAL_WRITE)
        return super().unlink()
