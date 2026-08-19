# Interview audio recording

Pechu AI can save raw audio from browser-based voice interviews using either
the modular STT/LLM/TTS pipeline or a supported voice-to-voice pipeline. It
does not record text chat or Twilio calls.

> **Status:** This capability is implemented in source. It is not evidence that
> recording is active at [pechu.vercel.app](https://pechu.vercel.app); the
> hosted backend is not yet provisioned or connected. Keep testing synthetic
> until the required institutional, ethics, privacy, and security approvals
> are complete.

Recording is **off by default** and must be enabled per agent with **Store
interview audio**. Storage configuration and the agent toggle are separate
controls.

## Current storage defaults

Pechu AI currently supports local disk and S3-compatible object storage. Azure
Blob Storage is not yet implemented as an audio backend.

```env
AUDIO_STORAGE_BACKEND=local
AUDIO_STORAGE_LOCAL_PATH=/data/pechu-recordings
AUDIO_S3_PREFIX=pechu-recordings
```

In the single-VM Docker stack, `./data/recordings` on the host is mounted at
`/data/pechu-recordings` in the backend container. Local container storage is
not appropriate for an autoscaled or replaceable backend unless it is backed by
a deliberately mounted durable volume.

Settings saved in **Settings → Interview audio storage** are held in Redis and
override matching environment values. They apply to newly started recording
sessions. Dashboard-managed storage credentials are secret-bearing Redis data;
prefer a platform secret store for shared or governed deployments.

## Enable recording

1. Configure local or S3-compatible storage.
2. Open an eligible voice agent.
3. Under **Interview Settings**, enable **Store interview audio** and save.
4. Run a synthetic interview, end it normally, and verify the manifest and both
   downloads before enabling the setting anywhere else.

For S3-compatible storage:

```env
AUDIO_STORAGE_BACKEND=s3
AUDIO_S3_BUCKET=your-private-bucket
AUDIO_S3_PREFIX=pechu-recordings
AUDIO_S3_REGION=ap-southeast-1
AUDIO_S3_ACCESS_KEY_ID=...
AUDIO_S3_SECRET_ACCESS_KEY=...
# Optional for a compatible non-AWS service:
# AUDIO_S3_ENDPOINT_URL=https://object-storage.example
```

Use a private bucket or dedicated prefix, block public access, enable
encryption, scope credentials to only the required objects, and apply a
retention policy. The current S3 implementation expects explicit access-key
credentials; workload-identity support has not been verified.

If S3 is selected without a bucket, recording cannot start. The session will
record a failure state rather than silently storing data elsewhere.

## Files and layout

Each finalized session can contain:

| File | Contents |
|---|---|
| `session_user.wav` | Participant microphone audio captured while the agent is not speaking |
| `session_agent.wav` | Agent audio generated during the session |
| `manifest.json` | file names, roles, sample rates, durations, pipeline type, and write errors |

The WAV files are mono, 16-bit PCM. Sample rate follows the active pipeline and
can differ between participant and agent files. Audio is session-level rather
than split into transcript-turn clips.

```text
studies/{study_id}/
  agents/{agent_id}/
    participants/{participant_id}/
      sessions/{session_id}/
        manifest.json
        session_user.wav
        session_agent.wav
```

Participant identifiers are sanitized before being used as path components;
missing identifiers use `anonymous`. On S3, the current prefix is prepended
to this tree. A current object therefore resembles:

```text
s3://your-private-bucket/pechu-recordings/studies/.../sessions/.../session_user.wav
```

The backend buffers audio during the call and writes files when the session
ends. A process crash can therefore lose the unfinalized buffer. Test memory,
duration, concurrency, disconnect, timeout, and storage-failure behavior for
the intended protocol.

The session's `audio_recording_status` becomes `complete`, `partial`, or
`failed`. Treat `partial` as an exception requiring inspection of
`manifest.json` and backend logs.

## Authenticated API

The dashboard uses the same protected API as other administrative data:

| Method | Path | Purpose |
|---|---|---|
| `GET` | `/api/studies/{study_id}/agents/{agent_id}/sessions/{session_id}/audio` | Read the manifest summary |
| `GET` | `/api/studies/{study_id}/agents/{agent_id}/sessions/{session_id}/audio/{filename}` | Download a recorded WAV file |

When `AUTH_ENABLED=true`, these routes require the authenticated dashboard
session. Object-storage URLs are not made public.

## Legacy OASIS storage compatibility and migration

Historical deployments may contain these exact storage contracts:

- local root `/data/oasis-recordings`;
- S3 prefix `oasis-recordings`;
- persisted URIs such as
  `local:///data/oasis-recordings/studies/...` or
  `s3://bucket/oasis-recordings/studies/...`.

When the configured local root is the current default
`/data/pechu-recordings`, Pechu AI writes only to that current root and falls
back to `/data/oasis-recordings` only when a requested current file is
missing. When the configured S3 prefix is the current default
`pechu-recordings`, it similarly reads a missing object from
`oasis-recordings` in the **same bucket with the same credentials**. A custom
local root or custom prefix does not activate this fallback.

The current Docker Compose file mounts only `/data/pechu-recordings`.
Consequently, the local fallback cannot see historical host files unless an
operator deliberately makes the old directory available in the container or
copies the data through an approved migration. Compatibility code is not a
backup and does not prove that legacy media is reachable.

Existing `audio_storage_uri` values may legitimately retain their historical
URI. Do not bulk-rewrite them unless the corresponding files or objects have
also been migrated and verified.

A safe migration sequence is:

1. Stop new recordings and inventory the database rows, paths, object counts,
   sizes, and retention requirements.
2. Take an immutable backup of the legacy database and media.
3. Copy, rather than move, historical media into the current root or prefix.
4. Compare counts and checksums, then test manifest and WAV downloads through
   the authenticated API.
5. Resume synthetic tests first and retain the legacy copy for an approved
   recovery window.
6. Remove legacy media only through the study's authorized retention and
   deletion process.

## Consent, security, and retention

Raw voice is identifiable and potentially sensitive research data. Before any
approved participant use:

- state what is recorded, why, by whom, and for how long;
- provide withdrawal and deletion procedures that include audio and backups;
- limit access separately from ordinary dashboard access where required;
- encrypt data in transit, at rest, and in backups;
- document provider, region, residency, and breach-response arrangements;
- decide whether transcripts alone satisfy the protocol;
- verify deletion and restoration with synthetic records.

Recording availability must never be treated as implied consent. A per-agent
toggle is a technical setting, not an ethics or governance approval.
