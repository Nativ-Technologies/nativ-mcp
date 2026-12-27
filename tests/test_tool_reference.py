import asyncio
import sys
import unittest
from pathlib import Path

from jsonschema import Draft202012Validator

from nativ_mcp.server import mcp

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

from tool_reference import CALLS, VALUES, example  # noqa: E402


class ToolReferenceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tools = asyncio.run(mcp.list_tools())

    def test_every_example_is_a_valid_call(self):
        for tool in self.tools:
            with self.subTest(tool=tool.name):
                arguments = example(tool)
                self.assertLessEqual(set(arguments), set(tool.input_schema.get("properties", {})))
                Draft202012Validator(tool.input_schema).validate(arguments)

    def test_every_example_value_is_used(self):
        required = {name for tool in self.tools for name in tool.input_schema.get("required", [])}
        # The shape of "segments" differs from tool to tool, so CALLS holds it.
        self.assertEqual(set(VALUES), required - {"segments"})
        self.assertLessEqual(set(CALLS), {tool.name for tool in self.tools})


if __name__ == "__main__":
    unittest.main()
