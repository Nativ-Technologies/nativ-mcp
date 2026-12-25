# Nativ plugin

Translate and localize with Nativ from Claude Code, Claude or Cursor. Nativ uses your team's own brand voice, glossary, style guides and translation memory.

It adds:

- **The Nativ server.** Tools for text, app strings, images, dubbing and subtitles.
- **A localization skill.** It tells the assistant which tool fits which job, how to keep placeholders in i18n files, and when to ask you first.

## What you need

A Nativ account and an API key. Create the key in the [Nativ dashboard](https://dashboard.usenativ.com/settings?tab=api-keys), under Settings, API Keys. Generation uses your Nativ credits.

## Install

**Claude Code**

```bash
claude plugin marketplace add Nativ-Technologies/nativ-mcp
claude plugin install nativ@nativ
```

Claude Code asks for your API key and stores it securely.

**Cursor**

Install Nativ from the Cursor Marketplace once it is listed there, and set `NATIV_API_KEY` in the plugin's variables. Until then, use the [one-click server install](https://www.usenativ.com/integrations/mcp/).

**Only the skill, for any other agent**

```bash
npx skills add Nativ-Technologies/nativ-mcp
```

## Try it

- "Localize `locales/en.json` into French and German. Keep the placeholders."
- "Translate the text in this banner into Japanese and show me the wording first."
- "Would this image cause problems in Saudi Arabia or Japan?"
- "Translate these subtitles into Spanish and keep the timings."

## What it can change

Translating creates new drafts and uses credits. Some tools change shared workspace data: saving to translation memory, editing style guides or languages, cloning or deleting voices, and deleting subtitles. Those tools are marked, so your assistant can ask you first. The skill tells it to save wording only after you approve it.

Text and files you ask it to work on are sent to Nativ. See the [privacy policy](https://www.usenativ.com/legal/privacy-policy/).

## Help

[Setup and workflows](https://www.usenativ.com/integrations/mcp/), [support](https://www.usenativ.com/support/), or founders@usenativ.com.
