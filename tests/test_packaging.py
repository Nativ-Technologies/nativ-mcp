"""Every place an assistant installs Nativ from must agree with the server."""
import json
import re
import subprocess
import sys
import unittest
from pathlib import Path

from nativ_mcp import __version__
from nativ_mcp.catalog import SERVER_DESCRIPTION, SERVER_TITLE, TOOLS
from nativ_mcp.setup_guide import HOSTED_URL
from nativ_mcp.sign_in import CLAUDE_PATH, CLAUDE_TOOLS

ROOT = Path(__file__).resolve().parents[1]
PLUGIN, CURSOR_PLUGIN = ROOT / "plugins/nativ", ROOT / "plugins/nativ-cursor"
DIRECTORY_PLUGIN = ROOT / "plugins/nativ-directory"  # The one in Anthropic's plugin directory.
PLUGIN_FILES = {".claude-plugin/plugin.json", ".claude-plugin/icon.png", ".mcp.json", "LICENSE", "README.md", "skills/nativ-localization/SKILL.md"}
MCP_CONFIGS = {
    PLUGIN / ".mcp.json": "${user_config.api_key}",
    CURSOR_PLUGIN / "mcp.json": "${NATIV_API_KEY}",
    ROOT / "gemini-extension.json": "${NATIV_API_KEY}",
    ROOT / "plugins/nativ-antigravity/mcp_config.json": "${NATIV_API_KEY}",
    ROOT / "mcp_config.json": "${NATIV_API_KEY}",
}


def load(path):
    return json.loads(path.read_text())


class PackagingTests(unittest.TestCase):
    def test_generated_files_match_the_catalogue(self):
        result = subprocess.run([sys.executable, str(ROOT / "scripts/update_docs.py"), "--check"], capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_release_versions_agree(self):
        self.assertEqual(load(ROOT / "npm/package.json")["version"], __version__)
        self.assertIn(f'version = "{__version__}"', (ROOT / "pyproject.toml").read_text())

    def test_every_client_uses_the_hosted_address_and_no_real_key(self):
        for path, placeholder in MCP_CONFIGS.items():
            with self.subTest(path=path.relative_to(ROOT)):
                server = load(path)["mcpServers"]["nativ"]
                self.assertEqual(server.get("url") or server["serverUrl"], HOSTED_URL)
                self.assertEqual(server["headers"], {"X-API-Key": placeholder})

    def test_plugins_are_named_and_versioned_together(self):
        claude, cursor = load(PLUGIN / ".claude-plugin/plugin.json"), load(CURSOR_PLUGIN / ".cursor-plugin/plugin.json")
        for field in ("name", "displayName", "version", "description", "homepage", "repository", "license"):
            self.assertEqual(claude[field], cursor[field], field)
        self.assertEqual(claude["version"], load(ROOT / "gemini-extension.json")["version"])
        self.assertTrue(claude["userConfig"]["api_key"]["sensitive"])
        self.assertIn("NATIV_API_KEY", cursor["variables"]["properties"])
        for image in (PLUGIN / ".claude-plugin/icon.png", CURSOR_PLUGIN / cursor["logo"]):
            self.assertTrue(image.read_bytes().startswith(b"\x89PNG"))
        for marketplace, plugin in ((".claude-plugin/marketplace.json", PLUGIN), (".cursor-plugin/marketplace.json", CURSOR_PLUGIN)):
            entry = load(ROOT / marketplace)["plugins"][0]
            self.assertEqual((ROOT / entry["source"]).resolve(), plugin)
            self.assertEqual(entry["name"], claude["name"])

    def test_antigravity_plugin_is_ready_for_its_marketplace(self):
        """The rules are at https://antigravity.google/docs/build-plugins/."""
        claude = load(PLUGIN / ".claude-plugin/plugin.json")
        for root, name in ((ROOT / "plugins/nativ-antigravity", "plugin.json"), (ROOT, ".antigravity-plugin/plugin.json")):
            manifest = load(root / name)
            for field in ("name", "displayName", "version", "description", "homepage", "repository", "license"):
                self.assertEqual(manifest[field], claude[field], field)
            self.assertTrue(120 <= len(manifest["description"]) <= 160)
            self.assertLessEqual(len(manifest["suggestedPrompts"]), 3)
            self.assertTrue((root / manifest["logo"]).read_bytes().startswith(b"\x89PNG"))
            self.assertTrue((root / "skills/nativ-localization/SKILL.md").is_file())
            asked = load(root / "mcp_config.json")["mcpServers"]["nativ"]["variables"]
            self.assertEqual([variable["name"] for variable in asked], ["NATIV_API_KEY"])

    def test_claude_plugin_reads_nothing_from_the_computer(self):
        """Claude's directory refuses other tools' settings files and keys taken from the environment."""
        for plugin in (PLUGIN, DIRECTORY_PLUGIN):
            self.assertEqual({str(path.relative_to(plugin)) for path in plugin.rglob("*") if path.is_file()}, PLUGIN_FILES)
            for name in PLUGIN_FILES - {".claude-plugin/icon.png"}:
                self.assertNotIn("$NATIV_API_KEY", (plugin / name).read_text(), name)
                self.assertNotIn("${NATIV_API_KEY}", (plugin / name).read_text(), name)

    def test_directory_plugin_keeps_to_the_directory_rules(self):
        """Sign-in instead of a key, no AI images, video or audio, and nothing that runs outside the server."""
        manifest, full = load(DIRECTORY_PLUGIN / ".claude-plugin/plugin.json"), load(PLUGIN / ".claude-plugin/plugin.json")
        for field in ("name", "displayName", "author", "repository", "license", "supportUrl", "privacyPolicyUrl", "termsOfServiceUrl"):
            self.assertEqual(manifest[field], full[field], field)
        self.assertNotIn("userConfig", manifest)
        self.assertTrue((DIRECTORY_PLUGIN / manifest["icon"]).read_bytes().startswith(b"\x89PNG"))
        address = HOSTED_URL.removesuffix("/mcp") + CLAUDE_PATH
        self.assertEqual(load(DIRECTORY_PLUGIN / ".mcp.json"), {"mcpServers": {"nativ": {"type": "http", "url": address}}})
        for name in PLUGIN_FILES - {".claude-plugin/icon.png", "LICENSE"}:
            text = (DIRECTORY_PLUGIN / name).read_text()
            self.assertNotRegex(text, r"(?i)\b(npx|uvx|pip|curl|bash|dub|dubbing|voice-over|clone)\b", name)
        skill, readme = ((DIRECTORY_PLUGIN / name).read_text() for name in ("skills/nativ-localization/SKILL.md", "README.md"))
        self.assertIn(f'version: "{manifest["version"]}"', skill)
        self.assertIn(f"{len(CLAUDE_TOOLS)} tools", readme)

    def test_skill_can_be_installed_and_names_real_tools(self):
        for plugin, tools in ((PLUGIN, TOOLS), (DIRECTORY_PLUGIN, CLAUDE_TOOLS)):
            with self.subTest(plugin=plugin.name):
                self.check_skill(plugin / "skills/nativ-localization/SKILL.md", tools)

    def check_skill(self, path, tools):
        text = path.read_text()
        header, body = re.match(r"---\n(.*?)\n---\n(.*)", text, re.S).groups()
        name = re.search(r"^name: (.+)$", header, re.M).group(1)
        description = re.search(r"^description: (.+)$", header, re.M).group(1)
        self.assertEqual(name, path.parent.name)
        self.assertRegex(name, r"^[a-z0-9]+(-[a-z0-9]+)*$")
        self.assertLessEqual(len(description), 1024)
        self.assertNotIn(": ", description)  # Would need quoting in YAML.
        self.assertLess(len(body.splitlines()), 500)
        fields = {"output_format", "max_characters", "speaker_id", "video_id", "stem_id", "output_path"}
        for word in re.findall(r"`([a-z]+(?:_[a-z]+)+)`", body):
            self.assertIn(word, set(tools) | fields)
        self.assertNotRegex(text, r"nativ_[A-Za-z0-9]{16,}")

    def test_registry_entry_says_what_nativ_does(self):
        server = load(ROOT / "server.json")
        self.assertEqual((server["title"], server["description"]), (SERVER_TITLE, SERVER_DESCRIPTION))
        self.assertLessEqual(len(server["title"]), 100)
        self.assertLessEqual(len(server["description"]), 100)
        self.assertEqual(server["remotes"][0]["url"], HOSTED_URL)
        for word in ("localization", "translation", "subtitles", "dubbing"):
            self.assertIn(word, f"{server['title']} {server['description']}")

    def test_package_pages_keep_the_registry_ownership_marker(self):
        for path in ("README.md", "npm/README.md", "README.fr.md"):
            self.assertRegex((ROOT / path).read_text(), r"\bmcp-name:\s*io\.github\.Nativ-Technologies/nativ(?=\s)")
        self.assertEqual(load(ROOT / "npm/package.json")["mcpName"], "io.github.Nativ-Technologies/nativ")


if __name__ == "__main__":
    unittest.main()
