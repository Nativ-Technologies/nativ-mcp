# Nativ plugin

Translate and localize with Nativ from Claude Code and Claude. Nativ uses your team's own brand voice, glossary, style guides and translation memory.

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

## Where your content goes

Text and files you ask it to work on are sent to Nativ at `mcp.usenativ.com`. For locale files, the skill can use Nativ's command line tools, which send the text to `api.usenativ.com`. Nativ keeps the results in your workspace until you remove them or ask us to. See the [privacy policy](https://www.usenativ.com/legal/privacy-policy/).

## Help

[Setup and workflows](https://www.usenativ.com/integrations/mcp/), [support](https://www.usenativ.com/support/), or founders@usenativ.com.
