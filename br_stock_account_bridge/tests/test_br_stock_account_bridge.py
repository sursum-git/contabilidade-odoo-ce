if __name__.startswith("odoo.addons."):
    from odoo.tests.common import TransactionCase

    class TestBrStockAccountBridgeInstall(TransactionCase):
        def test_models_are_available(self):
            self.assertIn("br.stock.account.event", self.env)
