# FAQ

Questions about Pechu AI, its upstream heritage, and its deployment paths.

> **Deployment status (19 August 2026):** [pechu.vercel.app](https://pechu.vercel.app) has the branded frontend, but Vercel Authentication currently gates anonymous visitors and the Azure backend is not yet provisioned or connected. Use synthetic data only. See [the architecture status](docs/ARCHITECTURE.md).

## Contents

- [Is the hosted Pechu AI site fully connected?](#is-the-hosted-pechu-ai-site-fully-connected)
- [Can I just start with OpenAI and add more providers later?](#can-i-just-start-with-openai-and-add-more-providers-later)
- [Which AI providers does Pechu AI support? Can I use OpenRouter?](#which-ai-providers-does-pechu-ai-support-can-i-use-openrouter)
- [Which model IDs work today?](#which-model-ids-work-today)
- [Can I run Pechu AI entirely with open-source models?](#can-i-run-pechu-ai-entirely-with-open-source-models)
- [Can I run this on our institutional HPC / GPU cluster?](#can-i-run-this-on-our-institutional-hpc--gpu-cluster)
- [What about European cloud providers instead of on-prem?](#what-about-european-cloud-providers-instead-of-on-prem)
- [Can I keep my data in the EU when using OpenAI?](#can-i-keep-my-data-in-the-eu-when-using-openai)
- [Do I need approval from OpenAI to use the EU endpoint?](#do-i-need-approval-from-openai-to-use-the-eu-endpoint)
- [Why no Azure OpenAI Realtime voice-to-voice?](#why-no-azure-openai-realtime-voice-to-voice)
- [What's the difference between "modular" and "voice-to-voice"?](#whats-the-difference-between-modular-and-voice-to-voice)
- [Can I use NVIDIA PersonaPlex for self-hosted voice-to-voice?](#can-i-use-nvidia-personaplex-for-self-hosted-voice-to-voice)
- [Do I need an OpenAI API key?](#do-i-need-an-openai-api-key)
- [What templates ship with Pechu AI?](#what-templates-ship-with-pechu-ai)
- [Why are new agents active by default? Can I make them draft instead?](#why-are-new-agents-active-by-default-can-i-make-them-draft-instead)
- [Where does my data go?](#where-does-my-data-go)
- [Can I use this for phone interviews?](#can-i-use-this-for-phone-interviews)
- [How many concurrent interviews can it handle?](#how-many-concurrent-interviews-can-it-handle)
- [What server specs do I need for cloud deployment?](#what-server-specs-do-i-need-for-cloud-deployment)
- [Are API keys hidden from participants?](#are-api-keys-hidden-from-participants)
- [Can I pipe data from Qualtrics into the interview?](#can-i-pipe-data-from-qualtrics-into-the-interview)
- [Can the agent end the interview on its own?](#can-the-agent-end-the-interview-on-its-own)
- [How do I deploy Pechu AI?](#how-do-i-deploy-pechu-ai)
- [How do I update the legacy-compatible Docker deployment?](#how-do-i-update-the-legacy-compatible-docker-deployment)
- [Are database migrations applied automatically?](#are-database-migrations-applied-automatically)
- [What's the deal with the license?](#whats-the-deal-with-the-license)
- [What languages are supported?](#what-languages-are-supported)
- [Something is broken](#something-is-broken)

---

<details>
<summary id="is-the-hosted-pechu-ai-site-fully-connected"><strong>Is the hosted Pechu AI site fully connected?</strong></summary>

No. The frontend deployment at [pechu.vercel.app](https://pechu.vercel.app) is verified through authorized access, but Vercel Authentication currently gates anonymous visitors and there is no verified Azure Container Apps backend behind it. Features that require REST or WebSocket calls—including studies, settings, sessions, interviews, monitoring, and exports—will not work end to end until the backend, Azure SQL schema, managed Redis, and any required private storage are provisioned and connected.

The recommended target is Vercel → Azure Container Apps → Azure SQL Database + managed Redis + approved private storage. Follow [the architecture status](docs/ARCHITECTURE.md) and [preview-first deployment sequence](docs/VERCEL.md). A live frontend is not evidence of backend or research readiness.

</details>

<details>
<summary id="can-i-just-start-with-openai-and-add-more-providers-later"><strong>Can I just start with OpenAI and add more providers later?</strong></summary>

Yes. With only `OPENAI_API_KEY` set in `.env`, the source defaults to `openai/gpt-5.6-luna` for text, `gpt-realtime-whisper` plus `gpt-4o-mini-tts` for modular voice, and `openai/gpt-realtime-2.1-mini` for voice-to-voice. Run `docker compose up -d`, open `http://localhost`, and create a study from one of the five templates. Verify the selected provider and complete a synthetic interview before using a share link.

Add Deepgram, ElevenLabs, Cartesia, Google, Anthropic, Scaleway, Azure, GCP, or self-hosted endpoints whenever you want to swap in something different. You don't have to commit upfront.

</details>

<details>
<summary id="which-ai-providers-does-pechu-ai-support-can-i-use-openrouter"><strong>Which AI providers does Pechu AI support? Can I use OpenRouter?</strong></summary>

Pechu AI has integrations for the providers below. Each one has a dedicated environment variable and a matching field in **Settings**, where a dashboard value overrides `.env` at runtime. These are source-level integrations; provider availability, account access, regions, and model lifecycle must still be checked with the provider.

**LLM (text generation):**

| Provider | Env var | Model ID format | Notes |
|---|---|---|---|
| OpenAI | `OPENAI_API_KEY` | `openai/gpt-5.6-sol`, `openai/gpt-5.6-terra`, `openai/gpt-5.6-luna`, ... | Set `OPENAI_USE_EU=true` to route through `eu.api.openai.com`. |
| Anthropic | `ANTHROPIC_API_KEY` | `anthropic/claude-opus-4-7`, `anthropic/claude-sonnet-4-6`, `anthropic/claude-haiku-4-5` | Text only. No native voice-to-voice. |
| Google AI | `GOOGLE_API_KEY` | `google/gemini-3.5-flash`, `google/gemini-2.5-pro`, `google/gemini-3.1-pro-preview` | Same key works for Gemini Live voice-to-voice. |
| Scaleway | `SCALEWAY_SECRET_KEY` | `scaleway/qwen3-235b-...`, `scaleway/llama-3.3-70b-instruct`, ... | EU-hosted Generative APIs (Paris). |
| Azure OpenAI | `AZURE_OPENAI_API_KEY` + `AZURE_OPENAI_ENDPOINT` + `AZURE_OPENAI_API_VERSION` | `azure/<your-deployment-name>` | Use your Azure deployment name, not the OpenAI model name. |
| GCP Vertex AI | `GCP_API_KEY` + `GCP_PROJECT_ID` + `GCP_LOCATION` | `gcp/gemini-2.5-pro`, `gcp/gemini-2.5-flash`, ... | Vertex AI's OpenAI-compatible shim. |
| **Anything OpenAI-compatible (incl. OpenRouter)** | `OPENAI_COMPATIBLE_LLM_URL` + `OPENAI_COMPATIBLE_LLM_API_KEY` | `custom/<model>` | See below. |

**STT (speech-to-text):** OpenAI GPT Realtime Whisper / Whisper / GPT-4o Transcribe, Deepgram (`DEEPGRAM_API_KEY`), Scaleway Whisper, and OpenAI-compatible self-hosted servers. Set `SELF_HOSTED_STT_URL` to show the self-hosted option.

**TTS (text-to-speech):** OpenAI TTS, ElevenLabs (`ELEVENLABS_API_KEY`), Cartesia (`CARTESIA_API_KEY`), and OpenAI-compatible self-hosted servers. Set `SELF_HOSTED_TTS_URL` to show the self-hosted option.

**Voice-to-voice:** OpenAI Realtime (`gpt-realtime-2.1`, `gpt-realtime-2.1-mini`, `gpt-realtime-2`, `gpt-realtime-1.5`, `gpt-realtime`, `gpt-realtime-mini`) and Google Gemini Live.

**Yes, OpenRouter works.** And so does Groq, Mistral La Plateforme, DeepInfra, Together AI, Fireworks, your own LiteLLM proxy, vLLM, Ollama, anything that speaks the OpenAI Chat Completions protocol. Use the `custom/` prefix:

```env
# in .env
OPENAI_COMPATIBLE_LLM_URL=https://openrouter.ai/api/v1
OPENAI_COMPATIBLE_LLM_API_KEY=sk-or-v1-...
```

Then in the dashboard, pick **Custom (OpenAI-compatible)** as the LLM and enter the model with the `custom/` prefix:

```
custom/anthropic/claude-sonnet-4.6
custom/openai/gpt-5.5
custom/meta-llama/llama-3.3-70b-instruct
```

(For OpenRouter, the model ID after `custom/` is whatever OpenRouter calls it, see [openrouter.ai/models](https://openrouter.ai/models). Same idea for Groq, Mistral, etc.)

The `custom/` route only covers the **LLM** step. STT and TTS are configured separately through `SELF_HOSTED_STT_URL` and `SELF_HOSTED_TTS_URL`, which accept OpenAI-compatible audio endpoints.

</details>

<details>
<summary id="which-model-ids-work-today"><strong>Which model IDs work today?</strong></summary>

The agent form loads its model and voice lists from `GET /api/settings/catalog`. It shows configured providers only. Saved unavailable choices remain visible.

Use **Settings → Verify configured providers** or `python scripts/verify_providers.py` to check the configured models. Results include the endpoint, model, and latency, but not credentials.

For "I want to type a model ID directly" workflows, the repository catalog currently contains the following families. A catalog entry means Pechu AI recognizes the ID; it does not guarantee that the provider still offers it to your account. Check the linked provider catalog and run the smoke test before a pilot.

**OpenAI repository entries** ([provider catalog](https://developers.openai.com/api/docs/models)):
- Frontier text: `openai/gpt-5.6-sol`, `openai/gpt-5.6-terra`, `openai/gpt-5.6-luna`, `openai/gpt-5.5`, `openai/gpt-5.5-pro`, `openai/gpt-5.4`, `openai/gpt-5.4-pro`, `openai/gpt-5.4-mini`, `openai/gpt-5.4-nano`, `openai/gpt-5`, `openai/gpt-5-mini`, `openai/gpt-5-nano`, `openai/gpt-4.1`, `openai/gpt-4o`, `openai/gpt-4o-mini`, `openai/o3`
- Realtime (voice-to-voice): `openai/gpt-realtime-2.1`, `openai/gpt-realtime-2.1-mini`, `openai/gpt-realtime-2`, `openai/gpt-realtime-1.5`, `openai/gpt-realtime`, `openai/gpt-realtime-mini`. Note: GPT Realtime 2.x supports a `reasoning_effort` knob that Pechu AI does not expose yet, so it runs at the provider default.
- STT: `gpt-realtime-whisper` (streaming Realtime transcription), `whisper-1`, `gpt-4o-transcribe`, `gpt-4o-mini-transcribe`, `gpt-4o-transcribe-diarize`
- TTS: `gpt-4o-mini-tts`, `tts-1`, `tts-1-hd`

**Anthropic repository entries** ([provider catalog](https://platform.claude.com/docs/en/about-claude/models/overview)):
- Preferred catalog entries: `anthropic/claude-opus-4-7`, `anthropic/claude-sonnet-4-6`, `anthropic/claude-haiku-4-5`
- Compatibility entries retained in source: `anthropic/claude-opus-4-6`, `anthropic/claude-sonnet-4-5`, `anthropic/claude-opus-4-5`

**Google Gemini repository entries** ([provider catalog](https://ai.google.dev/gemini-api/docs/models)):
- Stable text: `google/gemini-3.5-flash`, `google/gemini-2.5-pro`, `google/gemini-3.1-flash-lite`
- Preview text (Gemini 3 family): `google/gemini-3.1-pro-preview`, `google/gemini-3-flash-preview`
- Voice-to-voice (Live API): `google/gemini-3.1-flash-live-preview`, `google/gemini-2.5-flash-native-audio-latest`

If a provider releases a new model after this list was written, you can usually just type its ID into the **Custom model** field of the agent form. The prefix routing (`openai/`, `anthropic/`, `google/`, etc.) passes the model name straight through to the provider's SDK.

</details>

<details>
<summary id="can-i-run-pechu-ai-entirely-with-open-source-models"><strong>Can I run Pechu AI entirely with open-source models?</strong></summary>

For **text interviews**, yes. Pechu AI uses LiteLLM, so you can point it at Ollama, vLLM, or an OpenAI-API-compatible endpoint. "OpenAI-compatible" describes the API protocol; it does not mean the request is sent to OpenAI.

For **voice interviews** (modular pipeline), mostly yes. The LLM can be any OpenAI-compatible server. STT and TTS support self-hosted providers too, anything that implements `/v1/audio/transcriptions` or `/v1/audio/speech` works (e.g. Speaches/faster-whisper for STT, Kokoro or Piper for TTS).

The gap is **voice-to-voice mode**, which currently needs OpenAI Realtime or Google Gemini Live. These are proprietary streaming audio protocols and there's no open-source equivalent yet.

RAG embeddings (for the knowledge base) can also be self-hosted by pointing `EMBEDDING_API_URL` at any OpenAI-compatible embedding server.

</details>

<details>
<summary id="can-i-run-this-on-our-institutional-hpc--gpu-cluster"><strong>Can I run this on our institutional HPC / GPU cluster?</strong></summary>

Yes, but involve the team responsible for the cluster. Pechu AI is an orchestration layer and does not itself require GPUs. Self-hosted LLM, STT, and TTS model servers may require them.

HPC setups vary: schedulers, network controls, storage mounts, identity, and firewall rules are institution-specific. Once an approved model endpoint is reachable from the backend, configure its URL in the environment or dashboard.

We don't try to abstract over HPC infrastructure on purpose. Every setup is different, and the people running these clusters know their environment better than we do.

</details>

<details>
<summary id="what-about-european-cloud-providers-instead-of-on-prem"><strong>What about European cloud providers instead of on-prem?</strong></summary>

This can be more practical than operating GPUs on premises. Host approved open-source models on a selected European provider and point Pechu AI at those endpoints. Region selection alone does not prove that all processing and support access stay in one jurisdiction; review each provider's terms and data flows.

Pechu AI has built-in support for Scaleway and Azure. Other services can use the LiteLLM or compatible self-hosted STT/TTS paths where their APIs match.

</details>

<details>
<summary id="can-i-keep-my-data-in-the-eu-when-using-openai"><strong>Can I keep my data in the EU when using OpenAI?</strong></summary>

Pechu AI has a **Settings > OpenAI Data Residency** toggle that routes its implemented OpenAI chat, Realtime, speech, and embedding paths through `eu.api.openai.com` instead of the default host.

You can also set it persistently via `.env`:

```env
OPENAI_USE_EU=true
```

The toggle alone is not proof of data residency. Eligibility, supported endpoints and models, storage and inference regions, system data, abuse-monitoring controls, and contractual requirements vary. Confirm the current OpenAI data-controls documentation and your organisation's agreement, then verify the exact end-to-end flow with synthetic data.

OpenAI's current data-controls guide: <https://platform.openai.com/docs/models/default-usage-policies-by-endpoint>

</details>

<details>
<summary id="do-i-need-approval-from-openai-to-use-the-eu-endpoint"><strong>Do I need approval from OpenAI to use the EU endpoint?</strong></summary>

Possibly. Regional-processing eligibility and abuse-monitoring or retention controls depend on the OpenAI organisation, project, endpoint, model, and contract. Ask the administrator for your OpenAI organisation to confirm that the project is eligible for the EU regional endpoint and that the intended endpoints satisfy the study's approved data-flow requirements.

Confirm with whoever manages your OpenAI org before flipping the toggle. If your project isn't approved and you enable it anyway, requests will fail with an error from OpenAI. You won't lose data, but interviews won't work until you either turn it off or get the project approved.

Do not infer eligibility from a successful non-regional API call. Check the current [OpenAI data-controls documentation](https://platform.openai.com/docs/models/default-usage-policies-by-endpoint), provider pricing, and the specific model catalog before enabling the toggle.

</details>

<details>
<summary id="why-no-azure-openai-realtime-voice-to-voice"><strong>Why no Azure OpenAI Realtime voice-to-voice?</strong></summary>

Pipecat, the voice pipeline framework used by Pechu AI, has an `AzureRealtimeLLMService`, but this repository does not contain evidence of a verified Azure Realtime voice-to-voice integration. The modular Azure path remains the safer path to test first.

We don't ship stuff we can't test. The modular pipeline with Azure (separate STT + LLM + TTS) works fine and is the reliable Azure path today.

</details>

<details>
<summary id="whats-the-difference-between-modular-and-voice-to-voice"><strong>What's the difference between "modular" and "voice-to-voice"?</strong></summary>

**Modular** chains three separate services: STT > LLM > TTS. You can mix and match providers for each step. Most flexible, supports self-hosted for all three.

**Voice-to-voice** sends audio directly to a single multimodal model that does everything (listening, thinking, speaking). Lower latency, more natural feel, but you're locked to the providers that support it (OpenAI Realtime or Gemini Live right now). No self-hosted option for this yet.

</details>

<details>
<summary id="can-i-use-nvidia-personaplex-for-self-hosted-voice-to-voice"><strong>Can I use NVIDIA PersonaPlex for self-hosted voice-to-voice?</strong></summary>

Not today. PersonaPlex is open-source (MIT license, weights on HuggingFace), so it's technically viable. But it uses the Moshi WebSocket protocol, which is different from OpenAI Realtime or Gemini Live. Someone would need to write a new Pipecat service to bridge the two. Probably 1-2 weeks of work.

Also: PersonaPlex v1 is English-only, needs ~24GB VRAM, and can drift during long conversations. Promising but not ready for research interviews yet.

</details>

<details>
<summary id="do-i-need-an-openai-api-key"><strong>Do I need an OpenAI API key?</strong></summary>

Only if you use OpenAI models. If you run everything through Scaleway, Azure, GCP, Google, or self-hosted endpoints, no OpenAI key needed.

The **knowledge base** (RAG) also supports self-hosted embeddings. By default it uses OpenAI's `text-embedding-3-small`, but you can point it at any OpenAI-compatible embedding server by setting `EMBEDDING_API_URL`. One thing to watch out for: the database schema expects 1536-dimensional vectors (what OpenAI outputs). If your model outputs a different dimension, you'll need a DB migration.

</details>

<details>
<summary id="what-templates-ship-with-pechu-ai"><strong>What templates ship with Pechu AI?</strong></summary>

Five research-oriented templates, available under **New Study > From Template**:

- **Semi-Structured Qualitative Interview (Voice)**: open-ended interview that probes for concrete examples and stays neutral. Good default for lived-experience and attitude research. No fixed question order.
- **Structured Topic-Guide Interview (Voice)**: same neutral stance, but with a fixed three-topic guide and probes asked in order. The agent paraphrases each topic naturally and auto-advances after the configured follow-ups. Use when every participant needs to cover the same topics in the same order (comparative qualitative work).
- **Cognitive Interview / Survey Pretest (Voice)**: runs the standard cognitive interviewing protocol (comprehension, recall, judgment, response probes) to test how participants interpret survey items before you field them. Items are read verbatim.
- **Open-Ended Survey Follow-Up (Text Chat)**: text agent designed to be embedded at the end of a Qualtrics, REDCap, or LimeSurvey questionnaire to collect open-ended reasoning behind quantitative answers.
- **Conversational Phone Survey (Voice-to-Voice)**: low-latency phone survey via Twilio + OpenAI Realtime. Useful when you want to reach participants who don't use the web.

All five can be instantiated with the OpenAI defaults. The phone template still requires Twilio provisioning, credentials, public HTTP/WSS endpoints, and end-to-end validation before a call can work. Edit and verify the prompt, model, modality, language, and provider configuration after creating any template.

</details>

<details>
<summary id="why-are-new-agents-active-by-default-can-i-make-them-draft-instead"><strong>Why are new agents active by default? Can I make them draft instead?</strong></summary>

Active by default because the most common path is "create the agent, copy the share link, send to a participant". Forcing a manual flip from draft to active was a footgun for first-time users who'd send the link and wonder why nothing loaded.

Existing agents keep their current status (the change only affects newly created ones). If you prefer to review the prompt and provider settings before the link goes live, set the status dropdown to **Draft** in the agent form. Draft and Paused agents return 404 on the widget config and reject all interview connections, the gate is still there, it's just not the default anymore.

</details>

<details>
<summary id="where-does-my-data-go"><strong>Where does my data go?</strong></summary>

Data location depends on the deployment. The legacy Docker Compose path stores application records in its PostgreSQL database. The recommended Pechu AI cloud path uses Azure SQL Database. Managed Redis holds active-session coordination and dashboard runtime overrides, and approved private object storage is required if audio retention is enabled.

Audio, text, prompts, embeddings, and related metadata may be sent to the providers you configure. Self-hosting a model does not by itself prove that nothing leaves the network; verify logging, telemetry, backups, monitoring, and support access for the complete deployment.

For OpenAI specifically, you can route those calls through the EU regional endpoint so customer content stays in the EEA, see [Can I keep my data in the EU when using OpenAI?](#can-i-keep-my-data-in-the-eu-when-using-openai).

</details>

<details>
<summary id="can-i-use-this-for-phone-interviews"><strong>Can I use this for phone interviews?</strong></summary>

The source includes a Twilio Media Streams path (beta). A usable phone deployment still requires a provisioned number, backend, public webhook and WebSocket endpoints, credentials, and end-to-end verification. None of that is verified on the current Vercel-only site.

Incoming calls only for now. No outbound calling yet.

</details>

<details>
<summary id="how-many-concurrent-interviews-can-it-handle"><strong>How many concurrent interviews can it handle?</strong></summary>

There is no verified cloud concurrency figure yet. Capacity depends on the interview modality, container CPU and memory, WebSocket ingress behavior, Redis latency, database performance, model-provider quotas, audio-provider limits, and participant turn timing.

Text interviews typically use one WebSocket plus model calls. Modular voice holds simultaneous STT, LLM, and TTS connections, while voice-to-voice uses provider-specific streaming sessions. Those paths must be tested separately.

Before scheduling a pilot, run representative synthetic load tests against the exact Azure Container Apps revision and provider accounts. Measure connection success, latency, disconnects, rate-limit behavior, database/Redis saturation, memory, and recovery. Do not infer production capacity from a local unit test or container build.
</details>

<details>
<summary id="what-server-specs-do-i-need-for-cloud-deployment"><strong>What server specs do I need for cloud deployment?</strong></summary>

No production sizing has been verified. Start with a non-production Azure Container Apps revision, managed Redis, and the selected Azure SQL tier, then size from synthetic measurements of the real text and voice workloads.

The frontend is static and already hosted on Vercel. The backend is an async FastAPI/Pipecat orchestrator, but voice processing can still consume substantial memory and hold long-lived connections. Provider quotas may limit capacity before compute does. Self-hosted models add separate GPU, networking, and operations requirements.

The legacy Docker Compose stack can run on one VM for development and small controlled tests, but it should not be described as production-ready without backup, restore, monitoring, identity, access control, patching, retention, load, and recovery validation.

See [the architecture status](docs/ARCHITECTURE.md) for the selected target and remaining measurements.

</details>

<details>
<summary id="are-api-keys-hidden-from-participants"><strong>Are API keys hidden from participants?</strong></summary>

Yes. Provider keys are never sent to the participant browser. The backend does transmit them to the configured provider endpoints when authenticating server-side requests, so endpoint selection and transport security remain part of the deployment review.

- Keys from `.env` are read by the backend container at startup. Keys set through the **Settings** dashboard are stored in Redis. Both are server-side only.
- The participant-facing interview widget (`/interview/{widget_key}`) loads a public config endpoint that returns the agent's display settings (title, avatar, colors, modality) — no secrets. The interview itself runs over a WebSocket where audio/text flows through the backend to the AI provider. The browser never sees an API key.
- The dashboard shows keys as masked values (e.g. `sk-...7x2f`). Full keys are only sent *to* the server when an admin updates them via PUT.
- If you enable dashboard authentication (set `AUTH_USERNAME` and `AUTH_PASSWORD` in `.env`), only authenticated users can view or change keys. The interview widget routes are always public — that's by design, since participants need to access them without logging in.

Short version: participants interact with Pechu AI through the backend. Provider keys stay on the backend and must never be exposed through Vercel `VITE_*` variables.

</details>

<details>
<summary id="can-i-pipe-data-from-qualtrics-into-the-interview"><strong>Can I pipe data from Qualtrics into the interview?</strong></summary>

Partially, with workarounds. Pechu AI does not have a native Qualtrics API integration, but the interview widget can be embedded in an iframe and receive a participant identifier through a URL parameter. Review consent, linkage, cross-origin, and platform-specific constraints before using this design.

**What works today:**

1. **Embed as iframe.** In Qualtrics, add a "Text/Graphic" question with custom HTML:
   ```html
   <iframe src="https://your-pechu-site.example/interview/WIDGET_KEY?pid=${e://Field/ResponseID}" width="100%" height="700" allow="microphone"></iframe>
   ```
   The `pid` parameter links the Pechu AI session to the Qualtrics response. Use a pseudonymous identifier approved for the study; do not place direct identifiers in the URL.

2. **One agent per condition.** If you have 3 experimental conditions, create 3 agents with different system prompts (each describing the condition context). In Qualtrics, use branch logic to show the iframe with the matching `WIDGET_KEY` for each condition. This is the cleanest approach when conditions are discrete.

**What doesn't work (yet):**

- A condition encoded inside `pid` is stored as participant metadata but is not injected into the model prompt. Do not instruct the model to parse it.
- There's no `?condition=X&prior_answer=Y` URL parameter that gets injected into the system prompt automatically. The only first-class URL parameter is `pid`.
- Pechu AI cannot call the Qualtrics API mid-interview to pull in earlier survey responses.
- There's no automatic redirect back to Qualtrics when the interview ends (see [Can the agent end the interview on its own?](#can-the-agent-end-the-interview-on-its-own)).

For most experimental designs, the "one agent per condition" approach is simplest and avoids fragile URL parameter parsing. If you need the LLM to reference specific prior answers, put that context in the system prompt or use the knowledge base to upload condition-specific documents.

</details>

<details>
<summary id="can-the-agent-end-the-interview-on-its-own"><strong>Can the agent end the interview on its own?</strong></summary>

Not automatically in the current version. Here's how session endings work:

- **Max duration:** If you set a max duration (e.g. 30 minutes), Pechu AI terminates the session when time runs out. The participant sees "Interview complete. Thank you for your participation. You may close this page now."
- **Structured interview guide:** When the agent finishes all topics, it delivers the configured closing message (e.g. "Thank you for your time"). But this is a *conversational* close — the WebSocket stays open and the participant can keep talking until they click **End Interview** or the max duration expires.
- **Participant clicks End Interview:** The button in the widget closes the session immediately.


Programmatic end-of-interview signaling and redirect URLs are on the roadmap.

</details>

<details>
<summary id="how-do-i-deploy-pechu-ai"><strong>How do I deploy Pechu AI?</strong></summary>

For the selected hosted architecture, follow [the preview-first Vercel and Azure sequence](docs/VERCEL.md). The frontend is already live, but the Azure Container Apps backend, managed identity, Redis, conditional private storage, and live Azure SQL migration remain pending.

The repository also retains an upstream-compatible single-VM installer for local or controlled Docker deployment:

```bash
ssh root@your-server-ip
curl -fsSLo /tmp/pechu-install.sh \
  https://raw.githubusercontent.com/MucheliSS/Oasis/main/scripts/install.sh
less /tmp/pechu-install.sh
sudo bash /tmp/pechu-install.sh
```

New installations use `/opt/pechu` and `PECHU_*` overrides. The script retains `/opt/oasis` and related `OASIS_*` names so existing installations can still be updated. Those are compatibility identifiers, not the Pechu AI customer-facing brand.

The provider-neutral single-VM guide is [`docs/DEPLOYMENT.md`](docs/DEPLOYMENT.md).

Updates are a single command too:

```bash
sudo bash /opt/pechu/scripts/update.sh           # pulls latest, rebuilds, restarts
sudo bash /opt/pechu/scripts/update.sh --backup  # same, but dumps Postgres first
```

For a preserved legacy installation, use the same commands under `/opt/oasis`.

Postgres and Redis data live in Docker volumes and survive updates.

</details>

<details>
<summary id="how-do-i-update-the-legacy-compatible-docker-deployment"><strong>How do I update the legacy-compatible Docker deployment?</strong></summary>

Yes, both `backend` and `frontend` images bake the source code at build time, so any code change needs a rebuild.

**If you used the installer** ([`scripts/install.sh`](scripts/install.sh)) to deploy on a server, just run the companion updater:

```bash
sudo bash /opt/pechu/scripts/update.sh --backup
```

That backs up Postgres under `/opt/pechu/backups/`, pulls the configured branch, rebuilds the backend and frontend images, restores the configured Caddy hostname, restarts the stack, and prunes old build cache. A preserved legacy installation continues to use `/opt/oasis`. The updater refuses to overwrite tracked local code changes; keep intentional changes on a maintained fork. Use `--no-build` only when the pulled revision does not require rebuilt images.

**If you cloned manually** (local dev or a custom server), do it by hand:

```bash
git pull
docker compose down
docker compose up -d --build
```

Either way, Postgres and Redis data persists in the named volumes (`pgdata`, `redisdata`). Do not remove those volumes unless you have deliberately approved permanent data deletion and verified a restorable backup. Local Docker Compose enables startup migrations; hosted Azure SQL uses the separate reviewed migration process described in the next question.

API keys you set through the dashboard live in Redis and survive a backend restart. Keys in `.env` are read fresh on every container start.

</details>

<details>
<summary id="are-database-migrations-applied-automatically"><strong>Are database migrations applied automatically?</strong></summary>

It depends on the deployment. Local Docker Compose explicitly enables startup migrations for its PostgreSQL container. The production backend container defaults to `RUN_MIGRATIONS_ON_START=false`.

For Azure SQL, render and review the migration, then run it once through a separate approved migration identity before promoting the application. Do not let multiple scaled replicas race to perform the first migration. See [the Azure SQL guide](docs/AZURE_SQL.md).

If a migration fails, the backend container exits and `docker compose logs backend` will show the Alembic error. Most failures are because the DB has drifted from what Alembic expects (someone ran SQL by hand, or you switched between branches with conflicting migrations). In that case, fix the schema manually or restore from a backup, don't force-skip the migration.

</details>

<details>
<summary id="whats-the-deal-with-the-license"><strong>What's the deal with the license?</strong></summary>

Pechu AI is a modified distribution of [OASIS: Open Agentic Survey Interview System](https://github.com/oasis-surveys/oasis-platform). The upstream work is copyright © 2025–2026 Max M. Lang and is licensed under the **GNU Affero General Public License v3 (AGPL-3.0)**. Pechu AI modifications are distributed under the same license.

If a modified version is offered as a network service, the AGPL source-availability requirements apply. Retain the repository's `LICENSE` and `NOTICE` files and make the corresponding source available to users of the service. This summary is not legal advice.

The original OASIS citation is preserved in the [README](README.md#upstream-oasis-citation). Cite the software and version actually used, and do not attribute Pechu AI modifications to the upstream author.

</details>

<details>
<summary id="what-languages-are-supported"><strong>What languages are supported?</strong></summary>

The language dropdown in the agent form includes twelve common languages (English, Spanish, French, German, Portuguese, Dutch, Italian, Chinese, Japanese, Korean, Arabic, Hindi). If you need a language that isn't in the list — like Finnish (`fi`) — select **Custom (provider code)** and type the provider-specific code directly.

**What the language setting does:** It tells the STT (speech-to-text) provider what language to expect in the audio stream. This improves transcription accuracy. For example, setting `fi` tells Whisper to expect Finnish speech rather than trying to auto-detect. The setting is also passed to some TTS providers. It does **not** control what language the LLM responds in — that's determined by your **system prompt**. If you want the agent to conduct interviews in Finnish, you need to do both: set the language to `fi` *and* write the system prompt in Finnish (or instruct the LLM to respond in Finnish).

For text-only interviews, the language setting has no effect — the LLM's response language is entirely controlled by the system prompt.

**Provider-specific codes:**

- **OpenAI Whisper / GPT-4o Transcribe**: ISO 639-1 codes (`en`, `fi`, `fr`, `de`, …). Finnish is `fi`. See [OpenAI language support](https://platform.openai.com/docs/guides/speech-to-text#supported-languages).
- **Deepgram**: BCP-47 style codes (`en-US`, `pt-BR`, `nl`). See [Deepgram language docs](https://developers.deepgram.com/docs/models-languages-overview).
- **Azure STT/TTS**: full locale codes (`en-US`, `fi-FI`, `zh-CN`). See [Azure language support](https://learn.microsoft.com/en-us/azure/ai-services/speech-service/language-support).
- **OpenAI Realtime / Gemini Live (voice-to-voice)**: language is part of the system prompt context; the code is stored but may not map to a provider-level setting in all V2V pipelines.

The custom code field accepts up to 10 characters. If you're unsure which code your provider needs, check their documentation.

**One code for both STT and TTS:** Pechu AI uses a single language setting for the whole pipeline. The code is mainly used by STT, and many TTS providers auto-detect language from the text. If providers require different formats, use the value required by the selected STT path and verify the complete pipeline.

You don't need to modify any UI labels or source code to use a new language. The language setting is a backend/pipeline parameter — the participant-facing interview widget has no language-specific UI text.

</details>

<details>
<summary id="something-is-broken"><strong>Something is broken</strong></summary>

[Open an issue in this repository](https://github.com/MucheliSS/Oasis/issues/new/choose) using synthetic examples. Redact credentials, private tenant details, and participant information. Before reporting an API failure on the hosted site, check the [current architecture status](docs/ARCHITECTURE.md): its backend is not yet connected.

</details>
