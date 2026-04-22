{
    "name": "Contabilidade BR - Conciliacao",
    "summary": "Modulo opcional de conciliacao para a suite contabil BR",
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
        "views/br_account_journal_views.xml",
        "views/br_account_reconciliation_views.xml",
        "wizards/br_account_reconciliation_undo_wizard_views.xml",
    ],
    "installable": True,
    "application": False,
}
