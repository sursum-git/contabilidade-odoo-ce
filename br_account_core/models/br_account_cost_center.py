from datetime import date as dt_date

from odoo import api, fields, models
from odoo.exceptions import ValidationError


def _date_ranges_overlap(start_a, end_a, start_b, end_b):
    end_a = end_a or dt_date.max
    end_b = end_b or dt_date.max
    return start_a <= end_b and start_b <= end_a


class BrAccountCostCenterPlan(models.Model):
    _name = "br.account.cost.center.plan"
    _description = "Plano de Centro de Custo Contabil BR"
    _order = "date_start desc, code, id"

    MSG_OVERLAPPING_PLAN = (
        "A empresa nao pode ter dois planos de centro de custo vigentes na mesma data."
    )
    MSG_INVALID_DATES = "A vigencia inicial deve ser menor ou igual a vigencia final."
    MSG_DELETE_USED_PLAN = (
        "Nao e permitido excluir plano de centro de custo usado em lancamento."
    )

    code = fields.Char(string="Codigo", required=True)
    name = fields.Char(string="Nome", required=True)
    company_id = fields.Many2one("res.company", string="Empresa")
    date_start = fields.Date(string="Vigencia Inicial", required=True)
    date_end = fields.Date(string="Vigencia Final")
    active = fields.Boolean(default=True)
    version = fields.Char(string="Versao")
    cost_center_ids = fields.One2many(
        "br.account.cost.center",
        "plan_id",
        string="Centros de Custo",
    )
    path_ids = fields.One2many(
        "br.account.cost.center.path",
        "plan_id",
        string="Paths de Centro",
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

    def _rebuild_cost_center_paths(self):
        path_model = (
            self.env["br.account.cost.center.path"]
            .sudo()
            .with_context(allow_path_write=True, active_test=False)
        )
        center_model = self.env["br.account.cost.center"].with_context(active_test=False)
        for plan in self:
            existing_paths = path_model.search([("plan_id", "=", plan.id)])
            if existing_paths:
                existing_paths.unlink()
            centers = center_model.search([("plan_id", "=", plan.id)])
            vals_list = []
            for center in centers:
                ancestor = center
                depth = 0
                while ancestor:
                    vals_list.append(
                        {
                            "plan_id": plan.id,
                            "ancestor_cost_center_id": ancestor.id,
                            "descendant_cost_center_id": center.id,
                            "depth": depth,
                            "is_direct": depth == 1,
                            "active": ancestor.active and center.active,
                        }
                    )
                    ancestor = ancestor.parent_id
                    depth += 1
            if vals_list:
                path_model.create(vals_list)

    def unlink(self):
        move_count = self.env["br.account.move.line"].with_context(active_test=False).search_count(
            [("cost_center_id.plan_id", "in", self.ids)]
        )
        if move_count:
            raise ValidationError(self.MSG_DELETE_USED_PLAN)
        return super().unlink()


class BrAccountCostCenter(models.Model):
    _name = "br.account.cost.center"
    _description = "Centro de Custo Contabil BR"
    _order = "plan_id, code, id"

    MSG_DUPLICATE_CODE = "O codigo do centro de custo deve ser unico dentro do plano."
    MSG_PARENT_CYCLE = "Nao e permitido criar ciclo na hierarquia de centros."
    MSG_PARENT_PLAN_MISMATCH = "O centro pai deve pertencer ao mesmo plano."
    MSG_DELETE_USED_COST_CENTER = (
        "Nao e permitido excluir centro de custo usado em lancamento."
    )

    _cost_center_code_uniq = models.Constraint(
        "unique(plan_id, code)",
        MSG_DUPLICATE_CODE,
    )

    plan_id = fields.Many2one(
        "br.account.cost.center.plan",
        string="Plano",
        required=True,
        ondelete="restrict",
        index=True,
    )
    code = fields.Char(string="Codigo", required=True)
    name = fields.Char(string="Nome", required=True)
    parent_id = fields.Many2one(
        "br.account.cost.center",
        string="Pai",
        ondelete="restrict",
        index=True,
    )
    child_ids = fields.One2many(
        "br.account.cost.center",
        "parent_id",
        string="Filhos",
    )
    level = fields.Integer(
        string="Nivel",
        compute="_compute_level",
        store=True,
        recursive=True,
    )
    allow_posting = fields.Boolean(string="Permite Lancamento", default=False)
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

    def get_descendant_cost_center_ids(self, include_self=True):
        self.ensure_one()
        path_domain = [("ancestor_cost_center_id", "=", self.id)]
        if not include_self:
            path_domain.append(("depth", ">", 0))
        paths = self.env["br.account.cost.center.path"].with_context(
            active_test=False
        ).search(path_domain)
        return paths.mapped("descendant_cost_center_id").ids

    @api.constrains("parent_id", "plan_id")
    def _constrain_parent_rules(self):
        self._check_parent_rules()

    @api.model_create_multi
    def create(self, vals_list):
        records = super().create(vals_list)
        (records | records.mapped("parent_id"))._check_parent_rules()
        records.mapped("plan_id")._rebuild_cost_center_paths()
        return records

    def write(self, vals):
        old_plans = self.mapped("plan_id")
        old_parents = self.mapped("parent_id")
        result = super().write(vals)
        (self | self.mapped("parent_id") | old_parents)._check_parent_rules()
        (old_plans | self.mapped("plan_id"))._rebuild_cost_center_paths()
        return result

    def unlink(self):
        line_count = self.env["br.account.move.line"].with_context(active_test=False).search_count(
            [("cost_center_id", "in", self.ids)]
        )
        if line_count:
            raise ValidationError(self.MSG_DELETE_USED_COST_CENTER)
        plans = self.mapped("plan_id")
        result = super().unlink()
        plans._rebuild_cost_center_paths()
        return result


class BrAccountCostCenterPath(models.Model):
    _name = "br.account.cost.center.path"
    _description = "Caminho de Centro de Custo Contabil BR"
    _order = "plan_id, ancestor_cost_center_id, depth, descendant_cost_center_id"

    MSG_MANUAL_WRITE = (
        "A tabela de caminhos de centro de custo nao pode ser editada manualmente."
    )

    _cost_center_path_uniq = models.Constraint(
        "unique(plan_id, ancestor_cost_center_id, descendant_cost_center_id)",
        "Caminho de centro de custo duplicado para o mesmo plano.",
    )

    plan_id = fields.Many2one(
        "br.account.cost.center.plan",
        string="Plano",
        required=True,
        ondelete="cascade",
        index=True,
    )
    ancestor_cost_center_id = fields.Many2one(
        "br.account.cost.center",
        string="Centro Ancestral",
        required=True,
        ondelete="cascade",
        index=True,
    )
    descendant_cost_center_id = fields.Many2one(
        "br.account.cost.center",
        string="Centro Descendente",
        required=True,
        ondelete="cascade",
        index=True,
    )
    depth = fields.Integer(string="Profundidade", required=True)
    is_direct = fields.Boolean(string="Pai Direto", required=True, default=False)
    active = fields.Boolean(default=True)

    def init(self):
        index_definitions = (
            ("br_accp_plan_ancestor_idx", "plan_id, ancestor_cost_center_id"),
            ("br_accp_plan_descendant_idx", "plan_id, descendant_cost_center_id"),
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
