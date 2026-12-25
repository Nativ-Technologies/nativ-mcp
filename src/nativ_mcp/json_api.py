"""Additive JSON-only HTTP access to existing Nativ MCP tools."""

from __future__ import annotations

import copy
import json
import logging
import math
from typing import Any

from jsonschema import Draft202012Validator, FormatChecker
from starlette.requests import Request
from starlette.responses import JSONResponse
from starlette.routing import Route

from nativ_mcp import __version__
from nativ_mcp.catalog import SERVER_WEBSITE, TOOLS, TOOLSETS
from nativ_mcp.errors import OUTCOMES, NativToolError
from nativ_mcp.runtime import hosted_request


logger = logging.getLogger(__name__)
MAX_JSON_BYTES = 1024 * 1024
URL_FIELDS = {"file_path", "image_path", "audio_path", "video_path", "subtitle_path", "glossary_path", "reference_path", "consent_path", "review_state_path", "job_state_path"}
# Only the new HTTP adapter accepts native arrays here. MCP's existing string
# arguments and serialized JSON remain unchanged.
ARRAY_FIELDS = {
    "localize_image": {"replacements": {
        "type": "object", "properties": {"original": {"type": "string"}, "translated": {"type": "string"}},
        "required": ["original", "translated"], "additionalProperties": False,
    }},
    "synthesize_audio": {"segments": {
        "type": "object", "properties": {
            "text": {"type": "string", "minLength": 1}, "start_ms": {"type": "integer", "minimum": 0},
            "end_ms": {"type": "integer", "minimum": 0}, "original": {"type": "string"},
        }, "required": ["text"], "additionalProperties": True,
    }},
}


def input_schema(tool: Any) -> dict:
    schema = copy.deepcopy(tool.input_schema)
    schema["additionalProperties"] = False
    for name, prop in schema.get("properties", {}).items():
        if name in URL_FIELDS:
            prop["description"] = "Public HTTPS media URL, including an unexpired presigned S3/GCS HTTPS URL."
            # Optional file arguments use an empty string for absence.
            prop["pattern"] = r"^https://" if name in schema.get("required", []) else r"^(https://|$)"
        if name in ARRAY_FIELDS.get(tool.name, {}):
            description = (
                "Image text replacements as an array of original/translated pairs."
                if name == "replacements" else
                "Speech segments as an array with text and optional start_ms, end_ms and original text."
            )
            prop.clear()
            prop.update({"type": "array", "minItems": 1, "items": ARRAY_FIELDS[tool.name][name], "description": description})
    return schema


# A working request for the calls people start with.
EXAMPLES: dict[str, dict[str, Any]] = {
    "translate": {
        "text": "Your next chapter starts here", "target_language": "French", "target_language_code": "fr",
        "context": "Headline on a sign-up page",
    },
    "translate_batch": {
        "texts": ["Sign up", "Log in", "Forgot password?"], "target_language": "German", "target_language_code": "de",
        "context": "Buttons in a web app", "output_format": "json",
    },
    "localize_image": {
        "image_path": "https://example.com/banner.png", "target_language_code": "fr-FR",
        "replacements": [{"original": "Buy now", "translated": "Achetez maintenant"}],
    },
    "localize_subtitles": {"subtitle_path": "https://example.com/episode-1.srt", "target_language_codes": "fr,de"},
    "check_image_cultural_fit": {"image_path": "https://example.com/banner.png", "countries": "Saudi Arabia, Japan"},
}
FILES_NOTE = "Files go in as public HTTPS links. Files that Nativ makes come back in `artifacts` as download links that last one hour."


def openapi_schema(tools: list[Any], server_url: str) -> dict:
    paths = {}
    for tool in tools:
        info = TOOLS.get(tool.name)
        body: dict[str, Any] = {"schema": input_schema(tool)}
        if tool.name in EXAMPLES:
            body["example"] = EXAMPLES[tool.name]
        paths[f"/tools/{tool.name}"] = {"post": {
            "operationId": tool.name,
            "summary": tool.title or tool.name,
            "description": f"{tool.description or ''}\n\n{FILES_NOTE}",
            **({"tags": [info.toolset]} if info else {}),
            # Lets assistants that import this file skip a confirmation for reads.
            **({"x-openai-isConsequential": False} if info and info.effect == "read" else {}),
            "security": [{"NativAPIKey": []}],
            "requestBody": {"required": True, "content": {"application/json": body}},
            "responses": {
                "200": {"description": "Tool result with optional media download URLs.", "content": {"application/json": {"schema": {"$ref": "#/components/schemas/ToolResponse"}}}},
                **{code: {"description": description, "content": {"application/json": {"schema": {"$ref": "#/components/schemas/Error"}}}} for code, description in {
                    "400": "The body is not valid JSON", "401": "The API key is missing, wrong or expired",
                    "402": "Not enough credits", "403": "The account's role or plan does not allow this",
                    "404": "Unknown tool, or an ID that does not exist",
                    "413": "The request or file is too large", "415": "Use application/json, or a supported file type",
                    "422": "An argument is wrong. The message says which",
                    "429": "Too many requests. Try again shortly", "500": "The result could not be saved",
                    "502": "Nativ could not finish the work. See `code` and `retryable`",
                    "503": "Sign-in checks are temporarily unavailable",
                    "504": "Nativ ran out of time. Check usage before repeating a paid step",
                }.items()},
            },
        }}
    return {
        "openapi": "3.1.0", "info": {
            "title": "Nativ JSON Tools API", "version": __version__,
            "description": (
                "Localize text, images, audio, video and subtitles in a team's brand voice, using its glossary, style "
                "guides and translation memory. Every operation is one POST with a JSON body, for software that does "
                f"not speak MCP. {FILES_NOTE} Add ?toolsets=text,images to this file's address for a shorter schema."
            ),
            "contact": {"name": "Nativ", "url": "https://www.usenativ.com/support/", "email": "founders@usenativ.com"},
            "termsOfService": "https://www.usenativ.com/legal/terms-of-service/",
        }, "servers": [{"url": server_url}],
        "externalDocs": {"description": "Setup and workflows", "url": SERVER_WEBSITE},
        "tags": [
            {"name": name, "description": text}
            for name, text in {"setup": "Help with connecting. No credits used.", **TOOLSETS}.items()
            if any(TOOLS[tool.name].toolset == name for tool in tools if tool.name in TOOLS)
        ],
        "security": [{"NativAPIKey": []}],
        "paths": paths,
        "components": {
            "securitySchemes": {"NativAPIKey": {
                "type": "apiKey", "in": "header", "name": "X-API-Key",
                "description": "Create a key in the Nativ dashboard under Settings, API Keys. It starts with nativ_.",
            }},
            "schemas": {
                "Artifact": {"type": "object", "properties": {
                    "url": {"type": "string", "format": "uri"}, "filename": {"type": "string"},
                    "mime_type": {"type": "string"}, "expires_in_seconds": {"type": "integer"},
                }, "required": ["url", "filename", "mime_type", "expires_in_seconds"]},
                "ToolResponse": {"type": "object", "properties": {
                    "tool": {"type": "string"}, "text": {"type": "string"},
                    "data": {"type": ["object", "null"], "additionalProperties": True},
                    "artifacts": {"type": "array", "items": {"$ref": "#/components/schemas/Artifact"}},
                }, "required": ["tool", "text", "data", "artifacts"]},
                "Error": {"type": "object", "properties": {
                    "error": {"type": "string", "description": "What went wrong and what to do next."},
                    "code": {"type": "string", "enum": sorted(OUTCOMES), "description": "Stable reason, when the tool itself failed."},
                    "retryable": {"type": "boolean", "description": "True when repeating the same call can help."},
                }, "required": ["error"]},
            },
        },
    }


def _finite_numbers(value: Any) -> bool:
    if isinstance(value, float):
        return math.isfinite(value)
    if isinstance(value, dict):
        return all(_finite_numbers(v) for v in value.values())
    if isinstance(value, list):
        return all(_finite_numbers(v) for v in value)
    return True


def routes(mcp: Any, server_url: str) -> list[Route]:
    async def schema(request: Request):
        return JSONResponse(openapi_schema(await mcp.list_tools(), server_url))

    async def invoke(request: Request):
        name = request.path_params["name"]
        tools = {tool.name: tool for tool in await mcp.list_tools()}
        if name not in tools:
            return JSONResponse({"error": "Unknown tool."}, status_code=404)
        if request.headers.get("content-type", "").partition(";")[0].strip().lower() != "application/json":
            return JSONResponse({"error": "Use Content-Type: application/json."}, status_code=415)
        body = bytearray()
        async for chunk in request.stream():
            if len(body) + len(chunk) > MAX_JSON_BYTES:
                return JSONResponse({"error": "JSON requests are limited to 1 MiB. Send media as a HTTPS URL."}, status_code=413)
            body.extend(chunk)
        try:
            args = json.loads(body)
        except (ValueError, UnicodeDecodeError, RecursionError):
            return JSONResponse({"error": "Provide a valid JSON object."}, status_code=400)
        try:
            finite = _finite_numbers(args)
        except RecursionError:
            return JSONResponse({"error": "JSON nesting is too deep."}, status_code=400)
        if not isinstance(args, dict) or not finite:
            return JSONResponse({"error": "Provide a JSON object with finite numeric values."}, status_code=400)
        validator = Draft202012Validator(input_schema(tools[name]), format_checker=FormatChecker())
        error = next(validator.iter_errors(args), None)
        if error is not None:
            # Do not echo submitted signed URLs or arbitrary request data.
            location = ".".join(str(part) for part in error.absolute_path) or "request"
            return JSONResponse({"error": f"Invalid {location}: {error.validator} constraint."}, status_code=422)
        for field in ARRAY_FIELDS.get(name, {}):
            if field in args:
                args[field] = json.dumps(args[field], ensure_ascii=False)
        try:
            result = await mcp.call_tool(name, args)
            if result.is_error:
                raise RuntimeError("Tool returned an error")
        except Exception as exc:
            # The SDK wraps a tool's own error, so look at the cause as well.
            reason = exc if isinstance(exc, NativToolError) else exc.__cause__
            if isinstance(reason, NativToolError):
                logger.warning("JSON tool %s stopped (%s)", name, reason.code)
                return JSONResponse(
                    {"error": str(reason), "code": reason.code, "retryable": reason.retryable},
                    status_code=reason.http_status,
                )
            logger.error("JSON tool %s failed (%s)", name, type(exc).__name__)
            return JSONResponse({
                "error": "Tool execution failed. Check media URLs and arguments, then retry.",
                "code": "nativ_error", "retryable": False,
            }, status_code=502)
        remote = hosted_request.get()
        return JSONResponse({
            "tool": name,
            "text": "\n".join(c.text for c in result.content if hasattr(c, "text")),
            "data": result.structured_content,
            "artifacts": remote.artifacts if remote is not None else [],
        })

    return [Route("/json-openapi.json", schema), Route("/tools/{name}", invoke, methods=["POST"])]
