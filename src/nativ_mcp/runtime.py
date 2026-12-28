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
    # ChatGPT and Claude list this connection in their directories.
    in_directory: bool = False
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


def stop_offering_to_listen(server) -> None:
    """Take ``subscriptions/listen`` off a server. The SDK puts it on every one.

    It is the newer way to wait for messages, as a POST instead of a GET. With it, the
    SDK tells apps that the tool list can change, so they open a connection to hear about
    that, and it stays open for an hour. Our list never changes while a server runs. In
    December 2026, 13 minutes of use in Claude left ten of those open, in 40 places.
    Without it, the SDK tells apps that the list does not change, and they do not ask.
    """
    handlers = getattr(getattr(server, "_lowlevel_server", None), "_request_handlers", {})
    handlers.pop("subscriptions/listen", None)
