<p align="center">
  <img src="frontend/public/pechu-mark.svg" alt="Pechu AI mark" width="112"/>
</p>

<h1 align="center">Pechu AI</h1>
<h3 align="center">Conversational research interviews, thoughtfully guided</h3>

<p align="center">
  Research-oriented platform for AI-powered conversational interviews.
  <br/>
  Voice and text. Any model provider. Your infrastructure, your data.
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white" alt="Python"/>
  <img src="https://img.shields.io/badge/FastAPI-009688?logo=fastapi&logoColor=white" alt="FastAPI"/>
  <img src="https://img.shields.io/badge/React-18-61DAFB?logo=react&logoColor=black" alt="React"/>
  <img src="https://img.shields.io/badge/Tailwind_CSS-38B2AC?logo=tailwindcss&logoColor=white" alt="Tailwind"/>
  <img src="https://img.shields.io/badge/PostgreSQL-16-4169E1?logo=postgresql&logoColor=white" alt="PostgreSQL"/>
  <img src="https://img.shields.io/badge/Redis-7-DC382D?logo=redis&logoColor=white" alt="Redis"/>
  <img src="https://img.shields.io/badge/Docker-2496ED?logo=docker&logoColor=white" alt="Docker"/>
  <img src="https://img.shields.io/badge/Pipecat-AI_Pipeline-black" alt="Pipecat"/>
  <img src="https://img.shields.io/badge/LiteLLM-Multi_Provider-orange" alt="LiteLLM"/>
</p>

<p align="center">
  <a href="https://pechu.vercel.app">Live frontend</a> · <a href="docs/ARCHITECTURE.md">Architecture</a> · <a href="docs/VERCEL.md">Deployment</a> · <a href="FAQ.md">FAQ</a>
</p>

---

## What is Pechu AI?

Pechu AI is an open-source platform for conversational research interviews. Define a study, configure an agent with a system prompt and model, and share an interview link with participants. The backend stores transcripts and session data in infrastructure you control.

The project supports follow-up probing, semi-structured interview guides, participant tracking, study-level organization, voice and text modalities, and auditable adaptive behavior.

> **Current deployment status (19 August 2026):** the branded Vite frontend is deployed at [pechu.vercel.app](https://pechu.vercel.app) and verified through authorized access. Vercel Authentication currently gates anonymous visitors. The Azure backend has not yet been provisioned or connected, so API-backed workflows are not operational on that URL. The repository contains the backend and Azure SQL compatibility work, but a live database migration and end-to-end cloud verification remain pending. Use synthetic data only until the documented institutional approvals are complete.

Pechu AI is derived from [OASIS: Open Agentic Survey Interview System](https://github.com/oasis-surveys/oasis-platform). The original copyright, AGPL-3.0 license, notice, and citation metadata are retained. See [License and upstream provenance](#license-and-upstream-provenance).

## Demo

These workflow recordings come from the upstream interface and predate the
Pechu AI visual rebrand. The study, agent, and data-management flow remains a
useful reference, but labels and styling may differ from the current frontend.

<p align="center">
  <strong>1. Setup a Study</strong><br/><br/>
</p>

https://github.com/user-attachments/assets/25633a6b-26c5-4030-89d9-40638b67aff7

<p align="center">
  <strong>2. Create and Configure an Agent</strong><br/><br/>
</p>

https://github.com/user-attachments/assets/4ac63d6e-fdbd-44da-818d-3a4e53417ddc

<p align="center">
  <strong>3. Collect and Manage Data</strong><br/><br/>
</p>

https://github.com/user-attachments/assets/bbf5a613-a28a-4dd0-a962-9250ac1f05a1

## Features

- **Voice + text interviews.** Real-time speech (STT > LLM > TTS) or clean text chat with customizable avatars.
- **Voice-to-voice.** Stream audio directly to multimodal models (OpenAI Realtime, Gemini Live) for lower latency.
- **Semi-structured mode.** Define question guides with follow-up probes and transition logic. The agent follows a structured backbone while keeping conversation natural.
- **Multi-provider.** OpenAI, Google Gemini, Scaleway, Azure, GCP Vertex, or any LiteLLM-compatible provider. Custom model IDs supported.
- **Self-hosted STT/TTS.** OpenAI Whisper, Deepgram, ElevenLabs, Cartesia, Scaleway, or bring your own OpenAI-compatible server.
- **Knowledge base (RAG).** Upload documents for chunking and embedding. Agents can retrieve relevant context during interviews. Embeddings work with OpenAI or a compatible self-hosted server.
- **Engagement metrics & adaptive behavior.** Per-turn engagement scoring for voice and text (lexical, latency, energy signals), plus an opt-in rule-based policy that can offer breaks, soften questions, or adjust speaking pace — shadow mode by default, every action audited.
- **Research-first.** Study-level organization, participant identifiers (random/predefined/self-reported), diarized transcripts, session analytics, data export.
- **Phone interviews (beta).** Twilio Media Streams for incoming calls.
- **Deployable on your infrastructure.** The complete stack can run with Docker Compose. The recommended cloud design separates the Vercel frontend from the Azure backend and data services.

See the [FAQ](FAQ.md) for questions about self-hosting, HPC clusters, European cloud providers, and running with fully open-source models.

## Architecture

The recommended cloud topology is:

```text
Browser -- HTTPS static assets --> Vercel: Pechu AI Vite frontend
Browser -- HTTPS/WSS -----------> Azure Container Apps: FastAPI/Pipecat backend
                                     -> Azure SQL through managed identity
                                     -> managed Redis
                                     -> approved private object storage
                                     -> configured AI and speech providers
```

Only the frontend is currently live. The Azure Container Apps backend, managed identity, managed Redis, durable audio storage, and live Azure SQL schema are not yet provisioned or verified. See [Architecture](docs/ARCHITECTURE.md) for the component and status matrix, [Vercel deployment](docs/VERCEL.md) for the staged release sequence, and [Azure SQL](docs/AZURE_SQL.md) for migration controls.

The repository also retains the original five-service Docker Compose option—Caddy, frontend, backend, PostgreSQL, and Redis—for local development or a controlled single-VM deployment.

All three interview pipelines live in the backend. Modular voice and text chat
share the same engagement and adaptive processors; voice-to-voice trades that
flexibility for the lowest latency.

### Engagement metrics & adaptive behavior

Pechu AI can score participant engagement on every turn (word count, hedging,
response latency, voiced energy) and — optionally — adapt the agent with a
rule-based, fully audited policy. It ships in a non-acting shadow mode by
default, so you can review what the policy *would* do before letting it touch
a real interview.

<p align="center">
  <img src="misc/adaptive-behavior.svg" alt="Adaptive behavior flow: each participant turn is scored by the engagement processor, the adaptive policy engine matches triggers to actions, shadow mode only logs to the audit trail while live mode injects a hidden guidance note or adjusts speaking pace before the agent's next turn" width="800"/>
</p>

Details and the exact default texts: [`docs/ENGAGEMENT_METRICS.md`](docs/ENGAGEMENT_METRICS.md)
and [`docs/ADAPTIVE_BEHAVIOR.md`](docs/ADAPTIVE_BEHAVIOR.md).

## Quick Start

You need Docker and an OpenAI API key. That's the minimum to run a complete text or voice interview end-to-end. Other providers are optional and can be added later.

### 1. Clone and configure

```bash
git clone https://github.com/MucheliSS/Oasis.git
cd Oasis
cp .env.example .env
```

Open `.env` and set two values:

```env
OPENAI_API_KEY=sk-...
SECRET_KEY=some-random-secret
```

That's enough to start. With just an OpenAI key, the source defaults to GPT-5.6 Luna for text, Realtime Whisper plus GPT-4o Mini TTS for modular voice, and GPT Realtime 2.1 Mini for voice-to-voice. Add `DEEPGRAM_API_KEY`, `ELEVENLABS_API_KEY`, `GOOGLE_API_KEY`, etc. later if you want those providers. Provider access and model availability must still be verified for your account.

### 2. Start it

```bash
docker compose up -d
```

Open `http://localhost`. The dashboard is there.

### 3. Run a synthetic first study

1. Click **New Study**, give it a name.
2. Click **From Template** and pick one of the five research templates (semi-structured qualitative, structured topic-guide, cognitive interview pretest, open-ended survey follow-up, or telephone survey).
3. The agent is **Active by default**. Copy the share link from the agent page.
4. Open the link in a new tab to take the interview yourself, or send it to participants.

Transcripts appear live under the session in the dashboard. Export to CSV/JSON when you're done.

---

## Deployment

The Pechu AI frontend is deployed at [pechu.vercel.app](https://pechu.vercel.app), but Vercel Authentication currently protects it from anonymous access and it is not yet connected to a deployed backend. Do not treat the current URL as a publicly released or end-to-end research service.

The recommended hosted path is Vercel for the frontend and Azure Container Apps for the long-running FastAPI/Pipecat backend, with Azure SQL Database, managed Redis, and approved private storage. Follow the staged sequence in [`docs/VERCEL.md`](docs/VERCEL.md); do not place backend or database secrets in Vercel.

The repository also retains the original single-VM installer for Docker-based testing or controlled self-hosting:

```bash
ssh root@your-server-ip
curl -fsSLo /tmp/pechu-install.sh \
  https://raw.githubusercontent.com/MucheliSS/Oasis/main/scripts/install.sh
less /tmp/pechu-install.sh
sudo bash /tmp/pechu-install.sh
```

The single-VM guide is [`docs/DEPLOYMENT.md`](docs/DEPLOYMENT.md). It describes the legacy-compatible Docker path, not the current Vercel/Azure target.

New installations use `/opt/pechu` and `PECHU_*` overrides. The installer still accepts `OASIS_REPO_URL`, `OASIS_REPO_BRANCH`, and `/opt/oasis` for compatibility with existing installations. These identifiers are not the customer-facing Pechu AI brand.

The split cloud architecture is not a direct import of `docker-compose.yml`. Azure deployment requires separately provisioned identity, data, cache, storage, network, and secret-management resources.

### Going further

See `.env.example` for every option (Google, Scaleway, Azure, GCP Vertex, self-hosted STT/TTS, RAG embeddings, Twilio, dashboard auth) and the [FAQ](FAQ.md) for self-hosting on HPC and European cloud guidance.

## Project Structure

```
pechu-ai/
├── backend/
│   ├── app/
│   │   ├── api/          # REST + WebSocket endpoints
│   │   ├── models/       # SQLAlchemy ORM models
│   │   ├── schemas/      # Pydantic request/response schemas
│   │   ├── pipeline/     # Pipecat pipeline runner
│   │   ├── knowledge/    # RAG: chunking, embedding, retrieval
│   │   ├── config.py     # Environment settings
│   │   └── main.py       # FastAPI entry point
│   ├── alembic/          # DB migrations
│   ├── tests/
│   └── Dockerfile
├── frontend/
│   ├── src/
│   │   ├── pages/        # Dashboard + interview widget
│   │   ├── components/   # Shared UI
│   │   ├── contexts/     # React contexts
│   │   └── lib/          # API client, utils
│   └── Dockerfile
├── docker/
│   └── Caddyfile
├── docker-compose.yml
└── .env.example
```

## Testing

All external calls are mocked. No API keys needed to run tests.

```bash
# Backend
cd backend && pip install -r requirements.txt && pytest tests/ -v --cov=app

# Frontend
cd frontend && npm install && npx vitest run
```

CI runs for pushes and pull requests targeting `main` or `develop`. The larger scheduled suite is evaluated weekly and runs every third ISO week; it can also be started manually.

## Why

Commercial conversational AI platforms are built for support and sales. Research needs different things:

- **Methodological control.** Semi-structured guides, probing logic, participant tracking built in, not bolted on.
- **Transparency.** Reviewers should know what system, models, and data storage you used.
- **Affordability.** Academic budgets aren't enterprise budgets. Self-hosting with pay-as-you-go API keys is often the only option.
- **Data sovereignty.** Especially in Europe, running your own infrastructure is often a compliance requirement.

## Contributing

Contributions welcome. Read [CONTRIBUTING.md](CONTRIBUTING.md) first.

- [Open an issue in this repository](https://github.com/MucheliSS/Oasis/issues/new/choose)
- Keep reports synthetic and redact credentials, participant information, and private institutional details.

## License and upstream provenance

Pechu AI is a modified distribution of **OASIS: Open Agentic Survey Interview System**. The original OASIS work is copyright © 2025–2026 Max M. Lang and is licensed under the **GNU Affero General Public License v3 (AGPL-3.0)**. The Pechu AI modifications are distributed under the same license.

If you provide a modified version as a network service, the AGPL source-availability requirements apply. Retain the [LICENSE](LICENSE) and [NOTICE](NOTICE) files and make the corresponding source available to users of the service.

See [LICENSE](LICENSE), [NOTICE](NOTICE), and the [FAQ](FAQ.md#whats-the-deal-with-the-license). This summary is not legal advice.

### Upstream OASIS citation

Do not attribute Pechu AI modifications to the original OASIS author. When the upstream software is relevant to published work, retain its original citation:

```bibtex
@software{lang2026oasis,
  author       = {Lang, Max M.},
  title        = {{OASIS}: Open Agentic Survey Interview System},
  year         = {2026},
  url          = {https://github.com/oasis-surveys/oasis-platform},
  note         = {Self-hosted platform for AI-powered conversational interviews},
  doi          = {10.5281/zenodo.19041570}
}
```
