# Optional single-VM Docker deployment

This guide describes Pechu AI's self-contained Docker deployment on one Ubuntu
virtual machine. It is an **optional alternative** to the recommended split
architecture in [ARCHITECTURE.md](ARCHITECTURE.md):

- frontend on Vercel;
- FastAPI backend on Azure Container Apps;
- Azure SQL, managed Redis, and durable object storage.

[https://pechu.vercel.app](https://pechu.vercel.app) currently serves the
frontend. Its backend has not yet been provisioned or connected. Running this
guide creates a separate full-stack deployment at the VM's hostname; it does
not connect the existing Vercel site automatically.

Use this path for controlled evaluation or a small, approved deployment where
one team owns the host. Keep it synthetic-only until institutional, ethics,
privacy, security, and data-governance approvals are complete.

## What runs on the VM

Docker Compose starts five services:

| Service | Purpose | Publicly exposed |
|---|---|---|
| Caddy | HTTPS and reverse proxy | Ports 80 and 443 |
| Frontend | Pechu AI dashboard and interview UI | No; reached through Caddy |
| Backend | FastAPI, WebSockets, and interview pipelines | No; reached through Caddy |
| PostgreSQL with pgvector | Application data and embeddings | No |
| Redis | runtime state, settings, and provider-key overrides | No |

The database and Redis use Docker named volumes. Local interview audio uses
`./data/recordings` on the host, mounted at
`/data/pechu-recordings` in the backend container. See
[AUDIO_RECORDING.md](AUDIO_RECORDING.md).

## Before you start

Prepare:

1. A fresh Ubuntu 22.04 or newer VM with root or passwordless `sudo` access.
   The installer is written for Ubuntu and warns on other distributions.
2. At least 4 GB RAM for building and running the stack. Capacity still needs
   to be tested against expected interview duration and concurrency.
3. An SSH key and a firewall or cloud security group allowing only the access
   you require. The installer configures UFW for SSH, HTTP, and HTTPS.
4. A DNS name whose A/AAAA records point to the VM, or the installer's
   generated `pechu.<address>.sslip.io` hostname.
5. An OpenAI API key for the installer's initial provider configuration.
6. A documented backup, retention, incident-response, and access-control plan.

The installer runs as root, upgrades host packages, installs Docker using
Docker's convenience script, enables UFW, fail2ban, unattended security
updates, and starts containers. Review it before running it on a managed host.

## Install

The repository currently retains its historical GitHub slug. Download the
script, inspect it, and run it from an interactive terminal so its prompts can
read from the terminal:

```bash
curl -fsSLo /tmp/pechu-install.sh \
  https://raw.githubusercontent.com/MucheliSS/Oasis/main/scripts/install.sh
less /tmp/pechu-install.sh
sudo bash /tmp/pechu-install.sh
```

The script may ask for a reboot after system packages are upgraded. Reconnect
by SSH and run the downloaded script again. On a new installation it:

- installs into `/opt/pechu`;
- creates `.env` with mode `600`;
- prompts for the public hostname, OpenAI key, and dashboard password;
- generates the application and PostgreSQL secrets;
- derives exact `CORS_ORIGINS` and `PUBLIC_BASE_URL` HTTPS values from the hostname;
- enables dashboard authentication;
- builds the images and starts the stack.

To use a maintained fork or a different install directory, set Pechu-prefixed
overrides for the installer process:

```bash
sudo env \
  PECHU_REPO_URL=https://github.com/your-org/your-repo.git \
  PECHU_REPO_BRANCH=main \
  PECHU_DIR=/srv/pechu \
  bash /tmp/pechu-install.sh
```

Do not put API keys or passwords in those command-line overrides.

## Verify

From the install directory:

```bash
cd /opt/pechu
docker compose ps
docker compose logs --tail=100 backend
docker compose logs --tail=100 caddy
```

Then check the public dependency-aware health endpoint:

```bash
curl -fsS https://your-pechu-host.example/api/health
```

A ready response has HTTP 200, `"healthy": true`, and `ok` for `api`,
`database`, and `redis`. Also complete a synthetic login, settings save,
text interview, voice interview, export, and reconnect test before relying on
the deployment. A running container is not enough evidence that an end-to-end
interview works.

If the health check fails:

```bash
docker compose ps
docker compose logs --tail=200 backend postgres redis caddy
df -h
free -h
```

For certificate problems, confirm DNS points to this VM and that inbound ports
80 and 443 are open. Do not expose PostgreSQL or Redis to the public internet.

## Configuration

The installer preserves an existing `.env`. Edit it only through an approved
secret-management workflow, keep it out of Git, and restart the affected
services after a change:

```bash
cd /opt/pechu
sudoedit .env
docker compose up -d
```

Provider keys and audio-storage settings entered in the dashboard are stored in
Redis and override matching environment values. Treat the Redis volume as
secret-bearing data. For shared or governed deployments, prefer platform
secret stores and narrowly scoped credentials.

The backend container currently runs Alembic migrations on startup. Take a
verified database backup before upgrades and review migrations before applying
them to any approved dataset.

## Update

For a new `/opt/pechu` installation:

```bash
sudo bash /opt/pechu/scripts/update.sh --backup
```

For a preserved legacy installation:

```bash
sudo bash /opt/oasis/scripts/update.sh --backup
```

The updater refuses to continue when it finds tracked local edits other than
the installer-rendered `docker/Caddyfile`. It then fetches the configured
branch, resets tracked files to that branch, restores the hostname from `.env`,
reloads Caddy, rebuilds when the revision changed, restarts services, and
optionally writes a compressed PostgreSQL dump under `backups/`. Keep
intentional code changes on a maintained fork. After every update, verify the
configured hostname in `docker/Caddyfile`, HTTPS, `/api/health`, and a
synthetic interview.

The SQL dump does not back up Redis, local audio, `.env`, or provider-side
assets. Preserve those separately according to the approved recovery plan.

## Pechu and legacy OASIS install compatibility

New automation should use:

- `PECHU_DIR`
- `PECHU_REPO_URL`
- `PECHU_REPO_BRANCH`

The installer and updater still accept `OASIS_DIR`, `OASIS_REPO_URL`, and
`OASIS_REPO_BRANCH` for existing automation.

If `/opt/oasis/.git` exists and `/opt/pechu` does not, the installer keeps
using `/opt/oasis`. The updater detects `/opt/pechu` first and then
`/opt/oasis`; set `PECHU_DIR` explicitly if both checkouts exist.

This preservation is a data-safety boundary. Docker Compose derives its default
project and named-volume prefix from the install directory. Renaming or moving
`/opt/oasis` to `/opt/pechu` can attach a new `pechu_*` volume set instead
of the existing `oasis_*` volumes, making the application appear to have lost
its data. Do not rename the directory, volume names, PostgreSQL user, or
database name without a separately reviewed migration, inventory, backup, and
restore test.

## Backup and recovery

At minimum, inventory and protect:

- the PostgreSQL named volume and tested SQL dumps;
- the Redis named volume, which can contain settings and secrets;
- `.env`;
- `data/recordings` when local audio is enabled;
- the exact Git revision, domain configuration, and any approved overrides.

Encrypt backups, restrict access, keep them outside the VM, and test restoration
into an isolated environment. Record actual Docker volume names with
`docker volume ls`; do not assume every installation uses the same prefix.

## Security and research-readiness gate

Before any approved participant use:

- require HTTPS and strong dashboard credentials;
- restrict SSH by source network where feasible;
- rotate initial provider and application secrets;
- confirm database, Redis, and storage are not public;
- define consent, withdrawal, retention, deletion, and breach procedures;
- verify provider data-processing and regional-residency terms;
- configure monitoring, alerting, log retention, and recovery ownership;
- run an authenticated synthetic end-to-end test in every enabled modality.

The installer supplies a useful host baseline, not institutional accreditation
or a production-readiness guarantee.

## Stop or decommission

To pause the application without deleting data:

```bash
cd /opt/pechu
docker compose stop
```

Use `/opt/oasis` for a preserved legacy installation.

Permanent removal is intentionally not expressed as a copy-and-paste command:
the checkout, Docker volumes, audio, secrets, DNS, certificates, and external
backups have different retention and recovery consequences. Inventory the
exact targets, verify off-host backups and retention obligations, obtain the
required approval, and follow the organization's decommissioning procedure.
