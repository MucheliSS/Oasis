# Pechu AI on Vercel with an Azure backend

Status reviewed: 19 August 2026.

## Current verified state

The branded Vite frontend is deployed at [https://pechu.vercel.app](https://pechu.vercel.app) and has been verified through authorized access. Vercel Authentication is currently scoped to protect all non-custom domains, so anonymous visitors see Vercel's login gate. The Azure backend has not yet been provisioned or connected. Consequently, API-backed study, settings, session, export, and interview workflows are not yet operational end to end.

| Item | State |
|---|---|
| Vercel frontend and Pechu alias | **Verified through authorized access** |
| Anonymous access to the Pechu alias | **Protected; release approval pending** |
| External API/WebSocket URL support in the frontend | **Implemented in source** |
| FastAPI/Pipecat Azure backend | **Not provisioned** |
| Managed Redis and private audio storage | **Not provisioned** |
| Azure SQL schema migration | **Not run against the live database** |
| Cloud REST, WSS, text, voice, monitoring, and export checks | **Not verified** |

See [ARCHITECTURE.md](ARCHITECTURE.md) for the full status and component matrix.

## Target deployment

```text
Browser -- HTTPS static assets --> Vercel: Pechu AI Vite frontend
Browser -- HTTPS REST + WSS ----> Azure Container Apps: FastAPI/Pipecat backend
                                      | managed identity
                                      |----> Azure SQL Database
                                      | TLS
                                      |----> Managed Redis
                                      `----> Private object storage
```

Vercel hosts only the browser application. After an approved public release, the production alias can be public while generated preview and deployment URLs remain protected. The browser connects directly to the backend origin embedded through `VITE_API_ORIGIN`; Vercel does not proxy the API in this design. The long-running backend, WebSockets, credentials, data access, and provider calls belong on Azure Container Apps. This is a split deployment, not a direct import of the five-service `docker-compose.yml` stack.

## Implemented in this repository

- `frontend/vercel.json` builds the Vite app and preserves SPA routes.
- `VITE_API_ORIGIN` routes browser API, WebSocket, monitoring, export, audio, and Twilio webhook URLs to a separately deployed backend.
- Backend `CORS_ORIGINS` accepts an explicit comma-separated allowlist.
- Browser WebSockets enforce that exact origin allowlist; monitor connections use a 60-second purpose-bound ticket, and configured Twilio HTTP/WSS entry points validate Twilio signatures.
- `/api/live` is process-only liveness, while `/api/health` is dependency-aware readiness and returns a non-success response when SQL or Redis is unavailable.
- The backend container includes Microsoft ODBC Driver 18 and the Azure SQL async dependencies.
- SQLAlchemy models and Alembic migrations include PostgreSQL and Azure SQL paths, including Azure SQL native vectors.
- Production database migration is separated from application startup; local Docker Compose opts into startup migration for its local PostgreSQL service.

These are source-code capabilities. They do not prove that the Azure services exist or work together.

## Vercel configuration

The Vercel project root is `frontend`. Set this public build variable in **Preview** first:

```dotenv
VITE_API_ORIGIN=https://<azure-backend-host>
```

Use an origin only—no trailing `/api`, credentials, query string, or secret. Because Vite embeds environment variables during the build, changing `VITE_API_ORIGIN` requires a new deployment.

Configure the backend with the exact browser origins:

```dotenv
CORS_ORIGINS=https://<verified-preview>.vercel.app,https://pechu.vercel.app
```

Do not use `*` with authenticated requests. Do not put Azure SQL, Redis, AI-provider, authentication, or storage secrets in `VITE_*` values; every such value is readable by site visitors.

## Azure backend prerequisites

Before connecting Vercel, provision a non-production backend with:

- Azure Container Apps and a Microsoft Entra managed identity;
- an approved Azure SQL database and a least-privilege contained user for that identity;
- managed Redis over TLS;
- approved private object storage if audio recording is enabled;
- a secret-management path for the application, authentication, and provider credentials; and
- ingress that supports the required REST and WebSocket routes.

The backend startup path requires Redis. A database connection alone is not sufficient.

## Preview-first release sequence

1. Build and test the backend container.
2. Provision the non-production Azure identity, Redis, and conditional private storage.
3. Render and review `alembic upgrade head --sql` for the selected Azure SQL database.
4. Run the migration exactly once through an approved migration identity.
5. Deploy one backend replica and require `/api/health` to report the API, database, and Redis as healthy.
6. Add the exact Vercel preview origin to backend `CORS_ORIGINS`.
7. Set Preview `VITE_API_ORIGIN`, deploy, and verify with synthetic data.
8. Exercise authentication, study creation, text and voice WebSockets, reconnect behavior, monitoring, exports, provider failures, and serverless-database wake-up.
9. Add `https://pechu.vercel.app` to `CORS_ORIGINS` and promote the already-verified artifacts.
10. With explicit release approval, change Vercel Authentication to Standard Protection so the production domain is public while preview and generated deployment URLs remain protected.
11. Re-run anonymous and authenticated production smoke checks through the Pechu alias.

## Remaining gates

- Azure Container Apps, managed identity, managed Redis, and private storage have not been provisioned or verified.
- The Azure SQL migration and live database compatibility checks remain pending.
- Interviews can run for up to two hours; verify ingress/WebSocket behavior at the configured maximum duration.
- Measure container size, cold start, memory, concurrency, and scale-to-zero behavior in a real preview.
- Local recording paths are not durable cloud storage. Keep recording disabled until approved private storage and retention controls exist.
- The dashboard's basic application login is not institutional SSO or study-level RBAC.
- Authentication, authorization, data location, subprocessors, backups, retention, withdrawal, and provider selection remain institutional decisions.

Use synthetic data only until those gates have been reviewed and explicitly approved.

## References

- [Pechu AI architecture](ARCHITECTURE.md)
- [Azure SQL configuration](AZURE_SQL.md)
- [Vercel deployments](https://vercel.com/docs/deployments)
- [Vercel deployment protection](https://vercel.com/docs/deployment-protection)
- [Vite on Vercel](https://vercel.com/docs/frameworks/frontend/vite)
