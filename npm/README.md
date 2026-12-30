# Nativ MCP server

mcp-name: io.github.Nativ-Technologies/nativ

**AI localization and translation for Claude, ChatGPT, Codex, Grok Build (formerly Cursor), VS Code, Antigravity and any other MCP client.**

Nativ translates and localizes in your team's own brand voice. It uses your glossary, style guides and translation memory, so results stay consistent from one job to the next. This server gives AI assistants the whole of Nativ:

- **Text:** marketing copy, product text, UI strings and i18n files
- **Images:** read the words in an image, translate them and put them back in place
- **Video and audio:** transcribe, translate, clone voices and dub, with one speaker or several
- **Subtitles:** translate, review and export SRT and ITT files
- **Cultural checks:** find out whether an image could cause problems in a country before you launch there

[Website](https://www.usenativ.com) · [Setup guide](https://www.usenativ.com/integrations/mcp/) · [Get an API key](https://dashboard.usenativ.com/settings?tab=api-keys)

## Install

In Claude, ChatGPT, Claude Code, Codex, Gemini CLI, opencode and the Grok Build terminal you sign in, and no API key is needed. New to Nativ? Pick Google or GitHub on the sign-in page, and you have a free workspace with 8,000 credits. No card needed. In a team, you need to be an admin or maintainer. Other apps and the local server use a key. Create one in the [dashboard](https://dashboard.usenativ.com/settings?tab=api-keys), under Settings, API Keys. It starts with `nativ_`.

[![Add to Grok Build](https://img.shields.io/badge/Grok_Build-Add_server-111111)](https://cursor.com/en/install-mcp?name=nativ&config=eyJ1cmwiOiJodHRwczovL21jcC51c2VuYXRpdi5jb20vbWNwIiwiaGVhZGVycyI6eyJYLUFQSS1LZXkiOiIke2VudjpOQVRJVl9BUElfS0VZfSJ9fQ%3D%3D)
[![Install in VS Code](https://img.shields.io/badge/VS_Code-Install_server-0098FF?logo=visualstudiocode&logoColor=white)](https://insiders.vscode.dev/redirect/mcp/install?name=nativ&inputs=%5B%7B%22type%22%3A%22promptString%22%2C%22id%22%3A%22nativ-api-key%22%2C%22description%22%3A%22Nativ%20API%20key%22%2C%22password%22%3Atrue%7D%5D&config=%7B%22type%22%3A%22http%22%2C%22url%22%3A%22https%3A//mcp.usenativ.com/mcp%22%2C%22headers%22%3A%7B%22X-API-Key%22%3A%22%24%7Binput%3Anativ-api-key%7D%22%7D%7D)

There are two ways to run it:

| | Hosted server | Local server |
| --- | --- | --- |
| Address | `https://mcp.usenativ.com/mcp` | `npx -y nativ-mcp` |
| Access | Sign in from your app, or send an `X-API-Key` header | `NATIV_API_KEY` in the environment |
| Files | Public HTTPS links in, download links out (they last one hour) | Files on your computer |

### Claude Code

```bash
claude mcp add --transport http nativ https://mcp.usenativ.com/mcp
claude mcp login nativ
```

The second command opens your browser to sign in. To use an API key instead, skip the second command and add `--header "X-API-Key: $NATIV_API_KEY"` to the first.

Or install the plugin, which adds a localization skill and stores your key for you:

```bash
claude plugin marketplace add Nativ-Technologies/nativ-mcp
claude plugin install nativ@nativ
```

### Claude on the web, on a computer or on a phone

In Claude, open **Plugins**, search for **Nativ** and add it. Then connect it and sign in with a Nativ admin or maintainer account. You do not need an API key.

You can also choose **Add**, then **Add custom connector**, and enter `https://mcp.usenativ.com/claude/mcp`. On Team and Enterprise plans, an owner may have to allow it first.

The plugin translates text, app strings and subtitles, uses your translation memory, reads the words in images and checks images for cultural problems. It does not make images, video or audio. For those, use Claude Code or the local server below.

### Claude Desktop, with files on your computer

Open Settings, then Desktop app, then Manage next to Extensions. Under Local MCP servers, choose Edit config and add:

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
```

On a Mac, the file is `~/Library/Application Support/Claude/claude_desktop_config.json`. Restart Claude afterwards.

### ChatGPT

Install the [Nativ plugin](https://chatgpt.com/plugins/plugin_asdk_app_6adff967a998819186903fa2d1984535) and sign in. No API key is needed. It has its own smaller set of tools for campaign copy, images and approved translation memory.

### Codex

```bash
codex mcp add nativ --url https://mcp.usenativ.com/mcp
codex mcp login nativ
```

To use an API key instead, skip the second command and add `--bearer-token-env-var NATIV_API_KEY` to the first.

### Grok Build (formerly Cursor)

In the terminal:

```bash
grok mcp add --transport http nativ https://mcp.usenativ.com/mcp
grok mcp login nativ
```

In the desktop app, use the button above, or add this to `~/.cursor/mcp.json`. The file kept its old name, and the terminal reads it too:

```json
{
  "mcpServers": {
    "nativ": {
      "url": "https://mcp.usenativ.com/mcp",
      "headers": { "X-API-Key": "${env:NATIV_API_KEY}" }
    }
  }
}
```

### VS Code

Use the button above, or add this to `.vscode/mcp.json`. VS Code asks for the key once and stores it:

```json
{
  "inputs": [
    { "type": "promptString", "id": "nativ-api-key", "description": "Nativ API key", "password": true }
  ],
  "servers": {
    "nativ": {
      "type": "http",
      "url": "https://mcp.usenativ.com/mcp",
      "headers": { "X-API-Key": "${input:nativ-api-key}" }
    }
  }
}
```

### Grok, Perplexity, Mistral, Notion and other apps on the web

Add a custom MCP server, which some apps call a connector, with this address:

```text
https://mcp.usenativ.com/connect/mcp
```

If the app asks how to sign in, choose OAuth and leave the client ID and secret empty. Nativ's sign-in page opens, and you sign in with an admin or maintainer account.

Nativ accepts this sign-in from Grok, Perplexity, Mistral, Google Antigravity, Devin, Notion, Linear, Lovable, Replit and Glama. If another app says that its callback address is not approved, write to founders@usenativ.com.

<details>
<summary>Antigravity, Gemini CLI, Copilot CLI, Devin Desktop, opencode and other clients</summary>

**Google Antigravity** (app, CLI and IDE)

```bash
agy mcp add -H "X-API-Key: $NATIV_API_KEY" nativ https://mcp.usenativ.com/mcp
```

Or install the plugin, which adds a localization skill and asks for your key: `agy plugin install https://github.com/Nativ-Technologies/nativ-mcp`

**Gemini CLI**

```bash
gemini mcp add --scope user --transport http nativ https://mcp.usenativ.com/mcp
```

Then start Gemini CLI and enter `/mcp auth nativ` to sign in. Or install the extension, which adds a localization skill and asks for your key: `gemini extensions install https://github.com/Nativ-Technologies/nativ-mcp`

**GitHub Copilot CLI**

```bash
copilot mcp add --transport http nativ https://mcp.usenativ.com/mcp --header 'X-API-Key: ${NATIV_API_KEY}'
```

**opencode**

```bash
opencode mcp add nativ --url https://mcp.usenativ.com/mcp
opencode mcp auth nativ
```

**Devin Desktop**, formerly Windsurf (`~/.config/devin/mcp_config.json`)

```json
{
  "mcpServers": {
    "nativ": {
      "url": "https://mcp.usenativ.com/mcp",
      "headers": { "X-API-Key": "${env:NATIV_API_KEY}" }
    }
  }
}
```

A version that is still called Windsurf reads `~/.codeium/windsurf/mcp_config.json`, and there `url` is called `serverUrl`.

**Any other client:** transport Streamable HTTP, URL `https://mcp.usenativ.com/mcp`. Send your key in `X-API-Key` or `Authorization: Bearer`, or leave it out if the client supports MCP sign-in. For a local server, the command is `npx` with the arguments `-y nativ-mcp`, or `uvx` with `nativ-mcp`.

**`spawn npx ENOENT` or `spawn uvx ENOENT`:** desktop apps do not always see your shell's PATH. Use the full path to the command, which `which npx` prints.

</details>

### Only the skill

The skill teaches any coding agent how to localize with Nativ, including how to keep placeholders safe in i18n files:

```bash
npx skills add Nativ-Technologies/nativ-mcp
```

## Try it

- "Localize `locales/en.json` into French and German. Keep the placeholders."
- "Translate this headline into Japanese in our brand voice, under 30 characters."
- "Translate the text in this banner into Arabic. Show me the wording before you make the image."
- "Dub this video into Hindi and keep the background music."
- "Translate these subtitles into Spanish and keep the timings."
- "Would this image cause problems in Saudi Arabia or Japan?"

## Tools

<!-- tools:start -->
**Text.** Translate and localize text, search translation memory, read brand voice and languages.

| Tool | What it does | Workspace data |
| --- | --- | --- |
| `translate` | Translate text |  |
| `translate_batch` | Translate several texts together |  |
| `search_translation_memory` | Search translation memory |  |
| `add_translation_memory_entry` | Save an approved translation | Saves |
| `get_languages` | List workspace languages |  |
| `get_brand_voice` | Read the brand voice |  |
| `get_style_guides` | Read style guides |  |
| `submit_translation_feedback` | Send translation feedback | Saves |

**Images.** Read and replace the words inside images, and check images for cultural problems.

| Tool | What it does | Workspace data |
| --- | --- | --- |
| `extract_image_text` | Read text in an image |  |
| `localize_image` | Translate the text in an image |  |
| `check_image_cultural_fit` | Check an image for cultural issues |  |

**Dubbing.** Transcribe, translate, voice and dub audio and video, including cloned voices.

| Tool | What it does | Workspace data |
| --- | --- | --- |
| `get_audio_capabilities` | Check audio and video limits |  |
| `transcribe_audio` | Transcribe audio or video |  |
| `transcribe_audio_detailed` | Transcribe with speakers and timings |  |
| `parse_audio_script` | Read a voice-over script |  |
| `translate_dialogue` | Translate dialogue for dubbing |  |
| `list_voices` | List available voices |  |
| `preview_voice` | Preview a voice |  |
| `get_voice_consent_script` | Get the voice consent wording |  |
| `clone_voice` | Clone a voice with recorded consent | Saves |
| `create_byo_voice` | Save a cloned voice | Saves |
| `delete_saved_voice` | Delete a saved voice | Deletes |
| `synthesize_audio` | Create a voice-over |  |
| `synthesize_audio_advanced` | Dub with several voices |  |
| `register_video` | Upload a video for dubbing | Saves |
| `remux_video` | Put new audio on a video |  |
| `localize_video_dialogue` | Dub a video with several speakers |  |
| `review_video_dialogue` | Quality-check a dubbed video |  |
| `rerun_video_dialogue` | Redo lines in a dubbed video |  |

**Subtitles.** Parse, translate, review and export subtitles and captions (SRT, ITT).

| Tool | What it does | Workspace data |
| --- | --- | --- |
| `localize_subtitles` | Translate subtitles |  |
| `parse_subtitle` | Read a subtitle file |  |
| `upload_subtitle` | Save a subtitle file | Saves |
| `list_subtitles` | List saved subtitles |  |
| `localize_subtitle_file` | Translate a saved subtitle file | Saves |
| `get_subtitle_download_url` | Get a subtitle download link |  |
| `get_subtitle_review` | Read subtitle review rows |  |
| `update_subtitle_review` | Save subtitle edits | Changes |
| `export_subtitle` | Export subtitles |  |
| `delete_subtitle` | Delete a saved subtitle file | Deletes |

**Workspace.** Manage translation memory entries, style guides and per-language settings.

| Tool | What it does | Workspace data |
| --- | --- | --- |
| `get_translation_memory_stats` | Count translation memory entries |  |
| `list_translation_memory_entries` | Browse translation memory |  |
| `update_translation_memory_entry` | Edit a translation memory entry | Changes |
| `delete_translation_memory_entry` | Delete a translation memory entry | Deletes |
| `list_language_settings` | Read full language settings |  |
| `get_language_formality_options` | List formality levels |  |
| `update_language_formality` | Change a language's formality | Changes |
| `update_language_custom_style` | Change a language's style notes | Changes |
| `list_style_guides` | Read full style guides |  |
| `get_combined_prompt` | Read all active brand guidance |  |
| `create_style_guide` | Create a style guide | Saves |
| `update_style_guide` | Edit a style guide | Changes |
| `delete_style_guide` | Delete a style guide | Deletes |
| `upload_style_guide` | Import a style guide | Saves |
| `reorder_style_guides` | Reorder style guides | Changes |

`nativ_setup_guide` explains how to connect each AI client. It works without an API key.
<!-- tools:end -->

### Load only what you need

Add toolsets to the hosted URL, or set `NATIV_TOOLSETS` for the local server:

```text
https://mcp.usenativ.com/mcp?toolsets=text,images
```

## What it can change

Every tool says whether it reads, creates, changes or deletes, so your assistant can ask you first.

- **Translating** creates drafts and uses credits. Nothing is saved to translation memory until you approve it.
- **Saving, editing and deleting** affect the whole workspace: translation memory, style guides, language settings, saved voices and saved subtitles.
- **Cloning a voice** needs your confirmation that you own the voice or have the speaker's permission.

When something fails, the message says what went wrong and what to do next. For example, whether to update the key, top up credits or send a smaller file.

## Questions

**Is this localization or translation?** Both. Translation changes the language. Localization (also spelled localisation) adapts tone, formality, terms and cultural references so the result reads as if it was written there. Nativ applies your brand voice and style guides to every request.

**What does it cost?** This server is free. The work it does uses Nativ credits, and a new account has 8,000 of them, once and without a card. A headline costs 100 credits for each language. A list of up to 500 lines costs as much as one text: 10 credits a word for the first 100 words, then 1 a word. You can buy more from $10, without a subscription, and Pro costs $49 a month for 70,000 credits. See [prices](https://www.usenativ.com/pricing/). When credits run out, the message says how many are missing and [where to get more](https://dashboard.usenativ.com/credits).

**Which languages?** More than 150 for text. Voices for dubbing cover fewer languages. Ask your assistant to run `get_languages` and `list_voices`.

**Can I use it without MCP?** Yes. Every tool is also a JSON endpoint: `POST https://mcp.usenativ.com/tools/translate`. Here is the [schema](https://mcp.usenativ.com/json-openapi.json). There are SDKs for [Python](https://github.com/Nativ-Technologies/nativ-python) (`pip install nativ`) and [Node.js](https://github.com/Nativ-Technologies/nativ-node) (`npm install nativ-sdk`), tools for [LangChain](https://github.com/Nativ-Technologies/langchain-nativ), [LlamaIndex](https://github.com/Nativ-Technologies/llamaindex-nativ) and the [Vercel AI SDK](https://github.com/Nativ-Technologies/nativ-vercel-ai), and a [GitHub Action](https://github.com/Nativ-Technologies/nativ-github-action) for i18n files.

**Can I use it from the Claude or OpenAI API?** Yes. Both can call the hosted server themselves, so there is no tool loop to write. Pass `https://mcp.usenativ.com/mcp` as the server address and your key as the authorization token. Here are [both examples](https://www.usenativ.com/integrations/build/#ai-apis).

**Can it translate a whole locale file?** Yes. Ask your assistant, or run one command: `npx nativ-sdk localize locales/en.json --to fr,de,ja` (with Python, `uvx nativ localize`). It translates only the strings that are missing and leaves out any translation that lost a placeholder.

**Where does my content go?** To Nativ, using your key. See the [privacy policy](https://www.usenativ.com/legal/privacy-policy/) and [security policy](https://www.usenativ.com/legal/security-policy/).

## Settings

| Variable | Needed | What it does |
| --- | --- | --- |
| `NATIV_API_KEY` | Yes | Your Nativ API key |
| `NATIV_TOOLSETS` | No | Tools to load: `text`, `images`, `dubbing`, `subtitles`, `workspace`. The default is all of them |
| `NATIV_API_URL` | No | A different API address. The default is `https://api.usenativ.com` |

The server also offers four prompts (`localize_content`, `localize_ad`, `review_translation`, `batch_localize_strings`) and four resources (`nativ://languages`, `nativ://style-guides`, `nativ://brand-prompt`, `nativ://tm/stats`).

## More

- [Every tool, with its inputs and an example call](https://github.com/Nativ-Technologies/nativ-mcp/blob/main/docs/tools.md)
- [Which tools to combine, and what each result contains](https://github.com/Nativ-Technologies/nativ-mcp/blob/main/docs/using-nativ.md)
- [Every workflow and its tools](https://github.com/Nativ-Technologies/nativ-mcp/blob/main/docs/capabilities.md)
- [The hosted server: sign-in, limits and the JSON API](https://github.com/Nativ-Technologies/nativ-mcp/blob/main/docs/hosting.md)
- [Lire en français](https://github.com/Nativ-Technologies/nativ-mcp/blob/main/README.fr.md)

## Listings

[![Nativ on Glama](https://glama.ai/mcp/servers/Nativ-Technologies/nativ-mcp/badges/score.svg)](https://glama.ai/mcp/servers/Nativ-Technologies/nativ-mcp)
[![Nativ on LobeHub](https://lobehub.com/badge/mcp/nativ-ai-nativ-mcp)](https://lobehub.com/mcp/nativ-ai-nativ-mcp)

On [Glama](https://glama.ai/mcp/servers/Nativ-Technologies/nativ-mcp) you can browse the tools and test the server in the MCP Inspector before you install it. Nativ is also in the [official MCP registry](https://registry.modelcontextprotocol.io) as `io.github.Nativ-Technologies/nativ`.

## Development

```bash
git clone https://github.com/Nativ-Technologies/nativ-mcp.git
cd nativ-mcp
uv sync --extra hosted
uv run python -m unittest discover -s tests
NATIV_API_KEY=nativ_your_key npx @modelcontextprotocol/inspector uv run nativ-mcp
```

Tool titles, descriptions and safety hints live in `src/nativ_mcp/catalog.py`. After changing them, run `uv run python scripts/update_docs.py`.

## License

MIT. See [LICENSE](https://github.com/Nativ-Technologies/nativ-mcp/blob/main/LICENSE). Questions and problems: [open an issue](https://github.com/Nativ-Technologies/nativ-mcp/issues) or write to founders@usenativ.com.
