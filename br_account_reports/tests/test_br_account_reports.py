if __name__.startswith("odoo.addons."):
    from odoo.tests.common import TransactionCase

    class TestBrAccountReportsInstall(TransactionCase):
        def test_module_is_installed(self):
            module = self.env["ir.module.module"].search(
                [("name", "=", "br_account_reports")],
                limit=1,
            )
            self.assertTrue(module)
            self.assertEqual(module.state, "installed")

        def test_security_and_menu_are_loaded(self):
            self.assertTrue(self.env.ref("br_account_reports.group_br_account_reports_user"))
            self.assertTrue(self.env.ref("br_account_reports.group_br_account_reports_manager"))
            self.assertTrue(self.env.ref("br_account_reports.br_account_reports_menu_root"))
