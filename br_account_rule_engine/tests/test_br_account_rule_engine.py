if __name__.startswith("odoo.addons."):
    from odoo.tests.common import TransactionCase

    class TestBrAccountRuleEngineInstall(TransactionCase):
        def test_module_is_installed(self):
            module = self.env["ir.module.module"].search(
                [("name", "=", "br_account_rule_engine")],
                limit=1,
            )
            self.assertTrue(module)
            self.assertEqual(module.state, "installed")

        def test_security_and_menu_are_loaded(self):
            self.assertTrue(self.env.ref("br_account_rule_engine.group_br_account_rule_engine_user"))
            self.assertTrue(self.env.ref("br_account_rule_engine.group_br_account_rule_engine_manager"))
            self.assertTrue(self.env.ref("br_account_rule_engine.br_account_rule_engine_menu_root"))
