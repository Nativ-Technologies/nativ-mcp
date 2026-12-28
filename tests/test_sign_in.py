"""Signing in from Claude and other AI apps. Off by default, and separate from ChatGPT."""
import asyncio
import json
import os
import re
import unittest
from unittest.mock import AsyncMock, patch

import httpx

from nativ_mcp import sign_in
from nativ_mcp.catalog import TOOLS
from nativ_mcp.hosted import create_app
from nativ_mcp.runtime import hosted_request
from nativ_mcp.server import _get_client

FULL = "https://mcp.usenativ.com/mcp"
CONNECT = "https://mcp.usenativ.com/connect/mcp"
CLAUDE = "https://mcp.usenativ.com/claude/mcp"
PLUGIN = "https://mcp.usenativ.com/chatgpt/mcp"


class Hosted:
    """A running hosted app with a stand-in for the Nativ API's token check."""

    def __init__(self, **environment):
        self.environment = {"NATIV_MCP_PUBLIC_URL": FULL, **environment}
        self.tokens = {"nat_full": FULL, "nat_connect": CONNECT, "nat_claude": CLAUDE, "nat_plugin": PLUGIN}
        self.calls = []

    async def api(self, request):
        self.calls.append((request.url.path, dict(request.headers)))
        if request.url.path == "/oauth/mcp-token":
            token = request.headers["Authorization"].removeprefix("Bearer ")
            if token == "nat_outage":
                return httpx.Response(500)
            resource = request.url.params["resource"]
            if self.tokens.get(token) == resource:
                return httpx.Response(200, json={"active": True, "resource": resource, "scope": "nativ:localize", "user_id": "42"})
            return httpx.Response(401, json={"active": False})
        return httpx.Response(200 if request.headers.get("X-API-Key") == "nativ_alice" else 401, json={})

    async def __aenter__(self):
        with patch.dict(os.environ, self.environment):
            self.app = create_app(artifact_store=None, api_transport=httpx.MockTransport(self.api))
        ready, self.stop = asyncio.Event(), asyncio.Event()

        async def lifespan():
            async with self.app.router.lifespan_context(self.app):
                ready.set()
                await self.stop.wait()

        self.task = asyncio.create_task(lifespan())
        await ready.wait()
        self.http = httpx.AsyncClient(transport=httpx.ASGITransport(app=self.app), base_url="https://mcp.usenativ.com")
        return self

    async def __aexit__(self, *error):
        await self.http.aclose()
        self.stop.set()
        await self.task

    async def rpc(self, path, method, params=None, **headers):
        response = await self.http.post(path, headers={"Accept": "application/json, text/event-stream", "MCP-Protocol-Version": "2025-11-25", **headers},
                                        json={"jsonrpc": "2.0", "id": 1, "method": method, "params": params or {}})
        if response.headers.get("content-type", "").startswith("text/event-stream"):
            body = next(json.loads(line[6:]) for line in response.text.splitlines() if line.startswith("data: ") and '"id"' in line)
            return httpx.Response(response.status_code, json=body, request=response.request)
        return response


def bearer(token):
    return {"Authorization": f"Bearer {token}"}


class SignInTests(unittest.IsolatedAsyncioTestCase):
    async def test_everything_is_off_until_it_is_switched_on(self):
        async with Hosted() as hosted:
            self.assertIn((await hosted.http.get("/.well-known/oauth-protected-resource/mcp")).status_code, (401, 404))
            for path, token in (("/claude/mcp", "nat_claude"), ("/connect/mcp", "nat_connect")):
                self.assertIn((await hosted.rpc(path, "tools/list", **bearer(token))).status_code, (401, 404))
                self.assertIn((await hosted.http.get(f"/.well-known/oauth-protected-resource{path}")).status_code, (401, 404))
            refused = await hosted.rpc("/mcp", "tools/list", **bearer("nat_full"))
            self.assertEqual(refused.status_code, 401)
            self.assertNotIn("www-authenticate", refused.headers)
            self.assertFalse([path for path, _ in hosted.calls if path == "/oauth/mcp-token"])
            self.assertTrue((await hosted.http.get("/mcp/server-card")).json()["remotes"][0]["headers"][0]["isRequired"])

    async def test_each_address_says_where_to_sign_in(self):
        async with Hosted(NATIV_MCP_SIGN_IN="1") as hosted:
            for resource, path in ((FULL, "/mcp"), (CONNECT, "/connect/mcp"), (CLAUDE, "/claude/mcp")):
                refused = await hosted.rpc(path, "tools/call", {"name": "get_languages", "arguments": {}})
                self.assertEqual(refused.status_code, 401)
                where = refused.headers["www-authenticate"].split('resource_metadata="')[1].split('"')[0]
                self.assertEqual(where, f"https://mcp.usenativ.com/.well-known/oauth-protected-resource{path}")
                self.assertRegex(refused.json()["error"], "Sign in to Nativ|Connect your Nativ account")
                document = (await hosted.http.get(where, headers={"Origin": "https://claude.ai"})).json()
                self.assertEqual(document["resource"], resource)
                self.assertEqual(document["authorization_servers"], ["https://api.usenativ.com/oauth/mcp"])
            # ChatGPT's own documents are untouched.
            for path in ("/.well-known/oauth-protected-resource", "/.well-known/oauth-protected-resource/chatgpt/mcp"):
                document = (await hosted.http.get(path)).json()
                self.assertEqual((document["resource"], document["authorization_servers"]), (PLUGIN, ["https://api.usenativ.com"]))
            # Without a key or a sign-in, people can still look around.
            self.assertEqual((await hosted.rpc("/mcp", "tools/list")).status_code, 200)

    async def test_a_sign_in_works_on_its_own_address_only(self):
        async with Hosted(NATIV_MCP_SIGN_IN="1") as hosted:
            for path, token, expected in (
                ("/mcp", "nat_full", 200), ("/connect/mcp", "nat_connect", 200), ("/claude/mcp", "nat_claude", 200), ("/chatgpt/mcp", "nat_plugin", 200),
                ("/connect/mcp", "nat_full", 401), ("/mcp", "nat_connect", 401), ("/connect/mcp", "nat_claude", 401), ("/connect/mcp", "nat_outage", 503),
                ("/mcp", "nat_claude", 401), ("/mcp", "nat_plugin", 401), ("/claude/mcp", "nat_full", 401), ("/claude/mcp", "nat_plugin", 401),
                ("/chatgpt/mcp", "nat_claude", 401), ("/mcp", "nat_unknown", 401), ("/mcp", "nat_" + "x" * 600, 401), ("/mcp", "nat_outage", 503),
            ):
                with self.subTest(path=path, token=token[:12]):
                    self.assertEqual((await hosted.rpc(path, "tools/list", **bearer(token))).status_code, expected)
            expired = await hosted.rpc("/mcp", "tools/list", **bearer("nat_unknown"))
            self.assertIn('error="invalid_token"', expired.headers["www-authenticate"])
            # A sign-in is not an API key: other headers and the JSON API refuse it.
            self.assertEqual((await hosted.rpc("/mcp", "tools/list", **{"X-API-Key": "nat_full"})).status_code, 401)
            self.assertEqual((await hosted.http.post("/tools/get_languages", headers=bearer("nat_full"), json={})).status_code, 401)
            self.assertEqual((await hosted.rpc("/claude/mcp", "tools/list", **{"X-API-Key": "nativ_alice"})).status_code, 401)
            self.assertEqual((await hosted.rpc("/mcp", "tools/list", **{"X-API-Key": "nativ_alice"})).status_code, 200)

    async def test_connect_asks_for_the_sign_in_before_anything_else(self):
        """Many apps look for a 401 when they connect, and never offer a sign-in without one."""
        started = {"protocolVersion": "2025-11-25", "capabilities": {}, "clientInfo": {"name": "t", "version": "1"}}
        async with Hosted(NATIV_MCP_SIGN_IN="1") as hosted:
            for method, params in (("initialize", started), ("tools/list", {}), ("ping", {})):
                refused = await hosted.rpc("/connect/mcp", method, params)
                self.assertEqual(refused.status_code, 401, method)
                self.assertIn("/.well-known/oauth-protected-resource/connect/mcp", refused.headers["www-authenticate"])
                self.assertEqual((await hosted.rpc("/mcp", method, params)).status_code, 200, method)
            for headers in (bearer("nat_connect"), {"X-API-Key": "nativ_alice"}):
                answer = (await hosted.rpc("/connect/mcp", "initialize", started, **headers)).json()["result"]
                self.assertEqual(answer["serverInfo"]["name"], "nativ")
                tools = (await hosted.rpc("/connect/mcp", "tools/list", **headers)).json()["result"]["tools"]
                self.assertEqual([tool["name"] for tool in tools], [tool["name"] for tool in (await hosted.rpc("/mcp", "tools/list")).json()["result"]["tools"]])
            few = (await hosted.rpc("/connect/mcp?toolsets=text", "tools/list", **bearer("nat_connect"))).json()["result"]["tools"]
            self.assertLess(len(few), len(tools))

    async def test_signed_in_apps_cannot_hold_a_place_by_waiting_for_messages(self):
        async with Hosted(NATIV_MCP_SIGN_IN="1") as hosted:
            for path, token in (("/mcp", "nat_full"), ("/connect/mcp", "nat_connect"), ("/claude/mcp", "nat_claude"), ("/chatgpt/mcp", "nat_plugin")):
                waiting = await asyncio.wait_for(hosted.http.get(path, headers={"Accept": "text/event-stream", **bearer(token)}), timeout=3)
                self.assertEqual((path, waiting.status_code, waiting.headers["Allow"]), (path, 405, "POST"))
                self.assertEqual((await hosted.http.get(path, headers={"Accept": "text/event-stream"})).status_code, 401)

    async def test_an_empty_key_does_not_get_in_the_way_of_signing_in(self):
        """An app that treats the key as optional can send its header with no value."""
        async with Hosted(NATIV_MCP_SIGN_IN="1") as hosted:
            for empty in ("", "  "):
                with self.subTest(empty=empty):
                    self.assertEqual((await hosted.rpc("/mcp", "tools/list", **{"X-API-Key": empty})).status_code, 200)
                    refused = await hosted.rpc("/mcp", "tools/call", {"name": "get_languages", "arguments": {}}, **{"X-API-Key": empty})
                    self.assertEqual(refused.status_code, 401)
                    self.assertIn("resource_metadata=", refused.headers["www-authenticate"])
                    self.assertEqual((await hosted.rpc("/mcp", "tools/list", **{"X-API-Key": empty}, **bearer("nat_full"))).status_code, 200)
            # Two real credentials are still refused.
            self.assertEqual((await hosted.rpc("/mcp", "tools/list", **{"X-API-Key": "nativ_alice"}, **bearer("nat_full"))).status_code, 400)

    async def test_tools_run_as_the_person_who_signed_in(self):
        seen = []

        async def languages(client):
            seen.append((client.headers.get("Authorization"), client.headers.get("X-API-Key"), hosted_request.get().identity))
            return {"languages": []}

        async with Hosted(NATIV_MCP_SIGN_IN="1") as hosted:
            with patch("nativ_mcp.client.NativClient.get_languages", languages):
                for path, token in (("/mcp", "nat_full"), ("/connect/mcp", "nat_connect"), ("/claude/mcp", "nat_claude")):
                    self.assertEqual((await hosted.rpc(path, "tools/call", {"name": "get_languages", "arguments": {}}, **bearer(token))).status_code, 200)
        self.assertEqual(seen, [(f"Bearer {token}", None, "42") for token in ("nat_full", "nat_connect", "nat_claude")])
        self.assertIsNone(hosted_request.get())

    async def test_claude_connection_offers_only_what_its_directory_allows(self):
        async with Hosted(NATIV_MCP_SIGN_IN="1") as hosted:
            tools = (await hosted.rpc("/claude/mcp", "tools/list", **bearer("nat_claude"))).json()["result"]["tools"]
            self.assertEqual([tool["name"] for tool in tools], list(sign_in.CLAUDE_TOOLS))
            for tool in tools:
                self.assertTrue(tool["title"])
                self.assertEqual(tool["annotations"]["title"], tool["title"])
                self.assertIn("destructiveHint", tool["annotations"])
                self.assertFalse([name for name in set(TOOLS) - set(sign_in.CLAUDE_TOOLS) if name in json.dumps(tool)], tool["name"])
                self.assertLessEqual(len(tool["name"]), 64)
                # Each description covers its own tool. The instructions say how tools work together.
                self.assertFalse([name for name in TOOLS if "_" in name and name in tool["description"]], tool["name"])
                self.assertNotIn("use translate", tool["description"])
            for name in ("localize_image", "synthesize_audio", "clone_voice", "preview_voice", "localize_video_dialogue", "delete_style_guide"):
                answer = (await hosted.rpc("/claude/mcp", "tools/call", {"name": name, "arguments": {}}, **bearer("nat_claude"))).json()
                self.assertTrue(answer.get("error") or answer["result"]["isError"], name)
            started = (await hosted.rpc("/claude/mcp", "initialize", {"protocolVersion": "2025-11-25", "capabilities": {}, "clientInfo": {"name": "t", "version": "1"}}, **bearer("nat_claude"))).json()
            instructions = started["result"]["instructions"]
            catalogue = {tool.name: tool.description for tool in sign_in.build_tools(sign_in.CLAUDE_TOOLS)}
            for name, changes in sign_in.CLAUDE_WORDING.items():
                for catalogue_wording, _ in changes:
                    self.assertIn(catalogue_wording, catalogue[name])
        self.assertLess(len(instructions), 2048)
        hidden = set(TOOLS) - set(sign_in.CLAUDE_TOOLS)
        self.assertFalse([name for name in hidden if name in instructions])

    async def test_card_and_landing_page_mention_sign_in_once_it_works(self):
        async with Hosted(NATIV_MCP_SIGN_IN="true") as hosted:
            self.assertFalse((await hosted.http.get("/mcp/server-card")).json()["remotes"][0]["headers"][0]["isRequired"])
            self.assertIn("Sign in from your AI app", (await hosted.http.get("/")).text)

    async def test_only_the_app_directories_hide_where_to_get_credits(self):
        from nativ_mcp.client import NativClient
        from nativ_mcp.errors import out_of_credits

        async def refuse(*args, **kwargs):
            raise out_of_credits(httpx.Response(402, json={"detail": "Insufficient credits. Available: 20, Required: 300. Get more: https://dashboard.usenativ.com/credits"}))

        text = {"text": "Hello", "target_language": "French", "target_language_code": "fr"}
        async with Hosted(NATIV_MCP_SIGN_IN="true") as hosted:
            with patch.object(NativClient, "_request", refuse):
                for path, headers, tool, shown in (("/mcp", {"X-API-Key": "nativ_alice"}, "translate", True), ("/mcp", bearer("nat_full"), "translate", True), ("/connect/mcp", bearer("nat_connect"), "translate", True),
                                                   ("/claude/mcp", bearer("nat_claude"), "translate", False), ("/chatgpt/mcp", bearer("nat_plugin"), "localize_text", False)):
                    with self.subTest(path=path, headers=list(headers)):
                        result = (await hosted.rpc(path, "tools/call", {"name": tool, "arguments": text}, **headers)).json()["result"]
                        self.assertTrue(result["isError"])
                        message = result["content"][0]["text"]
                        self.assertIn("Insufficient Nativ credits for this request", message)
                        self.assertEqual("it needs 300, and the workspace has 20 left" in message, shown, message)
                        self.assertEqual(re.findall(r"https?://\S+[^\s.,]", message), ["https://dashboard.usenativ.com/credits"] if shown else [], message)

    def test_a_local_server_uses_the_key(self):
        with patch.dict(os.environ, {"NATIV_API_KEY": "nativ_local"}):
            self.assertEqual(_get_client().headers["X-API-Key"], "nativ_local")


if __name__ == "__main__":
    unittest.main()
