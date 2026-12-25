#!/usr/bin/env python3
"""Check what assistants and directories can see on a deployed server. Needs no API key."""
import json
import sys
from urllib.error import HTTPError
from urllib.request import Request, urlopen


def fetch(url, body=None):
    headers = {"Accept": "application/json, text/event-stream", "User-Agent": "nativ-discovery-check/1.0"}
    data = None
    if body is not None:
        data, headers["Content-Type"] = json.dumps(body).encode(), "application/json"
    try:
        with urlopen(Request(url, data=data, headers=headers), timeout=30) as response:
            return response.status, response.headers.get("Content-Type", ""), response.read().decode()
    except HTTPError as error:
        return error.code, error.headers.get("Content-Type", ""), error.read().decode()


def rpc(method, params=None):
    return {"jsonrpc": "2.0", "id": 1, "method": method, "params": params or {}}


def main():
    base = (sys.argv[1] if len(sys.argv) > 1 else "https://mcp.usenativ.com").rstrip("/").removesuffix("/mcp")
    failures = []

    def check(label, passed, detail=""):
        print(("ok    " if passed else "FAIL  ") + label + (f": {detail}" if detail and not passed else ""))
        if not passed:
            failures.append(label)

    for path, kind in (("/", "text/markdown"), ("/llms.txt", "text/plain"), ("/mcp/server-card", "application/mcp-server-card+json"),
                       ("/.well-known/ai-catalog.json", "application/ai-catalog+json"), ("/json-openapi.json", "application/json")):
        status, content_type, _ = fetch(base + path)
        check(f"GET {path}", status == 200 and content_type.startswith(kind), f"{status} {content_type}")
    status, _, text = fetch(base + "/mcp", rpc("initialize", {"protocolVersion": "2025-11-25", "capabilities": {}, "clientInfo": {"name": "check", "version": "1"}}))
    check("describes itself without a key", status == 200 and "localize" in text, str(status))
    status, _, text = fetch(base + "/mcp", rpc("tools/list"))
    tools = json.loads(text)["result"]["tools"] if status == 200 else []
    check("lists tools without a key", bool(tools), str(status))
    check("every tool has a title and safety hints", bool(tools) and all(t.get("title") and "readOnlyHint" in t.get("annotations", {}) for t in tools))
    status, _, text = fetch(base + "/mcp", rpc("tools/call", {"name": "nativ_setup_guide", "arguments": {"client": "codex"}}))
    check("setup help runs without a key", status == 200 and "codex mcp add" in text, str(status))
    status, _, _ = fetch(base + "/mcp", rpc("tools/call", {"name": "get_languages", "arguments": {}}))
    check("other tools still need a key", status == 401, str(status))
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
