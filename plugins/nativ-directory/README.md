# Nativ plugin

Translate and localize with Nativ from Claude. Nativ uses your team's own brand voice, glossary, style guides and translation memory.

It adds:

- **The Nativ server.** 12 tools for text, app strings, subtitles and translation memory, for reading the words in an image, and for checking an image for cultural problems.
- **A localization skill.** It tells the assistant which tool fits which job, how to keep placeholders in i18n files, and when to ask you first.

## What you need

A Nativ account with the admin or maintainer role. When you connect the plugin, a Nativ page opens and you sign in. You do not need an API key. New to Nativ? [Create an account](https://dashboard.usenativ.com) first. Translations use your Nativ credits.

## Try it

- "Localize this `en.json` into French and German. Keep the placeholders."
- "Translate these three headlines into Japanese, at most 30 characters each."
- "Would this image cause problems in Saudi Arabia or Japan?"
- "Translate these subtitles into Spanish and keep the timings."
- "What does our brand voice say about how to address customers in German?"

## What it can change

One tool saves something that your team shares: it adds a translation to translation memory. The skill tells the assistant to do that only after you approve the exact wording. No tool edits or deletes anything, and none of them makes images, video or audio. Translating uses credits.

## Where your content goes

The plugin sends the text you ask it to work on, and links to your files, to Nativ at `mcp.usenativ.com`. It sends nothing to anyone else and runs no programs on your computer. Nativ keeps your translations in your workspace until you remove them or ask us to. See the [privacy policy](https://www.usenativ.com/legal/privacy-policy/).

## If something does not work

- **It asks you to sign in again.** Connect Nativ again in your plugin or connector settings. In Claude Code, run `/mcp`.
- **"This needs an admin or maintainer".** Ask the owner of your Nativ workspace to change your role.
- **It cannot open your file.** Give it a public `https://` link. For text and i18n files, paste the content or attach the file to the chat.
- **You are out of credits.** The error says so. Top up in the [Nativ dashboard](https://dashboard.usenativ.com).

More help: [setup and workflows](https://www.usenativ.com/integrations/claude/), [support](https://www.usenativ.com/support/), or founders@usenativ.com.
