# Hosted Nativ MCP

The hosted service exposes the existing tools, resources, and prompts at `/mcp`
over Streamable HTTP with SSE responses. Clients that request progress receive
an update every 15 seconds while a tool is running. Updates count elapsed
seconds without claiming a completion percentage. This keeps supporting
clients' idle timers active without changing model reasoning or tool results.
Authenticated requests validate the caller's Nativ API key on every request
and forwards that caller's key to the REST API. It never uses `NATIV_API_KEY`
from the server environment for hosted calls.

## Connect

Use an MCP client that supports a remote Streamable HTTP URL and custom headers:

```json
{
  "mcpServers": {
    "nativ": {
      "url": "https://mcp.usenativ.com/mcp",
      "headers": {
        "X-API-Key": "nativ_your_api_key_here"
      }
    }
  }
}
```

`Authorization: Bearer nativ_your_api_key_here` is also accepted when a client
supports manually configured bearer credentials. Supply only one credential
header. Interactive sign-in is optional: see [Signing in instead of using a key](#signing-in-instead-of-using-a-key).
The separate ChatGPT connection below has a different catalogue.

### Public capability discovery

Without credentials, `POST /mcp` supports only `initialize`, `server/discover` (the newer protocol's replacement for it), `ping`, `notifications/initialized`, `tools/list`, and `tools/call` for `nativ_setup_guide`. These use a separate SDK server with static public tool descriptions and schemas, without resource or prompt handlers. `nativ_setup_guide` returns fixed setup text. They do not contact Nativ’s customer API, consume credits or return workspace content. The catalogue matches the executable server, but executing any other tool still requires a valid API key. An invalid or revoked credential is rejected rather than silently falling back to anonymous access.

All tool calls, workspace resources, prompts, JSON adapters, generated output routes and the focused ChatGPT connection retain their existing authentication. Anonymous batches and unknown methods are rejected. Discovery retains host/origin checks, limits request bodies to 64 KiB with a five-second read deadline, and takes at most three requests at a time, so an instance always has room for someone with a key. Further requests queue for up to ten seconds, because an app sends its first requests together, and a directory lists a server that answers 429 as down. The full server remains stateless and its authenticated SSE/progress behaviour is unchanged.

`GET` on an MCP address answers 405 once the caller is authenticated. An app sends it to wait for messages the server starts itself, and a stateless server has none. Codex keeps such a connection open for as long as the server lets it, which was an hour. In December 2026 idle ones took all 40 places (ten instances with four each), and Cloud Run answered 429 to everyone else. Progress of a running tool arrives on the POST that started it, so nothing is lost.

### Public description files

These need no key, allow any origin and never read an account:

| Address | What it is |
| --- | --- |
| `/` and `/llms.txt` | A short text page about the server, for people and agents |
| `/mcp/server-card` | MCP server card: name, endpoint and required header |
| `/.well-known/ai-catalog.json` | AI catalogue that points to the card |
| `/.well-known/mcp/server-card.json`, `/.well-known/mcp.json` | The same card, where older scanners look |
| `/.well-known/glama.json` | Shows the Glama directory that Nativ runs this server. Keep it published |
| `/json-openapi.json`, `/openapi.json` | Schemas for the JSON tools API and the REST API |

### Loading part of the catalogue

Add `?toolsets=text,images` to the endpoint, or send `X-Nativ-Toolsets: text,images`. A local server reads `NATIV_TOOLSETS`. The names are `text`, `images`, `dubbing`, `subtitles` and `workspace`. An unknown name returns 400 with the list. Tools outside the selection are hidden and refuse to run. `/json-openapi.json?toolsets=text` returns a shorter schema for builders with an operation limit.

### Errors

Every failure says what happened and what to do next. The JSON API also returns `code` and `retryable`:

| Status | `code` | Meaning |
| --- | --- | --- |
| 401 | `unauthorized` | The key is missing, wrong, expired or revoked |
| 402 | `insufficient_credits` | The message says how many credits are missing and where to get more |
| 403 | `forbidden` | The account's role or plan does not allow it |
| 404 | `not_found` | The ID or storage path does not exist |
| 413, 415 | `too_large`, `unsupported_file` | Use a smaller file, or another type |
| 422 | `invalid_input` | The message names the argument |
| 429 | `rate_limited` | Retry after the time given |
| 502 | `unavailable`, `unreachable` | Temporary. Retrying once can help |
| 502 | `no_result` | Nothing usable came back. Check usage first |
| 504 | `timeout` | The work may have finished. Check usage before repeating a paid step |

Before version 0.6.0 every one of these was a plain 502 on the JSON API.

### Signing in instead of using a key

On at `mcp.usenativ.com` since 26 December 2026. `NATIV_MCP_SIGN_IN=1 bash deploy.sh` turns it on for a deployment, and `NATIV_MCP_SIGN_IN=0` turns it off. Later deployments keep the setting. While it is off, only API keys work and nothing below exists. It needs a Nativ API that serves `/oauth/mcp`.

Admins and maintainers of a Nativ workspace sign in with their Nativ password, Google or GitHub. If the account or the team uses two-step sign-in, the page also asks for the code from the authenticator app.

| Address | Made for | Tools |
| --- | --- | --- |
| `/mcp` | Claude Code, Codex, Grok Build, VS Code and other clients | Every tool |
| `/connect/mcp` | Apps that only offer a sign-in when the server asks for one at once | Every tool |
| `/claude/mcp` | Claude's connector directory, which does not list image, video or audio generation | Text, subtitles, reading and checking images |

`/mcp` lets anyone connect and list the tools first, and asks for the sign-in when a tool is called. The other two ask as soon as an app connects.

A call without credentials returns 401 with a `WWW-Authenticate` header that points to `/.well-known/oauth-protected-resource/mcp` (or `/connect/mcp`, `/claude/mcp`). That document names the sign-in service, `https://api.usenativ.com/oauth/mcp`. A sign-in works on the address it was made for and nowhere else. It does not work on the JSON API. API keys keep working on `/mcp` and `/connect/mcp`.

An app that runs on its own servers needs its callback address on the API's list, `MCP_PUBLIC_REDIRECT_URIS`. Claude, Grok, Perplexity, Mistral, Google Antigravity, Devin, Notion, Linear, Lovable, Replit and Glama are on it. Apps that run on the person's computer use a local callback, which always works.

The ChatGPT connection keeps its own sign-in, documents and tokens.

### Authentication boundaries

| Connection | Authentication | Catalogue |
| --- | --- | --- |
| Local stdio | `NATIV_API_KEY` in the server environment | Every tool |
| Hosted `/mcp` and `/connect/mcp` | `X-API-Key`, manually configured bearer credential or sign-in | Every tool |
| JSON `/tools/{tool_name}` | Nativ API key | Every tool; native JSON adapter bodies |
| `/chatgpt/mcp` | Resource-bound OAuth sign-in | Seven focused copy, image, context and memory tools |

For the focused connection, the exact protected resource is
`https://mcp.usenativ.com/chatgpt/mcp`, with scope `nativ:localize` and S256 PKCE.
It does not accept a manually supplied Nativ API key. Custom ChatGPT connection
availability depends on workspace policy and compatible callbacks; public
plugin-directory approval is a separate publication state. The existing public
custom GPT uses its own GPT Actions connection, not the full MCP catalogue.

Read [the usage guide](using-nativ.md) before applying assumptions from one
connection to another. [ChatGPT plugin maintenance](chatgpt-plugin.md) describes
the focused connection’s release and permission boundaries.

For REST connector builders, `/openapi.json` serves a focused OpenAPI 3.1 schema
for the localization API, including its `X-API-Key` security scheme and
`https://api.usenativ.com` server URL. It describes REST operations, not the MCP
wire protocol. REST media operations use multipart uploads.

## JSON-only API connectors

For clients that only support `application/json`, import
`https://mcp.usenativ.com/json-openapi.json`. It describes one HTTP endpoint per tool,
one per tool, under `/tools/{tool_name}`. These use the same `X-API-Key`
header and account permissions as hosted MCP.

For example, transcribe an audio/video URL without uploading multipart data:

```http
POST /tools/transcribe_audio
Content-Type: application/json
X-API-Key: nativ_your_api_key_here
```

```json
{
  "file_path": "https://your-storage.example.com/video.mp4",
  "source_language_code": "en"
}
```

For an image localization call, use `/tools/localize_image` with an HTTPS
`image_path`, `target_language_code`, and a native JSON `replacements` array:

```json
{
  "image_path": "https://your-storage.example.com/banner.png",
  "target_language_code": "fr",
  "replacements": [{"original": "Hello", "translated": "Bonjour"}]
}
```

Responses are JSON objects containing `tool`, `text`, `data`, and `artifacts`.
Generated files appear in `artifacts` with `url`, `filename`, `mime_type`, and
`expires_in_seconds` (3600). A client can display or forward those URLs without
processing file bytes. Reading or understanding the media still requires the
client's own image/video capabilities.

The JSON adapter accepts a native array for `synthesize_audio.segments` as well.
Existing MCP calls continue to use their original string arguments for
`replacements` and `segments`. The `/openapi.json` schema also documents existing
REST operations used by the added tools. Backend REST endpoints are unchanged.
JSON adapter bodies are limited to 1 MiB; media
uses HTTPS URLs rather than embedded base64.

## Media

Hosted tools take a public HTTPS URL in their existing `file_path`, `image_path`,
`audio_path`, `video_path`, `subtitle_path`, `glossary_path`, `reference_path`, or
`consent_path` argument. Presigned
S3/GCS HTTPS URLs work while valid. `s3://`, `gs://`, HTTP, local paths, private
networks, and metadata endpoints are rejected. Downloads are limited to 100 MiB,
120 seconds, and five redirects; every hop is checked and pinned to a public IP.
Media hosts never receive the caller's Nativ key.

Hosted output paths are filename hints. Image/audio/video/subtitle outputs are
stored privately in GCS and returned as signed download URLs valid for one hour.
The bucket lifecycle deletes objects after one day (Cloud Storage processes
lifecycle deletion asynchronously). URLs are bearer capabilities; share them
only with intended recipients. No generated files depend on a particular Cloud
Run instance. The stdio transport continues to read/write local files.

## Complete localization workflows

Version 0.5.0 added 30 tools to the original 21, and later releases added more. All tools register through the
same server for stdio, hosted MCP, and the JSON adapter. No backend or frontend
deployment is needed. Existing tool arguments and output schemas are unchanged.
See [the coverage audit](capabilities.md) for workflow mappings and boundaries.

`create_byo_voice` creates a saved ElevenLabs clone from original audio/video
when `clip_reference=true`, with optional speech-only `clip_ranges`. It requires
the user's ownership/permission confirmation. For Google cloning, supply a
consent recording; `get_voice_consent_script` returns the required wording.
`list_voices` includes the caller's saved clones, and the returned `voice_id`
works with `preview_voice`, `synthesize_audio`, and `synthesize_audio_advanced`.
There is no difference in voice-cloning tools between local and hosted MCP.

For JSON-only clients, for example:

```json
{
  "reference_path": "https://your-storage.example.com/original.mp4",
  "confirm_ownership": true,
  "clip_reference": true,
  "name": "Campaign speaker",
  "language_code": "hi",
  "clip_ranges": [{"start_ms": 1000, "end_ms": 29000}]
}
```

Send this to `POST /tools/create_byo_voice`. Native arrays and objects are used
by all new tools. `storage_path` on saved-subtitle tools is an account-scoped
storage key from `list_subtitles`, not a URL or local file path.

Use `transcribe_audio_detailed` to retain complete timed segments and speaker
IDs, `translate_dialogue` for shared-context speaker turns, and
`synthesize_audio_advanced` to assign each speaker a saved voice. These tools
use existing account models and provider reasoning defaults. They do not alter
model configuration, duration limits, pricing, or provider verification rules.

## Deployment

Deploy the backend that prices a list as one request (nativ-backend pull request
146) before a server that sends whole lists. `translate_batch` sends up to 500
lines in one request, within the API's 50,000-character text limit. The API cuts
the list into calls of 32 lines, runs them side by side and charges once, when
every line is there. The MCP batch path uses the account's selected model, TM,
and style guides. Existing tool arguments and successful response formatting are
preserved.
MCP uses the account's model and provider reasoning defaults. There are no
MCP-specific reasoning overrides.

Backend MCP batches have a 180-second processing deadline, and the MCP tool
has a 240-second overall deadline. Incomplete results and timeouts are MCP
tool errors (HTTP 502 through the JSON adapter); they are not successful
translation strings. The server does not repeat a failed request. The API charges a
list of up to 500 lines only when it is complete. For longer lists, the requests
before the failed one may already have been billed, so check usage before repeating
them.

To investigate latency, compare identical inputs, tool arguments, API key,
and backend URL. Logs include `mcp_batch_start` / `mcp_batch_complete`,
`mcp_translation_tm`, and `translation_model` elapsed times without source
text or credentials. Check Cloud Run CPU, memory, and request concurrency
alongside these timings before increasing instance size.

```bash
uv sync --extra hosted
uv run python -m unittest discover -s tests
bash deploy.sh
```

The service sends its traffic to one named revision, so a new deployment gets no
traffic by itself. Give it the tag `next`, check it at the address the command
prints, then switch. The server refuses other tags, because it only answers on
host names it knows. Switching back to the old name is the way back.

```bash
gcloud run services update-traffic nativ-mcp --project nativ-backend --region us-central1 --update-tags next=NEW_REVISION
gcloud run services update-traffic nativ-mcp --project nativ-backend --region us-central1 --to-revisions NEW_REVISION=100
```

After deployment, set `NATIV_API_KEY` for a test account and verify the service:

```bash
uv run --extra hosted python scripts/smoke_hosted.py https://mcp.usenativ.com/mcp --media
```

`--media` generates a short unbilled voice preview to verify output storage,
URL signing, and download. Omit it to run only read-only checks.

The script creates a dedicated `nativ-mcp` Cloud Run service and service account,
a private output bucket, and the account permissions needed to write outputs
and sign URLs using IAM. It does not deploy the Nativ backend. Cloud Run accepts
public traffic; application middleware authenticates MCP requests. `/health`
and both OpenAPI schema routes are public. The service uses stateless requests,
so requests can go to any replica. The JSON-only `/tools/*` adapter still
returns application/json. Server-initiated sampling and elicitation are not
used by the current Nativ tools.

Set `MCP_PROJECT`, `MCP_REGION`, `MCP_SERVICE`, `MCP_BUCKET`, or `MCP_PUBLIC_URL`
to override deployment defaults. `NATIV_MCP_ALLOWED_HOSTS` contains additional
exact hostnames; `NATIV_MCP_ALLOWED_ORIGINS` contains comma-separated browser
origins. Server-side clients do not need CORS. Add the intended browser client's
origin explicitly if it sends an Origin header.

Cloud Run deployment returns a working `run.app` URL. Configure custom-domain
routing and DNS before sharing `https://mcp.usenativ.com/mcp` as live. For a
production custom domain, an HTTPS load balancer is the Google-recommended
option. This project already uses Cloud Run domain mappings for its API;
`deploy/configure_domain.py` can add the MCP subdomain using the same pattern:

```bash
uv run --extra hosted python deploy/configure_domain.py nativ-backend us-central1 nativ-mcp mcp.usenativ.com
```

The script prints the required DNS records and refuses to replace an existing
mapping to a different service. Cloud Run domain mappings remain preview. The
same routing can expose `/mcp` under `api.usenativ.com` if its ingress is moved
to a load balancer with path routing.

Refresh the bundled REST schema after changing backend API contracts:

```bash
curl --fail https://api.usenativ.com/openapi.json -o /tmp/nativ-openapi.json
python scripts/export_openapi.py /tmp/nativ-openapi.json
```

## Dependency and protocol checks

The hosted image installs the hashed `requirements-hosted.txt`, exported from
`uv.lock`. Release 0.5.2 raises the SDK floor to MCP 2.2 and updates the affected
certificate, HTTP transport, JWT, ASN.1 and telemetry dependencies. The service
remains stateless, so the SDK's new stateful idle-session expiry does not apply.
Expected media-validation and batch-timeout failures use deliberate `ToolError`
messages. Unexpected exceptions retain the SDK's generic client-facing error;
raw exception text and signed URLs are not exposed to callers.

CI tests Python 3.10 and 3.11, including credential isolation, revoked keys,
anonymous metadata versus execution, HTTP/SSE compatibility and media URL
restrictions. It also audits the exact hashed hosted pins with pip-audit.
A clean dependency audit describes known advisories at check time, not a promise
that the service has no vulnerabilities.
