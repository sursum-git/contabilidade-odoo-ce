from datetime import date as dt_date


INTERCOMPANY_TRANSACTION_TYPES = [
    ("expense_allocation", "Rateio de Despesas"),
    ("service_charge", "Cobranca de Servico"),
    ("cost_sharing", "Compartilhamento de Custos"),
    ("reimbursement", "Reembolso"),
    ("loan", "Mutuo"),
    ("advance", "Adiantamento"),
    ("cash_transfer", "Transferencia de Caixa"),
    ("manual", "Manual"),
]


def date_ranges_overlap(start_a, end_a, start_b, end_b):
    end_a = end_a or dt_date.max
    end_b = end_b or dt_date.max
    return start_a <= end_b and start_b <= end_a
