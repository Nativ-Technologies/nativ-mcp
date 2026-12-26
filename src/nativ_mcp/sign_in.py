"""Sign-in for Claude and other AI apps, instead of an API key.

Off until NATIV_MCP_SIGN_IN is set, because it needs the matching Nativ API
release. The ChatGPT plugin has its own sign-in and does not use this module.
"""

from __future__ import annotations

import os
from typing import Any
from urllib.parse import urlsplit

import httpx
from mcp.server.mcpserver.tools import Tool
from mcp.types import Icon

from nativ_mcp import __version__
from nativ_mcp.catalog import SERVER_DESCRIPTION, SERVER_ICON, SERVER_NAME, SERVER_TITLE, SERVER_WEBSITE
from nativ_mcp.client import DEFAULT_API_URL
from nativ_mcp.progress import tool_progress
from nativ_mcp.registration import NativServer, build_tools

SCOPE = "nativ:localize"
CLAUDE_PATH = "/claude/mcp"
# The same tools as /mcp, but nothing works before the sign-in. /mcp lets anyone
# look around first, and many apps then never offer a sign-in.
CONNECT_PATH = "/connect/mcp"

# Claude's connector directory does not list tools that generate images, video
# or audio. This connection covers the rest of the localization work.
CLAUDE_TOOLS = (
    "translate", "translate_batch", "search_translation_memory", "add_translation_memory_entry",
    "get_languages", "get_brand_voice", "get_style_guides", "get_combined_prompt",
    "extract_image_text", "check_image_cultural_fit", "localize_subtitles", "parse_subtitle",
)
# The directory wants each description to cover its own tool only. How the tools
# work together is in CLAUDE_INSTRUCTIONS.
CLAUDE_WORDING = {
    "translate": [(" For several related strings, use translate_batch.", "")],
    "translate_batch": [
        ("costs less than separate translate calls", "costs less than one call for each text"),
        (" For a back-translation, use translate.", ""),
    ],
    "get_brand_voice": [("; get_combined_prompt returns the full text.", ".")],
    "get_style_guides": [(" Use list_style_guides for full text and IDs.", "")],
    "localize_subtitles": [("; use upload_subtitle when edits need saving and review.", ".")],
}
CLAUDE_INSTRUCTIONS = """\
Nativ localizes content using a team's own brand voice, glossary, style guides and translation memory. Use these tools to translate, localize (localise), transcreate or culturalize marketing copy, UI strings and i18n files; to translate subtitles or captions; to read the words in an image; or to check an image for cultural problems before it runs in a market.

Which tool fits:
- One text: translate. Several related strings, UI labels or cues: translate_batch, in one call.
- Subtitles or captions: localize_subtitles, for an SRT/ITT file or a video.
- Words in an image: extract_image_text, then translate.
- Cultural check: check_image_cultural_fit.

Good to know:
- get_languages and get_brand_voice show the workspace's languages and voice. Read them once at the start of a job.
- get_combined_prompt returns the full brand voice and every active style guide. get_brand_voice and get_style_guides shorten them.
- Only translate can add a back-translation.
- Files need a public HTTPS link. Files that Nativ makes come back as links that last one hour.
- Results are drafts. Save wording to translation memory only after the user approves it.
- Generation uses the workspace's credits. If a call fails, report the error instead of filling in a translation."""


def enabled() -> bool:
    return os.environ.get("NATIV_MCP_SIGN_IN", "").strip().lower() in ("1", "true", "yes", "on")


def issuer() -> str:
    return os.environ.get("NATIV_API_URL", DEFAULT_API_URL).rstrip("/") + "/oauth/mcp"


def metadata_path(resource: str) -> str:
    return "/.well-known/oauth-protected-resource" + urlsplit(resource).path


def challenge(resource: str, *, invalid: bool = False) -> str:
    """Tells an MCP client where to sign the person in."""
    parts = urlsplit(resource)
    value = f'Bearer resource_metadata="{parts.scheme}://{parts.netloc}{metadata_path(resource)}", scope="{SCOPE}"'
    return value + ', error="invalid_token"' if invalid else value


def protected_resource(resource: str) -> dict[str, Any]:
    return {
        "resource": resource, "authorization_servers": [issuer()], "scopes_supported": [SCOPE],
        "bearer_methods_supported": ["header"], "resource_name": "Nativ", "resource_documentation": SERVER_WEBSITE,
    }


async def token_owner(client: httpx.AsyncClient, token: str, resource: str) -> str | None:
    """The workspace a token belongs to, or None. Raises when Nativ cannot be asked."""
    if not token.startswith("nat_") or len(token) > 512:
        return None
    response = await client.get("/oauth/mcp-token", params={"resource": resource}, headers={"Authorization": f"Bearer {token}"})
    if response.status_code in (401, 403):
        return None
    response.raise_for_status()
    record = response.json()
    if record.get("active") is not True or record.get("resource") != resource or record.get("scope") != SCOPE:
        return None
    return str(record.get("user_id") or "") or None


def claude_tools() -> list[Tool]:
    tools = []
    for tool in build_tools(CLAUDE_TOOLS):
        description = tool.description
        for catalogue_wording, claude_wording in CLAUDE_WORDING.get(tool.name, []):
            description = description.replace(catalogue_wording, claude_wording, 1)
        # The directory looks for the title among the annotations too.
        tools.append(tool.model_copy(update={"description": description, "annotations": tool.annotations.model_copy(update={"title": tool.title})}))
    return tools


def create_claude_server() -> NativServer:
    from nativ_mcp import server  # noqa: F401  Registers every tool first.

    return NativServer(
        SERVER_NAME, title=SERVER_TITLE, description=SERVER_DESCRIPTION, instructions=CLAUDE_INSTRUCTIONS,
        website_url=SERVER_WEBSITE, icons=[Icon(src=SERVER_ICON, mime_type="image/png", sizes=["180x180"])],
        version=__version__, middleware=[tool_progress], tools=claude_tools(),
    )
