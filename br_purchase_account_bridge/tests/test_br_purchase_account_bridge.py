if __name__.startswith("odoo.addons."):
    from odoo.tests.common import TransactionCase

    class TestBrPurchaseAccountBridgeInstall(TransactionCase):
        def test_models_are_available(self):
            self.assertIn("br.purchase.account.event", self.env)
