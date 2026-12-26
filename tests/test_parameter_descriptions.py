"""Descriptions are additive: existing calls keep exactly the same contracts."""
import json
import unittest
from pathlib import Path
from mcp import Client
from nativ_mcp.server import mcp
from nativ_mcp.chatgpt import create_plugin_server
from nativ_mcp.json_api import openapi_schema


def without_descriptions(value):
    if isinstance(value, dict):
        return {k: without_descriptions(v) for k, v in value.items() if k != 'description'}
    if isinstance(value, list):
        return [without_descriptions(v) for v in value]
    return value


def assert_compatible(test, before, after):
    """Existing callers keep working: nothing removed, renamed, retyped or newly required."""
    before, after = without_descriptions(before), without_descriptions(after)
    test.assertEqual(before.get('output_schema'), after.get('output_schema'), before.get('name'))
    old, new = before['input_schema'], after['input_schema']
    test.assertEqual(old.get('required', []), new.get('required', []), before.get('name'))
    for name, schema in old.get('properties', {}).items():
        test.assertEqual(schema, new['properties'].get(name), (before.get('name'), name))
    for name in set(new.get('properties', {})) - set(old.get('properties', {})):
        test.assertIn('default', new['properties'][name], (before.get('name'), name))


class ParameterDescriptionTests(unittest.IsolatedAsyncioTestCase):
    async def test_every_parameter_documented_without_contract_changes(self):
        baseline = json.loads((Path(__file__).parent / 'fixtures/parameter-schema-before-descriptions.json').read_text())
        for name, server in [('mcp', mcp), ('plugin', create_plugin_server())]:
            async with Client(server) as client:
                tools = (await client.list_tools()).tools
            actual = [t.model_dump(mode='json', exclude_none=True) for t in tools]
            by_name = {tool["name"]: tool for tool in actual}
            for before in baseline[name]:
                self.assertIn(before["name"], by_name)
                assert_compatible(self, before, by_name[before["name"]])
                # A tool that deletes must never lose its warning.
                if (before.get("annotations") or {}).get("destructive_hint"):
                    self.assertTrue(by_name[before["name"]]["annotations"]["destructive_hint"], before["name"])
            if name == 'mcp':
                added = set(by_name) - {before["name"] for before in baseline[name]}
                self.assertEqual(added, {"localize_video_dialogue", "review_video_dialogue", "rerun_video_dialogue", "nativ_setup_guide"})
            for tool in tools:
                for parameter, schema in tool.input_schema.get('properties', {}).items():
                    self.assertTrue(schema.get('description', '').strip(), (tool.name, parameter))
                # Telling an app to leave out something it must send only causes failed calls.
                # The ChatGPT plugin keeps the texts OpenAI approved it with.
                for parameter in tool.input_schema.get('required', []) if name == 'mcp' else []:
                    text = tool.input_schema['properties'][parameter]['description']
                    self.assertNotRegex(text.lower(), r'leave (it )?(empty|out)|omit|empty (uses|omits)', (tool.name, parameter))
            if name == 'mcp':
                schema = openapi_schema(tools, 'https://mcp.usenativ.com')
                for path, item in schema['paths'].items():
                    props = item['post']['requestBody']['content']['application/json']['schema']['properties']
                    for parameter, prop in props.items():
                        self.assertTrue(prop.get('description', '').strip(), (path, parameter))
