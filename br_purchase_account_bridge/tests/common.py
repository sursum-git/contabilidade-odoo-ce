if __name__.startswith("odoo.addons."):
    from odoo.addons.br_account_rule_engine.tests.common import BrAccountRuleEngineTestMixin

    class BrPurchaseAccountBridgeTestMixin(BrAccountRuleEngineTestMixin):
        def _create_purchase_bridge_context(self):
            ctx = self._create_rule_engine_context()
            ctx["partner"] = self.env["res.partner"].create({"name": "Fornecedor Bridge"})
            ctx["item"] = self._create_item(name="Item Compra", company_id=self.env.company)
            ctx["value_class"] = self._create_value_class(
                name="Classe Compra",
                origin_scope="purchase",
                company_id=self.env.company,
            )
            ctx["alt_debit_account"] = self._create_account(
                ctx["debit_account"].plan_id,
                code="9.4",
                name="Conta Debito Compra Alternativa",
                allow_posting=True,
            )
            return ctx

        def _purchase_rule_lines(
            self,
            ctx,
            *,
            debit_account=False,
            credit_account=False,
            amount_source="gross_value",
        ):
            return [
                {
                    "sequence": 10,
                    "entry_type": "debit",
                    "account_definition_type": "fixed",
                    "account_id": debit_account or ctx["debit_account"],
                    "amount_source": amount_source,
                    "cost_center_source": "cost_center_id",
                    "item_source": "item_id",
                    "value_class_source": "value_class_id",
                    "currency_policy": "company",
                    "rate_date_policy": "movement_date",
                },
                {
                    "sequence": 20,
                    "entry_type": "credit",
                    "account_definition_type": "fixed",
                    "account_id": credit_account or ctx["credit_account"],
                    "amount_source": amount_source,
                    "cost_center_source": "cost_center_id",
                    "item_source": "item_id",
                    "value_class_source": "value_class_id",
                    "currency_policy": "company",
                    "rate_date_policy": "movement_date",
                },
            ]

        def _create_purchase_rule(
            self,
            ctx,
            *,
            purchase_event_type="goods_purchase",
            posting_mode="analytic",
            line_vals=False,
            **extra_vals,
        ):
            return self._create_rule(
                ctx,
                module="purchase",
                origin_model="br.purchase.account.event",
                posting_mode=posting_mode,
                movement_type=purchase_event_type,
                line_vals=line_vals or self._purchase_rule_lines(ctx),
                **extra_vals,
            )

        def _create_purchase_event(self, ctx, **extra_vals):
            values = {
                "name": extra_vals.pop("name", "Evento de Compra"),
                "company_id": extra_vals.pop("company_id", self.env.company),
                "purchase_event_type": extra_vals.pop(
                    "purchase_event_type",
                    "goods_purchase",
                ),
                "movement_date": extra_vals.pop("movement_date", "2026-11-10"),
                "document_date": extra_vals.pop("document_date", "2026-11-10"),
                "partner_id": extra_vals.pop("partner_id", ctx["partner"]),
                "partner_type": extra_vals.pop("partner_type", "supplier"),
                "gross_value": extra_vals.pop("gross_value", 100.0),
                "net_value": extra_vals.pop("net_value", 100.0),
                "discount_value": extra_vals.pop("discount_value", 0.0),
                "tax_value": extra_vals.pop("tax_value", 0.0),
                "cost_center_id": extra_vals.pop("cost_center_id", ctx["cost_center"]),
                "item_id": extra_vals.pop("item_id", ctx["item"]),
                "value_class_id": extra_vals.pop("value_class_id", ctx["value_class"]),
            }
            values.update(extra_vals)
            return self.env["br.purchase.account.event"].create(self._serialize_vals(values))
