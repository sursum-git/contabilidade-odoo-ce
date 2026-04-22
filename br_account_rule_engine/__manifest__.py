{
    "name": "Contabilidade BR - Motor de Regras",
    "summary": "Estrutura inicial do motor de regras contabil BR",
    "version": "19.0.1.0.0",
    "category": "Contabilidade",
    "license": "LGPL-3",
    "author": "Sursum Corda",
    "depends": [
        "br_account_core",
    ],
    "data": [
        "security/security.xml",
        "security/ir.model.access.csv",
        "views/menu.xml",
        "views/br_account_rule_views.xml",
        "views/br_account_posting_views.xml",
        "views/br_account_origin_link_views.xml",
    ],
    "installable": True,
    "application": False,
}
