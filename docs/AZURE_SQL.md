# Azure SQL target for Pechu AI

Status reviewed: 19 August 2026.

Pechu AI supports Azure SQL Database alongside the upstream PostgreSQL 16 and pgvector deployment. Azure SQL is used only by the separately deployed FastAPI backend. Database credentials and connection details must never be placed in the Vercel frontend.

## Current state

An Azure SQL logical server and database have been identified for this project, but the application has not connected to them and the Alembic migration chain has not been executed against the live database. The Azure Container Apps backend and its managed identity also remain unprovisioned.

| Capability | State |
|---|---|
| Async SQLAlchemy through `mssql+aioodbc` and ODBC Driver 18 | **Implemented in source** |
| Portable UUID, Unicode text, JSON, boolean defaults, and timestamps | **Implemented in source** |
| Native Azure SQL `VECTOR(1536)` and cosine-distance search | **Implemented in source** |
| Dialect-aware Alembic migrations | **Implemented and locally rendered** |
| Live Azure SQL connection | **Not verified** |
| Live schema migration and vector check | **Not performed** |
| Managed-identity database user and permissions | **Not provisioned or verified** |

The live database must therefore be treated as an empty or unknown target until it is inspected through an approved identity.

## Backend environment

Configure these as Azure backend settings or secrets. Do not commit real values to `.env`, GitHub, or Vercel.

```dotenv
APP_NAME=Pechu AI
APP_ENV=production
DEBUG=false
DATABASE_BACKEND=azure_sql
AZURE_SQL_SERVER=<server>.database.windows.net
AZURE_SQL_DATABASE=<database-name>
AZURE_SQL_PORT=1433
AZURE_SQL_ODBC_DRIVER=ODBC Driver 18 for SQL Server
AZURE_SQL_AUTHENTICATION=ActiveDirectoryMsi
AZURE_SQL_USER=
AZURE_SQL_PASSWORD=
AZURE_SQL_DISABLE_POOLING=true
CORS_ORIGINS=https://<verified-preview>.vercel.app,https://pechu.vercel.app
REDIS_URL=<managed-redis-tls-url>
AUTH_ENABLED=true
AUTH_USERNAME=<non-default-admin-name>
AUTH_PASSWORD=<secret>
SECRET_KEY=<long-random-secret>
```

Leave `AZURE_SQL_USER` empty for a system-assigned managed identity. For a user-assigned identity, set it to that identity's client ID. If the SQL logical server permits Microsoft Entra authentication only, preserve that security boundary; do not add SQL-password authentication merely to simplify deployment.

`REDIS_URL` is mandatory for the hosted backend. Azure SQL does not replace Redis.

## Identity and least privilege

Enable a managed identity on the Azure Container Apps backend. While signed in through an approved Microsoft Entra administrator or controlled migration identity, create a contained database user for the backend identity and grant only application data access:

```sql
CREATE USER [<backend-managed-identity-name>] FROM EXTERNAL PROVIDER;
ALTER ROLE db_datareader ADD MEMBER [<backend-managed-identity-name>];
ALTER ROLE db_datawriter ADD MEMBER [<backend-managed-identity-name>];
```

Do not grant the runtime identity `db_owner`. Use a separate, time-bounded identity or administrator-controlled release job with the DDL permissions needed for migrations. Remove or expire that access after the release.

## Controlled first migration

1. Confirm the exact target database and inspect whether it is empty. If it contains data, stop and establish a recoverable backup and migration plan.
2. Render the migration without applying it:

   ```bash
   cd backend
   alembic upgrade head --sql
   ```

3. Review the generated SQL Server DDL, including table names, constraints, defaults, and `VECTOR(1536)` columns.
4. Run `alembic upgrade head` once through the approved migration identity.
5. Verify `alembic current`, the expected tables, constraints, and vector column types.
6. Start one backend replica and require `/api/health` to report both `database` and `redis` as `ok`.
7. With synthetic data, exercise create/read/update/delete operations, transcript persistence, knowledge retrieval, exports, and a database pause/wake cycle.
8. Only after the backend passes should a Vercel preview be rebuilt with its `VITE_API_ORIGIN`.

Never run the first live migration concurrently from scaled application replicas. The production container defaults `RUN_MIGRATIONS_ON_START=false`; local Docker Compose opts into startup migration only for its local PostgreSQL workflow.

## Serverless development-tier behavior

If the selected database uses the free serverless allowance, it may auto-pause after its configured idle period or when free usage limits are exhausted. The ODBC connection includes retry settings, but a scheduled pilot should still perform a controlled synthetic `/api/health` warm-up before an interview window. The readiness route is intentionally unauthenticated for platform probes and returns only dependency status, not credentials or exception details.

Persistent database sessions can prevent auto-pause. Keep `AZURE_SQL_DISABLE_POOLING=true` for the free development database. Revisit pooling only after selecting an approved production tier and completing concurrency and recovery tests.

The identified database is not zone-redundant and must not be represented as a production continuity configuration. Define backup, restore, point-in-time recovery, service-tier, capacity, and failure-response requirements before real use.

## Verification record to capture

When the first connection is approved, record non-secret evidence for:

- backend revision and container digest;
- Azure region and service type;
- authentication mode and runtime identity name;
- Alembic revision before and after migration;
- expected table and vector-column checks;
- `/api/health` result without connection strings or tokens;
- pause/wake timings and failure behavior; and
- synthetic end-to-end test results.

Do not commit subscription IDs, tenant IDs, administrator identities, connection strings, access tokens, passwords, participant data, or provider keys.

## Boundaries

- Source-code compatibility is not evidence of a successful live migration.
- No source change alone creates the Azure backend, identity, firewall rules, Redis service, storage, backups, or secret-management controls.
- Basic dashboard authentication is not a substitute for institutional SSO, role-based authorization, and access review.
- Use synthetic data until security, privacy, ethics, identity, retention, withdrawal, processor, and provider approvals are complete.

See [ARCHITECTURE.md](ARCHITECTURE.md) for the complete deployment topology and [VERCEL.md](VERCEL.md) for the preview-first release sequence.
