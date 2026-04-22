from collections import defaultdict

from odoo import api, fields, models
from odoo.exceptions import ValidationError


class BrAccountPostingRun(models.Model):
    _name = "br.account.posting.run"
    _description = "Execucao de Rotina Contabil BR"
    _order = "date_start desc, id desc"

    MSG_INVALID_DATE_RANGE = "A data inicial da rotina deve ser menor ou igual a final."
    MSG_COMPETENCE_CLOSED = "Nao e permitido executar rotina em competencia fechada."
    MSG_COMPETENCE_COMPANY = "A competencia da rotina deve pertencer a mesma empresa."
    MSG_INVALID_STATE = "A rotina so pode ser executada a partir do estado draft."
    MSG_NO_COMPETENCE = "Nao existe competencia valida para contabilizar a data informada."
    MSG_NO_RULE = "Nenhuma regra contabil valida foi encontrada para a origem."
    MSG_NO_ORIGIN_LINK = "Lancamento automatico deve gerar ao menos um vinculo de origem."
    MSG_MOVE_LINK_MISMATCH = (
        "Nao foi possivel reconciliar os vinculos de origem com as linhas contabilizadas."
    )

    name = fields.Char(string="Nome", required=True)
    company_id = fields.Many2one(
        "res.company",
        string="Empresa",
        required=True,
        default=lambda self: self.env.company,
        ondelete="restrict",
        index=True,
    )
    module = fields.Selection(
        [
            ("finance", "Financeiro"),
            ("stock", "Estoque"),
            ("sales", "Vendas"),
            ("purchase", "Compras"),
            ("service", "Servico"),
            ("allocation", "Rateio"),
            ("intercompany", "Intercompanhia"),
            ("general", "Geral"),
        ],
        string="Modulo",
        required=True,
        default="general",
        index=True,
    )
    routine_type = fields.Selection(
        [
            ("daily", "Diaria"),
            ("monthly", "Mensal"),
            ("manual", "Manual"),
        ],
        string="Tipo de Rotina",
        required=True,
        default="manual",
        index=True,
    )
    date_start = fields.Date(string="Data Inicial", required=True, index=True)
    date_end = fields.Date(string="Data Final", required=True, index=True)
    competence_id = fields.Many2one(
        "br.account.competence",
        string="Competencia",
        ondelete="restrict",
    )
    calendar_id = fields.Many2one(
        "br.account.calendar",
        string="Calendario",
        ondelete="restrict",
    )
    calendar_period_id = fields.Many2one(
        "br.account.calendar.period",
        string="Periodo",
        ondelete="restrict",
    )
    state = fields.Selection(
        [
            ("draft", "Rascunho"),
            ("running", "Em Execucao"),
            ("done", "Concluida"),
            ("done_with_errors", "Concluida com Erros"),
            ("cancelled", "Cancelada"),
        ],
        string="Estado",
        required=True,
        default="draft",
        index=True,
    )
    started_at = fields.Datetime(string="Iniciado Em")
    finished_at = fields.Datetime(string="Finalizado Em")
    user_id = fields.Many2one(
        "res.users",
        string="Usuario",
        required=True,
        default=lambda self: self.env.user,
        ondelete="restrict",
    )
    total_records = fields.Integer(string="Total", required=True, default=0)
    processed_records = fields.Integer(string="Processados", required=True, default=0)
    success_records = fields.Integer(string="Sucesso", required=True, default=0)
    error_records = fields.Integer(string="Erros", required=True, default=0)
    log = fields.Text(string="Resumo")
    log_ids = fields.One2many(
        "br.account.posting.log",
        "posting_run_id",
        string="Registros",
    )
    move_ids = fields.One2many(
        "br.account.move",
        "account_posting_run_id",
        string="Lancamentos",
    )

    @api.constrains("date_start", "date_end")
    def _check_date_range(self):
        for record in self:
            if record.date_start > record.date_end:
                raise ValidationError(record.MSG_INVALID_DATE_RANGE)

    @api.constrains("competence_id", "company_id")
    def _check_competence_company(self):
        for record in self:
            if record.competence_id and record.competence_id.company_id != record.company_id:
                raise ValidationError(record.MSG_COMPETENCE_COMPANY)

    def _ensure_ready_to_run(self):
        self.ensure_one()
        if self.state != "draft":
            raise ValidationError(self.MSG_INVALID_STATE)
        if self.competence_id and self.competence_id.state == "closed":
            raise ValidationError(self.MSG_COMPETENCE_CLOSED)

    def _get_origin_date_field(self, model):
        for field_name in ("movement_date", "date", "document_date", "accounting_date"):
            if field_name in model._fields:
                return field_name
        return False

    def _iter_pending_origins(self):
        self.ensure_one()
        rule_model = self.env["br.account.rule"].with_context(active_test=False)
        active_rules = rule_model.search(
            [
                ("active", "=", True),
                ("company_id", "=", self.company_id.id),
                ("module", "=", self.module),
                ("routine_type", "=", self.routine_type),
                ("date_start", "<=", self.date_end),
                "|",
                ("date_end", "=", False),
                ("date_end", ">=", self.date_start),
            ]
        )
        collected = []
        for origin_model in set(active_rules.mapped("origin_model")):
            if origin_model not in self.env:
                continue
            model = self.env[origin_model].sudo().with_context(active_test=False)
            date_field = self._get_origin_date_field(model)
            if not date_field:
                continue
            domain = [
                (date_field, ">=", self.date_start),
                (date_field, "<=", self.date_end),
            ]
            if "company_id" in model._fields:
                domain.append(("company_id", "=", self.company_id.id))
            if "accounting_state" in model._fields:
                domain.append(("accounting_state", "=", "pending"))
            collected.extend(model.search(domain, order=f"{date_field}, id"))
        return collected

    def _resolve_competence(self, origin_date):
        self.ensure_one()
        if self.competence_id:
            return self.competence_id
        competence = self.env["br.account.competence"].search(
            [
                ("company_id", "=", self.company_id.id),
                ("date_start", "<=", origin_date),
                ("date_end", ">=", origin_date),
            ],
            limit=1,
        )
        if not competence:
            raise ValidationError(self.MSG_NO_COMPETENCE)
        if competence.state == "closed":
            raise ValidationError(self.MSG_COMPETENCE_CLOSED)
        return competence

    def _safe_model_value(self, origin, field_name):
        if field_name not in origin._fields:
            return False
        return origin[field_name]

    def _update_origin_accounting(self, origin, values):
        allowed_values = {}
        for field_name, value in values.items():
            if field_name not in origin._fields:
                continue
            allowed_values[field_name] = value.id if hasattr(value, "id") else value
        if allowed_values:
            origin.sudo().write(allowed_values)

    def _create_log(self, origin, *, status, message, rule=False, move=False):
        self.ensure_one()
        self.env["br.account.posting.log"].create(
            {
                "posting_run_id": self.id,
                "company_id": self.company_id.id,
                "origin_model": origin._name,
                "origin_id": origin.id,
                "rule_id": rule.id if rule else False,
                "status": status,
                "message": message,
                "account_move_id": move.id if move else False,
            }
        )

    def _build_line_payload(self, origin, rule, rule_line, *, move_date):
        amount = rule_line.resolve_amount(origin, posting_run=self)
        if not amount:
            return False
        account = rule_line.resolve_account(origin)
        cost_center = rule_line.resolve_dimension(
            origin,
            "cost_center_source",
            "br.account.cost.center",
        )
        item = rule_line.resolve_dimension(origin, "item_source", "br.account.item")
        value_class = rule_line.resolve_dimension(
            origin,
            "value_class_source",
            "br.account.value.class",
        )
        line_vals = {
            "sequence": rule_line.sequence,
            "date": move_date,
            "account_id": account.id,
            "debit": amount if rule_line.entry_type == "debit" else 0.0,
            "credit": amount if rule_line.entry_type == "credit" else 0.0,
            "message_template_id": rule_line.message_template_id.id or False,
            "cost_center_id": cost_center.id if cost_center else False,
            "item_id": item.id if item else False,
            "value_class_id": value_class.id if value_class else False,
        }
        if rule_line.currency_policy == "origin":
            currency = self._safe_model_value(origin, "transaction_currency_id")
            amount_currency = self._safe_model_value(origin, "amount_currency")
            exchange_rate = float(self._safe_model_value(origin, "exchange_rate") or 0.0)
            if currency:
                signed_amount_currency = abs(float(amount_currency or 0.0))
                if rule_line.entry_type == "credit":
                    signed_amount_currency *= -1
                line_vals.update(
                    {
                        "transaction_currency_id": currency.id,
                        "amount_currency": signed_amount_currency,
                        "exchange_rate": exchange_rate,
                        "exchange_rate_date": rule_line.resolve_rate_date(origin, self),
                    }
                )
        return line_vals

    def _resolve_origin_payload(self, origin, rule):
        self.ensure_one()
        origin_date = self.env["br.account.rule"]._get_origin_date(origin)
        competence = self._resolve_competence(origin_date)
        move_date = origin_date if rule.posting_mode == "analytic" else self.date_end
        line_vals = []
        for rule_line in rule.line_ids.sorted("sequence"):
            payload = self._build_line_payload(origin, rule, rule_line, move_date=move_date)
            if payload:
                line_vals.append(payload)
        return {
            "origin": origin,
            "rule": rule,
            "origin_date": origin_date,
            "competence": competence,
            "move_date": move_date,
            "line_vals": line_vals,
        }

    def _line_signature(self, line_vals):
        return (
            line_vals["sequence"],
            line_vals["account_id"],
            line_vals.get("cost_center_id") or False,
            line_vals.get("item_id") or False,
            line_vals.get("value_class_id") or False,
            line_vals.get("message_template_id") or False,
            line_vals.get("transaction_currency_id") or False,
            line_vals.get("exchange_rate") or 0.0,
            line_vals.get("exchange_rate_date") or False,
        )

    def _aggregate_summary_lines(self, payloads):
        line_map = {}
        for payload in payloads:
            for line_vals in payload["line_vals"]:
                key = self._line_signature(line_vals)
                if key not in line_map:
                    line_map[key] = dict(line_vals)
                    continue
                line_map[key]["debit"] += line_vals["debit"]
                line_map[key]["credit"] += line_vals["credit"]
                line_map[key]["amount_currency"] = (
                    line_map[key].get("amount_currency", 0.0)
                    + line_vals.get("amount_currency", 0.0)
                )
        return [line_map[key] for key in sorted(line_map)]

    def _move_line_signature(self, move_line):
        return (
            move_line.sequence,
            move_line.account_id.id,
            move_line.cost_center_id.id or False,
            move_line.item_id.id or False,
            move_line.value_class_id.id or False,
            move_line.message_template_id.id or False,
            move_line.transaction_currency_id.id or False,
            move_line.exchange_rate or 0.0,
            move_line.exchange_rate_date or False,
        )

    def _prepare_origin_link_values(
        self,
        *,
        payload,
        move,
        move_line,
        line_vals,
        posting_mode,
    ):
        debit_amount = float(line_vals.get("debit") or 0.0)
        credit_amount = float(line_vals.get("credit") or 0.0)
        return {
            "company_id": self.company_id.id,
            "source_module": self.module,
            "origin_model": payload["origin"]._name,
            "origin_id": payload["origin"].id,
            "posting_run_id": self.id,
            "rule_id": payload["rule"].id,
            "account_move_id": move.id,
            "account_move_line_id": move_line.id,
            "posting_mode": posting_mode,
            "amount": debit_amount or credit_amount,
            "debit_amount": debit_amount,
            "credit_amount": credit_amount,
            "currency_id": (
                line_vals.get("transaction_currency_id")
                or move_line.transaction_currency_id.id
                or False
            ),
            "amount_currency": float(line_vals.get("amount_currency") or 0.0),
            "cost_center_id": line_vals.get("cost_center_id") or False,
            "item_id": line_vals.get("item_id") or False,
            "value_class_id": line_vals.get("value_class_id") or False,
            "posting_date": move.date,
            "history_snapshot": move_line.history or move.history or False,
        }

    def _create_origin_links(self, payloads, move, *, posting_mode):
        self.ensure_one()
        move_line_map = defaultdict(list)
        for move_line in move.line_ids.sorted(key=lambda line: (line.sequence, line.id)):
            move_line_map[self._move_line_signature(move_line)].append(move_line)

        allocation_map = {
            signature: list(lines)
            for signature, lines in move_line_map.items()
        }
        link_vals_list = []
        for payload in payloads:
            for line_vals in payload["line_vals"]:
                signature = self._line_signature(line_vals)
                if posting_mode == "analytic":
                    candidates = allocation_map.get(signature, [])
                    if not candidates:
                        raise ValidationError(self.MSG_MOVE_LINK_MISMATCH)
                    move_line = candidates.pop(0)
                else:
                    candidates = move_line_map.get(signature, [])
                    if not candidates:
                        raise ValidationError(self.MSG_MOVE_LINK_MISMATCH)
                    move_line = candidates[0]
                link_vals_list.append(
                    self._prepare_origin_link_values(
                        payload=payload,
                        move=move,
                        move_line=move_line,
                        line_vals=line_vals,
                        posting_mode=posting_mode,
                    )
                )
        if not link_vals_list:
            raise ValidationError(self.MSG_NO_ORIGIN_LINK)
        self.env["br.account.origin.link"].create(link_vals_list)

    def _prepare_move_values(self, *, rule, competence, move_date, line_vals, origin=False):
        self.ensure_one()
        move_vals = {
            "name": (
                f"{self.name}-{rule.code}-{origin.id}"
                if origin
                else f"{self.name}-{rule.code}-SUMMARY"
            ),
            "company_id": self.company_id.id,
            "date": move_date,
            "competence_id": competence.id,
            "journal_id": rule.journal_id.id,
            "message_template_id": rule.message_template_id.id or False,
            "source_module": self.module,
            "is_automatic": True,
            "account_rule_id": rule.id,
            "account_posting_run_id": self.id,
            "line_ids": [(0, 0, line_vals_item) for line_vals_item in line_vals],
        }
        if origin:
            move_vals.update(
                {
                    "origin_model": origin._name,
                    "origin_id": origin.id,
                }
            )
        unique_currencies = {
            line_vals_item.get("transaction_currency_id")
            for line_vals_item in line_vals
            if line_vals_item.get("transaction_currency_id")
        }
        if len(unique_currencies) == 1:
            currency_id = next(iter(unique_currencies))
            move_vals["transaction_currency_id"] = currency_id
        unique_rates = {
            line_vals_item.get("exchange_rate")
            for line_vals_item in line_vals
            if line_vals_item.get("exchange_rate")
        }
        if len(unique_rates) == 1:
            move_vals["exchange_rate"] = next(iter(unique_rates))
        unique_rate_dates = {
            line_vals_item.get("exchange_rate_date")
            for line_vals_item in line_vals
            if line_vals_item.get("exchange_rate_date")
        }
        if len(unique_rate_dates) == 1:
            move_vals["exchange_rate_date"] = next(iter(unique_rate_dates))
        return move_vals

    def _create_and_post_move(self, *, rule, competence, move_date, line_vals, origin=False):
        move = self.env["br.account.move"].create(
            self._prepare_move_values(
                rule=rule,
                competence=competence,
                move_date=move_date,
                line_vals=line_vals,
                origin=origin,
            )
        )
        move.action_post()
        return move

    def _process_analytic_payload(self, payload):
        self.ensure_one()
        origin = payload["origin"]
        rule = payload["rule"]
        move = self._create_and_post_move(
            rule=rule,
            competence=payload["competence"],
            move_date=payload["move_date"],
            line_vals=payload["line_vals"],
            origin=origin,
        )
        self._create_origin_links([payload], move, posting_mode="analytic")
        self._update_origin_accounting(
            origin,
            {
                "accounting_state": "processed",
                "account_move_id": move,
                "account_rule_id": rule,
                "account_posting_run_id": self,
                "accounting_date": move.date,
                "accounting_error_message": False,
            },
        )
        self._create_log(
            origin,
            status="success",
            message=f"Origem contabilizada com a regra {rule.code}.",
            rule=rule,
            move=move,
        )
        self.success_records += 1
        self.processed_records += 1

    def _process_summary_group(self, group_payloads):
        self.ensure_one()
        rule = group_payloads[0]["rule"]
        competence = group_payloads[0]["competence"]
        move = self._create_and_post_move(
            rule=rule,
            competence=competence,
            move_date=self.date_end,
            line_vals=self._aggregate_summary_lines(group_payloads),
        )
        self._create_origin_links(group_payloads, move, posting_mode="summary")
        for payload in group_payloads:
            origin = payload["origin"]
            self._update_origin_accounting(
                origin,
                {
                    "accounting_state": "processed",
                    "account_move_id": move,
                    "account_rule_id": rule,
                    "account_posting_run_id": self,
                    "accounting_date": move.date,
                    "accounting_error_message": False,
                },
            )
            self._create_log(
                origin,
                status="success",
                message=f"Origem contabilizada em modo sintetico com a regra {rule.code}.",
                rule=rule,
                move=move,
            )
            self.success_records += 1
            self.processed_records += 1

    def _process_origin_error(self, origin, exc, *, rule=False):
        self.ensure_one()
        self._update_origin_accounting(
            origin,
            {
                "accounting_state": "error",
                "account_rule_id": rule or False,
                "account_posting_run_id": self,
                "accounting_error_message": str(exc),
            },
        )
        self._create_log(
            origin,
            status="error",
            message=str(exc),
            rule=rule,
        )
        self.error_records += 1
        self.processed_records += 1

    def action_run(self):
        for record in self:
            record._ensure_ready_to_run()
            record.write(
                {
                    "state": "running",
                    "started_at": fields.Datetime.now(),
                    "finished_at": False,
                    "total_records": 0,
                    "processed_records": 0,
                    "success_records": 0,
                    "error_records": 0,
                    "log": False,
                }
            )
            pending_origins = record._iter_pending_origins()
            record.total_records = len(pending_origins)
            summary_groups = defaultdict(list)
            for origin in pending_origins:
                rule = self.env["br.account.rule"].select_rule_for_origin(
                    origin,
                    module=record.module,
                    routine_type=record.routine_type,
                    company=record.company_id,
                )
                if not rule:
                    record._process_origin_error(origin, record.MSG_NO_RULE)
                    continue
                try:
                    with self.env.cr.savepoint():
                        payload = record._resolve_origin_payload(origin, rule)
                        if rule.posting_mode == "summary":
                            summary_groups[(rule.id, payload["competence"].id)].append(payload)
                        else:
                            record._process_analytic_payload(payload)
                except Exception as exc:  # noqa: BLE001
                    record._process_origin_error(origin, exc, rule=rule)
            for group_payloads in summary_groups.values():
                try:
                    with self.env.cr.savepoint():
                        record._process_summary_group(group_payloads)
                except Exception as exc:  # noqa: BLE001
                    for payload in group_payloads:
                        record._process_origin_error(
                            payload["origin"],
                            exc,
                            rule=payload["rule"],
                        )
            final_state = "done_with_errors" if record.error_records else "done"
            record.write(
                {
                    "state": final_state,
                    "finished_at": fields.Datetime.now(),
                    "log": (
                        f"Processados {record.processed_records} de {record.total_records}; "
                        f"sucesso={record.success_records}; erro={record.error_records}."
                    ),
                }
            )
        return True

    def action_cancel(self):
        self.write({"state": "cancelled", "finished_at": fields.Datetime.now()})
        return True


class BrAccountPostingLog(models.Model):
    _name = "br.account.posting.log"
    _description = "Registro de Rotina Contabil BR"
    _order = "created_at desc, id desc"

    posting_run_id = fields.Many2one(
        "br.account.posting.run",
        string="Execucao",
        required=True,
        ondelete="cascade",
        index=True,
    )
    company_id = fields.Many2one(
        "res.company",
        string="Empresa",
        required=True,
        ondelete="restrict",
        index=True,
    )
    origin_model = fields.Char(string="Modelo de Origem", required=True, index=True)
    origin_id = fields.Integer(string="ID de Origem", required=True, index=True)
    rule_id = fields.Many2one(
        "br.account.rule",
        string="Regra",
        ondelete="restrict",
    )
    status = fields.Selection(
        [
            ("success", "Sucesso"),
            ("error", "Erro"),
            ("warning", "Aviso"),
            ("skipped", "Ignorado"),
        ],
        string="Status",
        required=True,
        default="success",
        index=True,
    )
    message = fields.Text(string="Mensagem", required=True)
    account_move_id = fields.Many2one(
        "br.account.move",
        string="Lancamento",
        ondelete="restrict",
    )
    created_at = fields.Datetime(
        string="Criado Em",
        required=True,
        default=fields.Datetime.now,
    )


class BrAccountRuleEngineSampleOrigin(models.Model):
    _name = "br.account.rule.engine.sample.origin"
    _description = "Origem de Exemplo do Motor de Regras Contabil BR"
    _order = "movement_date, id"

    name = fields.Char(string="Nome", required=True)
    company_id = fields.Many2one(
        "res.company",
        string="Empresa",
        required=True,
        default=lambda self: self.env.company,
        ondelete="restrict",
        index=True,
    )
    movement_date = fields.Date(string="Data do Movimento", required=True, index=True)
    document_date = fields.Date(string="Data do Documento")
    operation_type = fields.Char(string="Tipo de Operacao")
    document_type = fields.Char(string="Tipo de Documento")
    movement_type = fields.Char(string="Tipo de Movimento")
    partner_type = fields.Char(string="Tipo de Parceiro")
    product_type = fields.Char(string="Tipo de Produto")
    stock_operation_type = fields.Char(string="Tipo de Operacao de Estoque")
    accounting_state = fields.Selection(
        [
            ("pending", "Pendente"),
            ("processed", "Processado"),
            ("error", "Erro"),
            ("cancelled", "Cancelado"),
            ("reversed", "Estornado"),
        ],
        string="Estado Contabil",
        required=True,
        default="pending",
        index=True,
    )
    account_move_id = fields.Many2one(
        "br.account.move",
        string="Lancamento",
        ondelete="restrict",
    )
    account_rule_id = fields.Many2one(
        "br.account.rule",
        string="Regra Aplicada",
        ondelete="restrict",
    )
    account_posting_run_id = fields.Many2one(
        "br.account.posting.run",
        string="Execucao",
        ondelete="restrict",
    )
    accounting_date = fields.Date(string="Data da Contabilizacao")
    accounting_error_message = fields.Text(string="Erro Contabil")
    gross_value = fields.Float(string="Valor Bruto", required=True, default=0.0)
    net_value = fields.Float(string="Valor Liquido", default=0.0)
    discount_value = fields.Float(string="Desconto", default=0.0)
    interest_value = fields.Float(string="Juros", default=0.0)
    penalty_value = fields.Float(string="Multa", default=0.0)
    tax_value = fields.Float(string="Impostos", default=0.0)
    stock_cost = fields.Float(string="Custo de Estoque", default=0.0)
    transaction_currency_id = fields.Many2one(
        "res.currency",
        string="Moeda da Transacao",
        ondelete="restrict",
    )
    amount_currency = fields.Float(string="Valor em Moeda", digits=(16, 6))
    exchange_rate = fields.Float(string="Taxa", digits=(16, 8))
    exchange_rate_date = fields.Date(string="Data da Taxa")
    account_id = fields.Many2one(
        "br.account.account",
        string="Conta",
        ondelete="restrict",
    )
    counterpart_account_id = fields.Many2one(
        "br.account.account",
        string="Conta de Contrapartida",
        ondelete="restrict",
    )
    cost_center_id = fields.Many2one(
        "br.account.cost.center",
        string="Centro de Custo",
        ondelete="restrict",
    )
    item_id = fields.Many2one(
        "br.account.item",
        string="Item",
        ondelete="restrict",
    )
    value_class_id = fields.Many2one(
        "br.account.value.class",
        string="Classe de Valor",
        ondelete="restrict",
    )
