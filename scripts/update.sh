#!/usr/bin/env bash
# ============================================================
#  Pechu - One-command updater
# ============================================================
#  Usage (on the server):
#
#      bash /opt/pechu/scripts/update.sh
#
#  Legacy installs at /opt/oasis remain supported. If the updater is missing,
#  download and inspect it before running it:
#
#      curl -fsSLo /tmp/pechu-update.sh \
#        https://raw.githubusercontent.com/MucheliSS/Oasis/main/scripts/update.sh
#      less /tmp/pechu-update.sh
#      sudo bash /tmp/pechu-update.sh
#
#  What it does:
#    1. Pulls latest code from the configured repository branch
#    2. Rebuilds containers
#    3. Restarts services with zero-downtime where possible
#    4. Prunes old build cache to save disk
#    5. Optionally backs up the database first (--backup flag)
#
#  Postgres + Redis data live in Docker volumes and are preserved.
# ============================================================

set -euo pipefail

# ── Colours ──────────────────────────────────────────────────
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
BOLD='\033[1m'
NC='\033[0m'

log()    { printf "${BLUE}[pechu]${NC} %s\n" "$*"; }
ok()     { printf "${GREEN}[ ok ]${NC} %s\n" "$*"; }
warn()   { printf "${YELLOW}[warn]${NC} %s\n" "$*"; }
fail()   { printf "${RED}[fail]${NC} %s\n" "$*" >&2; exit 1; }

# Prefer the Pechu names while accepting the legacy OASIS_* variables. Detect
# /opt/oasis before defaulting to /opt/pechu so existing Compose projects keep
# their original volume namespace.
if [[ -n "${PECHU_DIR:-}" ]]; then
    INSTALL_DIR="$PECHU_DIR"
elif [[ -n "${OASIS_DIR:-}" ]]; then
    INSTALL_DIR="$OASIS_DIR"
elif [[ -d /opt/pechu/.git ]]; then
    INSTALL_DIR="/opt/pechu"
elif [[ -d /opt/oasis/.git ]]; then
    INSTALL_DIR="/opt/oasis"
else
    INSTALL_DIR="/opt/pechu"
fi

REPO_URL_OVERRIDE="${PECHU_REPO_URL:-${OASIS_REPO_URL:-}}"
REPO_URL="${REPO_URL_OVERRIDE:-https://github.com/MucheliSS/Oasis.git}"
REPO_BRANCH="${PECHU_REPO_BRANCH:-${OASIS_REPO_BRANCH:-main}}"
DO_BACKUP=0
SKIP_BUILD=0

# ── Parse args ───────────────────────────────────────────────
for arg in "$@"; do
    case "$arg" in
        --backup)        DO_BACKUP=1 ;;
        --no-build)      SKIP_BUILD=1 ;;
        -h|--help)
            cat <<HELP
Usage: $0 [options]

Options:
  --backup       Dump the Postgres database to ./backups/ before updating
  --no-build     Pull code only, skip 'docker compose build' (faster, but
                 requires no Dockerfile / dependency changes)
  -h, --help     Show this help
HELP
            exit 0
            ;;
        *) fail "Unknown option: $arg (try --help)" ;;
    esac
done

# ── Sanity checks ────────────────────────────────────────────
if [[ ! -d "$INSTALL_DIR/.git" ]]; then
    fail "Pechu isn't installed at $INSTALL_DIR. Run install.sh first, set PECHU_DIR, or use the legacy OASIS_DIR variable."
fi
if [[ ! -f "$INSTALL_DIR/.env" ]]; then
    fail "Pechu has no .env at $INSTALL_DIR. Restore or configure it before updating."
fi

cd "$INSTALL_DIR"

if ! command -v docker >/dev/null 2>&1; then
    fail "Docker isn't installed."
fi

# ── 1. Optional backup ───────────────────────────────────────
if [[ $DO_BACKUP -eq 1 ]]; then
    log "Backing up database before update…"
    BACKUP_DIR="$INSTALL_DIR/backups"
    mkdir -p "$BACKUP_DIR"
    TIMESTAMP=$(date +%Y%m%d-%H%M%S)
    BACKUP_FILE="$BACKUP_DIR/pechu-$TIMESTAMP.sql.gz"

    # Read POSTGRES_USER / POSTGRES_DB from .env (defaults match docker-compose.yml)
    PG_USER=$(grep -E '^POSTGRES_USER=' .env | head -1 | cut -d= -f2- | tr -d '"' || echo pechu)
    PG_DB=$(grep -E '^POSTGRES_DB=' .env | head -1 | cut -d= -f2- | tr -d '"' || echo pechu)
    PG_USER=${PG_USER:-pechu}
    PG_DB=${PG_DB:-pechu}

    docker compose exec -T postgres pg_dump -U "$PG_USER" "$PG_DB" | gzip > "$BACKUP_FILE"
    ok "Backup written to $BACKUP_FILE ($(du -h "$BACKUP_FILE" | cut -f1))"
fi

# ── 2. Pull latest code ──────────────────────────────────────
log "Fetching latest code…"
CURRENT_REV=$(git rev-parse HEAD)

# The updater intentionally re-renders docker/Caddyfile from .env, but it must
# not silently erase other tracked edits made by an operator.
if ! git diff --quiet -- . ':(exclude)docker/Caddyfile' \
   || ! git diff --cached --quiet -- . ':(exclude)docker/Caddyfile'; then
    fail "Tracked local changes are present. Commit or stash them before updating."
fi

CURRENT_ORIGIN=$(git remote get-url origin 2>/dev/null || true)
if [[ -z "$REPO_URL_OVERRIDE" && -n "$CURRENT_ORIGIN" ]]; then
    # Preserve an existing checkout's remote unless explicitly overridden.
    REPO_URL="$CURRENT_ORIGIN"
fi
if [[ "$CURRENT_ORIGIN" != "$REPO_URL" ]]; then
    warn "Updating origin from ${CURRENT_ORIGIN:-<unset>} to $REPO_URL."
    git remote set-url origin "$REPO_URL"
fi
git fetch --prune origin "$REPO_BRANCH"
git reset --hard "origin/$REPO_BRANCH"
NEW_REV=$(git rev-parse HEAD)

# install.sh renders the chosen hostname into the tracked Caddyfile. The reset
# above restores the repository's :80 development default, so reapply the
# preserved .env value before deciding whether the update is complete.
DOMAIN_FINAL=$(grep -E '^DOMAIN=' .env | head -1 | cut -d= -f2- | tr -d '"' || true)
CADDYFILE="$INSTALL_DIR/docker/Caddyfile"
if [[ -n "$DOMAIN_FINAL" && "$DOMAIN_FINAL" != "localhost" ]]; then
    # Preserve explicit cross-origin values while migrating older .env files
    # that predate production CORS and canonical-origin validation.
    for setting in CORS_ORIGINS PUBLIC_BASE_URL; do
        current=$(grep -E "^${setting}=" .env | head -1 | cut -d= -f2- | tr -d '"' || true)
        if [[ -z "$current" ]]; then
            if grep -q -E "^${setting}=" .env; then
                sed -i -E "s|^${setting}=.*|${setting}=https://$DOMAIN_FINAL|" .env
            else
                printf '\n%s=https://%s\n' "$setting" "$DOMAIN_FINAL" >> .env
            fi
        fi
    done
    chmod 600 .env
    sed -i -E "0,/^[[:space:]]*[^[:space:]{]+[[:space:]]*\{[[:space:]]*$/s//$DOMAIN_FINAL {/" "$CADDYFILE"
    ok "Caddyfile restored for $DOMAIN_FINAL."
else
    fail "DOMAIN in .env must be a public hostname so production HTTPS and origin checks can be configured."
fi

if [[ "$CURRENT_REV" == "$NEW_REV" ]]; then
    ok "Already on the latest commit ($NEW_REV)."
    SKIP_BUILD=1
else
    echo
    log "Updating from $CURRENT_REV  →  $NEW_REV"
    log "Changes since last update:"
    git log --oneline "$CURRENT_REV..$NEW_REV" | sed 's/^/    /'
    echo
fi

# ── 3. Rebuild + restart ─────────────────────────────────────
if [[ $SKIP_BUILD -eq 0 ]]; then
    log "Rebuilding containers…"
    docker compose build
fi

log "Starting / restarting services…"
docker compose up -d

# A bind-mounted Caddyfile does not itself trigger a container recreation.
# Reload explicitly so a restored/changed DOMAIN takes effect without waiting
# for a future restart.
docker compose exec -T caddy caddy reload --config /etc/caddy/Caddyfile

# ── 4. Verify ────────────────────────────────────────────────
echo
log "Container status:"
docker compose ps

# ── 5. Cleanup old images ────────────────────────────────────
log "Pruning old Docker images…"
docker image prune -af --filter "until=168h" >/dev/null 2>&1 || true

echo
ok "═══════════════════════════════════════════════════════════"
ok "  Update complete!"
ok "═══════════════════════════════════════════════════════════"
echo
echo "  ${BOLD}Verify:${NC}"
echo "    docker compose logs -f          # tail all logs"
echo "    docker compose ps               # status"
echo
if [[ $DO_BACKUP -eq 1 ]]; then
    echo "  ${BOLD}Restore from backup if needed:${NC}"
    echo "    gunzip -c $BACKUP_FILE | docker compose exec -T postgres psql -U $PG_USER -d $PG_DB"
    echo
fi
