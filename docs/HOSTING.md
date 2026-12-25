# Hosted fictional demo

The cloud entry point is separate from the local Windows setup. It accepts only the dedicated demo schema on Railway's private network. Use a **Free** workspace with available capacity and keep MySQL private. Never upload local environment files, source CSVs, credentials or the reconciliation report.

## Services

1. Create a new project with a MySQL 8.4 service and a persistent data volume. Leave public TCP access disabled. Use a fresh database server with an owner account allowed to create schemas, users and triggers.
2. Connect the web service to the main branch of this repository. Railpack reads `.python-version`, installs `requirements.txt` and runs `python -m database.hosted` from `railpack.json`. It uses the port assigned by the platform. Set the health check to `/_stcore/health`.
3. Supply the settings below through the hosting service's private variable editor. Use independent, randomly generated secrets stored in your password manager. Do not reuse local credentials.

| Setting | Value |
|---|---|
| DB_HOST | MySQL service's private host ending in .railway.internal |
| DB_PORT | Internal MySQL port, typically 3306 |
| DB_NAME | sales_intelligence_hub_demo |
| DB_USER | sih_demo_app |
| DB_PASSWORD | Unique runtime secret of at least 20 characters |
| SIH_BOOTSTRAP | 1 for first launch only |
| DB_OWNER | MySQL owner username for first launch only |
| DB_OWNER_PASSWORD | Private reference to the MySQL owner password for first launch only |
| DEMO_SUPER_PASSWORD | Unique secret of at least 16 characters for director, first launch only |
| DEMO_ADMIN_PASSWORD | Different secret of at least 16 characters for manager, first launch only |

## First launch and verification

The bootstrap creates the tables, installs both triggers, loads the fictional seed and grants a dedicated runtime user access to the four tables. It checks the two demo identities and a minimum of 480 sales. It refuses to reload an existing population. If setup stops partway through, inspect the private service logs and schema before retrying. There is no automatic reset.

After the initial health check, remove SIH_BOOTSTRAP, both owner variables and both demo passwords from the web service. Keep the runtime settings. Redeploy and verify the health check again. Only the web service needs a public HTTPS domain. Confirm director can see all eight branches and manager sees only Chennai. Verify a split payment, logout, and a report download. Use fictional records only.

The free plan can sleep and may pause when its usage allowance is exhausted. Check the [provider's current limits](https://docs.railway.com/pricing/free-plan) before an evaluation. Do not upgrade or add billing for this demo.
