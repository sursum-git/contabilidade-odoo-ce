if __name__.startswith("odoo.addons."):
    from odoo.tests.common import TransactionCase

    class TestBrAccountAllocationInstall(TransactionCase):
        def test_models_are_available(self):
            self.env["br.account.allocation.matrix"]
            self.env["br.account.allocation.matrix.line"]
            self.env["br.account.allocation.rule"]
