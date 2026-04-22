#!/usr/bin/env bash
set -eu

ODOO_DB_HOST="${ODOO_DB_HOST:-db}"
ODOO_DB_PORT="${ODOO_DB_PORT:-5432}"
ODOO_DB_USER="${ODOO_DB_USER:-odoo}"
ODOO_DB_PASSWORD="${ODOO_DB_PASSWORD:-odoo}"

ODOO_TEST_DB="${ODOO_TEST_DB:-odoo_test_contabilidade}"
ODOO_TEST_MODULES="${ODOO_TEST_MODULES:-br_account_core,br_account_rule_engine,br_account_reports,br_account_allocation,br_account_reconciliation,br_account_intercompany,br_finance_account_bridge,br_sale_account_bridge,br_purchase_account_bridge,br_stock_account_bridge}"
ODOO_TEST_TAGS="${ODOO_TEST_TAGS:-}"
ODOO_TEST_HTTP_PORT="${ODOO_TEST_HTTP_PORT:-8090}"
ODOO_TEST_LOG_LEVEL="${ODOO_TEST_LOG_LEVEL:-info}"

args=(
  -c /proj_contabilidade/deploy/odoo-test.conf
  --db_host "${ODOO_DB_HOST}"
  --db_port "${ODOO_DB_PORT}"
  --db_user "${ODOO_DB_USER}"
  --db_password "${ODOO_DB_PASSWORD}"
  --database "${ODOO_TEST_DB}"
  --init "${ODOO_TEST_MODULES}"
  --test-enable
  --stop-after-init
  --http-port "${ODOO_TEST_HTTP_PORT}"
  --log-level "${ODOO_TEST_LOG_LEVEL}"
)

if [ -n "${ODOO_TEST_TAGS}" ]; then
  args+=(
    --test-tags "${ODOO_TEST_TAGS}"
  )
fi

exec odoo "${args[@]}" "$@"
