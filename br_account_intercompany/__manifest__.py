{
    "name": "Contabilidade BR - Intercompanhia",
    "summary": "Transacoes intercompanhia para a suite contabil BR",
    "version": "19.0.1.0.0",
    "category": "Contabilidade",
    "license": "LGPL-3",
    "author": "Sursum Corda",
    "depends": [
        "br_account_core",
        "br_account_rule_engine",
    ],
    "data": [
        "security/security.xml",
        "security/ir.model.access.csv",
        "views/menu.xml",
        "views/br_account_intercompany_profile_views.xml",
        "views/br_account_intercompany_rule_views.xml",
        "views/br_account_intercompany_transaction_views.xml",
        "views/br_account_move_views.xml",
    ],
    "installable": True,
    "application": False,
}
