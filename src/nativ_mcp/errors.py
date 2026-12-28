"""Tell an assistant what went wrong and what to do next.

The MCP SDK hides any exception it does not recognise behind "Error executing
tool translate", so an assistant with no credits, a revoked key or a mistyped
argument had nothing to act on. The classes here are ones the SDK passes
through. They also keep their original Python types, so existing `except`
clauses still catch them.

Messages are written for the assistant and its user. They never contain API
keys, signed media URLs or raw server output.
"""

from __future__ import annotations

import functools
import re
from typing import Any, Awaitable, Callable

import httpx
from mcp.server.mcpserver.exceptions import ToolError

from nativ_mcp.catalog import API_KEYS_URL, PLANS_URL
from nativ_mcp.runtime import hosted_request

_MAX_DETAIL = 300
# Pages of our own that the API points to. Other links can be signed media URLs.
_OUR_PAGES = re.compile(r"https://(?:www|dashboard)\.usenativ\.com(?:/[A-Za-z0-9/_-]*)?")


# HTTP status for the JSON adapter, and whether repeating the same call can help.
# A timeout is not retryable: the work may have finished and used credits.
OUTCOMES: dict[str, tuple[int, bool]] = {
    "invalid_input": (422, False),
    "unauthorized": (401, False),
    "insufficient_credits": (402, False),
    "forbidden": (403, False),
    "not_found": (404, False),
    "too_large": (413, False),
    "unsupported_file": (415, False),
    "rate_limited": (429, True),
    "unavailable": (502, True),
    "unreachable": (502, True),
    "timeout": (504, False),
    "no_result": (502, False),
    "not_saved": (500, False),
    "nativ_error": (502, False),
}


class NativToolError(ToolError, RuntimeError):
    """A failure we expected, with a message that is safe to show."""

    code = "nativ_error"

    def __init__(self, message: str, *, code: str | None = None):
        super().__init__(message)
        if code:
            self.code = code

    @property
    def http_status(self) -> int:
        return OUTCOMES[self.code][0]

    @property
    def retryable(self) -> bool:
        return OUTCOMES[self.code][1]


class InvalidInput(NativToolError, ValueError):
    """The arguments were wrong in a way the caller can fix."""

    code = "invalid_input"


class InsufficientCredits(NativToolError):
    code = "insufficient_credits"


def _safe_detail(response: httpx.Response) -> str:
    """The API's own explanation, without links to files, input values or long dumps."""
    try:
        detail = response.json().get("detail")
    except (ValueError, AttributeError):
        return ""
    if isinstance(detail, list):  # FastAPI field errors: name the field, not its value.
        parts = []
        for item in detail[:3]:
            if isinstance(item, dict) and isinstance(item.get("msg"), str):
                field = ".".join(str(part) for part in item.get("loc", []) if part not in ("body", "query", "path"))
                parts.append(f"{field}: {item['msg']}" if field else item["msg"])
        detail = "; ".join(parts)
    if not isinstance(detail, str):
        return ""
    detail = re.sub(r"\S+://\S+", _keep_our_pages, detail)
    detail = re.sub(r"\b(nativ|nat|natr)_[A-Za-z0-9_-]{6,}", "[key removed]", detail)
    detail = re.sub(r"\s+", " ", detail).strip()
    return detail[: _MAX_DETAIL - 1] + "…" if len(detail) > _MAX_DETAIL else detail


def _keep_our_pages(link: re.Match[str]) -> str:
    page = _OUR_PAGES.match(link.group())
    if page is None or link.group()[page.end():].strip(".,;:!?)"):
        return "[link removed]"
    return "[link removed]" if _in_app_directory() else link.group()


def _signed_in_with_oauth() -> bool:
    remote = hosted_request.get()
    return remote is not None and remote.authentication == "oauth"


def _in_app_directory() -> bool:
    """ChatGPT and Claude list these connections. ChatGPT's rules do not let an app show plans or sell credits."""
    remote = hosted_request.get()
    return remote is not None and remote.in_directory


def out_of_credits(response: httpx.Response) -> InsufficientCredits:
    """Say how many credits are missing and where to get more, instead of leaving a dead end."""
    if _in_app_directory():
        return InsufficientCredits("Insufficient Nativ credits for this request.")
    detail = _safe_detail(response)
    if detail and not detail.lower().startswith("insufficient"):
        return InsufficientCredits(f"This workspace's Nativ plan does not cover this request. Nativ said: {detail}")
    # Some workspaces have an agreement that counts words, and no plan to buy.
    unit = "words" if detail.lower().startswith("insufficient words") else "credits"
    amounts = [re.search(rf"{name}: ([\d,.]*\d)", detail) for name in ("Required", "Available")]
    message = f"Insufficient Nativ {unit} for this request"
    if all(amounts):
        message += ": it needs {}, and the workspace has {} left".format(*(amount.group(1) for amount in amounts))
    if unit == "words":
        return InsufficientCredits(message + ". A workspace admin can ask Nativ for more.")
    return InsufficientCredits(message + f". The user can get more credits at {PLANS_URL}, then try again.")


def explain_response(response: httpx.Response) -> NativToolError:
    """Turn an API error status into a next step."""
    status = response.status_code
    detail = _safe_detail(response)
    because = f" Nativ said: {detail}" if detail else ""
    if status == 401:
        if _signed_in_with_oauth():
            return NativToolError("The Nativ sign-in has expired. Reconnect Nativ, then try again.", code="unauthorized")
        return NativToolError(
            "Nativ did not accept the API key: it is wrong, expired or revoked. "
            f"Create a new key at {API_KEYS_URL} and update it in this client's settings "
            "(NATIV_API_KEY for a local server, or the X-API-Key header for the hosted one).",
            code="unauthorized",
        )
    if status == 402:
        return out_of_credits(response)
    if status == 403:
        return NativToolError(
            "This Nativ account's role or plan does not allow this action. A workspace admin can change that." + because,
            code="forbidden",
        )
    if status == 404:
        return NativToolError(
            "Nativ could not find that item. IDs and storage paths come from the matching list tool; "
            "get a current one and try again." + because,
            code="not_found",
        )
    if status == 413:
        return NativToolError("The file is too large for Nativ. Use a smaller or shorter file." + because, code="too_large")
    if status == 415:
        return NativToolError("Nativ does not accept this file type here." + because, code="unsupported_file")
    if status == 429:
        wait = response.headers.get("retry-after", "")
        when = f" in {wait} seconds" if wait.isdigit() else " in a minute"
        return NativToolError(f"Nativ is receiving too many requests from this workspace. Try again{when}.", code="rate_limited")
    if 400 <= status < 500:
        return InvalidInput(f"Nativ could not accept this request (HTTP {status})." + (because or " Check the arguments."))
    return NativToolError(
        f"Nativ had a temporary problem (HTTP {status}) and returned no result. "
        "Try once more. If it was a paid step, check usage in the dashboard before repeating it again.",
        code="unavailable",
    )


def explain_request_error(error: httpx.RequestError) -> NativToolError:
    if isinstance(error, httpx.TimeoutException):
        return NativToolError(
            "Nativ did not answer in time. The job may still have finished, so check usage in the dashboard "
            "before repeating a paid step. Smaller batches and shorter files help.",
            code="timeout",
        )
    return NativToolError("Could not reach Nativ. Check the network connection, then try again.", code="unreachable")


def clear_errors(function: Callable[..., Awaitable[Any]]) -> Callable[..., Awaitable[Any]]:
    """Wrap a tool so API and network failures arrive as readable messages."""

    @functools.wraps(function)
    async def wrapper(*args: Any, **kwargs: Any) -> Any:
        try:
            return await function(*args, **kwargs)
        except ToolError:
            raise
        except httpx.HTTPStatusError as error:
            raise explain_response(error.response) from error
        except httpx.RequestError as error:
            raise explain_request_error(error) from error

    return wrapper
