if __name__.startswith("odoo.addons."):
    from odoo.tests.common import TransactionCase

    class TestBrAccountCoreInstall(TransactionCase):
        def test_module_is_installed(self):
            module = self.env["ir.module.module"].search(
                [("name", "=", "br_account_core")],
                limit=1,
            )
            self.assertTrue(module)
            self.assertEqual(module.state, "installed")

        def test_security_and_menu_are_loaded(self):
            self.assertTrue(self.env.ref("br_account_core.group_br_account_core_user"))
            self.assertTrue(self.env.ref("br_account_core.group_br_account_core_manager"))
            self.assertTrue(self.env.ref("br_account_core.br_account_core_menu_root"))
            self.assertTrue(self.env.ref("br_account_core.br_account_core_menu_config"))
