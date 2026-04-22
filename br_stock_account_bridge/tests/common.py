if __name__.startswith("odoo.addons."):
    from odoo.addons.br_account_rule_engine.tests.common import BrAccountRuleEngineTestMixin

    class BrStockAccountBridgeTestMixin(BrAccountRuleEngineTestMixin):
        def _create_stock_bridge_context(self):
            ctx = self._create_rule_engine_context()
            ctx["item"] = self._create_item(name="Item Estoque", company_id=self.env.company)
            ctx["value_class"] = self._create_value_class(
                name="Classe Estoque",
                origin_scope="stock",
                company_id=self.env.company,
            )
            ctx["alt_debit_account"] = self._create_account(
                ctx["debit_account"].plan_id,
                code="9.5",
                name="Conta Debito Estoque Alternativa",
                allow_posting=True,
            )
            return ctx

        def _stock_rule_lines(
            self,
            ctx,
            *,
            debit_account=False,
            credit_account=False,
            amount_source="stock_cost",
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

        def _create_stock_rule(
            self,
            ctx,
            *,
            stock_event_type="incoming",
            posting_mode="analytic",
            line_vals=False,
            **extra_vals,
        ):
            return self._create_rule(
                ctx,
                module="stock",
                origin_model="br.stock.account.event",
                posting_mode=posting_mode,
                stock_operation_type=stock_event_type,
                line_vals=line_vals or self._stock_rule_lines(ctx),
                **extra_vals,
            )

        def _create_stock_event(self, ctx, **extra_vals):
            stock_cost = extra_vals.pop("stock_cost", 100.0)
            values = {
                "name": extra_vals.pop("name", "Evento de Estoque"),
                "company_id": extra_vals.pop("company_id", self.env.company),
                "stock_event_type": extra_vals.pop("stock_event_type", "incoming"),
                "movement_date": extra_vals.pop("movement_date", "2026-11-10"),
                "document_date": extra_vals.pop("document_date", "2026-11-10"),
                "gross_value": extra_vals.pop("gross_value", stock_cost),
                "net_value": extra_vals.pop("net_value", stock_cost),
                "stock_cost": stock_cost,
                "product_type": extra_vals.pop("product_type", "stockable"),
                "cost_center_id": extra_vals.pop("cost_center_id", ctx["cost_center"]),
                "item_id": extra_vals.pop("item_id", ctx["item"]),
                "value_class_id": extra_vals.pop("value_class_id", ctx["value_class"]),
            }
            values.update(extra_vals)
            return self.env["br.stock.account.event"].create(self._serialize_vals(values))
