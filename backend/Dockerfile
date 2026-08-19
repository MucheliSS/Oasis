FROM python:3.12-slim-bookworm

WORKDIR /app

# System dependencies for PostgreSQL and Azure SQL (ODBC Driver 18).
RUN apt-get update && \
    apt-get install -y --no-install-recommends \
        ca-certificates curl gcc libgssapi-krb5-2 libpq-dev unixodbc-dev && \
    curl -sSL -O \
        https://packages.microsoft.com/config/debian/$(grep VERSION_ID /etc/os-release | cut -d '"' -f 2 | cut -d '.' -f 1)/packages-microsoft-prod.deb && \
    dpkg -i packages-microsoft-prod.deb && \
    rm packages-microsoft-prod.deb && \
    apt-get update && \
    ACCEPT_EULA=Y apt-get install -y --no-install-recommends msodbcsql18 && \
    rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

# Production releases run Alembic as one controlled job before the service is
# promoted. Local Compose explicitly opts into startup migrations.
CMD ["sh", "-c", "set -e; if [ \"${RUN_MIGRATIONS_ON_START:-false}\" = \"true\" ]; then alembic upgrade head; fi; exec uvicorn app.main:app --host 0.0.0.0 --port 8000"]
