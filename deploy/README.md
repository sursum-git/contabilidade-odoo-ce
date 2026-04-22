# Deploy Contabilidade

## Escopo

- addons contabeis: `/proj_contabilidade`
- deploy proprio: `/proj_contabilidade/deploy`

Esse deploy nao depende dos addons do projeto EDI em `/proj_edi_odoo`.
Como a suite contabil atual nao usa `queue_job`, este deploy fica enxuto: `web`, `db` e `odoo-tests`.

## Arquivos

- `odoo-web.conf`
- `odoo-test.conf`
- `start-web.sh`
- `run-tests.sh`
- `docker-compose.yml`
- `.env.example`

## Subida manual

```bash
bash /proj_contabilidade/deploy/start-web.sh
```

## Docker Compose

Copie o arquivo de ambiente:

```bash
cp /proj_contabilidade/deploy/.env.example /proj_contabilidade/deploy/.env
```

Subida:

```bash
docker compose -f /proj_contabilidade/deploy/docker-compose.yml up -d
```

Parada:

```bash
docker compose -f /proj_contabilidade/deploy/docker-compose.yml down
```

## Testes

Execucao local:

```bash
bash /proj_contabilidade/deploy/run-tests.sh
```

Exemplo sobrescrevendo modulos:

```bash
ODOO_TEST_MODULES=br_account_core,br_account_rule_engine bash /proj_contabilidade/deploy/run-tests.sh
```

Via Docker Compose:

```bash
docker compose -f /proj_contabilidade/deploy/docker-compose.yml --profile test run --rm odoo-tests
```
