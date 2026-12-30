"""Public, static descriptions of the hosted server for people and software.

Everything here is fixed text about the service. Nothing reads an account, so
these pages are open to any origin and need no API key.
"""

from __future__ import annotations

import hashlib
import json
from typing import Any
from urllib.parse import urlsplit

from mcp_types.version import KNOWN_PROTOCOL_VERSIONS
from starlette.requests import Request
from starlette.responses import RedirectResponse, Response
from starlette.routing import Route

from nativ_mcp import __version__
from nativ_mcp.catalog import (
    API_KEYS_URL, PRICING_URL, SERVER_DESCRIPTION, SERVER_ICON, SERVER_TITLE, SERVER_WEBSITE, TOOLS, TOOLSETS,
)
from nativ_mcp.setup_guide import CHATGPT_PLUGIN_URL

REGISTRY_NAME = "io.github.Nativ-Technologies/nativ"
CARD_TYPE = "application/mcp-server-card+json"
CATALOG_TYPE = "application/ai-catalog+json"
PATHS = frozenset({
    "/", "/llms.txt", "/robots.txt", "/favicon.ico", "/mcp/server-card", "/.well-known/ai-catalog.json",
    "/.well-known/mcp/server-card.json", "/.well-known/mcp.json", "/.well-known/glama.json",
})
# Shows the Glama directory that Nativ runs this server. It is public, not a secret.
GLAMA_CLAIM = {
    "$schema": "https://glama.ai/mcp/schemas/connector.json",
    "claim": "glama_claim_vWttdenuzgnzhIKy13WOZuuytLuSFArR",
}


def server_card(public_url: str, sign_in: bool = False) -> dict[str, Any]:
    """How to connect, in the format of the MCP server card specification."""
    return {
        "$schema": "https://static.modelcontextprotocol.io/schemas/v1/server-card.schema.json",
        "name": REGISTRY_NAME,
        "version": __version__,
        "title": SERVER_TITLE,
        "description": SERVER_DESCRIPTION,
        "websiteUrl": SERVER_WEBSITE,
        "repository": {"url": "https://github.com/Nativ-Technologies/nativ-mcp", "source": "github"},
        "icons": [{"src": SERVER_ICON, "mimeType": "image/png", "sizes": ["180x180"]}],
        "remotes": [{
            "type": "streamable-http",
            "url": public_url,
            "headers": [{
                "name": "X-API-Key", "description": f"Nativ API key. Create one at {API_KEYS_URL}",
                "isRequired": not sign_in, "isSecret": True, "placeholder": "nativ_...",
            }],
            "supportedProtocolVersions": list(KNOWN_PROTOCOL_VERSIONS),
        }],
    }


def ai_catalog(public_url: str) -> dict[str, Any]:
    return {"specVersion": "1.0", "entries": [
        {"identifier": "urn:air:usenativ.com:mcp:nativ", "type": CARD_TYPE, "url": f"{public_url}/server-card"},
    ]}


def about(public_url: str, sign_in: bool = False) -> str:
    """The page an agent or a person sees when they open the server's address."""
    origin = public_url.removesuffix("/mcp").rstrip("/")
    signing_in = (
        "- Sign in from your AI app when it asks. Somebody without an account picks Google or GitHub there "
        "and gets a free workspace.\n- Or send a Nativ API key as `X-API-Key: <key>` or `Authorization: Bearer <key>`."
        if sign_in else
        "- Sign in with a Nativ API key, sent as `X-API-Key: <key>` or `Authorization: Bearer <key>`."
    )
    names = {key: [name for name, info in TOOLS.items() if info.toolset == key] for key in TOOLSETS}
    toolsets = "\n".join(f"- **{key}**: {text} Tools: {', '.join(names[key])}." for key, text in TOOLSETS.items())
    return f"""# Nativ MCP server

> {SERVER_DESCRIPTION} It uses a team's own glossary, style guides and translation memory.

This is an API for AI assistants and software. Use it to translate or localize (localise) marketing copy, UI strings and i18n files, translate the words inside an image, dub video, translate subtitles, or check an image for cultural problems before a launch.

## Connect

- MCP endpoint: {public_url} (Streamable HTTP)
{signing_in} Create a key at {API_KEYS_URL}
- Local server for files on your own computer: `npx -y nativ-mcp` with `NATIV_API_KEY` set
- ChatGPT: install the Nativ plugin and sign in, no key needed: {CHATGPT_PLUGIN_URL}
- Setup steps for each AI app: {SERVER_WEBSITE}

Listing the tools needs no key. Neither does the `nativ_setup_guide` tool, which explains the setup for each app.

## Tools

{toolsets}

Add `?toolsets=text,images` to the endpoint to load only what you need.

## What it costs

A new account has 8,000 free credits, once and without a card. For each language, text costs 10 credits a word for the first 100 words, then 1 a word, and at least 100. A list of up to 500 lines counts as one text. You can buy more from $10, without a subscription, and Pro costs $49 a month for 70,000 credits: {PRICING_URL}

## Without MCP

- JSON tools API: `POST {origin}/tools/<tool name>` with the same key. Schema: {origin}/json-openapi.json
- REST API: https://api.usenativ.com. Schema: {origin}/openapi.json
- App strings from a shell: `npx nativ-sdk localize locales/en.json --to fr,de` (or `uvx nativ localize`) translates a JSON or ARB locale file and checks every placeholder

## More

- MCP server card: {public_url}/server-card
- Source code and docs: https://github.com/Nativ-Technologies/nativ-mcp
- Python: `pip install nativ`. Node.js: `npm install nativ-sdk`
- Support: https://www.usenativ.com/support/
"""


def routes(public_url: str, sign_in: bool = False) -> list[Route]:
    def static(body: str | dict[str, Any], media_type: str) -> Any:
        data = (body if isinstance(body, str) else json.dumps(body, ensure_ascii=False, indent=2) + "\n").encode()
        headers = {
            "ETag": f'"{hashlib.sha256(data).hexdigest()[:32]}"',
            "Cache-Control": "public, max-age=3600",
            "Access-Control-Allow-Origin": "*",
            "Access-Control-Allow-Methods": "GET",
            "Access-Control-Allow-Headers": "Content-Type, If-None-Match",
            "Access-Control-Expose-Headers": "ETag",
            "X-Content-Type-Options": "nosniff",
        }

        async def endpoint(request: Request) -> Response:
            if request.method == "OPTIONS":
                return Response(status_code=204, headers=headers)
            if headers["ETag"] in request.headers.get("if-none-match", ""):
                return Response(status_code=304, headers=headers)
            return Response(data, media_type=media_type, headers=headers)

        return endpoint

    async def favicon(request: Request) -> Response:
        return RedirectResponse("https://www.usenativ.com/favicon.ico", status_code=302)

    card, text = server_card(public_url, sign_in), about(public_url, sign_in)
    methods = ["GET", "OPTIONS"]
    host = urlsplit(public_url).netloc
    return [
        Route("/", static(text, "text/markdown; charset=utf-8"), methods=methods),
        Route("/llms.txt", static(text, "text/plain; charset=utf-8"), methods=methods),
        Route("/robots.txt", static(f"# {host}\nUser-agent: *\nAllow: /\n", "text/plain; charset=utf-8"), methods=methods),
        Route("/favicon.ico", favicon),
        Route("/mcp/server-card", static(card, CARD_TYPE), methods=methods),
        # Older scanners look here. The content is the same card.
        Route("/.well-known/mcp/server-card.json", static(card, CARD_TYPE), methods=methods),
        Route("/.well-known/mcp.json", static(card, CARD_TYPE), methods=methods),
        Route("/.well-known/ai-catalog.json", static(ai_catalog(public_url), CATALOG_TYPE), methods=methods),
        Route("/.well-known/glama.json", static(GLAMA_CLAIM, "application/json"), methods=methods),
    ]
