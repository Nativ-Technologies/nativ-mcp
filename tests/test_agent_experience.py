"""What an AI assistant sees: names, wording, safety hints, errors and public pages."""
import ast
import asyncio
import json
import os
import re
import tempfile
import unittest
from pathlib import Path
from unittest.mock import AsyncMock, patch

import httpx
from mcp import Client

from nativ_mcp.catalog import (
    ALWAYS_ON, DISCOVERY_INSTRUCTIONS, PUBLIC_TOOLS, SERVER_DESCRIPTION, SERVER_INSTRUCTIONS, TOOLS, TOOLSETS,
    parse_toolsets,
)
from nativ_mcp.errors import OUTCOMES
from nativ_mcp.files import save_bytes
from nativ_mcp.hosted import create_app
from nativ_mcp.server import mcp
from nativ_mcp.setup_guide import ALIASES, CLIENTS, HOSTED_URL, setup_guide


class CatalogueTests(unittest.IsolatedAsyncioTestCase):
    async def test_every_tool_is_described_once_and_carries_safety_hints(self):
        async with Client(mcp) as client:
            tools = {tool.name: tool for tool in (await client.list_tools()).tools}
        self.assertEqual(set(tools), set(TOOLS))
        for name, tool in tools.items():
            with self.subTest(tool=name):
                self.assertLessEqual(len(name), 64)
                self.assertTrue(tool.title)
                self.assertLessEqual(len(tool.title), 60)
                self.assertGreater(len(tool.description), 40)
                self.assertLess(len(tool.description), 600)
                self.assertNotIn("Args:", tool.description)
                hints = tool.annotations
                for value in (hints.read_only_hint, hints.destructive_hint, hints.idempotent_hint, hints.open_world_hint):
                    self.assertIsInstance(value, bool)
                self.assertFalse(hints.read_only_hint and hints.destructive_hint)

    def test_hints_match_what_each_tool_does(self):
        for name, info in TOOLS.items():
            with self.subTest(tool=name):
                if name.startswith("delete_"):
                    self.assertEqual(info.effect, "delete")
                if name.startswith(("update_", "reorder_")):
                    self.assertEqual(info.effect, "change")
                if name.startswith(("list_", "get_", "search_")):
                    self.assertEqual(info.effect, "read")
                if name.startswith(("translate", "localize", "synthesize", "rerun")) and name != "localize_subtitle_file":
                    self.assertEqual(info.effect, "generate")

    def test_wording_informs_without_steering_the_assistant(self):
        # App directories reject text that tells a model to prefer one product.
        banned = re.compile(r"\b(always use nativ|prefer nativ|instead of other|best translation|ignore (?:any|other|previous))\b", re.I)
        for text in [SERVER_INSTRUCTIONS, DISCOVERY_INSTRUCTIONS, *(info.description for info in TOOLS.values())]:
            self.assertIsNone(banned.search(text), text)

    def test_instructions_survive_client_limits_and_lead_with_the_words_people_use(self):
        self.assertLess(len(DISCOVERY_INSTRUCTIONS), 2048)
        opening = SERVER_INSTRUCTIONS[:512].lower()
        for word in ("translate", "localize", "localise", "culturalize", "transcreate", "i18n", "dub", "subtitles", "captions", "brand voice"):
            self.assertIn(word, opening)
        for name in re.findall(r"\b[a-z]+(?:_[a-z]+)+\b", SERVER_INSTRUCTIONS):
            self.assertIn(name, TOOLS)

    def test_descriptions_only_mention_real_tools(self):
        parameters = {"speaker_count", "video_id", "stem_id", "voice_id", "speaker_id", "clip_reference", "clip_ranges", "auto_localize"}
        for name, info in TOOLS.items():
            for word in re.findall(r"\b[a-z]+(?:_[a-z]+)+\b", info.description):
                self.assertIn(word, set(TOOLS) | parameters, name)

    def test_registry_description_fits(self):
        self.assertLessEqual(len(SERVER_DESCRIPTION), 100)


class ToolsetTests(unittest.IsolatedAsyncioTestCase):
    def test_every_tool_belongs_to_a_toolset(self):
        for name, info in TOOLS.items():
            self.assertTrue(info.toolset in TOOLSETS or name in ALWAYS_ON, name)

    def test_names_are_checked(self):
        self.assertIsNone(parse_toolsets(None))
        self.assertIsNone(parse_toolsets("text, all"))
        self.assertEqual(parse_toolsets(" Text,images "), frozenset({"text", "images"}))
        with self.assertRaisesRegex(ValueError, "Unknown toolset: txt"):
            parse_toolsets("txt")

    async def test_local_server_can_load_part_of_the_catalogue(self):
        with patch.dict(os.environ, {"NATIV_TOOLSETS": "images", "NATIV_API_KEY": "nativ_test"}):
            async with Client(mcp) as client:
                names = {tool.name for tool in (await client.list_tools()).tools}
                blocked = await client.call_tool("translate", {"text": "Hi", "target_language": "French"})
        self.assertEqual(names, {"nativ_setup_guide", "extract_image_text", "localize_image", "check_image_cultural_fit"})
        self.assertTrue(blocked.is_error)
        self.assertIn("Add 'text'", blocked.content[0].text)


class ErrorTests(unittest.IsolatedAsyncioTestCase):
    async def call(self, name, arguments, status=200, body=None, headers=None, error=None):
        def answer(request):
            if error:
                raise error
            return httpx.Response(status, json={} if body is None else body, headers=headers or {})

        real = httpx.AsyncClient
        with patch.dict(os.environ, {"NATIV_API_KEY": "nativ_test"}), patch(
            "nativ_mcp.client.httpx.AsyncClient", side_effect=lambda **kwargs: real(transport=httpx.MockTransport(answer), **kwargs),
        ):
            async with Client(mcp) as client:
                result = await client.call_tool(name, arguments)
        self.assertTrue(result.is_error, result)
        return result.content[0].text

    async def test_each_failure_says_what_to_do_next(self):
        text = {"text": "Hello", "target_language": "French"}
        for status, expected in (
            (401, "Create a new key at https://dashboard.usenativ.com"), (402, "Top up at https://dashboard.usenativ.com/credits, where plans start at $10"),
            (403, "workspace admin"), (404, "list tool"), (413, "too large"), (415, "file type"),
            (422, "could not accept"), (429, "Try again in a minute"), (500, "check usage"), (503, "Try once more"),
        ):
            with self.subTest(status=status):
                self.assertIn(expected, await self.call("translate", text, status))
        self.assertIn("in 7 seconds", await self.call("translate", text, 429, headers={"Retry-After": "7"}))
        self.assertIn("did not answer in time", await self.call("translate", text, error=httpx.ReadTimeout("slow")))
        self.assertIn("Could not reach Nativ", await self.call("translate", text, error=httpx.ConnectError("down")))

    async def test_api_explanations_are_shown_without_values_links_or_keys(self):
        text = {"text": "Hello", "target_language": "French"}
        message = await self.call("translate", text, 422, {"detail": [
            {"loc": ["body", "formality"], "msg": "Input should be 'neutral'", "input": "private customer copy"},
        ]})
        self.assertIn("formality: Input should be 'neutral'", message)
        self.assertNotIn("private customer copy", message)
        message = await self.call("translate", text, 400, {"detail": "Bad file https://cdn.example/x?sig=secret for nativ_abcdef123456 " + "x" * 900})
        self.assertNotIn("secret", message)
        self.assertNotIn("nativ_abcdef123456", message)
        self.assertLess(len(message), 500)
        for body in ([], {"detail": {"nested": 1}}, {"detail": [3]}, "text"):
            self.assertIn("HTTP 400", await self.call("translate", text, 400, body))
        # A server fault never repeats what the backend printed.
        self.assertNotIn("Traceback", await self.call("translate", text, 500, {"detail": "Traceback in customer.py"}))

    async def test_wrong_arguments_name_the_field_in_one_line(self):
        message = await self.call("translate", {"text": "Hello"})
        self.assertIn("target_language: Field required", message)
        self.assertNotIn("pydantic", message)
        self.assertNotIn("\n", message)

    async def test_mistakes_are_errors_not_successful_answers(self):
        for name, arguments, expected in (
            ("localize_image", {"image_path": "x.png", "replacements": "nope", "target_language_code": "fr"}, "JSON array"),
            ("localize_image", {"image_path": "x.png", "replacements": "[]", "target_language_code": "fr"}, "non-empty"),
            ("synthesize_audio", {"language": "French", "language_code": "fr", "voice_id": "v", "segments": "{"}, "JSON array"),
            ("localize_subtitles", {"target_language_codes": "fr"}, "subtitle_path"),
            ("localize_subtitles", {"target_language_codes": " ,", "subtitle_path": "a.srt"}, "target language code"),
            ("extract_image_text", {"image_path": "/missing/file.png"}, "full path"),
        ):
            with self.subTest(tool=name, expected=expected):
                self.assertIn(expected, await self.call(name, arguments))

    async def test_unexpected_faults_stay_private(self):
        with patch("nativ_mcp.client.NativClient.get_languages", AsyncMock(side_effect=KeyError("private detail"))):
            message = await self.call("get_languages", {})
        self.assertNotIn("private detail", message)
        self.assertIn("fault on Nativ's side", message)

    async def test_missing_key_points_to_the_right_page(self):
        with patch.dict(os.environ):
            os.environ.pop("NATIV_API_KEY", None)
            async with Client(mcp) as client:
                result = await client.call_tool("get_languages", {})
                guide = await client.call_tool("nativ_setup_guide", {"client": "Claude Code"})
        self.assertTrue(result.is_error)
        self.assertIn("settings?tab=api-keys", result.content[0].text)
        self.assertFalse(guide.is_error)
        self.assertIn("claude mcp add", guide.content[0].text)

    async def test_a_paid_result_is_kept_when_the_folder_is_read_only(self):
        with tempfile.TemporaryDirectory() as home:
            (Path(home) / "Downloads").mkdir()
            blocked = Path(home) / "not-a-folder"
            blocked.write_bytes(b"")
            with patch("nativ_mcp.files.Path.home", return_value=Path(home)):
                first = await save_bytes(b"audio", str(blocked / "dubbed.wav"))
                second = await save_bytes(b"again", str(blocked / "dubbed.wav"))
            self.assertEqual(Path(first).read_bytes(), b"audio")
            self.assertEqual(Path(second).name, "dubbed-1.wav")
            self.assertEqual(Path(first).parent, Path(home) / "Downloads")


class BatchFormatTests(unittest.IsolatedAsyncioTestCase):
    async def test_text_is_unchanged_and_json_is_opt_in(self):
        answer = {"translated_text": '["S\'inscrire", "Ligne 1\\nLigne 2"]', "segment_details": [{"tm_match": {"score": 100}}, {}]}
        with patch.dict(os.environ, {"NATIV_API_KEY": "nativ_test"}), patch(
            "nativ_mcp.client.NativClient._request", AsyncMock(return_value=answer),
        ):
            async with Client(mcp) as client:
                arguments = {"texts": ["Sign up", "Line 1\nLine 2"], "target_language": "French"}
                text = (await client.call_tool("translate_batch", arguments)).content[0].text
                data = json.loads((await client.call_tool("translate_batch", {**arguments, "output_format": "json"})).content[0].text)
        self.assertEqual(text, '**Batch translation to French** (2 items):\n1. "Sign up" → "S\'inscrire" (TM 100%)\n2. "Line 1\nLine 2" → "Ligne 1\nLigne 2"')
        self.assertEqual(data["translations"], [
            {"source": "Sign up", "translation": "S'inscrire", "tm_score": 100},
            {"source": "Line 1\nLine 2", "translation": "Ligne 1\nLigne 2", "tm_score": 0},
        ])

    async def test_a_limit_and_a_glossary_apply_to_every_text_and_long_results_are_marked(self):
        answer = {"translated_text": '["Jetzt sparen", "Kostenloser Versand ab heute"]'}
        with patch.dict(os.environ, {"NATIV_API_KEY": "nativ_test"}), patch(
            "nativ_mcp.client.NativClient._request", AsyncMock(return_value=answer),
        ) as upstream:
            async with Client(mcp) as client:
                arguments = {"texts": ["Save now", "Free delivery from today"], "target_language": "German",
                             "max_characters": 20, "glossary": "term,translation\ndelivery,Versand"}
                text = (await client.call_tool("translate_batch", arguments)).content[0].text
                data = json.loads((await client.call_tool("translate_batch", {**arguments, "output_format": "json"})).content[0].text)
        body = upstream.call_args.kwargs["json_body"]
        self.assertEqual((body["max_characters"], body["glossary"]), (20, "term,translation\ndelivery,Versand"))
        self.assertIn('1. "Save now" → "Jetzt sparen"\n', text)
        self.assertIn('"Kostenloser Versand ab heute" (too long: 28 characters)', text)
        self.assertIn("Over the limit of 20 characters: 2.", text)
        self.assertEqual([(item["characters"], item["over_limit"]) for item in data["translations"]], [(12, False), (28, True)])

    async def test_one_translation_over_its_limit_says_so(self):
        for limit, warned in ((20, True), (28, False), (0, False)):
            with self.subTest(limit=limit), patch.dict(os.environ, {"NATIV_API_KEY": "nativ_test"}), patch(
                "nativ_mcp.client.NativClient._request", AsyncMock(return_value={"translated_text": "Kostenloser Versand ab heute"}),
            ):
                async with Client(mcp) as client:
                    text = (await client.call_tool("translate", {"text": "Free delivery", "target_language": "German", "max_characters": limit})).content[0].text
                self.assertEqual("Over the limit" in text, warned)


class ShortAnswerTests(unittest.IsolatedAsyncioTestCase):
    """Whatever a tool returns, the user's assistant has to read."""

    async def call(self, name, arguments, answer):
        with patch.dict(os.environ, {"NATIV_API_KEY": "nativ_test"}), patch(
            "nativ_mcp.client.NativClient._request", AsyncMock(return_value=answer),
        ):
            async with Client(mcp) as client:
                return (await client.call_tool(name, arguments)).content[0].text

    async def test_the_brand_voice_is_sent_once(self):
        voice = "Speak plainly (always).\n\n--- Rules ---\nKeep {text} as it is."
        guide = "\n\n--- Length ---\nKeep it short."
        for stored in (voice, voice + "\n", "\n" + voice):
            with self.subTest(stored=stored):
                answer = {"base_prompt": voice, "style_guides_count": 2, "has_content": True,
                          "combined_prompt": f"{voice}\n\n--- Master Prompt ---\n{stored}{guide}"}
                result = json.loads(await self.call("get_combined_prompt", {}, answer))
                self.assertEqual(result, {"style_guides_count": 1, "has_content": True, "combined_prompt": voice + guide})

    async def test_other_guidance_is_left_alone(self):
        for answer in (
            {"base_prompt": None, "style_guides_count": 0, "combined_prompt": None, "has_content": False},
            {"base_prompt": None, "style_guides_count": 1, "combined_prompt": "\n\n--- Length ---\nShort.", "has_content": True},
            {"base_prompt": "Be kind.", "style_guides_count": 1, "combined_prompt": "Be kind.\n\n--- Tone ---\nBe kind. Be brief.", "has_content": True},
        ):
            with self.subTest(answer=answer):
                result = json.loads(await self.call("get_combined_prompt", {}, answer))
                self.assertEqual((result["combined_prompt"], result["style_guides_count"]), (answer["combined_prompt"], answer["style_guides_count"]))

    async def test_unrelated_texts_are_not_shown_as_matches(self):
        def match(score, text):
            return {"score": score, "match_type": "partial", "source_text": text, "target_text": text, "information_source": "manual"}
        answer = {"matches": [match(100, "Add to cart"), match(41.6, "Go to cart"), match(0.4, "Hello"), match(0, "Bye")]}
        text = await self.call("search_translation_memory", {"query": "Add to cart"}, answer)
        self.assertIn("(2 matches)", text)
        self.assertNotIn("Hello", text)
        self.assertNotIn("Bye", text)
        self.assertIn("No translation memory matches", await self.call("search_translation_memory", {"query": "x"}, {"matches": [match(0, "Bye")]}))


class PromptTests(unittest.IsolatedAsyncioTestCase):
    async def test_prompts_only_name_real_tools_and_fields(self):
        async with Client(mcp) as client:
            tools = (await client.list_tools()).tools
            known = {"over_limit"} | {tool.name for tool in tools}
            for tool in tools:
                known |= set(tool.input_schema.get("properties", {}))
            prompts = (await client.list_prompts()).prompts
            self.assertEqual({prompt.name for prompt in prompts}, {"localize_content", "localize_ad", "review_translation", "batch_localize_strings"})
            for prompt in prompts:
                filled = {argument.name: "10" for argument in prompt.arguments}
                text = (await client.get_prompt(prompt.name, filled)).messages[0].content.text
                self.assertLessEqual(set(re.findall(r"`([a-z_]+)`", text)), known, prompt.name)
                for argument in prompt.arguments:
                    self.assertTrue(argument.description, (prompt.name, argument.name))

    async def test_an_ad_prompt_only_has_the_steps_it_needs(self):
        async with Client(mcp) as client:
            async def steps(**extra):
                result = await client.get_prompt("localize_ad", {"ad_copy": "Save now\nFree delivery", "countries": "Germany, Japan", **extra})
                return result.messages[0].content.text
            plain, full = await steps(), await steps(max_characters="30", image="https://example.com/ad.png")
        self.assertNotIn("image", plain.split("## Ad copy")[0])
        self.assertNotIn("max_characters", plain)
        self.assertIn("`max_characters` to 30", full)
        self.assertIn("https://example.com/ad.png", full)
        for text in (plain, full):
            numbers = [int(line.split(".")[0]) for line in text.splitlines() if re.match(r"\d+\. ", line)]
            self.assertEqual(numbers, list(range(1, len(numbers) + 1)))
            self.assertTrue(text.endswith("Save now\nFree delivery"))


class SetupGuideTests(unittest.TestCase):
    def test_guides_are_short_and_contain_no_real_key(self):
        for name in ["", *CLIENTS, *ALIASES, "VS Code", "Some New Client"]:
            text = setup_guide(name)
            self.assertLess(len(text), 4000, name)
            self.assertIn("https://dashboard.usenativ.com/settings?tab=api-keys", text)
            self.assertNotRegex(text, r"nativ_[A-Za-z0-9]{16,}")
        self.assertIn(".vscode/mcp.json", setup_guide("VS Code"))
        self.assertIn("general settings", setup_guide("Some New Client"))
        for name, field in (("Claude API", "authorization_token"), ("OpenAI Responses", '"authorization"')):
            code = re.search(r"```python\n(.*?)```", setup_guide(name), re.DOTALL).group(1)
            ast.parse(code)
            self.assertIn(f"{HOSTED_URL}?toolsets=text", code)
            self.assertIn(field, code)
            for tool in re.findall(r'"allowed_tools": \[(.*?)\]', code):
                self.assertLessEqual(set(ast.literal_eval(f"[{tool}]")), set(TOOLS))
        self.assertTrue(set(ALIASES.values()) <= set(CLIENTS))

    def test_renamed_apps_answer_to_both_names(self):
        """Cursor became Grok Build and Windsurf became Devin Desktop. People ask for either."""
        for old, new in (("Cursor", "Grok Build"), ("Windsurf", "Devin Desktop"), ("agy", "Google Antigravity"), ("gemini", "Gemini CLI")):
            self.assertEqual(setup_guide(old), setup_guide(new))
            self.assertNotIn("general settings", setup_guide(old))
            self.assertIn(f"## {new}", setup_guide(old))
        for name in CLIENTS:
            if name != "other":
                self.assertIn(name, setup_guide(), "The overview lists every app")

    def test_apps_on_the_web_get_the_address_that_asks_for_the_sign_in(self):
        """Such an app often shows no sign-in for /mcp, because that answers without one."""
        for name in ("Perplexity", "Le Chat", "Notion", "Linear", "Lovable", "Replit", "grok.com"):
            self.assertIn("`https://mcp.usenativ.com/connect/mcp`", setup_guide(name), name)
        self.assertIn("grok mcp add", setup_guide("Grok"))

    def test_json_examples_parse(self):
        for name, text in CLIENTS.items():
            for block in re.findall(r"```json\n(.*?)```", text, re.S):
                config = json.loads(block)
                self.assertTrue(config.get("mcpServers") or config.get("servers") or config.get("mcp"), name)


class PublicSurfaceTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.upstream = []

        async def authenticate(request):
            self.upstream.append(request)
            return httpx.Response(200 if request.headers.get("X-API-Key") == "nativ_alice" else 401, json={})

        with patch.dict(os.environ, {"NATIV_MCP_PUBLIC_URL": "https://mcp.usenativ.com/mcp"}):
            self.app = create_app(artifact_store=None, api_transport=httpx.MockTransport(authenticate))
        self.ready, self.stop = asyncio.Event(), asyncio.Event()

        async def lifespan():
            async with self.app.router.lifespan_context(self.app):
                self.ready.set()
                await self.stop.wait()

        self.task = asyncio.create_task(lifespan())
        await self.ready.wait()
        self.http = httpx.AsyncClient(transport=httpx.ASGITransport(app=self.app), base_url="https://mcp.usenativ.com")

    async def asyncTearDown(self):
        await self.http.aclose()
        self.stop.set()
        await self.task

    async def rpc(self, method, params=None, path="/mcp", **headers):
        return await self.http.post(path, headers={"Accept": "application/json, text/event-stream", **headers},
                                    json={"jsonrpc": "2.0", "id": 1, "method": method, "params": params or {}})

    async def test_public_pages_open_from_any_origin_without_a_key(self):
        types = {
            "/": "text/markdown", "/llms.txt": "text/plain", "/robots.txt": "text/plain",
            "/mcp/server-card": "application/mcp-server-card+json", "/.well-known/mcp/server-card.json": "application/mcp-server-card+json",
            "/.well-known/mcp.json": "application/mcp-server-card+json", "/.well-known/ai-catalog.json": "application/ai-catalog+json",
            "/.well-known/glama.json": "application/json",
        }
        for path, content_type in types.items():
            with self.subTest(path=path):
                response = await self.http.get(path, headers={"Origin": "https://scanner.example"})
                self.assertEqual(response.status_code, 200)
                self.assertTrue(response.headers["content-type"].startswith(content_type))
                self.assertEqual(response.headers["access-control-allow-origin"], "*")
                again = await self.http.get(path, headers={"If-None-Match": response.headers["etag"]})
                self.assertEqual(again.status_code, 304)
                self.assertEqual((await self.http.options(path)).status_code, 204)
        self.assertEqual(self.upstream, [])

    async def test_server_card_matches_the_registry_and_the_live_server(self):
        card = (await self.http.get("/mcp/server-card")).json()
        registry = json.loads((Path(__file__).parents[1] / "server.json").read_text())
        self.assertEqual(card["name"], registry["name"])
        self.assertEqual(card["remotes"][0]["url"], registry["remotes"][0]["url"])
        self.assertEqual(card["remotes"][0]["headers"][0]["name"], registry["remotes"][0]["headers"][0]["name"])
        self.assertLessEqual(len(card["description"]), 100)
        self.assertRegex(card["name"], r"^[a-zA-Z0-9.-]+/[a-zA-Z0-9._-]+$")
        live = (await self.rpc("initialize", {"protocolVersion": "2025-11-25", "capabilities": {}, "clientInfo": {"name": "t", "version": "1"}})).json()["result"]
        for field in ("title", "description", "version", "websiteUrl"):
            self.assertEqual(card[field], live["serverInfo"][field])
        catalogue = (await self.http.get("/.well-known/ai-catalog.json")).json()
        self.assertEqual(catalogue["entries"][0]["url"], "https://mcp.usenativ.com/mcp/server-card")

    async def test_setup_help_runs_without_a_key_and_nothing_else_does(self):
        response = await self.rpc("tools/call", {"name": "nativ_setup_guide", "arguments": {"client": "cursor"}})
        self.assertEqual(response.status_code, 200)
        self.assertIn(".cursor/mcp.json", response.json()["result"]["content"][0]["text"])
        wrong = (await self.rpc("tools/call", {"name": "nativ_setup_guide", "arguments": {"client": 5}})).json()
        self.assertTrue(wrong["result"]["isError"])
        for name in sorted(set(TOOLS) - PUBLIC_TOOLS):
            response = await self.rpc("tools/call", {"name": name, "arguments": {}})
            self.assertEqual(response.status_code, 401, name)
            self.assertIn("settings?tab=api-keys", response.json()["error"])
        for params in ({"name": ["nativ_setup_guide"]}, {"name": "nativ_setup_guide "}, {"name": None}, ["nativ_setup_guide"], None):
            response = await self.http.post("/mcp", headers={"Accept": "application/json, text/event-stream"},
                                            json={"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": params})
            self.assertEqual(response.status_code, 401, params)
        self.assertEqual(self.upstream, [])

    async def test_newest_protocol_can_discover_without_a_key(self):
        meta = {"_meta": {
            "io.modelcontextprotocol/protocolVersion": "2026-07-28",
            "io.modelcontextprotocol/clientInfo": {"name": "indexer", "version": "1"},
            "io.modelcontextprotocol/clientCapabilities": {},
        }}
        response = await self.rpc("server/discover", meta, **{"MCP-Protocol-Version": "2026-07-28", "Mcp-Method": "server/discover"})
        self.assertEqual(response.status_code, 200, response.text)
        result = response.json()["result"]
        self.assertIn("2026-07-28", result["supportedVersions"])
        self.assertIn("nativ_setup_guide", result["instructions"])

    async def test_toolsets_apply_per_request(self):
        full = (await self.rpc("tools/list")).json()["result"]["tools"]
        part = (await self.rpc("tools/list", path="/mcp?toolsets=text")).json()["result"]["tools"]
        header = (await self.rpc("tools/list", **{"X-Nativ-Toolsets": "text"})).json()["result"]["tools"]
        self.assertEqual(len(full), len(TOOLS))
        self.assertEqual(part, header)
        self.assertEqual({tool["name"] for tool in part}, {name for name, info in TOOLS.items() if info.toolset == "text"} | {"nativ_setup_guide"})
        response = await self.rpc("tools/list", path="/mcp?toolsets=nope")
        self.assertEqual(response.status_code, 400)
        self.assertIn("Choose from text", response.json()["error"])
        schema = (await self.http.get("/json-openapi.json?toolsets=images")).json()
        self.assertEqual(len(schema["paths"]), 4)

    async def test_json_adapter_reports_a_reason_code(self):
        for status, code, expected, retryable in (
            (402, "insufficient_credits", 402, False), (429, "rate_limited", 429, True),
            (500, "unavailable", 502, True), (422, "invalid_input", 422, False),
        ):
            with self.subTest(status=status):
                failure = httpx.HTTPStatusError("x", request=httpx.Request("GET", "https://api.usenativ.com"), response=httpx.Response(status, json={}))
                with patch("nativ_mcp.client.NativClient.get_languages", AsyncMock(side_effect=failure)):
                    response = await self.http.post("/tools/get_languages", headers={"X-API-Key": "nativ_alice"}, json={})
                self.assertEqual(response.status_code, expected)
                self.assertEqual((response.json()["code"], response.json()["retryable"]), (code, retryable))
                self.assertTrue(response.json()["error"])

    async def test_json_schema_explains_itself(self):
        schema = (await self.http.get("/json-openapi.json")).json()
        self.assertEqual({tag["name"] for tag in schema["tags"]}, {"setup", *TOOLSETS})
        for path, item in schema["paths"].items():
            operation = item["post"]
            info = TOOLS[operation["operationId"]]
            self.assertEqual(operation["summary"], info.title)
            self.assertEqual("x-openai-isConsequential" in operation, info.effect == "read", path)
        statuses = {str(status) for status, _ in OUTCOMES.values()}
        self.assertTrue(statuses <= set(schema["paths"]["/tools/translate"]["post"]["responses"]))
        from jsonschema import Draft202012Validator
        for item in schema["paths"].values():
            body = item["post"]["requestBody"]["content"]["application/json"]
            if "example" in body:
                Draft202012Validator(body["schema"]).validate(body["example"])


if __name__ == "__main__":
    unittest.main()
