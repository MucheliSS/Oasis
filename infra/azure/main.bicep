targetScope = 'resourceGroup'

@description('Azure region for the Container Apps resources. Keep it close to Azure SQL.')
param location string = resourceGroup().location

@description('OCI image for the Pechu AI FastAPI backend. The image must be pullable by Container Apps.')
@minLength(1)
param backendImage string

@description('Name of the Azure Container App.')
param containerAppName string = 'pechu-api-${uniqueString(resourceGroup().id)}'

@description('Name of the Azure Container Apps managed environment.')
param containerAppsEnvironmentName string = 'pechu-env-${uniqueString(resourceGroup().id)}'

@description('Name of the Log Analytics workspace used for container logs.')
param logAnalyticsWorkspaceName string = 'pechu-logs-${uniqueString(resourceGroup().id)}'

@description('Azure SQL logical-server FQDN, for example oasis.database.windows.net.')
@minLength(1)
param sqlServerFqdn string

@description('Existing Azure SQL database name.')
@minLength(1)
param sqlDatabaseName string

@description('Redis TLS hostname without a scheme or port.')
@minLength(1)
param redisEndpoint string

@description('Redis TLS port. Azure Managed Redis commonly exposes a TLS-only endpoint.')
@minValue(1)
@maxValue(65535)
param redisPort int = 10000

@description('Optional Redis ACL username. Leave empty for password-only authentication.')
param redisUsername string = ''

@description('Redis database number.')
@minValue(0)
param redisDatabase int = 0

@secure()
@description('Redis access key or ACL password. The application currently authenticates with a Redis URL, not Redis Entra tokens.')
param redisPassword string

@secure()
@description('Long random key used to sign application JWTs.')
@minLength(32)
param secretKey string

@description('Application-level dashboard administrator username.')
@minLength(1)
param authUsername string

@secure()
@description('Application-level dashboard administrator password.')
@minLength(12)
param authPassword string

@secure()
@description('OpenAI API key used by the default text and voice provider configuration.')
param openAiApiKey string

@secure()
@description('Optional Deepgram API key.')
param deepgramApiKey string = ''

@secure()
@description('Optional ElevenLabs API key.')
param elevenLabsApiKey string = ''

@secure()
@description('Optional Cartesia API key.')
param cartesiaApiKey string = ''

@secure()
@description('Optional Google AI API key for Gemini models and Gemini Live.')
param googleApiKey string = ''

@secure()
@description('Optional Anthropic API key.')
param anthropicApiKey string = ''

@description('Optional Twilio account SID. Provide it with twilioAuthToken to enable phone interviews.')
param twilioAccountSid string = ''

@secure()
@description('Optional Twilio authentication token.')
param twilioAuthToken string = ''

@description('Optional Twilio phone number in E.164 format.')
param twilioPhoneNumber string = ''

@description('Comma-separated browser origins accepted by FastAPI CORS. Do not include paths.')
param corsOrigins string = 'https://pechu.vercel.app'

@description('Route OpenAI calls through the OpenAI EU regional endpoint when the associated OpenAI project is eligible.')
param openAiUseEu bool = false

@description('Minimum number of backend replicas. Zero preserves scale-to-zero for safe previews; use one only when a warm backend is intentionally required.')
@minValue(0)
@maxValue(20)
param minReplicas int = 0

@description('Maximum number of backend replicas.')
@minValue(1)
@maxValue(20)
param maxReplicas int = 1

@description('Initial concurrent-request target per replica. Long-lived voice sessions are resource intensive; load-test before raising it.')
@minValue(1)
@maxValue(100)
param httpConcurrency int = 5

@description('Container CPU cores expressed as an Azure Container Apps quantity.')
@allowed([
  '0.5'
  '0.75'
  '1.0'
  '1.25'
  '1.5'
  '1.75'
  '2.0'
  '4.0'
])
param containerCpu string = '1.0'

@description('Container memory quantity. Audio recording buffers PCM in memory, so measure before reducing this value.')
@allowed([
  '1Gi'
  '1.5Gi'
  '2Gi'
  '3Gi'
  '4Gi'
  '8Gi'
])
param containerMemory string = '2Gi'

@description('Tags applied to resources created by this template.')
param tags object = {
  application: 'pechu-ai'
  component: 'backend'
  managedBy: 'bicep'
}

var redisCredentials = empty(redisUsername)
  ? ':${uriComponent(redisPassword)}'
  : '${uriComponent(redisUsername)}:${uriComponent(redisPassword)}'
var redisUrl = 'rediss://${redisCredentials}@${redisEndpoint}:${redisPort}/${redisDatabase}'

var requiredSecrets = [
  {
    name: 'app-secret-key'
    value: secretKey
  }
  {
    name: 'auth-password'
    value: authPassword
  }
  {
    name: 'redis-url'
    value: redisUrl
  }
  {
    name: 'openai-api-key'
    value: openAiApiKey
  }
]

var optionalSecrets = concat(
  !empty(deepgramApiKey) ? [
    {
      name: 'deepgram-api-key'
      value: deepgramApiKey
    }
  ] : [],
  !empty(elevenLabsApiKey) ? [
    {
      name: 'elevenlabs-api-key'
      value: elevenLabsApiKey
    }
  ] : [],
  !empty(cartesiaApiKey) ? [
    {
      name: 'cartesia-api-key'
      value: cartesiaApiKey
    }
  ] : [],
  !empty(googleApiKey) ? [
    {
      name: 'google-api-key'
      value: googleApiKey
    }
  ] : [],
  !empty(anthropicApiKey) ? [
    {
      name: 'anthropic-api-key'
      value: anthropicApiKey
    }
  ] : [],
  !empty(twilioAuthToken) ? [
    {
      name: 'twilio-auth-token'
      value: twilioAuthToken
    }
  ] : []
)

var requiredEnvironment = [
  {
    name: 'APP_NAME'
    value: 'Pechu AI'
  }
  {
    name: 'APP_ENV'
    value: 'production'
  }
  {
    name: 'DEBUG'
    value: 'false'
  }
  {
    name: 'SECRET_KEY'
    secretRef: 'app-secret-key'
  }
  {
    name: 'DATABASE_BACKEND'
    value: 'azure_sql'
  }
  {
    name: 'AZURE_SQL_SERVER'
    value: sqlServerFqdn
  }
  {
    name: 'AZURE_SQL_DATABASE'
    value: sqlDatabaseName
  }
  {
    name: 'AZURE_SQL_PORT'
    value: '1433'
  }
  {
    name: 'AZURE_SQL_ODBC_DRIVER'
    value: 'ODBC Driver 18 for SQL Server'
  }
  {
    name: 'AZURE_SQL_AUTHENTICATION'
    value: 'ActiveDirectoryMsi'
  }
  {
    name: 'AZURE_SQL_DISABLE_POOLING'
    value: 'true'
  }
  {
    name: 'REDIS_URL'
    secretRef: 'redis-url'
  }
  {
    name: 'CORS_ORIGINS'
    value: corsOrigins
  }
  {
    // Canonical public origin used to reconstruct and validate Twilio webhook
    // signatures behind the Container Apps TLS-terminating proxy.
    name: 'PUBLIC_BASE_URL'
    value: canonicalPublicBaseUrl
  }
  {
    name: 'AUTH_ENABLED'
    value: 'true'
  }
  {
    name: 'AUTH_USERNAME'
    value: authUsername
  }
  {
    name: 'AUTH_PASSWORD'
    secretRef: 'auth-password'
  }
  {
    name: 'RUN_MIGRATIONS_ON_START'
    value: 'false'
  }
  {
    name: 'OPENAI_API_KEY'
    secretRef: 'openai-api-key'
  }
  {
    name: 'OPENAI_USE_EU'
    value: string(openAiUseEu)
  }
  {
    // The current backend supports local or S3-compatible recording storage.
    // Keep per-agent recording disabled until durable storage is configured.
    name: 'AUDIO_STORAGE_BACKEND'
    value: 'local'
  }
]

var optionalEnvironment = concat(
  !empty(deepgramApiKey) ? [
    {
      name: 'DEEPGRAM_API_KEY'
      secretRef: 'deepgram-api-key'
    }
  ] : [],
  !empty(elevenLabsApiKey) ? [
    {
      name: 'ELEVENLABS_API_KEY'
      secretRef: 'elevenlabs-api-key'
    }
  ] : [],
  !empty(cartesiaApiKey) ? [
    {
      name: 'CARTESIA_API_KEY'
      secretRef: 'cartesia-api-key'
    }
  ] : [],
  !empty(googleApiKey) ? [
    {
      name: 'GOOGLE_API_KEY'
      secretRef: 'google-api-key'
    }
  ] : [],
  !empty(anthropicApiKey) ? [
    {
      name: 'ANTHROPIC_API_KEY'
      secretRef: 'anthropic-api-key'
    }
  ] : [],
  !empty(twilioAuthToken) ? [
    {
      name: 'TWILIO_ACCOUNT_SID'
      value: twilioAccountSid
    }
    {
      name: 'TWILIO_AUTH_TOKEN'
      secretRef: 'twilio-auth-token'
    }
    {
      name: 'TWILIO_PHONE_NUMBER'
      value: twilioPhoneNumber
    }
  ] : []
)

resource logAnalytics 'Microsoft.OperationalInsights/workspaces@2022-10-01' = {
  name: logAnalyticsWorkspaceName
  location: location
  tags: tags
  properties: {
    features: {
      disableLocalAuth: false
      enableLogAccessUsingOnlyResourcePermissions: true
    }
    publicNetworkAccessForIngestion: 'Enabled'
    publicNetworkAccessForQuery: 'Enabled'
    retentionInDays: 30
    sku: {
      name: 'PerGB2018'
    }
  }
}

resource containerEnvironment 'Microsoft.App/managedEnvironments@2025-01-01' = {
  name: containerAppsEnvironmentName
  location: location
  tags: tags
  properties: {
    appLogsConfiguration: {
      destination: 'log-analytics'
      logAnalyticsConfiguration: {
        customerId: logAnalytics.properties.customerId
        sharedKey: logAnalytics.listKeys().primarySharedKey
      }
    }
  }
}

// Container Apps assigns the application hostname by prefixing the app name to
// its environment's default domain. This avoids a self-reference to the
// Container App resource while still supplying an exact canonical URL.
var canonicalPublicBaseUrl = 'https://${containerAppName}.${containerEnvironment.properties.defaultDomain}'

resource backend 'Microsoft.App/containerApps@2025-01-01' = {
  name: containerAppName
  location: location
  tags: tags
  identity: {
    type: 'SystemAssigned'
  }
  properties: {
    environmentId: containerEnvironment.id
    configuration: {
      activeRevisionsMode: 'Single'
      ingress: {
        external: true
        allowInsecure: false
        clientCertificateMode: 'ignore'
        targetPort: 8000
        // HTTP auto transport supports REST, WebSocket upgrades, and HTTP/2.
        transport: 'auto'
      }
      secrets: concat(requiredSecrets, optionalSecrets)
    }
    template: {
      containers: [
        {
          name: 'api'
          image: backendImage
          env: concat(requiredEnvironment, optionalEnvironment)
          resources: {
            // Bicep has no decimal parameter type. Convert the constrained
            // string to a JSON number so the ARM payload emits 0.5/1.0/etc.
            cpu: json(containerCpu)
            memory: containerMemory
          }
          probes: [
            {
              type: 'Liveness'
              httpGet: {
                path: '/api/live'
                port: 8000
                scheme: 'HTTP'
              }
              initialDelaySeconds: 30
              periodSeconds: 30
              timeoutSeconds: 5
              failureThreshold: 3
              successThreshold: 1
            }
            {
              type: 'Readiness'
              httpGet: {
                path: '/api/health'
                port: 8000
                scheme: 'HTTP'
              }
              initialDelaySeconds: 10
              periodSeconds: 10
              timeoutSeconds: 5
              failureThreshold: 3
              successThreshold: 1
            }
          ]
        }
      ]
      scale: {
        minReplicas: minReplicas
        maxReplicas: maxReplicas
        rules: [
          {
            name: 'http-concurrency'
            http: {
              metadata: {
                concurrentRequests: string(httpConcurrency)
              }
            }
          }
        ]
      }
      terminationGracePeriodSeconds: 300
    }
  }
}

output backendContainerAppName string = backend.name
output backendFqdn string = backend.properties.configuration.ingress.fqdn
output backendOrigin string = 'https://${backend.properties.configuration.ingress.fqdn}'
output livenessUrl string = 'https://${backend.properties.configuration.ingress.fqdn}/api/live'
output readinessUrl string = 'https://${backend.properties.configuration.ingress.fqdn}/api/health'
output managedIdentityPrincipalId string = backend.identity.principalId
output managedIdentityDatabaseUserName string = backend.name
output containerAppsEnvironment string = containerEnvironment.name
output logAnalyticsWorkspace string = logAnalytics.name
output publicBaseUrl string = canonicalPublicBaseUrl
output vercelApiOrigin string = canonicalPublicBaseUrl
