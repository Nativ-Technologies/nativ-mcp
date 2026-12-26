"""
Nativ MCP Server

Exposes Nativ's AI localization platform as an MCP server, enabling
translation, translation memory, and style guide access from any
MCP-compatible AI tool (Claude Code, Codex, Grok Build, etc.).
"""

import os
import sys
import json
import logging
import asyncio
import time
import uuid
import httpx
from mcp.server.mcpserver.exceptions import ToolError
from urllib.parse import urlparse
from typing import Annotated, Any, Literal

from mcp.types import Icon
from pydantic import Field

from nativ_mcp import __version__
from nativ_mcp.catalog import (
    API_KEYS_URL, DASHBOARD_URL, SERVER_DESCRIPTION, SERVER_ICON, SERVER_INSTRUCTIONS, SERVER_NAME, SERVER_TITLE,
    SERVER_WEBSITE,
)
from nativ_mcp.client import NativClient
from nativ_mcp.errors import InvalidInput, NativToolError, explain_request_error, explain_response
from nativ_mcp.files import read_file as _read_local_file, read_image as _read_local_image
from nativ_mcp.files import save_base64 as _save_base64_image, save_subtitle
from nativ_mcp.progress import tool_progress
from nativ_mcp.registration import NativServer, tool_registrar
from nativ_mcp.runtime import hosted_request
from nativ_mcp.setup_guide import setup_guide

logging.basicConfig(level=logging.INFO, stream=sys.stderr)
logger = logging.getLogger("nativ-mcp")
_BATCH_DEADLINE_SECONDS = 240
# Signed media URLs must not appear in httpx request logs.
logging.getLogger("httpx").setLevel(logging.WARNING)

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _get_client() -> NativClient:
    """Use the hosted caller's key, or the stdio environment key."""
    remote = hosted_request.get()
    api_key = remote.api_key if remote is not None else os.environ.get("NATIV_API_KEY")
    if not api_key:
        raise NativToolError(
            f"Nativ needs an API key. Create one at {API_KEYS_URL} and set NATIV_API_KEY in this server's "
            "environment, then restart it. The nativ_setup_guide tool has the exact settings for each AI client.",
            code="unauthorized",
        )
    base_url = os.environ.get("NATIV_API_URL")
    return NativClient(api_key, base_url, bearer=remote is not None and remote.authentication == "oauth")


def _fmt_json(data: Any) -> str:
    """Pretty-print JSON for LLM consumption."""
    return json.dumps(data, indent=2, ensure_ascii=False, default=str)


# ---------------------------------------------------------------------------
# MCP Server
# ---------------------------------------------------------------------------

mcp = NativServer(
    SERVER_NAME,
    title=SERVER_TITLE,
    description=SERVER_DESCRIPTION,
    instructions=SERVER_INSTRUCTIONS,
    website_url=SERVER_WEBSITE,
    icons=[Icon(src=SERVER_ICON, mime_type="image/png", sizes=["180x180"])],
    version=__version__,
    middleware=[tool_progress],
)
# Titles, descriptions and safety hints live in catalog.py.
tool = tool_registrar(mcp)


# ===================== TOOLS =====================


@tool
async def nativ_setup_guide(
    client: Annotated[str, Field(description='What to connect: claude-code, claude-desktop, chatgpt, codex, grok-build (Cursor), vscode, copilot-cli, antigravity, gemini-cli, devin-desktop (Windsurf), opencode, claude-api, openai-api, http-api, python or node. Leave empty for an overview.')] = "",
) -> str:
    """The only tool that runs without an API key: it returns fixed public text."""
    return setup_guide(client)


@tool
async def translate(
    text: Annotated[str, Field(description='The text to translate.')],
    target_language: Annotated[str, Field(description='Full target language name (e.g. "French", "German", "Japanese").')],
    target_language_code: Annotated[str, Field(description='Optional ISO language code (e.g. "fr", "de", "ja").')] = "",
    source_language: Annotated[str, Field(description='Source language name. Defaults to English.')] = "English",
    source_language_code: Annotated[str, Field(description='Source language code. Defaults to "en".')] = "en",
    context: Annotated[str, Field(description='Optional context to guide the translation (e.g. "marketing headline for Gen Z audience").')] = "",
    glossary: Annotated[str, Field(description='Optional inline glossary as CSV (e.g. "term,translation\\nbrand,marque").')] = "",
    formality: Annotated[str, Field(description='Tone override — one of: very_informal, informal, neutral, formal, very_formal.')] = "",
    max_characters: Annotated[int, Field(description='Optional strict character limit for the translation output. The result says if it is still too long.')] = 0,
    backtranslate: Annotated[bool, Field(description='If true, also returns a back-translation to verify intent.')] = False,
) -> str:
    """Translate text using Nativ's AI localization engine.

    Uses the team's translation memory, style guides, and brand voice
    automatically. Returns the translation along with TM match info and
    rationale.
    """
    client = _get_client()
    result = await client.translate(
        text=text,
        language=target_language,
        language_code=target_language_code or None,
        source_language=source_language,
        source_language_code=source_language_code,
        context=context or None,
        glossary=glossary or None,
        formality=formality or None,
        max_characters=max_characters if max_characters > 0 else None,
        backtranslate=backtranslate,
    )

    translated = result.get("translated_text") or ""
    parts = [f"**Translation ({target_language}):** {translated}"]
    if 0 < max_characters < len(translated):
        parts.append(f"\n**Over the limit:** {len(translated)} characters, the limit is {max_characters}. Get a shorter version before you use it.")

    tm = result.get("tm_match")
    if tm and tm.get("score", 0) > 0:
        parts.append(f"\n**TM Match:** {tm['score']:.0f}% ({tm.get('match_type', 'unknown')}) — source: {tm.get('tm_source', 'N/A')}")
        if tm.get("source_text"):
            parts.append(f"  TM reference: \"{tm['source_text']}\" → \"{tm.get('target_text', '')}\"")

    if result.get("backtranslation"):
        parts.append(f"\n**Back-translation:** {result['backtranslation']}")

    if result.get("rationale"):
        parts.append(f"\n**Rationale:** {result['rationale']}")

    return "\n".join(parts)


@tool
async def translate_batch(
    texts: Annotated[list[str], Field(description='List of texts to translate.')],
    target_language: Annotated[str, Field(description='Full target language name (e.g. "French").')],
    target_language_code: Annotated[str, Field(description='Optional ISO language code.')] = "",
    source_language: Annotated[str, Field(description='Source language name. Defaults to English.')] = "English",
    source_language_code: Annotated[str, Field(description='Source language code. Defaults to "en".')] = "en",
    context: Annotated[str, Field(description='Optional context to guide all translations.')] = "",
    formality: Annotated[str, Field(description='Tone override for all translations.')] = "",
    output_format: Annotated[Literal["text", "json"], Field(description='"text" returns a readable numbered list. "json" returns an array of source, translation and tm_score, which is easier to write back to a file.')] = "text",
    glossary: Annotated[str, Field(description='Optional inline glossary as CSV, used for every text (e.g. "term,translation\\nbrand,marque").')] = "",
    max_characters: Annotated[int, Field(description='Optional character limit for each translation, for example 30 for ad headlines. Results that are still too long are marked.')] = 0,
) -> str:
    """Translate multiple texts to a single target language.

    Use for lists of strings, UI labels, i18n files, subtitle cues, and
    voiceover segments. Prefer one batch over separate translate calls.
    Texts are translated together using the team's TM and style guides.
    A failed or incomplete batch is a tool error; do not synthesize its output.
    """
    client = _get_client()
    batch_id = uuid.uuid4().hex
    started = time.monotonic()
    logger.info("event=mcp_batch_start batch_id=%s tool=translate_batch items=%s", batch_id, len(texts))
    try:
        translated_results = await asyncio.wait_for(client.translate_batch(
            texts, target_language, language_code=target_language_code or None,
            source_language=source_language, source_language_code=source_language_code,
            context=context or None, formality=formality or None, glossary=glossary or None,
            max_characters=max_characters if max_characters > 0 else None,
        ), timeout=_BATCH_DEADLINE_SECONDS)
    except asyncio.TimeoutError as exc:
        logger.warning("event=mcp_batch_timeout batch_id=%s elapsed_s=%.3f", batch_id, time.monotonic() - started)
        raise NativToolError(
            "Batch translation exceeded its 240-second deadline. No complete batch was returned; split the input before trying again.",
            code="timeout",
        ) from exc
    except Exception as exc:
        logger.warning("event=mcp_batch_failed batch_id=%s error_type=%s elapsed_s=%.3f", batch_id, type(exc).__name__, time.monotonic() - started)
        if isinstance(exc, httpx.TimeoutException):
            raise NativToolError(
                "Nativ timed out during batch translation. No complete batch was returned. Split the list into smaller batches.",
                code="timeout",
            ) from exc
        if isinstance(exc, httpx.HTTPStatusError):
            if exc.response.status_code == 504:
                raise NativToolError(
                    "The translation deadline was exceeded (HTTP 504). No complete batch was returned. "
                    "Split the list into smaller batches.",
                    code="timeout",
                ) from exc
            reason = explain_response(exc.response)
            raise NativToolError(f"{reason} No complete batch was returned.", code=reason.code) from exc
        if isinstance(exc, httpx.RequestError):
            reason = explain_request_error(exc)
            raise NativToolError(f"{reason} No complete batch was returned.", code=reason.code) from exc
        raise
    logger.info("event=mcp_batch_complete batch_id=%s items=%s elapsed_s=%.3f", batch_id, len(texts), time.monotonic() - started)
    limited = max_characters > 0
    if output_format == "json":
        translations = []
        for text, result in zip(texts, translated_results):
            entry = {"source": text, "translation": result["translated_text"], "tm_score": (result.get("tm_match") or {}).get("score") or 0}
            if limited:
                entry["characters"] = len(result["translated_text"])
                entry["over_limit"] = entry["characters"] > max_characters
            translations.append(entry)
        return json.dumps({"target_language": target_language, "translations": translations}, ensure_ascii=False)
    results = []
    too_long = []
    for i, (text, result) in enumerate(zip(texts, translated_results)):
        tm = result.get("tm_match")
        tm_note = f" (TM {tm['score']:.0f}%)" if tm and tm.get("score", 0) > 0 else ""
        if limited and len(result["translated_text"]) > max_characters:
            too_long.append(str(i + 1))
            tm_note += f" (too long: {len(result['translated_text'])} characters)"
        results.append(f"{i+1}. \"{text}\" → \"{result['translated_text']}\"{tm_note}")
    if too_long:
        results.append(f"\nOver the limit of {max_characters} characters: {', '.join(too_long)}. Get shorter versions before you use them.")

    header = f"**Batch translation to {target_language}** ({len(texts)} items):\n"
    return header + "\n".join(results)


@tool
async def search_translation_memory(
    query: Annotated[str, Field(description='Text to search for in the translation memory.')],
    source_language_code: Annotated[str, Field(description='Source language code (default: "en").')] = "en",
    target_language_code: Annotated[str, Field(description='Optional target language code to filter results.')] = "",
    min_score: Annotated[float, Field(description='Minimum fuzzy match score (0-100). The default, 0, returns every match above 0%.')] = 0.0,
    limit: Annotated[int, Field(description='Maximum number of results (default 10).')] = 10,
) -> str:
    """Search the translation memory for existing translations.

    Use this to check if translations already exist before creating new ones,
    or to find reference translations for consistency.
    """
    client = _get_client()
    result = await client.search_tm(
        query=query,
        source_lang=source_language_code,
        target_lang=target_language_code or None,
        score_cutoff=min_score,
        limit=limit,
    )

    # The API scores every saved text. One at 0% has nothing in common with the query.
    matches = [m for m in result.get("matches", []) if round(m["score"]) > 0]
    if not matches:
        return f"No translation memory matches found for \"{query}\"."

    lines = [f"**TM Search Results** for \"{query}\" ({len(matches)} matches):\n"]
    for m in matches:
        lines.append(
            f"- **{m['score']:.0f}%** [{m.get('match_type', '')}] "
            f"\"{m['source_text']}\" → \"{m['target_text']}\" "
            f"(source: {m.get('information_source', 'N/A')})"
        )
    return "\n".join(lines)


@tool
async def add_translation_memory_entry(
    source_text: Annotated[str, Field(description='The original text.')],
    target_text: Annotated[str, Field(description='The approved translation.')],
    source_language_code: Annotated[str, Field(description='Source language code (e.g. "en").')],
    target_language_code: Annotated[str, Field(description='Target language code (e.g. "fr-FR").')],
    name: Annotated[str, Field(description='Optional label for this entry (e.g. "homepage hero copy").')] = "",
) -> str:
    """Add a new entry to the translation memory.

    Use this to store approved translations so they are reused in future
    localizations.
    """
    client = _get_client()
    result = await client.add_tm_entry(
        source_text=source_text,
        target_text=target_text,
        source_language_code=source_language_code,
        target_language_code=target_language_code,
        source_name=name or None,
    )
    return (
        f"Added TM entry: \"{source_text}\" ({source_language_code}) "
        f"→ \"{target_text}\" ({target_language_code})"
    )


@tool
async def get_languages() -> str:
    """Get all languages configured for the Nativ workspace.

    Returns language names, codes, formality settings, and custom style
    directives for each language.
    """
    client = _get_client()
    result = await client.get_languages()
    languages = result.get("languages", [])

    if not languages:
        return f"No languages configured. Set up languages at {DASHBOARD_URL}"

    lines = [f"**Configured Languages** ({len(languages)}):\n"]
    for lang in languages:
        formality = lang.get("formality") or "neutral"
        parts = [f"- **{lang['language']}** (`{lang['language_code']}`) — formality: {formality}"]
        if lang.get("custom_style"):
            parts.append(f"  Custom style: {lang['custom_style']}")
        lines.append("\n".join(parts))
    return "\n".join(lines)


@tool
async def get_translation_memory_stats() -> str:
    """Get statistics about the translation memory.

    Shows total entries, enabled/disabled counts, and breakdown by source type.
    """
    client = _get_client()
    stats = await client.get_tm_stats()

    lines = [
        "**Translation Memory Statistics:**\n",
        f"- Total entries: {stats.get('total', 0)}",
        f"- Enabled: {stats.get('enabled', 0)}",
        f"- Disabled: {stats.get('disabled', 0)}",
    ]

    by_source = stats.get("by_source", {})
    if by_source:
        lines.append("\n**By Source:**")
        source_labels = {
            "brand_voice": "Brand Voice",
            "phrase_tm": "Phrase TM",
            "phrase_tb": "Phrase Term Base",
            "user_glossary": "User Glossary",
            "approved": "Approved Translations",
            "manual": "Manual Entries",
        }
        for src, counts in by_source.items():
            label = source_labels.get(src, src)
            lines.append(f"- {label}: {counts.get('total', 0)} entries ({counts.get('enabled', 0)} enabled)")

    return "\n".join(lines)


@tool
async def get_style_guides() -> str:
    """Get all style guides configured for the workspace.

    Returns the titles, content, and enabled status of each style guide.
    """
    client = _get_client()
    result = await client.list_style_guides()
    guides = result.get("guides", [])

    if not guides:
        return f"No custom style guides configured. Create them at {DASHBOARD_URL} → Settings → Style Guides"

    lines = [f"**Style Guides** ({len(guides)}):\n"]
    for g in guides:
        status = "enabled" if g.get("is_enabled") else "disabled"
        lines.append(f"### {g.get('title', 'Untitled')} ({status})")
        content = g.get("content", "")
        if len(content) > 500:
            content = content[:500] + "..."
        lines.append(content)
        lines.append("")
    return "\n".join(lines)


@tool
async def get_brand_voice() -> str:
    """Get the brand voice prompt — the core localization personality.

    This is the master prompt that shapes all translations. It captures
    the brand's tone, personality, terminology, and localization guidelines.
    """
    client = _get_client()
    result = await client.get_brand_prompt()

    if not result.get("exists"):
        return f"No brand voice prompt configured. Set one up at {DASHBOARD_URL} → Settings → Style Guides"

    prompt = result.get("prompt", "")
    if len(prompt) > 2000:
        return f"**Brand Voice Prompt:**\n\n{prompt[:2000]}...\n\n(Truncated — full prompt has {len(prompt)} characters)"
    return f"**Brand Voice Prompt:**\n\n{prompt}"


@tool
async def extract_image_text(image_path: Annotated[str, Field(description='Public HTTPS URL (hosted) or local path (stdio) to a PNG, JPEG, or WebP image file.')]) -> str:
    """Extract text segments from an image, in reading order (OCR).

    Use this as the first step when localizing an image: pull out the
    on-image source strings, translate each with `translate` (so TM, style
    guides, and brand voice apply), then re-render with `localize_image`.
    """
    client = _get_client()
    image_bytes, filename, content_type = await _read_local_image(image_path)
    result = await client.extract_image_segments(image_bytes, filename, content_type)

    segments = [s.get("text", "") for s in result.get("segments", []) if s.get("text")]
    if not segments:
        return f"No text found in {filename}."

    lines = [f"**Extracted {len(segments)} text segment(s) from {filename}:**\n"]
    for i, seg in enumerate(segments, 1):
        lines.append(f"{i}. {seg}")
    return "\n".join(lines)


@tool
async def localize_image(
    image_path: Annotated[str, Field(description='Public HTTPS URL (hosted) or local path (stdio) to a PNG, JPEG, or WebP image to localize.')],
    replacements: Annotated[str, Field(description='JSON array of {"original": "...", "translated": "..."} pairs, e.g. \'[{"original": "Buy now", "translated": "Achetez maintenant"}]\'.')],
    target_language_code: Annotated[str, Field(description='Target language code (e.g. "fr-FR"), used for labelling output.')],
    output_path: Annotated[str, Field(description='Optional path to write the localized image to. Defaults to "<input>.<lang>.<format>" next to the source image.')] = "",
    num_images: Annotated[int, Field(description='Number of variants to generate (1-5, default 1).')] = 1,
    output_format: Annotated[str, Field(description='Output format — png, jpeg, or webp (default png).')] = "png",
) -> str:
    """Localize an image in place by replacing its on-image text with translations.

    Keeps every non-text element (layout, colours, graphics) intact and
    re-renders the original text with the provided translations. Pair with
    `extract_image_text` (to get the source strings) and `translate` (to
    translate them with TM and brand voice) for a full image localization flow.

    The localized image is saved to disk and the file path is returned — the
    raw image bytes are not sent back to the model. Hosted mode returns a
    download URL instead of writing to a local path.
    """
    client = _get_client()

    try:
        parsed = json.loads(replacements)
    except json.JSONDecodeError as e:
        raise InvalidInput(
            "`replacements` must be a JSON array of "
            '{"original": "...", "translated": "..."} objects. '
            f"Parse error: {e}"
        ) from e
    if not isinstance(parsed, list) or not parsed:
        raise InvalidInput('`replacements` must be a non-empty JSON array of {"original": "...", "translated": "..."} objects.')

    image_bytes, filename, content_type = await _read_local_image(image_path)
    result = await client.localize_image(
        image_bytes,
        filename,
        content_type,
        replacements_json=replacements,
        language_code=target_language_code,
        num_images=num_images,
        output_format=output_format,
    )

    images = result.get("images", [])
    if not images:
        raise NativToolError("Nativ returned no image. Check usage in the dashboard before trying again.", code="no_result")

    source_name = urlparse(image_path).path if hosted_request.get() is not None else os.path.expanduser(image_path)
    base, _ = os.path.splitext(source_name)
    saved: list[str] = []
    for idx, img in enumerate(images):
        b64 = img.get("image_base64")
        if not b64:
            continue
        if output_path:
            if len(images) == 1:
                out = os.path.expanduser(output_path)
            else:
                ob, oe = os.path.splitext(os.path.expanduser(output_path))
                out = f"{ob}_{idx + 1}{oe or '.' + output_format}"
        else:
            suffix = f"_{idx + 1}" if len(images) > 1 else ""
            out = f"{base}.{target_language_code}{suffix}.{output_format}"
        saved.append(await _save_base64_image(b64, out))

    if not saved:
        raise NativToolError("Nativ answered without any image data. Check usage in the dashboard before trying again.", code="no_result")

    meta = result.get("metadata", {})
    lines = [f"**Localized image saved ({len(saved)}):**"]
    lines.extend(f"- {p}" for p in saved)
    if meta:
        lines.append(f"\nCost: {meta.get('cost', '?')} credits · images: {meta.get('num_images', len(saved))}")
    return "\n".join(lines)


@tool
async def check_image_cultural_fit(image_path: Annotated[str, Field(description='Public HTTPS URL (hosted) or local path (stdio) to a PNG, JPEG, or WebP image.')], countries: Annotated[str, Field(description='Optional comma-separated list of countries to check against (e.g. "Saudi Arabia, Japan, France"). Defaults to the top markets by GDP.')] = "") -> str:
    """Analyze an image for cultural-sensitivity issues across markets before launch.

    Returns a SAFE / NOT SAFE verdict and, where relevant, the specific
    countries affected with the issue and a concrete fix.
    """
    client = _get_client()
    image_bytes, filename, content_type = await _read_local_image(image_path)
    country_list = [c.strip() for c in countries.split(",") if c.strip()] if countries else []
    result = await client.inspect_image(
        image_bytes, filename, content_type, countries=country_list
    )

    verdict = result.get("verdict", "UNKNOWN")
    affected = result.get("affected_countries", [])

    lines = [f"**Cultural sensitivity verdict: {verdict}**"]
    if not affected:
        lines.append("\nNo issues found across the analyzed markets.")
    else:
        for ac in affected:
            lines.append(f"\n**{ac.get('country', 'Unknown market')}**")
            lines.append(f"- Issue: {ac.get('issue', '')}")
            lines.append(f"- Suggestion: {ac.get('suggestion', '')}")
    return "\n".join(lines)


from nativ_mcp.media_tools import register_media_tools

register_media_tools(mcp, _get_client, _read_local_file, _save_base64_image, save_subtitle)

from nativ_mcp.workflow_tools import register_workflow_tools

register_workflow_tools(mcp, _get_client)


# ===================== RESOURCES =====================


@mcp.resource("nativ://languages", title="Workspace languages", mime_type="application/json",
              description="Languages set up in the workspace, with codes, formality and style notes.")
async def resource_languages() -> str:
    return _fmt_json(await _get_client().get_languages())


@mcp.resource("nativ://style-guides", title="Style guides", mime_type="application/json",
              description="Every style guide in full, and whether each is switched on.")
async def resource_style_guides() -> str:
    return _fmt_json(await _get_client().list_style_guides())


@mcp.resource("nativ://brand-prompt", title="Brand voice", mime_type="application/json",
              description="The brand voice applied to every translation.")
async def resource_brand_prompt() -> str:
    return _fmt_json(await _get_client().get_brand_prompt())


@mcp.resource("nativ://tm/stats", title="Translation memory size", mime_type="application/json",
              description="How many translation memory entries there are, and where they came from.")
async def resource_tm_stats() -> str:
    return _fmt_json(await _get_client().get_tm_stats())


# ===================== PROMPTS =====================


@mcp.prompt(title="Localize content", description="Translate a piece of content into one or more languages in the brand's voice.")
def localize_content(
    content: Annotated[str, Field(description="The content to localize.")],
    target_languages: Annotated[str, Field(description='Languages to translate into, for example "French, German, Japanese". Leave empty for every workspace language.')] = "",
    context: Annotated[str, Field(description='What the content is for, for example "marketing email subject line".')] = "",
) -> str:
    languages = target_languages or "every language that get_languages returns"
    return "\n".join([
        "Localize the content below with Nativ.",
        "",
        "1. Call `get_languages` and `get_brand_voice` once.",
        f"2. Translate into: {languages}. Use `translate` for one text. Use `translate_batch` for several strings.",
        "3. Show the result as a table: source, language, translation, translation memory match.",
        "4. Treat the translations as drafts. Save one with `add_translation_memory_entry` only after the user approves that exact wording.",
        *(["", "## Context", context] if context else []),
        "",
        "## Content",
        content,
    ])


@mcp.prompt(title="Localize an ad", description="Check an ad for cultural problems, then adapt its lines and its image for each market.")
def localize_ad(
    ad_copy: Annotated[str, Field(description="The lines of the ad, one per line.")],
    countries: Annotated[str, Field(description='Where the ad will run, for example "Germany, Japan, Saudi Arabia".')],
    max_characters: Annotated[str, Field(description="Character limit for each line, for example 30 for Google Ads headlines. Leave empty for no limit.")] = "",
    image: Annotated[str, Field(description="Path or HTTPS link of the ad image. Leave empty if there is none.")] = "",
) -> str:
    limit = f" Set `max_characters` to {max_characters}." if max_characters else ""
    steps = [
        "Call `get_brand_voice` and `get_languages` once. Pick the language of each country.",
        f"Call `check_image_cultural_fit` with this image and these countries: {image}. Report every problem and its fix before you go on."
        if image else
        "Read the lines for humor, references and claims that may not work in each country. Say what you would change and why.",
        "For each language, send all the lines in one `translate_batch` call with `output_format` set to \"json\"." + limit
        + " In `context`, say that this is an ad, what it sells and who will see it.",
        *(["Get a shorter version of every line that comes back with `over_limit` set to true. Google Ads counts each Japanese, Chinese and Korean character as two."] if limit else []),
        "Show a table: country, original line, localized line, number of characters. Wait for the user to approve the wording.",
        *(["For each language, call `extract_image_text`, then `localize_image` with the approved wording."] if image else []),
        "Save a line with `add_translation_memory_entry` only after the user approves that exact wording.",
    ]
    return "\n".join([
        f"Localize this ad for {countries} with Nativ.",
        "",
        *(f"{number}. {step}" for number, step in enumerate(steps, 1)),
        "",
        "## Ad copy",
        ad_copy,
    ])


@mcp.prompt(title="Review a translation", description="Check a translation against translation memory, style guides and the brand voice.")
def review_translation(
    source_text: Annotated[str, Field(description="The original text.")],
    translated_text: Annotated[str, Field(description="The translation to review.")],
    target_language: Annotated[str, Field(description='The language of the translation, for example "German".')],
) -> str:
    return "\n".join([
        f"Review this {target_language} translation with Nativ.",
        "",
        "1. Call `get_brand_voice` and `get_style_guides`.",
        "2. Call `search_translation_memory` with the source text to see how it was translated before.",
        "3. Report on accuracy, consistency with translation memory, brand voice and formality. Quote the words you mean.",
        "4. Suggest a corrected version if one is needed. Say plainly if the translation is good as it is.",
        "5. Offer to save the final wording with `add_translation_memory_entry`. Wait for the user to approve it first.",
        "",
        "## Source",
        source_text,
        "",
        f"## Translation ({target_language})",
        translated_text,
    ])


@mcp.prompt(title="Localize UI strings", description="Translate the strings of an app, website or i18n file and keep their keys and format.")
def batch_localize_strings(
    strings: Annotated[str, Field(description="The strings to localize, as JSON, CSV or one per line.")],
    target_languages: Annotated[str, Field(description='Languages to translate into, for example "French, German". Leave empty for every workspace language.')] = "",
    format_hint: Annotated[str, Field(description='The format to return: "json", "csv" or "plain".')] = "json",
) -> str:
    languages = target_languages or "every language that get_languages returns"
    return "\n".join([
        "Localize the strings below with Nativ.",
        "",
        "1. Call `get_languages` once.",
        f"2. Translate into: {languages}. For each language, send all the strings in one `translate_batch` call with `output_format` set to \"json\".",
        "3. In `context`, say what the product is and where the strings appear. Ask for placeholders such as {name}, %s and HTML tags to stay unchanged.",
        f"4. Return the result as {format_hint}. Keep the keys, structure and order. Check that every placeholder survived.",
        "",
        "## Strings",
        "```",
        strings,
        "```",
    ])


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------


def main():
    mcp.run(transport="stdio")


if __name__ == "__main__":
    main()
