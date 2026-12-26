"""Stateless Streamable HTTP hosting with per-request Nativ API keys."""

from __future__ import annotations

import os
import asyncio
import re
from contextlib import asynccontextmanager
from typing import Any
from pathlib import Path
from urllib.parse import urlparse

import httpx
from mcp.server.transport_security import TransportSecurityMiddleware, TransportSecuritySettings
from starlette.middleware.cors import CORSMiddleware
from starlette.requests import Request
from starlette.responses import JSONResponse, FileResponse, PlainTextResponse
from starlette.routing import Route, Mount

from nativ_mcp.catalog import API_KEYS_URL, SERVER_WEBSITE, parse_toolsets
from nativ_mcp.client import DEFAULT_API_URL
from nativ_mcp.json_api import routes as json_routes
from nativ_mcp.public_docs import PATHS as PUBLIC_PATHS, routes as public_routes
from nativ_mcp.registration import request_toolsets
from nativ_mcp.runtime import HostedRequest, decline_listening, hosted_request
from nativ_mcp import sign_in

KEY_HELP = f"Create a key at {API_KEYS_URL}. Setup steps: {SERVER_WEBSITE}"
# Seconds a request to look around may queue before it is turned away. Each takes
# a few milliseconds, and an app can send several at once.
DISCOVERY_WAIT = 10
# The API call that tells whether a key works. It looks up the key and answers from
# memory, in about 0.15 s. Until December 2026 this was /master-tm/stats, which counts
# translation memory up to 14 times: 1.5 s for every request, and up to 11 s.
KEY_CHECK = "/audio/capabilities"


class APIKeyMiddleware:
    def __init__(self, app: Any, client: httpx.AsyncClient, artifact_store: Any, security: TransportSecuritySettings, discovery_app: Any = None, sign_in_resource: str = ""):
        self.app = app
        self.client = client
        self.artifact_store = artifact_store
        self.security = TransportSecurityMiddleware(security)
        self.slots = asyncio.Semaphore(4)
        self.discovery_app = discovery_app
        # Cloud Run gives an instance four requests at a time. Looking around never
        # takes the last place, so there is room for someone with a key.
        self.discovery_slots = asyncio.Semaphore(3)
        # The addresses people can sign in to. Empty when only API keys work.
        self.sign_in_resources: dict[str, str] = {}
        self.open_paths = {"/health", *PUBLIC_PATHS}
        if sign_in_resource:
            self.sign_in_resources = {"/mcp": sign_in_resource, sign_in.CONNECT_PATH: sign_in_resource.removesuffix("/mcp") + sign_in.CONNECT_PATH}
            self.open_paths |= {sign_in.metadata_path(resource) for resource in (*self.sign_in_resources.values(), sign_in.CLAUDE_PATH)}

    async def __call__(self, scope: dict, receive: Any, send: Any) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return
        request = Request(scope, receive)
        if request.url.path in self.open_paths:
            await self.app(scope, receive, send)
            return
        invalid = await self.security.validate_request(request)
        if invalid is not None:
            await invalid(scope, receive, send)
            return
        # A connection can load part of the catalogue: ?toolsets=text,images
        try:
            toolsets = parse_toolsets(request.query_params.get("toolsets") or request.headers.get("x-nativ-toolsets"))
        except ValueError as exc:
            await JSONResponse({"error": str(exc)}, status_code=400)(scope, receive, send)
            return
        selection = request_toolsets.set(toolsets)
        try:
            await self._serve(request, scope, receive, send)
        finally:
            request_toolsets.reset(selection)

    @staticmethod
    def _refuse(resource: str, text: str, *, invalid: bool = False) -> JSONResponse:
        headers = {"WWW-Authenticate": sign_in.challenge(resource, invalid=invalid), "Cache-Control": "no-store"} if resource else {}
        return JSONResponse({"error": text}, status_code=401, headers=headers)

    async def _serve(self, request: Request, scope: dict, receive: Any, send: Any) -> None:
        if self.sign_in_resources and request.url.path == sign_in.CLAUDE_PATH:
            await self.app(scope, receive, send)
            return
        resource = self.sign_in_resources.get(request.url.path, "")
        look_around = self.discovery_app is not None
        if resource and request.url.path == sign_in.CONNECT_PATH:
            look_around = False
            scope = {**scope, "path": "/mcp", "raw_path": b"/mcp"}
            request = Request(scope, receive)
        if request.url.path in ("/openapi.json", "/json-openapi.json", "/chatgpt/mcp", "/.well-known/oauth-protected-resource", "/.well-known/oauth-protected-resource/chatgpt/mcp", "/.well-known/openai-apps-challenge"):
            await self.app(scope, receive, send)
            return
        keys = request.headers.getlist("x-api-key")
        authorization = request.headers.getlist("authorization")
        if self.sign_in_resources:
            # Where a key is optional, an app may send its header with no value.
            keys = [value for value in keys if value.strip()]
            authorization = [value for value in authorization if value.strip()]
        if len(keys) > 1 or len(authorization) > 1 or (keys and authorization):
            response = JSONResponse({"error": "Supply one API key using X-API-Key or Authorization: Bearer."}, status_code=400)
            await response(scope, receive, send)
            return
        if not keys and not authorization and look_around:
            from nativ_mcp.discovery import dispatch_discovery
            try:
                await asyncio.wait_for(self.discovery_slots.acquire(), timeout=DISCOVERY_WAIT)
            except asyncio.TimeoutError:
                await JSONResponse({"error": "Discovery is busy. Retry shortly."}, status_code=429, headers={"Retry-After": "2"})(scope, receive, send)
                return
            try:
                if await dispatch_discovery(self.discovery_app, scope, receive, send):
                    return
            finally:
                self.discovery_slots.release()
        api_key = keys[0].strip() if keys else ""
        if authorization:
            scheme, _, value = authorization[0].partition(" ")
            if scheme.lower() == "bearer":
                api_key = value.strip()
        if resource and authorization and api_key.startswith("nat_"):
            try:
                owner = await sign_in.token_owner(self.client, api_key, resource)
            except (httpx.HTTPError, ValueError):
                await JSONResponse({"error": "Nativ sign-in is temporarily unavailable."}, status_code=503)(scope, receive, send)
                return
            if owner is None:
                await self._refuse(resource, "The Nativ sign-in has expired. Sign in again.", invalid=True)(scope, receive, send)
                return
            await self._run(HostedRequest(api_key=api_key, artifact_store=self.artifact_store, authentication="oauth", identity=owner), scope, receive, send)
            return
        if not re.fullmatch(r"nativ_[A-Za-z0-9_-]{1,250}", api_key):
            text = "A Nativ API key is required in X-API-Key or Authorization: Bearer."
            if resource:
                text = "Sign in to Nativ from this app, or send a Nativ API key in X-API-Key or Authorization: Bearer."
            await self._refuse(resource, f"{text} {KEY_HELP}")(scope, receive, send)
            return
        try:
            # Revalidate on every request so revoked/expired keys lose access
            # immediately. Never send the key to any user-supplied URL.
            verification = await self.client.get(KEY_CHECK, headers={"X-API-Key": api_key})
        except httpx.HTTPError:
            verification = None
        if verification is None or verification.status_code not in (200, 401, 403):
            response = JSONResponse({"error": "Nativ authentication is temporarily unavailable."}, status_code=503)
            await response(scope, receive, send)
            return
        if verification.status_code != 200:
            await self._refuse(resource, f"Invalid or expired Nativ API key. {KEY_HELP}")(scope, receive, send)
            return
        await self._run(HostedRequest(api_key=api_key, artifact_store=self.artifact_store), scope, receive, send)

    async def _run(self, caller: HostedRequest, scope: dict, receive: Any, send: Any) -> None:
        if scope["method"] == "GET" and scope["path"] == "/mcp":
            await decline_listening()(scope, receive, send)
            return
        try:
            await asyncio.wait_for(self.slots.acquire(), timeout=0.1)
        except asyncio.TimeoutError:
            response = JSONResponse({"error": "Server is busy. Retry shortly."}, status_code=429, headers={"Retry-After": "2"})
            await response(scope, receive, send)
            return
        token = hosted_request.set(caller)
        try:
            await self.app(scope, receive, send)
        finally:
            hosted_request.reset(token)
            self.slots.release()


def create_app(*, artifact_store: Any = None, api_transport: httpx.AsyncBaseTransport | None = None):
    from nativ_mcp.server import mcp

    public_url = os.getenv("NATIV_MCP_PUBLIC_URL", "http://localhost:8080/mcp")
    hostname = urlparse(public_url).netloc
    hosts = [hostname, "localhost", "localhost:*", "127.0.0.1", "127.0.0.1:*"]
    hosts += [h.strip() for h in os.getenv("NATIV_MCP_ALLOWED_HOSTS", "").split(",") if h.strip()]
    origins = [o.strip() for o in os.getenv("NATIV_MCP_ALLOWED_ORIGINS", "").split(",") if o.strip()]
    security = TransportSecuritySettings(allowed_hosts=hosts, allowed_origins=origins)
    # SSE delivers progress on the active POST while a tool is running.
    # Stateless requests still work across replicas; the JSON tool adapter
    # remains application/json for connectors without MCP streaming support.
    app = mcp.streamable_http_app(json_response=False, stateless_http=True, transport_security=security)
    api_client = httpx.AsyncClient(
        base_url=os.getenv("NATIV_API_URL", DEFAULT_API_URL), timeout=15, follow_redirects=False,
        transport=api_transport,
    )
    from nativ_mcp.chatgpt import create_plugin_server, PluginAuthentication, SCOPE
    plugin = create_plugin_server().streamable_http_app(stateless_http=True, transport_security=security)
    plugin_resource = public_url.removesuffix("/mcp").rstrip("/") + "/chatgpt/mcp"
    plugin.add_middleware(PluginAuthentication, client=api_client, resource=plugin_resource, artifact_store=artifact_store)
    app.routes.append(Mount("/chatgpt", app=plugin))

    async def protected_resource(request):
        return JSONResponse({"resource": plugin_resource, "authorization_servers": [os.getenv("NATIV_API_URL", DEFAULT_API_URL).rstrip("/")],
                             "scopes_supported": [SCOPE], "bearer_methods_supported": ["header"],
                             "resource_name": "Nativ", "resource_documentation": "https://www.usenativ.com/integrations/mcp/"})

    async def domain_challenge(request):
        challenge = os.getenv("NATIV_OPENAI_DOMAIN_CHALLENGE", "")
        return PlainTextResponse(challenge, status_code=200 if challenge else 404)

    for path in ("/.well-known/oauth-protected-resource", "/.well-known/oauth-protected-resource/chatgpt/mcp"):
        app.routes.insert(0, Route(path, protected_resource))
    app.routes.insert(0, Route("/.well-known/openai-apps-challenge", domain_challenge))
    claude = None
    if sign_in.enabled():
        claude_resource = public_url.removesuffix("/mcp").rstrip("/") + sign_in.CLAUDE_PATH
        claude = sign_in.create_claude_server().streamable_http_app(stateless_http=True, transport_security=security)
        claude.add_middleware(PluginAuthentication, client=api_client, resource=claude_resource, artifact_store=artifact_store)
        app.routes.append(Mount("/claude", app=claude))

        def describe(resource):
            async def endpoint(request):
                return JSONResponse(sign_in.protected_resource(resource), headers={"Access-Control-Allow-Origin": "*", "Cache-Control": "public, max-age=300"})
            return endpoint

        for resource in (public_url, public_url.removesuffix("/mcp") + sign_in.CONNECT_PATH, claude_resource):
            app.routes.insert(0, Route(sign_in.metadata_path(resource), describe(resource)))
    from nativ_mcp.discovery import create_discovery_app
    discovery = create_discovery_app(mcp, security)
    original_lifespan = app.router.lifespan_context

    @asynccontextmanager
    async def lifespan(application):
        async with api_client, original_lifespan(application), plugin.router.lifespan_context(plugin), discovery.router.lifespan_context(discovery):
            if claude is None:
                yield
            else:
                async with claude.router.lifespan_context(claude):
                    yield

    app.router.lifespan_context = lifespan

    async def health(request: Request):
        return JSONResponse({"status": "ok", "transport": "streamable-http"})

    async def openapi(request: Request):
        return FileResponse(Path(__file__).with_name("rest-openapi.json"), media_type="application/json")

    app.routes.insert(0, Route("/health", health))
    app.routes.insert(0, Route("/openapi.json", openapi))
    # New routes reuse the existing tools without changing the MCP wire
    # protocol or the REST API schema already shared with customers.
    app.routes[:0] = json_routes(mcp, public_url.removesuffix("/mcp").rstrip("/"))
    app.routes[:0] = public_routes(public_url, sign_in=sign_in.enabled())
    app.add_middleware(APIKeyMiddleware, client=api_client, artifact_store=artifact_store, security=security, discovery_app=discovery,
                       sign_in_resource=public_url if sign_in.enabled() else "")
    if origins:
        app.add_middleware(
            CORSMiddleware, allow_origins=origins, allow_methods=["GET", "POST", "DELETE"],
            allow_headers=["Content-Type", "X-API-Key", "X-Nativ-Toolsets", "Authorization", "Mcp-Protocol-Version", "Mcp-Session-Id", "Mcp-Method", "Mcp-Name"],
            expose_headers=["Mcp-Session-Id"],
        )
    return app


def production_app():
    from nativ_mcp.artifacts import GCSArtifactStore

    bucket = os.environ.get("NATIV_MCP_OUTPUT_BUCKET")
    account = os.environ.get("NATIV_MCP_SIGNING_ACCOUNT")
    if not bucket or not account:
        raise RuntimeError("Hosted MCP requires NATIV_MCP_OUTPUT_BUCKET and NATIV_MCP_SIGNING_ACCOUNT.")
    return create_app(artifact_store=GCSArtifactStore(bucket, account))


def main():
    import uvicorn

    uvicorn.run("nativ_mcp.hosted:production_app", factory=True, host="0.0.0.0", port=int(os.getenv("PORT", "8080")))
