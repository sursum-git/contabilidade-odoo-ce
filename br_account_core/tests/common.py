if __name__.startswith("odoo.addons."):
    class BrAccountCoreTestMixin:
        def _get_index_names(self, table_name):
            self.env.cr.execute(
                """
                SELECT indexname
                FROM pg_indexes
                WHERE schemaname = current_schema()
                  AND tablename = %s
                """,
                [table_name],
            )
            return {row[0] for row in self.env.cr.fetchall()}

        def _assert_indexes_exist(self, table_name, expected_names):
            missing = set(expected_names) - self._get_index_names(table_name)
            self.assertFalse(
                missing,
                f"Indexes ausentes em {table_name}: {sorted(missing)}",
            )

        def _next_code(self, model_name, prefix):
            model = self.env[model_name].with_context(active_test=False)
            return f"{prefix}{model.search_count([]) + 1}"

        def _serialize_vals(self, values):
            serialized = {}
            for key, value in values.items():
                if hasattr(value, "id"):
                    serialized[key] = value.id
                else:
                    serialized[key] = value
            return serialized

        def _get_currency(self, code):
            currency = self.env["res.currency"].with_context(active_test=False).search(
                [("name", "=", code)],
                limit=1,
            )
            self.assertTrue(currency)
            return currency

        def _create_calendar(self, **extra_vals):
            values = {
                "code": extra_vals.pop("code", self._next_code("br.account.calendar", "CAL")),
                "name": extra_vals.pop("name", "Calendario Contabil"),
                "type": extra_vals.pop("type", "accounting"),
                "company_id": extra_vals.pop("company_id", self.env.company),
            }
            values.update(extra_vals)
            return self.env["br.account.calendar"].create(self._serialize_vals(values))

        def _create_period(
            self,
            calendar,
            *,
            code,
            name,
            date_start,
            date_end,
            sequence,
            year=2026,
            month=None,
            quarter=None,
            is_adjustment=False,
        ):
            values = {
                "calendar_id": calendar,
                "code": code,
                "name": name,
                "date_start": date_start,
                "date_end": date_end,
                "sequence": sequence,
                "year": year,
                "is_adjustment": is_adjustment,
            }
            if month is not None:
                values["month"] = month
            if quarter is not None:
                values["quarter"] = quarter
            return self.env["br.account.calendar.period"].create(self._serialize_vals(values))

        def _create_competence(self, period, *, code, name):
            return self.env["br.account.competence"].create(
                {
                    "company_id": self.env.company.id,
                    "calendar_period_id": period.id,
                    "code": code,
                    "name": name,
                }
            )

        def _create_account_plan(self, **extra_vals):
            values = {
                "code": extra_vals.pop(
                    "code",
                    self._next_code("br.account.account.plan", "AP"),
                ),
                "name": extra_vals.pop("name", "Plano de Contas"),
                "company_id": extra_vals.pop("company_id", self.env.company),
                "date_start": extra_vals.pop("date_start", "2026-01-01"),
                "date_end": extra_vals.pop("date_end", False),
                "version": extra_vals.pop("version", "2026.01"),
            }
            values.update(extra_vals)
            return self.env["br.account.account.plan"].create(self._serialize_vals(values))

        def _create_account(self, plan, **extra_vals):
            values = {
                "plan_id": plan,
                "code": extra_vals.pop(
                    "code",
                    self._next_code("br.account.account", "ACC"),
                ),
                "name": extra_vals.pop("name", "Conta"),
                "allow_posting": extra_vals.pop("allow_posting", False),
                "account_type": extra_vals.pop("account_type", "expense"),
                "nature": extra_vals.pop("nature", "debit"),
                "requires_cost_center": extra_vals.pop("requires_cost_center", False),
                "requires_item": extra_vals.pop("requires_item", False),
                "requires_value_class": extra_vals.pop("requires_value_class", False),
                "allow_reconciliation": extra_vals.pop("allow_reconciliation", False),
            }
            values.update(extra_vals)
            return self.env["br.account.account"].create(self._serialize_vals(values))

        def _create_cost_center_plan(self, **extra_vals):
            values = {
                "code": extra_vals.pop(
                    "code",
                    self._next_code("br.account.cost.center.plan", "CCP"),
                ),
                "name": extra_vals.pop("name", "Plano de Centros"),
                "company_id": extra_vals.pop("company_id", self.env.company),
                "date_start": extra_vals.pop("date_start", "2026-01-01"),
                "date_end": extra_vals.pop("date_end", False),
                "version": extra_vals.pop("version", "2026.01"),
            }
            values.update(extra_vals)
            return self.env["br.account.cost.center.plan"].create(self._serialize_vals(values))

        def _create_cost_center(self, plan, **extra_vals):
            values = {
                "plan_id": plan,
                "code": extra_vals.pop(
                    "code",
                    self._next_code("br.account.cost.center", "CC"),
                ),
                "name": extra_vals.pop("name", "Centro"),
                "allow_posting": extra_vals.pop("allow_posting", False),
            }
            values.update(extra_vals)
            return self.env["br.account.cost.center"].create(self._serialize_vals(values))

        def _create_company_plan(
            self,
            account_plan,
            cost_center_plan,
            *,
            date_start="2026-01-01",
            date_end=False,
        ):
            return self.env["br.account.company.plan"].create(
                {
                    "company_id": self.env.company.id,
                    "account_plan_id": account_plan.id,
                    "cost_center_plan_id": cost_center_plan.id,
                    "date_start": date_start,
                    "date_end": date_end,
                }
            )

        def _create_account_cost_center_matrix(self, account, cost_center, **extra_vals):
            values = {
                "company_id": extra_vals.pop("company_id", self.env.company),
                "account_plan_id": extra_vals.pop("account_plan_id", account.plan_id),
                "cost_center_plan_id": extra_vals.pop(
                    "cost_center_plan_id",
                    cost_center.plan_id,
                ),
                "account_id": extra_vals.pop("account_id", account),
                "cost_center_id": extra_vals.pop("cost_center_id", cost_center),
                "allowed": extra_vals.pop("allowed", True),
                "required": extra_vals.pop("required", False),
                "date_start": extra_vals.pop("date_start", "2026-01-01"),
                "date_end": extra_vals.pop("date_end", False),
                "active": extra_vals.pop("active", True),
                "notes": extra_vals.pop("notes", False),
            }
            values.update(extra_vals)
            return self.env["br.account.account.cost.center.matrix"].create(
                self._serialize_vals(values)
            )

        def _create_journal(self, **extra_vals):
            values = {
                "code": extra_vals.pop(
                    "code",
                    self._next_code("br.account.journal", "J"),
                ),
                "name": extra_vals.pop("name", "Diario Geral"),
                "type": extra_vals.pop("type", "general"),
                "company_id": extra_vals.pop("company_id", self.env.company),
                "allow_manual_entries": extra_vals.pop("allow_manual_entries", True),
                "active": extra_vals.pop("active", True),
            }
            values.update(extra_vals)
            return self.env["br.account.journal"].create(self._serialize_vals(values))

        def _create_message_variable(self, **extra_vals):
            values = {
                "code": extra_vals.pop(
                    "code",
                    self._next_code("br.account.message.variable", "VAR"),
                ),
                "name": extra_vals.pop("name", "Variavel"),
                "source_type": extra_vals.pop("source_type", "account_move"),
                "source_path": extra_vals.pop("source_path", "move.name"),
                "data_type": extra_vals.pop("data_type", "char"),
                "required": extra_vals.pop("required", False),
                "default_value": extra_vals.pop("default_value", False),
                "active": extra_vals.pop("active", True),
            }
            values.update(extra_vals)
            return self.env["br.account.message.variable"].create(values)

        def _create_message_template(self, **extra_vals):
            values = {
                "code": extra_vals.pop(
                    "code",
                    self._next_code("br.account.message.template", "TPL"),
                ),
                "name": extra_vals.pop("name", "Modelo"),
                "module": extra_vals.pop("module", "general"),
                "event_type": extra_vals.pop("event_type", "manual_entry"),
                "template_text": extra_vals.pop(
                    "template_text",
                    "Lancamento {move_name}",
                ),
                "company_id": extra_vals.pop("company_id", False),
                "date_start": extra_vals.pop("date_start", False),
                "date_end": extra_vals.pop("date_end", False),
                "active": extra_vals.pop("active", True),
            }
            values.update(extra_vals)
            return self.env["br.account.message.template"].create(self._serialize_vals(values))

        def _create_item(self, **extra_vals):
            values = {
                "code": extra_vals.pop(
                    "code",
                    self._next_code("br.account.item", "IT"),
                ),
                "name": extra_vals.pop("name", "Item"),
                "type": extra_vals.pop("type", "generic"),
                "company_id": extra_vals.pop("company_id", self.env.company),
            }
            values.update(extra_vals)
            return self.env["br.account.item"].create(self._serialize_vals(values))

        def _create_value_class(self, **extra_vals):
            values = {
                "code": extra_vals.pop(
                    "code",
                    self._next_code("br.account.value.class", "VC"),
                ),
                "name": extra_vals.pop("name", "Classe"),
                "nature": extra_vals.pop("nature", "both"),
                "origin_scope": extra_vals.pop("origin_scope", "general"),
                "company_id": extra_vals.pop("company_id", self.env.company),
            }
            values.update(extra_vals)
            return self.env["br.account.value.class"].create(self._serialize_vals(values))

        def _create_exchange_rate_type(self, **extra_vals):
            values = {
                "code": extra_vals.pop(
                    "code",
                    self._next_code("br.account.exchange.rate.type", "RT"),
                ),
                "name": extra_vals.pop("name", "Taxa"),
                "active": extra_vals.pop("active", True),
            }
            values.update(extra_vals)
            return self.env["br.account.exchange.rate.type"].create(values)

        def _create_exchange_rate(self, **extra_vals):
            values = {
                "currency_id": extra_vals.pop("currency_id"),
                "rate_type_id": extra_vals.pop("rate_type_id"),
                "date": extra_vals.pop("date", "2026-01-01"),
                "company_id": extra_vals.pop("company_id", self.env.company),
                "rate": extra_vals.pop("rate"),
            }
            values.update(extra_vals)
            return self.env["br.account.exchange.rate"].create(self._serialize_vals(values))

        def _create_move(
            self,
            competence,
            journal,
            *,
            name,
            line_vals,
            date=False,
            message_template=False,
            posting_currency=False,
            transaction_currency=False,
            exchange_rate=False,
            exchange_rate_date=False,
            exchange_rate_type=False,
            is_adjustment_entry=False,
            is_automatic=False,
            ref=False,
            history=False,
        ):
            values = {
                "name": name,
                "company_id": competence.company_id,
                "date": date or competence.date_start,
                "competence_id": competence,
                "journal_id": journal,
                "is_adjustment_entry": is_adjustment_entry,
                "is_automatic": is_automatic,
                "ref": ref,
                "history": history,
                "line_ids": [(0, 0, self._serialize_vals(line)) for line in line_vals],
            }
            if message_template:
                values["message_template_id"] = message_template
            if posting_currency:
                values["posting_currency_id"] = posting_currency
            if transaction_currency:
                values["transaction_currency_id"] = transaction_currency
            if exchange_rate:
                values["exchange_rate"] = exchange_rate
            if exchange_rate_date:
                values["exchange_rate_date"] = exchange_rate_date
            if exchange_rate_type:
                values["exchange_rate_type_id"] = exchange_rate_type
            return self.env["br.account.move"].create(self._serialize_vals(values))
