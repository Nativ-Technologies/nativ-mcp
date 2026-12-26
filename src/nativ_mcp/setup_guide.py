"""Static setup help, safe to show before anyone has an API key."""

from __future__ import annotations

import re

from nativ_mcp.catalog import API_KEYS_URL

HOSTED_URL = "https://mcp.usenativ.com/mcp"
CHATGPT_PLUGIN_URL = "https://chatgpt.com/plugins/plugin_asdk_app_6adff967a998819186903fa2d1984535"

OVERVIEW = f"""\
# Connect Nativ

Nativ translates and localizes text, images, audio, video and subtitles with a team's own brand voice, glossary, style guides and translation memory.

1. Connect one of these:
   - Hosted server: `{HOSTED_URL}` (Streamable HTTP). Media goes in and comes out as HTTPS links.
   - Local server: `npx -y nativ-mcp`. Reads and writes files on this computer.
2. Give it access:
   - Hosted server: sign in from the app with a Nativ admin or maintainer account, or send an API key in the header `X-API-Key: <key>`.
   - Local server: put an API key in `NATIV_API_KEY` in its environment.
   - Keys come from {API_KEYS_URL} (create an account first if needed) and start with `nativ_`. Store a key in the client's settings, not in a chat message.
3. Check it: ask for `get_languages`. It should list the workspace's languages.

In ChatGPT, install the Nativ plugin and sign in: {CHATGPT_PLUGIN_URL}

Call this tool again with `client` set for exact settings: claude-code, claude-desktop, chatgpt, codex, cursor, vscode, windsurf, gemini-cli, claude-api, openai-api, http-api, python or node."""

WORKFLOWS = """\
## Which tools to use

- One text: `translate`. Several strings, UI labels or an i18n file: `translate_batch`.
- Text inside an image: `extract_image_text`, then `translate`, then `localize_image`.
- Subtitles: `localize_subtitles`.
- Dubbing with one speaker: `transcribe_audio_detailed`, `translate_dialogue`, `synthesize_audio_advanced`. Several speakers: `localize_video_dialogue`.
- Cultural check of an image: `check_image_cultural_fit`.

To load fewer tools, add `?toolsets=text` to the hosted URL, or set `NATIV_TOOLSETS=text` locally. Toolsets: text, images, dubbing, subtitles, workspace.

## If something fails

- Key not accepted: create a new key and update the client's settings. Sign-in not accepted: sign in again with an admin or maintainer account.
- Not enough credits: top up in the Nativ dashboard.
- A file is not found on the hosted server: it cannot see files on this computer. Use an HTTPS link, or the local server.
- Download links from the hosted server stop working after one hour, so save the files.

Docs: https://www.usenativ.com/integrations/mcp/"""

CLIENTS: dict[str, str] = {
    "claude-code": f"""\
## Claude Code

Hosted:

```bash
claude mcp add --transport http nativ {HOSTED_URL}
claude mcp login nativ
```

The second command opens the browser, where the user signs in with a Nativ admin or maintainer account. If the command is unknown, update Claude Code. To use an API key instead, skip the second command and add `--header "X-API-Key: $NATIV_API_KEY"` to the first.

Local, for working with files on this computer:

```bash
claude mcp add nativ --env NATIV_API_KEY=$NATIV_API_KEY -- npx -y nativ-mcp
```

Run `/mcp` to check the connection.""",
    "claude-desktop": """\
## Claude Desktop, and Claude on the web or a phone

To sign in without an API key: open Plugins, choose Add, then Add custom connector, and enter `https://mcp.usenativ.com/claude/mcp`. On Team and Enterprise plans an owner adds it first. Then connect it and sign in with a Nativ admin or maintainer account. This connection has no tools that make images, video or audio.

For every tool, and for files on this computer, add the local server in Claude Desktop. Open Settings, then Desktop app, then Manage next to Extensions. Under Local MCP servers, choose Edit config. On a Mac the file is `~/Library/Application Support/Claude/claude_desktop_config.json`. Add this, then restart Claude:

```json
{
  "mcpServers": {
    "nativ": {
      "command": "npx",
      "args": ["-y", "nativ-mcp"],
      "env": { "NATIV_API_KEY": "nativ_your_key" }
    }
  }
}
```""",
    "chatgpt": f"""\
## ChatGPT

Install the Nativ plugin and sign in with a Nativ admin or maintainer account: {CHATGPT_PLUGIN_URL}

No API key is needed. The plugin covers campaign copy, approved translation memory and images from an HTTPS link.""",
    "codex": f"""\
## Codex

```bash
codex mcp add nativ --url {HOSTED_URL}
codex mcp login nativ
```

The browser opens, and the user signs in with a Nativ admin or maintainer account. To use an API key instead, skip the second command and add `--bearer-token-env-var NATIV_API_KEY` to the first, or put this in `~/.codex/config.toml`:

```toml
[mcp_servers.nativ]
url = "{HOSTED_URL}"
bearer_token_env_var = "NATIV_API_KEY"
```""",
    "cursor": f"""\
## Cursor

Add this to `.cursor/mcp.json` in a project, or `~/.cursor/mcp.json` for every project:

```json
{{
  "mcpServers": {{
    "nativ": {{
      "url": "{HOSTED_URL}",
      "headers": {{ "X-API-Key": "${{env:NATIV_API_KEY}}" }}
    }}
  }}
}}
```""",
    "vscode": f"""\
## VS Code (GitHub Copilot agent mode)

Add this to `.vscode/mcp.json`. VS Code asks for the key once and stores it securely:

```json
{{
  "inputs": [
    {{ "type": "promptString", "id": "nativ-api-key", "description": "Nativ API key", "password": true }}
  ],
  "servers": {{
    "nativ": {{
      "type": "http",
      "url": "{HOSTED_URL}",
      "headers": {{ "X-API-Key": "${{input:nativ-api-key}}" }}
    }}
  }}
}}
```""",
    "windsurf": f"""\
## Windsurf

Add this to `~/.codeium/windsurf/mcp_config.json`:

```json
{{
  "mcpServers": {{
    "nativ": {{
      "serverUrl": "{HOSTED_URL}",
      "headers": {{ "X-API-Key": "${{env:NATIV_API_KEY}}" }}
    }}
  }}
}}
```""",
    "gemini-cli": f"""\
## Gemini CLI

```bash
gemini extensions install https://github.com/Nativ-Technologies/nativ-mcp
```

It asks for the key. Or add this to `~/.gemini/settings.json`:

```json
{{
  "mcpServers": {{
    "nativ": {{
      "type": "http",
      "url": "{HOSTED_URL}",
      "headers": {{ "X-API-Key": "$NATIV_API_KEY" }}
    }}
  }}
}}
```""",
    "http-api": """\
## Plain HTTPS

Every tool is also a JSON endpoint, for software that does not speak MCP:

```bash
curl https://mcp.usenativ.com/tools/translate \\
  -H "X-API-Key: $NATIV_API_KEY" -H "Content-Type: application/json" \\
  -d '{"text": "Your next chapter starts here", "target_language": "French"}'
```

Schema: https://mcp.usenativ.com/json-openapi.json. REST API schema: https://mcp.usenativ.com/openapi.json""",
    "python": """\
## Python

```bash
pip install nativ
```

```python
from nativ import Nativ

client = Nativ()  # reads NATIV_API_KEY
result = client.translate("Your next chapter starts here", target_language="French")
print(result.translated_text)
```

For related strings, use `client.translate_batch([...], "French", shared_context=True)`. It sends up to 32 in one paid request and keeps terms consistent.

The same package adds a `nativ` command. This translates a whole JSON or ARB locale file, pays only for missing strings and checks every placeholder:

```bash
uvx nativ localize locales/en.json --to fr,de,ja
```

For agent frameworks there are `langchain-nativ` and `llamaindex-nativ`.""",
    "node": """\
## Node.js and TypeScript

```bash
npm install nativ-sdk
```

```ts
import { Nativ } from "nativ-sdk";

const nativ = new Nativ(); // reads NATIV_API_KEY
const result = await nativ.translate("Your next chapter starts here", "French");
console.log(result.translatedText);
```

For related strings, use `nativ.translateBatch([...], "French", { sharedContext: true })`. It sends up to 32 in one paid request and keeps terms consistent.

This translates a whole JSON or ARB locale file, pays only for missing strings and checks every placeholder:

```bash
npx nativ-sdk localize locales/en.json --to fr,de,ja
```

For the Vercel AI SDK, use `nativ-vercel-ai`.""",
    "claude-api": f"""\
## Claude API

Give Claude the Nativ tools in one request. Anthropic's servers call Nativ, so there is no tool loop to write.

```python
import os
import anthropic

response = anthropic.Anthropic().beta.messages.create(
    model="your-model",  # any current Claude model
    max_tokens=2000,
    messages=[{{"role": "user", "content": "Translate 'Welcome back' into French and Japanese with Nativ."}}],
    mcp_servers=[{{
        "type": "url",
        "name": "nativ",
        "url": "{HOSTED_URL}?toolsets=text",
        "authorization_token": os.environ["NATIV_API_KEY"],
    }}],
    tools=[{{"type": "mcp_toolset", "mcp_server_name": "nativ"}}],
    betas=["mcp-client-2025-11-20"],
)
print("".join(block.text for block in response.content if block.type == "text"))
```""",
    "openai-api": f"""\
## OpenAI API

Give the model the Nativ tools in one request to the Responses API. OpenAI's servers call Nativ, so there is no tool loop to write. The older Assistants API has ended.

```python
import os
from openai import OpenAI

response = OpenAI().responses.create(
    model="your-model",  # any current model that can use tools
    input="Translate 'Welcome back' into French and Japanese with Nativ.",
    tools=[{{
        "type": "mcp",
        "server_label": "nativ",
        "server_description": "Translation and localization in our brand voice",
        "server_url": "{HOSTED_URL}?toolsets=text",
        "authorization": os.environ["NATIV_API_KEY"],
        "allowed_tools": ["get_languages", "translate", "translate_batch", "search_translation_memory"],
        "require_approval": "never",
    }}],
)
print(response.output_text)
```

The allowed tools only read and translate. To let the model save to translation memory, add `add_translation_memory_entry` and ask for approval.""",
    "other": f"""\
## Any other MCP client

- Remote: transport `Streamable HTTP`, URL `{HOSTED_URL}`. Send the key in the header `X-API-Key` (or `Authorization: Bearer`), or leave it out if the client supports MCP sign-in.
- Local: command `npx`, arguments `-y nativ-mcp`, environment variable `NATIV_API_KEY`.""",
}


ALIASES = {
    "claude": "claude-desktop", "claude-app": "claude-desktop", "claudedesktop": "claude-desktop",
    "claudecode": "claude-code", "claude-cli": "claude-code",
    "openai": "chatgpt", "gpt": "chatgpt", "chat-gpt": "chatgpt",
    "anthropic": "claude-api", "anthropic-api": "claude-api", "messages-api": "claude-api",
    "openai-responses": "openai-api", "responses-api": "openai-api", "openai-agents": "openai-api",
    "openai-codex": "codex", "codex-cli": "codex",
    "vs-code": "vscode", "visual-studio-code": "vscode", "copilot": "vscode", "github-copilot": "vscode",
    "gemini": "gemini-cli",
    "api": "http-api", "http": "http-api", "rest": "http-api", "curl": "http-api", "rest-api": "http-api",
    "py": "python", "langchain": "python", "llamaindex": "python",
    "nodejs": "node", "node-js": "node", "javascript": "node", "typescript": "node", "vercel-ai": "node",
}


# These sign the user in, so a key is only another way to do it.
NO_KEY_NEEDED = ("claude-code", "chatgpt", "codex")


def setup_guide(client: str = "") -> str:
    name = re.sub(r"[^a-z0-9]+", "-", client.strip().lower()).strip("-")
    name = ALIASES.get(name, name)
    if not name:
        return f"{OVERVIEW}\n\n{WORKFLOWS}"
    steps = CLIENTS.get(name)
    if steps is None:
        steps = f"There are no saved steps for this client, so use the general settings.\n\n{CLIENTS['other']}"
    first = "Signing in needs no key. To use one instead, get it here" if name in NO_KEY_NEEDED else "Get a key first"
    return f"{first}: {API_KEYS_URL}\n\n{steps}\n\n{WORKFLOWS}"
