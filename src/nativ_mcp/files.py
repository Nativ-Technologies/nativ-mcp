"""Local files for stdio, bounded public HTTPS media for hosted MCP."""

from __future__ import annotations

import asyncio
import base64
import ipaddress
import logging
import mimetypes
import socket
import tempfile
from pathlib import Path
from urllib.parse import unquote

import httpx

from nativ_mcp.errors import InvalidInput, NativToolError
from nativ_mcp.runtime import hosted_request

logger = logging.getLogger(__name__)


async def _public_address(host: str, port: int) -> str:
    try:
        addresses = await asyncio.wait_for(
            asyncio.get_running_loop().getaddrinfo(host, port, type=socket.SOCK_STREAM),
            timeout=10,
        )
    except (OSError, asyncio.TimeoutError) as exc:
        raise InvalidInput("Could not find the website in that media link. Check the link and try again.") from exc
    ips = [ipaddress.ip_address(record[4][0]) for record in addresses]
    # Reject the entire hostname if any answer is private (including metadata,
    # loopback and IPv4-mapped IPv6), then pin the connection to a checked IP.
    if not ips or any(
        not ip.is_global or ip.is_multicast or (
            ip.version == 6 and (
                ip.ipv4_mapped is not None or ip.sixtofour is not None or ip.teredo is not None
                or ip in ipaddress.ip_network("64:ff9b::/96")
                or ip in ipaddress.ip_network("64:ff9b:1::/48")
            )
        ) for ip in ips
    ):
        raise InvalidInput("Media links must lead to a public website. This one does not resolve to a public IP address.")
    return str(ips[0])


async def download_media(url: str, max_bytes: int) -> tuple[bytes, str, str]:
    try:
        return await asyncio.wait_for(_download_media(url, max_bytes), timeout=120)
    except asyncio.TimeoutError as exc:
        raise NativToolError("Downloading the media took longer than two minutes. Use a faster link or a smaller file.", code="timeout") from exc


async def _download_media(url: str, max_bytes: int) -> tuple[bytes, str, str]:
    if "://" not in url or url.lower().startswith("file:"):
        raise InvalidInput(
            "The hosted Nativ server cannot read files on your computer. Give it a public HTTPS link to the file, "
            "or run the local server (npx -y nativ-mcp) to use local paths."
        )
    async with httpx.AsyncClient(timeout=120, follow_redirects=False, trust_env=False) as client:
        for _ in range(6):
            try:
                target = httpx.URL(url)
            except httpx.InvalidURL as exc:
                raise InvalidInput("That is not a valid public HTTPS link.") from exc
            if target.scheme != "https" or not target.host or target.userinfo or target.port not in (None, 443):
                raise InvalidInput("Use a public HTTPS link on the standard port, without a username or password in it.")
            address = await _public_address(target.host, 443)
            request = client.build_request(
                "GET", target.copy_with(host=address), headers={"Host": target.netloc.decode("ascii")},
            )
            # Preserve TLS verification of the original hostname while using a
            # pinned public IP. No Nativ credentials are sent to media hosts.
            request.extensions["sni_hostname"] = target.host
            try:
                response = await client.send(request, stream=True)
                try:
                    if response.status_code in (301, 302, 303, 307, 308):
                        location = response.headers.get("location")
                        if not location:
                            raise InvalidInput("The media link redirects to nowhere. Use the final link to the file.")
                        url = str(target.join(location))
                        continue
                    response.raise_for_status()
                    length = response.headers.get("content-length", "")
                    if length.isdigit() and int(length) > max_bytes:
                        raise InvalidInput(f"The file is over the hosted size limit of {max_bytes // (1024 * 1024)} MB. Use a smaller file, or the local server.")
                    data = bytearray()
                    async for chunk in response.aiter_bytes():
                        if len(data) + len(chunk) > max_bytes:
                            raise InvalidInput(f"The file is over the hosted size limit of {max_bytes // (1024 * 1024)} MB. Use a smaller file, or the local server.")
                        data.extend(chunk)
                    filename = Path(unquote(target.path)).name or "media"
                    mime = response.headers.get("content-type", "").split(";", 1)[0].strip()
                    mime = mime or mimetypes.guess_type(filename)[0] or "application/octet-stream"
                    # Existing image tools identify the format by extension.
                    if not Path(filename).suffix:
                        filename += mimetypes.guess_extension(mime) or ""
                    return bytes(data), filename, mime
                finally:
                    await response.aclose()
            except httpx.HTTPStatusError as exc:
                # Exceptions can contain signed URL credentials: never echo them.
                raise InvalidInput(
                    f"The media link returned HTTP {exc.response.status_code}. If it is a private or temporary link, "
                    "it may have expired. Get a new link that opens without signing in."
                ) from exc
            except httpx.HTTPError as exc:
                raise NativToolError("Could not download the media from that link. Check that it opens in a private browser window.", code="unreachable") from exc
    raise InvalidInput("The media link redirects too many times. Use the final link to the file.")


async def read_file(path: str) -> tuple[bytes, str, str]:
    remote = hosted_request.get()
    if remote is not None:
        return await download_media(path, remote.max_media_bytes)
    expanded = Path(path).expanduser()
    if not expanded.is_file():
        raise InvalidInput(f"File not found: {path}. Use the full path to a file on this computer.")
    mime = mimetypes.guess_type(expanded.name)[0] or "application/octet-stream"
    if expanded.suffix.lower() == ".itt":
        mime = "application/xml"
    return await asyncio.to_thread(expanded.read_bytes), expanded.name, mime


async def read_image(path: str) -> tuple[bytes, str, str]:
    data, filename, mime = await read_file(path)
    supported = {".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".webp": "image/webp"}
    image_type = supported.get(Path(filename).suffix.lower())
    if image_type is None:
        raise InvalidInput("Unsupported image type. Supported: PNG, JPEG, WebP.")
    return data, filename, image_type


async def save_bytes(data: bytes, path: str, content_type: str | None = None) -> str:
    remote = hosted_request.get()
    if remote is not None:
        # Treat output_path as a filename hint only. Never write caller paths on
        # the hosted filesystem; object names are random and expire.
        name = Path(path).name or "output"
        mime = content_type or mimetypes.guess_type(name)[0] or "application/octet-stream"
        url = await remote.artifact_store.save(data, name, mime)
        remote.artifacts.append({
            "url": url, "filename": name, "mime_type": mime,
            "expires_in_seconds": 3600,
        })
        return url
    return await asyncio.to_thread(_write_local, data, Path(path).expanduser())


def _write_local(data: bytes, target: Path) -> str:
    """Save a finished result, even when the chosen folder is read-only.

    Desktop apps often start local servers in "/", where a relative output name
    cannot be written. The result may already be paid for, so keep it.
    """
    try:
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)
        return str(target)
    except OSError as exc:
        logger.warning("event=output_folder_unwritable error_type=%s", type(exc).__name__)
    for folder in (Path.home() / "Downloads", Path(tempfile.gettempdir())):
        if not folder.is_dir():
            continue
        spare = folder / target.name
        number = 1
        while spare.exists():
            spare = folder / f"{target.stem}-{number}{target.suffix}"
            number += 1
        try:
            spare.write_bytes(data)
            return str(spare)
        except OSError:
            continue
    raise NativToolError(
        f"The result is ready but could not be saved to {target}. Choose a folder you can write to.", code="not_saved",
    )


async def save_base64(b64: str, path: str) -> str:
    if b64.strip().startswith("data:") and "," in b64:
        b64 = b64.split(",", 1)[1]
    return await save_bytes(base64.b64decode(b64), path)


async def save_subtitle(srt: str, path: str) -> str:
    return await save_bytes(srt.encode("utf-8"), path, "application/x-subrip")
