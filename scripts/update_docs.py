#!/usr/bin/env python3
"""Keep the README tables, tool reference, registry entry and skill copy in step with the catalogue.

Run it after editing src/nativ_mcp/catalog.py or the skill. `--check` changes
nothing and fails when something is out of date, which is what the tests use.
"""
import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from nativ_mcp.catalog import SERVER_DESCRIPTION, SERVER_TITLE, TOOLS, TOOLSETS  # noqa: E402
from tool_reference import tool_reference  # noqa: E402

START, END = "<!-- tools:start -->", "<!-- tools:end -->"
SKILL = Path("skills/nativ-localization/SKILL.md")
PLUGIN, CURSOR_PLUGIN = Path("plugins/nativ"), Path("plugins/nativ-cursor")
ANTIGRAVITY_PLUGIN = Path("plugins/nativ-antigravity")
MARKS = {"read": "", "generate": "", "save": "Saves", "change": "Changes", "delete": "Deletes"}


def tool_tables() -> str:
    parts = []
    for key, summary in TOOLSETS.items():
        parts += [f"**{key.capitalize()}.** {summary}", "", "| Tool | What it does | Workspace data |", "| --- | --- | --- |"]
        parts += [f"| `{name}` | {info.title} | {MARKS[info.effect]} |" for name, info in TOOLS.items() if info.toolset == key]
        parts.append("")
    parts.append("`nativ_setup_guide` explains how to connect each AI client. It works without an API key.")
    return "\n".join(parts)


def expected() -> dict[Path, str]:
    readme = (ROOT / "README.md").read_text()
    before, rest = readme.split(START, 1)
    after = rest.split(END, 1)[1]
    readme = f"{before}{START}\n{tool_tables()}\n{END}{after}"
    server = json.loads((ROOT / "server.json").read_text())
    server["title"], server["description"] = SERVER_TITLE, SERVER_DESCRIPTION
    skill = (ROOT / PLUGIN / SKILL).read_text()
    # Antigravity installs a plugin from the root of a repository, so the root needs the same settings.
    antigravity = json.loads((ROOT / ANTIGRAVITY_PLUGIN / "plugin.json").read_text())
    antigravity["logo"] = str(ANTIGRAVITY_PLUGIN / antigravity["logo"])
    return {
        Path("README.md"): readme,
        Path("npm/README.md"): readme,
        Path("docs/tools.md"): tool_reference(),
        Path("server.json"): json.dumps(server, indent=2, ensure_ascii=False) + "\n",
        SKILL: skill,
        CURSOR_PLUGIN / SKILL: skill,
        ANTIGRAVITY_PLUGIN / SKILL: skill,
        Path(".antigravity-plugin/plugin.json"): json.dumps(antigravity, indent=2, ensure_ascii=False) + "\n",
        Path("mcp_config.json"): (ROOT / ANTIGRAVITY_PLUGIN / "mcp_config.json").read_text(),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    check = parser.parse_args().check
    stale = []
    for path, content in expected().items():
        target = ROOT / path
        if target.is_file() and target.read_text() == content:
            continue
        stale.append(str(path))
        if not check:
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(content)
    if stale:
        print(("Out of date: " if check else "Updated: ") + ", ".join(stale))
    return 1 if stale and check else 0


if __name__ == "__main__":
    sys.exit(main())
