if __name__.startswith("odoo.addons."):
    from odoo.tests.common import TransactionCase

    class TestBrSaleAccountBridgeInstall(TransactionCase):
        def test_models_are_available(self):
            self.assertIn("br.sale.account.event", self.env)
