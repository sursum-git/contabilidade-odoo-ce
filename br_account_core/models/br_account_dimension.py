from odoo import fields, models


class BrAccountItem(models.Model):
    _name = "br.account.item"
    _description = "Item Contabil BR"
    _order = "type, code, id"

    MSG_DUPLICATE_CODE = "O codigo do item deve ser unico por empresa e tipo."

    _item_code_uniq = models.Constraint(
        "unique(company_id, type, code)",
        MSG_DUPLICATE_CODE,
    )

    code = fields.Char(string="Codigo", required=True)
    name = fields.Char(string="Nome", required=True)
    type = fields.Selection(
        [
            ("customer", "Cliente"),
            ("supplier", "Fornecedor"),
            ("product", "Produto"),
            ("product_group", "Grupo de Produto"),
            ("stock_group", "Grupo de Estoque"),
            ("service", "Servico"),
            ("contract", "Contrato"),
            ("project", "Projeto"),
            ("vehicle", "Veiculo"),
            ("asset", "Ativo"),
            ("cost_object", "Objeto de Custo"),
            ("generic", "Generico"),
        ],
        string="Tipo",
        required=True,
    )
    company_id = fields.Many2one("res.company", string="Empresa")
    active = fields.Boolean(default=True)
    origin_model = fields.Char(string="Modelo de Origem")
    origin_id = fields.Integer(string="ID de Origem")


class BrAccountValueClass(models.Model):
    _name = "br.account.value.class"
    _description = "Classe de Valor Contabil BR"
    _order = "code, id"

    code = fields.Char(string="Codigo", required=True)
    name = fields.Char(string="Nome", required=True)
    nature = fields.Selection(
        [
            ("debit", "Debito"),
            ("credit", "Credito"),
            ("both", "Ambos"),
        ],
        string="Natureza",
        required=True,
    )
    origin_scope = fields.Selection(
        [
            ("stock", "Estoque"),
            ("finance", "Financeiro"),
            ("sales", "Vendas"),
            ("purchase", "Compras"),
            ("service", "Servico"),
            ("allocation", "Rateio"),
            ("intercompany", "Intercompanhia"),
            ("general", "Geral"),
        ],
        string="Escopo de Origem",
        required=True,
    )
    company_id = fields.Many2one("res.company", string="Empresa")
    active = fields.Boolean(default=True)
