# Nativ for Google Antigravity

Translate and localize with Nativ from the Antigravity app, CLI and IDE. Nativ uses your team's own brand voice, glossary, style guides and translation memory.

It adds:

- **The Nativ server.** Tools for text, app strings, images, dubbing and subtitles.
- **A localization skill.** It tells the agent which tool fits which job, how to keep placeholders in i18n files, and when to ask you first.

## Set it up

You need a Nativ account and an API key. Create the key in the [Nativ dashboard](https://dashboard.usenativ.com/settings?tab=api-keys), under Settings, API Keys. Antigravity asks for it when you turn the plugin on. Generation uses your Nativ credits, and new accounts start with 8,000 free ones.

To install it from this repository:

```bash
agy plugin install https://github.com/Nativ-Technologies/nativ-mcp
```

To add only the server:

```bash
agy mcp add -H "X-API-Key: $NATIV_API_KEY" nativ https://mcp.usenativ.com/mcp
```

## Try it

- "Localize `locales/en.json` into French and German. Keep the placeholders."
- "Translate these three headlines into Japanese, at most 30 characters each."
- "Would this image cause problems in Saudi Arabia or Japan?"

## What it can change

Translating creates new drafts and uses credits. Some tools change shared workspace data, such as translation memory, style guides, voices and subtitles. Those tools are marked, so the agent can ask you first.

The plugin has no hooks and starts nothing by itself. Text and files you ask it to work on are sent to Nativ at `mcp.usenativ.com`. For whole locale files, the skill can use Nativ's command line tools, which send the text to `api.usenativ.com`. See the [privacy policy](https://www.usenativ.com/legal/privacy-policy/).

## Help

[Setup and workflows](https://www.usenativ.com/integrations/mcp/), [support](https://www.usenativ.com/support/), or founders@usenativ.com.
