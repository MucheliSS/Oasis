# Pechu AI architecture

Status reviewed: 19 August 2026.

This document distinguishes verified deployment state from source-code capability and the recommended target architecture. A component described as implemented is not necessarily provisioned, connected, security-approved, or ready for real participant data.

## Status vocabulary

- **Verified live** — deployed and directly checked at the stated endpoint.
- **Implemented in source** — represented in this repository and covered by the available local checks, but not necessarily exercised against live cloud services.
- **Recommended target** — the selected deployment design; provisioning is still required.
- **Unverified** — no successful live integration evidence is recorded in this repository.
- **Gated** — requires an explicit institutional, privacy, security, ethics, retention, or provider decision.

## Current state

| Component | State | Evidence and boundary |
|---|---|---|
| Pechu AI Vite frontend | **Verified through authorized access** | The branded frontend is deployed at [pechu.vercel.app](https://pechu.vercel.app). Vercel Authentication currently gates anonymous visitors; a public-release setting change requires explicit approval. |
| Frontend-to-backend connection | **Unverified / not connected** | The frontend supports `VITE_API_ORIGIN`, but no deployed backend origin has been connected and verified. API-backed study, settings, session, export, and interview flows are therefore not operational on the live frontend. |
| FastAPI/Pipecat backend | **Implemented in source** | REST, WebSocket, interview pipeline, authentication, settings, export, and health-check code exists. No Azure Container Apps service has yet been provisioned or verified. |
| Azure SQL compatibility | **Implemented in source** | Async SQL Server connectivity, dialect-aware types and migrations, and native vector support are present. The migration chain has not been run successfully against the live Azure SQL database. |
| Azure managed identity | **Recommended target** | The backend should authenticate to Azure SQL without a database password. The workload identity and contained database user are not yet provisioned or verified. |
| Managed Redis | **Required target** | Backend startup, active sessions, real-time pub/sub, and dashboard overrides require Redis. No managed Redis service is currently connected. |
| Private object storage | **Conditional target** | Required before cloud audio recording is enabled. Local container storage is not durable. No approved cloud storage integration is currently verified. |
| Authentication and authorization | **Implemented but gated** | Basic application authentication exists. It is not institutional SSO or role-based study authorization. |
| End-to-end research workflow | **Not verified** | No successful cloud API, database, Redis, WebSocket, text interview, voice interview, export, or reconnect test has been recorded against the target deployment. |

Use synthetic data only until the gated decisions and end-to-end checks are complete.

## Recommended hosted topology

```text
Researcher or participant browser
  |-- HTTPS static assets --> Vercel: Pechu AI Vite frontend
  |
  `-- HTTPS REST + WSS ---> Azure Container Apps: FastAPI + Pipecat backend
                                 | managed identity
                                 |----> Azure SQL Database
                                 | TLS
                                 |----> Managed Redis
                                 | private access
                                 |----> Private object storage
                                 `----> Approved AI, speech, embedding,
                                       and telephony providers
```

The frontend and backend are separate deployments. Vercel serves the browser assets and can expose the production domain publicly after release approval while retaining protection on previews. After loading the bundle, the browser connects directly to the Azure backend origin compiled into `VITE_API_ORIGIN`; Vercel is not an API proxy in this design. Vercel must not receive Azure SQL, Redis, model-provider, authentication, or storage secrets. The backend owns all secret-bearing and data-bearing operations.

## Component responsibilities

### Vercel frontend

- Serves the React/Vite dashboard and participant interview interface.
- Uses `VITE_API_ORIGIN` at build time to construct REST, WebSocket, monitoring, export, audio, and Twilio webhook URLs.
- Contains only public configuration. Every `VITE_*` value is visible in the browser bundle.
- Preserves single-page application routes through `frontend/vercel.json`.

### Azure Container Apps backend

- Hosts the long-running FastAPI and Pipecat service.
- Terminates REST and WebSocket traffic for text, modular voice, voice-to-voice, monitoring, and telephony flows.
- Uses a Microsoft Entra managed identity to connect to Azure SQL.
- Connects to managed Redis for session coordination, pub/sub, runtime settings, and provider smoke-test locks.
- Calls only approved AI, speech, embedding, and telephony providers.
- Stores audio only when an agent-level toggle is enabled and an approved durable storage backend is configured.

Container Apps is the recommended target, not a verified current deployment. Before promotion, measure image size, startup latency, memory, scale behavior, WebSocket stability, and the maximum configured interview duration.

### Azure SQL Database

- Stores study, agent, participant, session, transcript, engagement, knowledge, and configuration records.
- Uses dialect-aware SQLAlchemy models and Alembic migrations from this repository.
- Uses native `VECTOR(1536)` storage for embeddings on Azure SQL.
- Receives schema changes through one controlled migration job, not through every scaled application replica.

### Managed Redis

- Is a required backend dependency, not an optional cache.
- Stores active-session coordination, real-time transcript channels, dashboard provider settings, feature flags, and audio-storage overrides.
- Must use an approved TLS endpoint and access policy in hosted environments.

### Private object storage

- Is required only when interview audio retention is enabled.
- Must block public access and use a documented retention and deletion policy.
- Must not be replaced by an ephemeral Container Apps filesystem.

## Network and identity boundaries

1. Allow browser CORS only from exact approved frontend origins, beginning with `https://pechu.vercel.app` and the specific preview used for verification.
2. Browser WebSocket upgrades are checked against the same exact origin list. The researcher monitor exchanges the normal session JWT for a purpose-bound 60-second WebSocket ticket before connecting.
3. When Twilio is configured, validate `X-Twilio-Signature` on both the HTTP webhook and the Media Streams WebSocket upgrade using the canonical public backend URL.
4. Keep database and Redis endpoints inaccessible from the public browser.
5. Use managed identity for Azure SQL runtime access; do not weaken an Entra-only SQL server merely to add a SQL password.
6. Give the runtime identity data read/write permissions only. Use a separate, time-bounded migration identity for DDL.
7. Store secrets in the Azure backend environment or an approved secret manager. Never commit them or expose them through `VITE_*` variables.
8. Treat provider routing, geographic processing, subprocessors, backups, retention, and cross-border transfers as approval decisions rather than properties implied by the deployment region.

## Release and verification path

1. Provision a non-production Azure Container Apps environment, managed identity, managed Redis service, and private storage if audio is in scope.
2. Configure backend secrets and non-secret settings without committing values.
3. Create the least-privilege Azure SQL contained user for the backend identity.
4. Render and review the Alembic migration, then execute it once through an approved migration identity.
5. Start one backend replica and verify `/api/health` reports the API, database, and Redis as healthy.
6. Set backend `CORS_ORIGINS` to the exact Vercel preview and production origins.
7. Set Vercel Preview `VITE_API_ORIGIN` to the backend HTTPS origin and rebuild; Vite embeds the value at build time.
8. With synthetic data, verify REST requests, authentication, study creation, text and voice WebSockets, reconnect behavior, monitoring, exports, provider failures, and database wake-up behavior.
9. Promote the already-tested frontend artifact and backend revision. Re-check the production alias instead of assuming promotion preserved behavior.
10. With explicit approval, make only the production domain public and retain Vercel Authentication for previews and generated deployment URLs.
11. Keep real participant data out until security, privacy, ethics, retention, identity, and processor approvals are explicitly complete.

## Legacy Docker Compose topology

The repository retains a separate five-service Docker Compose deployment:

```text
Caddy -> React/Nginx frontend
      -> FastAPI/Pipecat backend -> PostgreSQL/pgvector
                                  -> Redis
```

This is useful for local development and controlled single-VM deployments. It is not the topology deployed at `pechu.vercel.app`, and its legacy `OASIS_*`, `/opt/oasis`, Redis-key, storage-prefix, and Docker-volume names may remain for upgrade compatibility. Those identifiers are not customer-facing branding and should be migrated only with an explicit data-preservation plan.

## Governance boundaries

- The current live site is a frontend demonstration, not a validated production research service.
- Basic dashboard authentication is not a substitute for institutional SSO, study-level RBAC, access review, or audited account lifecycle management.
- Deployment to a Singapore region does not by itself prove Singapore-only processing or resolve provider data-transfer terms.
- Audio retention, participant identifiers, knowledge-base documents, transcripts, and exports require approved retention, deletion, withdrawal, and incident-response procedures.
- Preserve the upstream OASIS copyright, AGPL-3.0 license, notice, and citation metadata when distributing Pechu AI.

## Related documents

- [Vercel and Azure deployment sequence](VERCEL.md)
- [Azure SQL configuration and migration controls](AZURE_SQL.md)
- [Legacy single-VM deployment](DEPLOYMENT.md)
- [Audio recording and storage](AUDIO_RECORDING.md)
- [Project FAQ](../FAQ.md)
