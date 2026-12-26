"""Request-local identity for the stateless hosted transport."""

from contextvars import ContextVar
from dataclasses import dataclass, field
from typing import Any


@dataclass(frozen=True)
class HostedRequest:
    api_key: str
    artifact_store: Any
    authentication: str = "api_key"
    identity: str = ""
    max_media_bytes: int = 100 * 1024 * 1024
    artifacts: list[dict[str, Any]] = field(default_factory=list)


hosted_request: ContextVar[HostedRequest | None] = ContextVar("nativ_hosted_request", default=None)


def decline_listening():
    """Answer to GET, which an app sends to wait for messages the server starts itself.

    This server is stateless and has none to send. An open connection would sit idle
    until it times out after an hour, and take one of the four places an instance
    has. In December 2026 those filled all ten instances, and Cloud Run turned
    everyone else away. The MCP standard allows a 405 here. Apps carry on without it.
    """
    from starlette.responses import JSONResponse

    return JSONResponse({"error": "Nativ sends no messages of its own here. Use POST."}, status_code=405, headers={"Allow": "POST"})
