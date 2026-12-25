"""Credential-free, SDK-backed metadata only, isolated from executable tools."""
from __future__ import annotations

import asyncio
import json
from typing import Any

from mcp.server.lowlevel import Server
from mcp.shared.exceptions import MCPError
from mcp.server.mcpserver.exceptions import ToolError
from mcp.types import METHOD_NOT_FOUND, CallToolResult, Icon, ListToolsResult, TextContent
from starlette.requests import Request
from starlette.responses import JSONResponse

from nativ_mcp import __version__
from nativ_mcp.catalog import (
    DISCOVERY_INSTRUCTIONS, PUBLIC_TOOLS, SERVER_DESCRIPTION, SERVER_ICON, SERVER_NAME, SERVER_TITLE, SERVER_WEBSITE,
)

# server/discover replaces the initialize handshake in protocol 2026-07-28.
PUBLIC_METHODS = frozenset({"initialize", "server/discover", "ping", "tools/list", "notifications/initialized"})
MAX_DISCOVERY_BODY = 64 * 1024


def _unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("Duplicate JSON object key")
        result[key] = value
    return result


def create_discovery_app(catalog, security):
    async def list_tools(context, params):
        # The source is the static registration catalogue, never a customer API.
        return ListToolsResult(tools=await catalog.list_tools())

    async def call_tool(context, params):
        # Setup help returns fixed public text. Everything else needs a key and
        # is not reachable from this server at all.
        if params.name not in PUBLIC_TOOLS:
            raise MCPError(code=METHOD_NOT_FOUND, message="This tool needs a Nativ API key.")
        try:
            return await catalog.call_tool(params.name, params.arguments or {})
        except ToolError as exc:
            return CallToolResult(content=[TextContent(type="text", text=str(exc))], is_error=True)

    # No resource, prompt or account handlers exist on this server.
    server = Server(
        SERVER_NAME, version=__version__, title=SERVER_TITLE, description=SERVER_DESCRIPTION,
        website_url=SERVER_WEBSITE,
        icons=[Icon(src=SERVER_ICON, mime_type="image/png", sizes=["180x180"])],
        instructions=DISCOVERY_INSTRUCTIONS,
        on_list_tools=list_tools,
        on_call_tool=call_tool,
    )
    return server.streamable_http_app(
        json_response=True, stateless_http=True, transport_security=security,
        max_request_body_size=MAX_DISCOVERY_BODY,
    )


def is_public(payload: Any) -> bool:
    """Metadata, and the one tool that only returns fixed public text."""
    if not isinstance(payload, dict) or not isinstance(payload.get("method"), str):
        return False
    if payload["method"] != "tools/call":
        return payload["method"] in PUBLIC_METHODS
    params = payload.get("params")
    name = params.get("name") if isinstance(params, dict) else None
    return isinstance(name, str) and name in PUBLIC_TOOLS


async def dispatch_discovery(app: Any, scope, receive, send):
    """Return True if handled; never pass consumed unauthenticated input onward."""
    request = Request(scope, receive)
    if scope.get("method") != "POST" or request.url.path != "/mcp":
        return False
    if request.headers.get("content-type", "").split(";", 1)[0].strip().lower() != "application/json":
        return False
    async def read_body():
        body = bytearray()
        while True:
            message = await receive()
            if message["type"] != "http.request":
                raise ConnectionError("Client disconnected")
            chunk = message.get("body", b"")
            if len(body) + len(chunk) > MAX_DISCOVERY_BODY:
                raise OverflowError("Request too large")
            body.extend(chunk)
            if not message.get("more_body", False):
                return bytes(body)
    try:
        body = await asyncio.wait_for(read_body(), timeout=5)
        payload = json.loads(body, object_pairs_hook=_unique_object)
    except (ValueError, UnicodeError, RecursionError):
        await JSONResponse({"error": "Invalid discovery request."}, status_code=400)(scope, receive, send)
        return True
    except asyncio.TimeoutError:
        await JSONResponse({"error": "Discovery request timed out."}, status_code=408)(scope, receive, send)
        return True
    except OverflowError:
        await JSONResponse({"error": "Discovery request exceeds 64 KiB."}, status_code=413)(scope, receive, send)
        return True
    except ConnectionError:
        return True
    # A batch, forged header, nested call, unsupported method or notification
    # cannot reach the real application. The SDK validates allowed envelopes.
    if not is_public(payload):
        return False
    replayed = False

    async def replay():
        nonlocal replayed
        if not replayed:
            replayed = True
            return {"type": "http.request", "body": bytes(body), "more_body": False}
        return await receive()

    await app(scope, replay, send)
    return True
