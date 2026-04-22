if __name__.startswith("odoo.addons."):
    from odoo.tests.common import TransactionCase

    class TestBrFinanceAccountBridgeInstall(TransactionCase):
        def test_models_are_available(self):
            self.assertIn("br.finance.account.event", self.env)
