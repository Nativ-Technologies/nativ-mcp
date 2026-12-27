"""Build docs/tools.md: every tool with its inputs and an example call.

Titles, descriptions and inputs come from the server itself. Only the example
values live here. update_docs.py writes the file, and the tests check every
example against the tool's own schema.
"""
import asyncio
import json
import re

from nativ_mcp.catalog import TOOLS, TOOLSETS
from nativ_mcp.server import mcp

REPOSITORY = "https://github.com/Nativ-Technologies/nativ-mcp"
FILES = "https://example.com/"
SECTIONS = {"setup": "Works without an API key and is always loaded."} | TOOLSETS
EFFECTS = {"save": "Saves to the workspace.", "change": "Changes saved data.", "delete": "Deletes saved data."}

# One value for each required input. Capitals stand for an ID that another tool returns.
VALUES = {
    "audio_path": FILES + "voice-over.wav",
    "consent_path": FILES + "consent.wav",
    "content": "Friendly and direct. Short sentences. No exclamation marks.",
    "custom_style": "Address the reader as vous. Use Canadian French spelling.",
    "entry_id": "ENTRY_ID",
    "file_path": FILES + "launch.mp4",
    "formality": "formal",
    "guide_id": "GUIDE_ID",
    "guide_ids": ["GUIDE_ID_1", "GUIDE_ID_2"],
    "image_path": FILES + "banner.png",
    "language": "French",
    "language_code": "fr",
    "mapping_id": 12,
    "output_path": "launch.fr.itt",
    "query": "Sign up",
    "reference_path": FILES + "speaker.wav",
    "replacements": '[{"original": "Buy now", "translated": "Achetez maintenant"}]',
    "review_state_path": "REVIEW_STATE_PATH",
    "selected_ids": ["3", "7"],
    "source_language_code": "en",
    "source_text": "Sign up",
    "storage_path": "STORAGE_PATH",
    "target_language": "French",
    "target_language_code": "fr-FR",
    "target_language_codes": "fr,de,ja",
    "target_languages": ["fr", "ja"],
    "target_text": "S'inscrire",
    "text": "Launch your product globally",
    "texts": ["Sign up", "Log in", "Settings"],
    "title": "Tone of voice",
    "updates": [{"row_index": 4, "translation": "Bienvenue", "approved": True}],
    "video_id": "VIDEO_ID",
    "voice_id": "VOICE_ID",
}

# Tools that need another value, or are clearer with an optional input.
CALLS = {
    "nativ_setup_guide": {"client": "claude-code"},
    "translate": {"context": "Headline on the homepage"},
    "translate_batch": {"context": "Buttons in a mobile app"},
    "check_image_cultural_fit": {"countries": "Saudi Arabia, Japan, France"},
    "transcribe_audio": {"file_path": FILES + "interview.mp3"},
    "transcribe_audio_detailed": {"speaker_count": 0, "keep_background_music": True},
    "parse_audio_script": {"file_path": FILES + "voice-over.docx"},
    "list_voices": {"language_code": "fr"},
    "translate_dialogue": {
        "segments": [
            {
                "id": "1", "text": "Hello and welcome.", "target_language": "French", "target_language_code": "fr",
                "start_ms": 0, "end_ms": 1800, "speaker_id": "SPEAKER_ID",
            }
        ]
    },
    "synthesize_audio": {"segments": '[{"text": "Bonjour et bienvenue.", "start_ms": 0, "end_ms": 1800}]'},
    "synthesize_audio_advanced": {
        "segments": [{"text": "Bonjour et bienvenue.", "start_ms": 0, "end_ms": 1800, "speaker_id": "SPEAKER_ID"}],
        "speaker_voices": {"SPEAKER_ID": "VOICE_ID"},
        "video_id": "VIDEO_ID",
    },
    "localize_video_dialogue": {"target_languages": [{"language": "French", "language_code": "fr"}]},
    "parse_subtitle": {"file_path": FILES + "launch.srt"},
    "localize_subtitles": {"subtitle_path": FILES + "launch.srt"},
    "upload_subtitle": {"file_path": FILES + "launch.itt"},
    "export_subtitle": {"regenerate": True},
    "list_translation_memory_entries": {"target_language_code": "fr", "search": "Sign up"},
    "update_translation_memory_entry": {"target_text": "Créer un compte"},
    "update_style_guide": {"is_enabled": False},
    "upload_style_guide": {"file_path": FILES + "tone-of-voice.docx"},
    "submit_translation_feedback": {
        "source": "Sign up", "result": "S'inscrire", "language": "French", "feedback": "Good for every button.",
    },
}

CODE = re.compile(
    r"(?<!`)\b(" + "|".join(name for name in TOOLS if "_" in name) + r"|[a-z_]+=(?:true|false))\b(?!`)"
)


def example(tool) -> dict:
    required = tool.input_schema.get("required", [])
    extra = CALLS.get(tool.name, {})
    return {name: VALUES[name] for name in required if name not in extra} | extra


def kind(schema: dict) -> str:
    if "anyOf" in schema:
        return " or ".join(kind(option) for option in schema["anyOf"] if option.get("type") != "null")
    if schema["type"] == "array":
        return f"array of {kind(schema['items'])}s"
    return schema["type"]


def default(value) -> str:
    if value is None or value == "":
        return "none" if value is None else "empty"
    return f"`{json.dumps(value)}`"


def inputs(tool) -> list[str]:
    properties = tool.input_schema.get("properties", {})
    if not properties:
        return ["No inputs.", ""]
    rows = ["| Input | Type | Default | Description |", "| --- | --- | --- | --- |"]
    for name, schema in properties.items():
        value = "required" if name in tool.input_schema.get("required", []) else default(schema["default"])
        description = schema["description"].replace("|", "\\|").replace("\n", " ")
        rows.append(f"| `{name}` | {kind(schema)} | {value} | {description} |")
    return rows + [""]


def tool_reference() -> str:
    tools = {tool.name: tool for tool in asyncio.run(mcp.list_tools())}
    parts = [
        "<!-- Written by scripts/update_docs.py. Change the text in src/nativ_mcp/catalog.py instead. -->",
        "# Nativ MCP tools: inputs and examples",
        "",
        f"The [Nativ MCP server]({REPOSITORY}) has {len(tools)} tools for translating and localizing text, images, "
        "audio, video and subtitles in a team's brand voice. This page lists every input and shows an example call.",
        "",
        "- Connect to `https://mcp.usenativ.com/mcp`, or run the server on your computer with `npx -y nativ-mcp` "
        f"or `uvx nativ-mcp`. The steps for each AI client are in the [README]({REPOSITORY}#install).",
        "- The hosted server reads files from public HTTPS links. The server on your computer, called stdio in the "
        "tables, takes the path of a file.",
        "- Each example shows the name and arguments of a tool call. Capitals such as `VOICE_ID` stand for a value "
        "that another tool returns.",
        "",
    ]
    for section, summary in SECTIONS.items():
        parts += [f"## {section.capitalize()}", "", summary, ""]
        if section in TOOLSETS:
            parts += [f"To load only these tools, connect to `https://mcp.usenativ.com/mcp?toolsets={section}`.", ""]
        for name, info in TOOLS.items():
            if info.toolset != section:
                continue
            call = {"name": name, "arguments": example(tools[name])}
            text = " ".join(filter(None, [CODE.sub(r"`\1`", info.description), EFFECTS.get(info.effect)]))
            parts += [f"### {name}", "", f"**{info.title}.** {text}", "", *inputs(tools[name])]
            parts += ["```json", json.dumps(call, indent=2, ensure_ascii=False), "```", ""]
    return "\n".join(parts)
