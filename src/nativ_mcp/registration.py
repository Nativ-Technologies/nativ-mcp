"""Register tools with catalogue text, safety hints and readable errors."""

from __future__ import annotations

import os
from contextvars import ContextVar
from typing import Any, Callable, Iterable

from mcp.server import MCPServer
from mcp.server.mcpserver.exceptions import ToolError, UnexpectedToolError
from mcp.server.mcpserver.tools import Tool
from pydantic import ValidationError

from nativ_mcp.catalog import TOOLS, parse_toolsets, tool_enabled, tool_metadata
from nativ_mcp.errors import InvalidInput, clear_errors
from nativ_mcp.runtime import stop_offering_to_listen

# Hosted callers choose per request; local servers use NATIV_TOOLSETS.
request_toolsets: ContextVar[frozenset[str] | None] = ContextVar("nativ_toolsets", default=None)


def current_toolsets() -> frozenset[str] | None:
    chosen = request_toolsets.get()
    return chosen if chosen is not None else parse_toolsets(os.environ.get("NATIV_TOOLSETS"))


class NativServer(MCPServer):
    """The full catalogue, or only the toolsets this connection asked for."""

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)
        stop_offering_to_listen(self)

    async def list_tools(self) -> list[Any]:
        chosen = current_toolsets()
        return [tool for tool in await super().list_tools() if tool_enabled(tool.name, chosen)]

    async def call_tool(self, name: str, arguments: dict[str, Any], context: Any = None) -> Any:
        chosen = current_toolsets()
        if name in TOOLS and not tool_enabled(name, chosen):
            raise InvalidInput(
                f"{name} is switched off on this connection, which only has these toolsets: "
                f"{', '.join(sorted(chosen or ()))}. Add '{TOOLS[name].toolset}' to use it."
            )
        try:
            return await super().call_tool(name, arguments, context)
        except UnexpectedToolError as exc:
            # The original text stays in the server log: it can hold private data.
            raise UnexpectedToolError(
                f"{name} stopped because of a fault on Nativ's side, and returned nothing. Try once more. "
                "If it keeps failing, tell the user and share the tool name and time with Nativ support."
            ) from exc.__cause__
        except ToolError as exc:
            if isinstance(exc.__cause__, ValidationError):
                problems = "; ".join(
                    f"{'.'.join(str(part) for part in error['loc']) or 'arguments'}: {error['msg']}"
                    for error in exc.__cause__.errors()[:5]
                )
                raise InvalidInput(f"{name} did not run because its arguments need fixing. {problems}.") from exc.__cause__
            raise


# Every registered tool by name, so a smaller connection can offer some of them.
functions: dict[str, Callable] = {}


def build_tools(names: Iterable[str]) -> list[Tool]:
    return [Tool.from_function(clear_errors(functions[name]), name=name, **tool_metadata(name)) for name in names]


def tool_registrar(server: MCPServer) -> Callable[[Callable], Callable]:
    """Return a decorator that registers a function as the tool of the same name.

    The decorated name keeps pointing at the plain function, because some tools
    call each other and should not turn one failure into a message about another.
    """

    def register(function: Callable) -> Callable:
        server.tool(**tool_metadata(function.__name__))(clear_errors(function))
        functions[function.__name__] = function
        return function

    return register
