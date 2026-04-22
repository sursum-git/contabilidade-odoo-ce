if __name__.startswith("odoo.addons."):
    from odoo.tests.common import TransactionCase

    class TestBrAccountReconciliationInstall(TransactionCase):
        def test_models_are_available(self):
            self.env["br.account.reconciliation"]
            self.env["br.account.reconciliation.line"]
            self.env["br.account.reconciliation.undo.wizard"]
