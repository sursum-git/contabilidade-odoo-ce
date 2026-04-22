from odoo import api, fields, models
from odoo.exceptions import ValidationError
from odoo.tools.float_utils import float_compare

from .common import INTERCOMPANY_TRANSACTION_TYPES


class BrAccountIntercompanyTransaction(models.Model):
    _name = "br.account.intercompany.transaction"
    _description = "Transacao de Intercompanhia Contabil BR"
    _order = "date desc, code, id desc"

    MSG_SAME_COMPANY = "Empresa origem e destino devem ser diferentes."
    MSG_AMOUNT_POSITIVE = "O valor da transacao intercompany deve ser maior que zero."
    MSG_INVALID_READY_STATE = "A transacao so pode ser preparada a partir de draft ou error."
    MSG_INVALID_PROCESS_STATE = "A transacao so pode ser processada a partir de ready."
    MSG_INVALID_REVERSE_STATE = "A transacao so pode ser estornada a partir de processed."
    MSG_PROFILE_SOURCE = "Nao existe perfil intercompany ativo da empresa origem para a destino."
    MSG_PROFILE_TARGET = "Nao existe perfil intercompany ativo da empresa destino para a origem."
    MSG_RULE = "Nao existe regra intercompany ativa para a relacao, tipo e vigencia."
    MSG_COMPETENCE = "Nao existe competencia aberta na data de competencia para a empresa."
    MSG_DATE_OUT_OF_COMPETENCE = (
        "A data contabil da transacao deve estar dentro da competencia escolhida."
    )
    MSG_UNSUPPORTED_CURRENCY = (
        "Transacao intercompany com moeda diferente da moeda das empresas ainda nao e suportada."
    )
    MSG_MOVE_VALUE_MISMATCH = (
        "Os lancamentos gerados nos dois lados devem ser coerentes com o valor da transacao."
    )

    code = fields.Char(string="Codigo", required=True)
    name = fields.Char(string="Nome", required=True)
    company_source_id = fields.Many2one(
        "res.company",
        string="Empresa Origem",
        required=True,
        default=lambda self: self.env.company,
        ondelete="restrict",
        index=True,
    )
    company_target_id = fields.Many2one(
        "res.company",
        string="Empresa Destino",
        required=True,
        ondelete="restrict",
        index=True,
    )
    transaction_type = fields.Selection(
        INTERCOMPANY_TRANSACTION_TYPES,
        string="Tipo de Transacao",
        required=True,
        default="manual",
        index=True,
    )
    date = fields.Date(
        string="Data",
        required=True,
        default=fields.Date.context_today,
        index=True,
    )
    competence_date = fields.Date(
        string="Data de Competencia",
        required=True,
        default=fields.Date.context_today,
        index=True,
    )
    amount = fields.Float(string="Valor", required=True, default=0.0, digits=(16, 2))
    currency_id = fields.Many2one(
        "res.currency",
        string="Moeda",
        required=True,
        default=lambda self: self.env.company.currency_id,
        ondelete="restrict",
    )
    state = fields.Selection(
        [
            ("draft", "Rascunho"),
            ("ready", "Pronta"),
            ("processing", "Processando"),
            ("processed", "Processada"),
            ("error", "Erro"),
            ("reversed", "Estornada"),
        ],
        string="Estado",
        required=True,
        default="draft",
        index=True,
    )
    history = fields.Text(string="Historico")
    origin_model = fields.Char(string="Modelo de Origem")
    origin_id = fields.Integer(string="ID de Origem")
    posting_run_id = fields.Many2one(
        "br.account.posting.run",
        string="Lote de Contabilizacao",
        ondelete="restrict",
    )
    source_move_id = fields.Many2one(
        "br.account.move",
        string="Lancamento Origem",
        ondelete="restrict",
        copy=False,
    )
    target_move_id = fields.Many2one(
        "br.account.move",
        string="Lancamento Destino",
        ondelete="restrict",
        copy=False,
    )
    elimination_group = fields.Char(string="Grupo de Eliminacao")
    elimination_type = fields.Char(string="Tipo de Eliminacao")
    consolidation_flag = fields.Boolean(
        string="Marcado para Consolidacao",
        default=True,
    )

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get("code") and not vals.get("elimination_group"):
                vals["elimination_group"] = vals["code"]
            if vals.get("transaction_type") and not vals.get("elimination_type"):
                vals["elimination_type"] = vals["transaction_type"]
        return super().create(vals_list)

    @api.constrains("company_source_id", "company_target_id")
    def _check_companies(self):
        for record in self:
            if record.company_source_id == record.company_target_id:
                raise ValidationError(record.MSG_SAME_COMPANY)

    @api.constrains("amount")
    def _check_amount(self):
        for record in self:
            if record.amount <= 0.0:
                raise ValidationError(record.MSG_AMOUNT_POSITIVE)

    def _history_with_entry(self, message):
        self.ensure_one()
        return f"{self.history.rstrip()}\n{message}" if self.history else message

    def _ensure_supported_currency(self):
        self.ensure_one()
        source_currency = self.company_source_id.currency_id
        target_currency = self.company_target_id.currency_id
        if self.currency_id != source_currency or self.currency_id != target_currency:
            raise ValidationError(self.MSG_UNSUPPORTED_CURRENCY)

    def _resolve_competence(self, company):
        self.ensure_one()
        competence = self.env["br.account.competence"].search(
            [
                ("company_id", "=", company.id),
                ("state", "=", "open"),
                ("date_start", "<=", self.competence_date),
                ("date_end", ">=", self.competence_date),
            ],
            limit=1,
        )
        if not competence:
            raise ValidationError(self.MSG_COMPETENCE)
        if self.date < competence.date_start or self.date > competence.date_end:
            raise ValidationError(self.MSG_DATE_OUT_OF_COMPETENCE)
        return competence

    def _get_processing_setup(self):
        self.ensure_one()
        self._ensure_supported_currency()
        profile_model = self.env["br.account.intercompany.profile"]
        rule_model = self.env["br.account.intercompany.rule"]
        source_profile = profile_model.get_active_profile(
            company=self.company_source_id,
            related_company=self.company_target_id,
            on_date=self.date,
        )
        if not source_profile:
            raise ValidationError(self.MSG_PROFILE_SOURCE)
        target_profile = profile_model.get_active_profile(
            company=self.company_target_id,
            related_company=self.company_source_id,
            on_date=self.date,
        )
        if not target_profile:
            raise ValidationError(self.MSG_PROFILE_TARGET)
        rule = rule_model.get_active_rule(
            company_source=self.company_source_id,
            company_target=self.company_target_id,
            transaction_type=self.transaction_type,
            on_date=self.date,
        )
        if not rule:
            raise ValidationError(self.MSG_RULE)
        return {
            "source_profile": source_profile,
            "target_profile": target_profile,
            "rule": rule,
            "source_competence": self._resolve_competence(self.company_source_id),
            "target_competence": self._resolve_competence(self.company_target_id),
        }

    def _prepare_dimension_vals(self, *, side, rule):
        vals = {}
        for field_name in ("cost_center_id", "item_id", "value_class_id"):
            rule_field = rule[f"{side}_{field_name}"]
            vals[field_name] = rule_field.id if rule_field else False
        return vals

    def _prepare_move_values(
        self,
        *,
        company,
        competence,
        journal,
        related_company,
        name_suffix,
        line_vals,
    ):
        self.ensure_one()
        return {
            "name": f"{self.code}-{name_suffix}",
            "company_id": company.id,
            "date": self.date,
            "competence_id": competence.id,
            "journal_id": journal.id,
            "ref": self.name,
            "history": self.history or self.name,
            "origin_model": self._name,
            "origin_id": self.id,
            "source_module": "intercompany",
            "source_ref": self.code,
            "is_automatic": True,
            "is_intercompany": True,
            "intercompany_transaction_id": self.id,
            "related_company_id": related_company.id,
            "account_posting_run_id": self.posting_run_id.id or False,
            "line_ids": [(0, 0, vals) for vals in line_vals],
        }

    def _prepare_source_move_values(self, setup):
        self.ensure_one()
        source_profile = setup["source_profile"]
        rule = setup["rule"]
        source_dimensions = self._prepare_dimension_vals(side="source", rule=rule)
        line_vals = [
            {
                "sequence": 10,
                "date": self.date,
                "account_id": source_profile.receivable_account_id.id,
                "debit": self.amount,
                "credit": 0.0,
                "history": self.history or self.name,
            },
            {
                "sequence": 20,
                "date": self.date,
                "account_id": rule.source_account_id.id,
                "debit": 0.0,
                "credit": self.amount,
                "history": self.history or self.name,
                **source_dimensions,
            },
        ]
        return self._prepare_move_values(
            company=self.company_source_id,
            competence=setup["source_competence"],
            journal=rule.source_journal_id,
            related_company=self.company_target_id,
            name_suffix="SRC",
            line_vals=line_vals,
        )

    def _prepare_target_move_values(self, setup):
        self.ensure_one()
        target_profile = setup["target_profile"]
        rule = setup["rule"]
        target_dimensions = self._prepare_dimension_vals(side="target", rule=rule)
        line_vals = [
            {
                "sequence": 10,
                "date": self.date,
                "account_id": rule.target_account_id.id,
                "debit": self.amount,
                "credit": 0.0,
                "history": self.history or self.name,
                **target_dimensions,
            },
            {
                "sequence": 20,
                "date": self.date,
                "account_id": target_profile.payable_account_id.id,
                "debit": 0.0,
                "credit": self.amount,
                "history": self.history or self.name,
            },
        ]
        return self._prepare_move_values(
            company=self.company_target_id,
            competence=setup["target_competence"],
            journal=rule.target_journal_id,
            related_company=self.company_source_id,
            name_suffix="TGT",
            line_vals=line_vals,
        )

    def _validate_move_pair(self, source_move, target_move):
        self.ensure_one()
        rounding = self.currency_id.rounding or 0.01
        if float_compare(source_move.total_debit, self.amount, precision_rounding=rounding):
            raise ValidationError(self.MSG_MOVE_VALUE_MISMATCH)
        if float_compare(target_move.total_debit, self.amount, precision_rounding=rounding):
            raise ValidationError(self.MSG_MOVE_VALUE_MISMATCH)

    def _create_move_pair(self, setup):
        self.ensure_one()
        move_model = self.env["br.account.move"]
        source_move = move_model.with_company(self.company_source_id).create(
            self._prepare_source_move_values(setup)
        )
        target_move = move_model.with_company(self.company_target_id).create(
            self._prepare_target_move_values(setup)
        )
        source_move.write({"related_account_move_id": target_move.id})
        target_move.write({"related_account_move_id": source_move.id})
        source_move.with_company(self.company_source_id).action_post()
        target_move.with_company(self.company_target_id).action_post()
        self._validate_move_pair(source_move, target_move)
        return source_move, target_move

    def _prepare_reversal_move_values(self, move, related_company, name_suffix):
        self.ensure_one()
        line_vals = []
        for sequence, line in enumerate(move.line_ids.sorted(key=lambda item: (item.sequence, item.id)), start=1):
            line_vals.append(
                {
                    "sequence": sequence * 10,
                    "date": move.date,
                    "account_id": line.account_id.id,
                    "debit": line.credit,
                    "credit": line.debit,
                    "history": self.history or f"Estorno {self.code}",
                    "cost_center_id": line.cost_center_id.id or False,
                    "item_id": line.item_id.id or False,
                    "value_class_id": line.value_class_id.id or False,
                    "partner_id": line.partner_id.id or False,
                    "product_id": line.product_id.id or False,
                }
            )
        return {
            "name": f"{move.name}-{name_suffix}",
            "company_id": move.company_id.id,
            "date": move.date,
            "competence_id": move.competence_id.id,
            "journal_id": move.journal_id.id,
            "ref": f"ESTORNO {move.name}",
            "history": self.history or f"Estorno coordenado {self.code}",
            "origin_model": self._name,
            "origin_id": self.id,
            "source_module": "intercompany",
            "source_ref": f"{self.code}:REV",
            "is_automatic": True,
            "is_intercompany": True,
            "intercompany_transaction_id": self.id,
            "related_company_id": related_company.id,
            "account_posting_run_id": self.posting_run_id.id or False,
            "line_ids": [(0, 0, vals) for vals in line_vals],
        }

    def action_ready(self):
        for record in self:
            if record.state not in ("draft", "error"):
                raise ValidationError(record.MSG_INVALID_READY_STATE)
            record._get_processing_setup()
            record.write(
                {
                    "state": "ready",
                    "history": record._history_with_entry(
                        "[READY] Transacao validada para processamento."
                    ),
                }
            )
        return True

    def action_process(self):
        for record in self:
            if record.state not in ("draft", "ready"):
                raise ValidationError(record.MSG_INVALID_PROCESS_STATE)
            setup = False
            try:
                if record.state == "draft":
                    setup = record._get_processing_setup()
                    record.write(
                        {
                            "state": "ready",
                            "history": record._history_with_entry(
                                "[READY] Transacao validada para processamento."
                            ),
                        }
                    )
                record.write({"state": "processing"})
                with self.env.cr.savepoint():
                    if not setup:
                        setup = record._get_processing_setup()
                    source_move, target_move = record._create_move_pair(setup)
            except ValidationError as exc:
                record.write(
                    {
                        "state": "error",
                        "source_move_id": False,
                        "target_move_id": False,
                        "history": record._history_with_entry(f"[ERROR] {exc}"),
                    }
                )
                continue
            except Exception as exc:  # noqa: BLE001
                record.write(
                    {
                        "state": "error",
                        "source_move_id": False,
                        "target_move_id": False,
                        "history": record._history_with_entry(f"[ERROR] {exc}"),
                    }
                )
                continue
            record.write(
                {
                    "state": "processed",
                    "source_move_id": source_move.id,
                    "target_move_id": target_move.id,
                    "history": record._history_with_entry(
                        "[PROCESSED] Lancamentos intercompany gerados nos dois lados."
                    ),
                }
            )
        return True

    def action_reverse(self):
        move_model = self.env["br.account.move"]
        for record in self:
            if record.state != "processed":
                raise ValidationError(record.MSG_INVALID_REVERSE_STATE)
            try:
                with self.env.cr.savepoint():
                    source_reversal = move_model.with_company(record.company_source_id).create(
                        record._prepare_reversal_move_values(
                            record.source_move_id,
                            record.company_target_id,
                            "REV",
                        )
                    )
                    target_reversal = move_model.with_company(record.company_target_id).create(
                        record._prepare_reversal_move_values(
                            record.target_move_id,
                            record.company_source_id,
                            "REV",
                        )
                    )
                    source_reversal.write({"related_account_move_id": target_reversal.id})
                    target_reversal.write({"related_account_move_id": source_reversal.id})
                    source_reversal.with_company(record.company_source_id).action_post()
                    target_reversal.with_company(record.company_target_id).action_post()
                    record.source_move_id.write(
                        {
                            "state": "reversed",
                            "reversal_move_id": source_reversal.id,
                        }
                    )
                    record.target_move_id.write(
                        {
                            "state": "reversed",
                            "reversal_move_id": target_reversal.id,
                        }
                    )
            except ValidationError:
                raise
            except Exception as exc:  # noqa: BLE001
                raise ValidationError(str(exc)) from exc
            record.write(
                {
                    "state": "reversed",
                    "history": record._history_with_entry(
                        "[REVERSED] Estorno coordenado concluido nos dois lados."
                    ),
                }
            )
        return True
