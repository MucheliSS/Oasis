# Pechu AI backend on Azure Container Apps

This directory describes the intended split deployment:

```text
Vercel Vite frontend (HTTPS/WSS)
  -> Azure Container Apps FastAPI/Pipecat backend
       -> existing Azure SQL Database through managed identity
       -> externally managed Redis over TLS
       -> configured AI/STT/TTS providers
```

`main.bicep` creates only the Container Apps environment, Log Analytics
workspace, and backend Container App. It deliberately does **not** create or
modify Azure SQL, Redis, SQL firewall rules, private endpoints, database users,
container registries, DNS, Vercel settings, or audio object storage.

## Prerequisites

- A Linux container image built from `backend/Dockerfile`, using an immutable
  tag or digest, and pullable by Azure Container Apps.
- The existing Azure SQL server and database. For this project the supplied
  values are `oasis.database.windows.net` and `free-sql-db-202608`.
- A TLS Redis endpoint and password. The backend requires Redis at startup for
  active-session state, dashboard overrides, and transcript Pub/Sub. Prefer
  Azure Managed Redis; the code currently authenticates through `REDIS_URL`,
  not a Redis Entra token.
- An OpenAI API key, or corresponding changes to make another supported
  provider the default.
- Azure CLI with Bicep support for local validation/deployment.

The SQL and Redis network paths must already permit traffic from the Container
Apps environment. For a governed production deployment, use private networking
or a controlled fixed-egress design rather than opening either service broadly.

## Preview safely

Copy the example without committing the local copy:

```powershell
Copy-Item main.example.bicepparam main.local.bicepparam
$env:PECHU_REDIS_PASSWORD = '<redis-password>'
$env:PECHU_SECRET_KEY = '<long-random-jwt-signing-key>'
$env:PECHU_AUTH_PASSWORD = '<dashboard-password>'
$env:PECHU_OPENAI_API_KEY = '<provider-key>'
```

Edit the image and Redis host in `main.local.bicepparam`, then run a read-only
resource preview:

```powershell
az deployment group what-if `
  --resource-group oasis-interview `
  --template-file main.bicep `
  --parameters main.local.bicepparam
```

Review the complete what-if output before any deployment. Deployment is an
explicit later action:

```powershell
az deployment group create `
  --resource-group oasis-interview `
  --template-file main.bicep `
  --parameters main.local.bicepparam
```

The template uses external HTTPS ingress with `transport: auto`, which supports
the REST routes and WebSocket upgrades used by voice, text, monitoring, and
Twilio. It keeps one revision active, starts with a low HTTP-concurrency target,
and exposes the backend FQDN and managed-identity principal ID as outputs. It
also derives `PUBLIC_BASE_URL` from the Container App name and the environment's
Azure-assigned default domain; Twilio signature validation uses that canonical
origin behind the TLS-terminating ingress proxy.

The safe-preview default is `minReplicas=0`. When no replica is running, the
readiness probe cannot continuously query SQL, so the serverless database can
reach its auto-pause window. This also means the first request can be delayed by
both Container Apps cold start and Azure SQL resume. Set `minReplicas=1` only
during scheduled **synthetic** interview windows after reviewing the resulting
Container Apps and database usage; with a warm replica, `/api/health` queries
SQL every 10 seconds and prevents SQL auto-pause. The preview also caps at one
replica; raise `maxReplicas` only after concurrency and state-sharing tests.

## Complete the database connection

Deployment gives the Container App a system-assigned managed identity. An
Azure SQL Microsoft Entra administrator must create a contained user for the
output identity name and grant runtime data access:

```sql
CREATE USER [<managedIdentityDatabaseUserName-output>] FROM EXTERNAL PROVIDER;
ALTER ROLE db_datareader ADD MEMBER [<managedIdentityDatabaseUserName-output>];
ALTER ROLE db_datawriter ADD MEMBER [<managedIdentityDatabaseUserName-output>];
```

Do not grant the runtime identity `db_owner`. Use a separate, time-bounded
migration identity with DDL permission. Run the migration from an approved
one-off job or administrator workstation that has ODBC Driver 18, the Azure SQL
environment variables, and an Entra authentication mode appropriate to that
host. The command inside that configured environment is:

```text
alembic upgrade head
```

For example, a Container Apps Job can use `ActiveDirectoryMsi` with its own
managed identity; an administrator workstation should use an approved Entra
method rather than copying a SQL password into this repository. Confirm the
single Alembic head before running the command and retain the migration log.

`RUN_MIGRATIONS_ON_START` remains `false`, so scaled replicas cannot race to
change the schema. The liveness probe calls `/api/live`; readiness calls
`/api/health`, which must return a non-success status while SQL or Redis is
unavailable.

## Connect Vercel

After readiness succeeds with synthetic data, set Vercel's production
`VITE_API_ORIGIN` to the `vercelApiOrigin` output and redeploy the already
reviewed frontend artifact. Keep `CORS_ORIGINS` restricted to exact browser
origins; add preview URLs deliberately rather than using wildcards.

Twilio webhooks, if enabled, must use the Azure backend origin directly.

The example parameter file reads secrets from the invoking process's
environment. For a durable production workflow, prefer a reviewed Key Vault or
CI secret integration; never commit resolved parameter JSON or a populated
`*.local.bicepparam` file.

## Known boundaries

- The supplied Azure SQL database is a free, auto-pausing development target;
  warm and verify it before scheduled tests and do not represent it as highly
  available production storage.
- Container Apps ingress has idle-timeout behavior. Keep WebSocket pings and
  reconnect logic enabled and test the application's two-hour session ceiling.
- Local container storage is ephemeral. The template explicitly leaves the
  backend on `AUDIO_STORAGE_BACKEND=local`; keep every agent's recording toggle
  off until an approved durable S3-compatible backend is configured or Azure
  Blob support is implemented.
- The backend buffers recorded PCM in memory until finalization. Load-test CPU,
  memory, and concurrency before raising `httpConcurrency` or replica limits.
- Application authentication is a single JWT-backed dashboard account, not
  institutional SSO or role-based access control.
- This artifact does not bypass security, privacy, ethics, data-location,
  retention, subprocessor, backup, or institutional approval gates. Use
  synthetic data until those gates are complete.
