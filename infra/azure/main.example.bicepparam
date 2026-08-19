using './main.bicep'

// Copy this file to main.local.bicepparam. The local form is ignored by Git.
// Keep secrets in environment variables rather than source control.

param location = 'southeastasia'
param backendImage = 'ghcr.io/your-org/pechu-api:replace-with-an-immutable-tag'

param sqlServerFqdn = 'oasis.database.windows.net'
param sqlDatabaseName = 'free-sql-db-202608'

param redisEndpoint = 'replace-with-managed-redis-hostname'
param redisPort = 10000
param redisPassword = readEnvironmentVariable('PECHU_REDIS_PASSWORD')

param secretKey = readEnvironmentVariable('PECHU_SECRET_KEY')
param authUsername = 'pechu-admin'
param authPassword = readEnvironmentVariable('PECHU_AUTH_PASSWORD')
param openAiApiKey = readEnvironmentVariable('PECHU_OPENAI_API_KEY')

param corsOrigins = 'https://pechu.vercel.app'
param minReplicas = 0
param maxReplicas = 1
param httpConcurrency = 5
