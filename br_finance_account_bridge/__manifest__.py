{
    "name": "Contabilidade BR - Ponte Financeira",
    "summary": "Ponte operacional financeira para o motor contabil BR",
    "version": "19.0.1.0.0",
    "category": "Contabilidade",
    "license": "LGPL-3",
    "author": "Sursum Corda",
    "depends": [
        "br_account_rule_engine",
        "product",
    ],
    "data": [
        "security/security.xml",
        "security/ir.model.access.csv",
        "views/menu.xml",
        "views/br_finance_account_event_views.xml",
    ],
    "installable": True,
    "application": False,
}
