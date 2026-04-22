if __name__.startswith("odoo.addons."):
    from odoo.tests.common import TransactionCase

    class TestBrAccountIntercompanyInstall(TransactionCase):
        def test_models_are_available(self):
            self.env["br.account.intercompany.profile"]
            self.env["br.account.intercompany.rule"]
            self.env["br.account.intercompany.transaction"]
