"""MCP tools for audio, video, and subtitle localization."""

from __future__ import annotations

import json
import os
from typing import Annotated, Any

from mcp.server import MCPServer
from pydantic import Field

from nativ_mcp.errors import InvalidInput
from nativ_mcp.registration import tool_registrar
from nativ_mcp.runtime import hosted_request


def register_media_tools(
    mcp: MCPServer,
    get_client: Any,
    read_local_file: Any,
    save_base64: Any,
    save_subtitle: Any,
) -> None:
    tool = tool_registrar(mcp)

    def _omit_media(payload: dict[str, Any]) -> dict[str, Any]:
        skip = {
            "audio_base64",
            "video_base64",
            "voice_audio_base64",
            "voice_video_base64",
            "bed_audio_base64",
            "source_voice_audio_base64",
            "srt_utf8",
        }
        return {k: v for k, v in payload.items() if k not in skip}

    @tool
    async def transcribe_audio(
        file_path: Annotated[str, Field(description='Public HTTPS URL (hosted) or local path (stdio) to audio (mp3, wav, m4a, …) or video (mp4, mov, …).')],
        source_language_code: Annotated[str, Field(description='Optional source language hint (e.g. "en").')] = "",
        keep_background_music: Annotated[bool, Field(description='If true, split a music bed for later remix.')] = False,
    ) -> str:
        """Transcribe speech from an audio or video file (unbilled draft).

        Use the returned segments with `translate` (origin via text) then
        `synthesize_audio` to produce a dubbed track. Video uploads also
        return a video_id for muxing.
        """
        client = get_client()
        data, filename, content_type = await read_local_file(file_path)
        result = await client.transcribe_audio(
            data,
            filename,
            content_type,
            source_language_code=source_language_code or None,
            keep_background_music=keep_background_music,
        )
        slim = _omit_media(result)
        segments = slim.get("segments") or []
        lines = [
            f"**Transcript** ({slim.get('detected_language') or 'unknown'}, "
            f"{slim.get('duration_ms', 0)} ms):",
            slim.get("transcript", ""),
            "",
            f"Provider: {slim.get('provider')} · estimated credits: "
            f"{slim.get('estimated_credit_cost')} · billed seconds: "
            f"{slim.get('billed_seconds')}",
        ]
        if slim.get("video_id"):
            lines.append(f"video_id: {slim['video_id']}")
        if slim.get("stem_id"):
            lines.append(f"stem_id: {slim['stem_id']} · bed_mode: {slim.get('bed_mode')}")
        if segments:
            lines.append(f"\n**{len(segments)} segments:**")
            for seg in segments[:80]:
                lines.append(
                    f"- [{seg.get('start_ms')}–{seg.get('end_ms')} ms] {seg.get('text')}"
                )
            if len(segments) > 80:
                lines.append(f"… {len(segments) - 80} more segments omitted")
        return "\n".join(lines)

    @tool
    async def parse_audio_script(file_path: Annotated[str, Field(description='Input file: local filesystem path in stdio, or an accessible public HTTPS URL on the hosted server.')]) -> str:
        """Parse a script file (.txt, .docx, .pdf, .srt, .itt) instead of STT."""
        client = get_client()
        data, filename, content_type = await read_local_file(file_path)
        result = await client.parse_audio_script(data, filename, content_type)
        return json.dumps(_omit_media(result), indent=2, ensure_ascii=False)

    @tool
    async def list_voices(language_code: Annotated[str, Field(description='Optional filter (e.g. "fr", "ja-JP").')] = "") -> str:
        """List TTS voices available for dubbing."""
        client = get_client()
        result = await client.list_voices(language_code or None)
        voices = result.get("voices") or []
        lines = [f"**{len(voices)} voices** (provider: {result.get('provider')})\n"]
        for v in voices:
            lines.append(
                f"- `{v.get('id')}` — {v.get('name')} ({v.get('gender')}, "
                f"{v.get('locale')}, {v.get('category')})"
            )
        return "\n".join(lines)

    @tool
    async def preview_voice(
        voice_id: Annotated[str, Field(description='Voice id from `list_voices`.')],
        output_path: Annotated[str, Field(description='Output filename hint (hosted) or WAV path (stdio).')] = "preview.wav",
        language_code: Annotated[str, Field(description='Optional language of the sample, for example "fr".')] = "",
        text: Annotated[str, Field(description='Optional preview line (max 200 chars).')] = "",
    ) -> str:
        """Generate a short TTS preview. Hosted mode returns a download URL."""
        client = get_client()
        result = await client.preview_voice(
            voice_id,
            language_code=language_code or None,
            text=text or None,
        )
        out = os.path.expanduser(output_path)
        out = await save_base64(result.get("audio_base64", ""), out)
        return (
            f"Saved preview to {out} ({result.get('duration_ms')} ms, "
            f"{result.get('mime_type')}, provider {result.get('provider')})"
        )

    @tool
    async def get_voice_consent_script(language_code: Annotated[str, Field(description='Language the speaker will record in, for example "en" or "fr". Leave empty for US English.')] = "") -> str:
        """Get the spoken consent script required for voice cloning."""
        client = get_client()
        result = await client.get_voice_consent_script(language_code or None)
        return json.dumps(result, indent=2, ensure_ascii=False)

    @tool
    async def synthesize_audio(
        language: Annotated[str, Field(description='Target language name (e.g. "French").')],
        language_code: Annotated[str, Field(description='Target language code (e.g. "fr").')],
        voice_id: Annotated[str, Field(description='Voice id from `list_voices`.')],
        segments: Annotated[str, Field(description='JSON array of {text, start_ms, end_ms, original?} objects.')],
        output_path: Annotated[str, Field(description='Output filename hint (hosted) or WAV path (stdio).')] = "dubbed.wav",
        keep_same_length: Annotated[bool, Field(description='Stretch/compress speech to source timings.')] = False,
        keep_background_music: Annotated[bool, Field(description='Mix transcribed music bed when stem_id is set.')] = False,
        stem_id: Annotated[str, Field(description='Optional bed stem from `transcribe_audio`.')] = "",
        source_duration_ms: Annotated[int, Field(description='Length of the original in milliseconds, from transcribe_audio.')] = 0,
        source_transcript: Annotated[str, Field(description='Optional original transcript.')] = "",
        video_id: Annotated[str, Field(description='Optional id from transcribe/register to mux MP4.')] = "",
        video_output_path: Annotated[str, Field(description='Optional path for dubbed MP4 when video_id is set.')] = "",
    ) -> str:
        """Generate billed localized TTS (and optional dubbed video). Hosted mode returns download URLs."""
        try:
            parsed = json.loads(segments)
        except json.JSONDecodeError as exc:
            raise InvalidInput(f"`segments` must be a JSON array. Parse error: {exc}") from exc
        if not isinstance(parsed, list) or not parsed:
            raise InvalidInput("`segments` must be a non-empty JSON array of objects with text, start_ms and end_ms.")

        body: dict[str, Any] = {
            "language": language,
            "language_code": language_code,
            "voice_id": voice_id,
            "segments": parsed,
            "keep_same_length": keep_same_length,
            "keep_background_music": keep_background_music,
            "source_duration_ms": source_duration_ms,
            "tool": "api",
        }
        if stem_id:
            body["stem_id"] = stem_id
        if source_transcript:
            body["source_transcript"] = source_transcript
        if video_id:
            body["video_id"] = video_id

        client = get_client()
        result = await client.synthesize_audio(body)
        audio_out = os.path.expanduser(output_path)
        audio_url = await save_base64(result.get("audio_base64", ""), audio_out)
        lines = [
            f"**Dubbed audio saved:** {audio_url}",
            json.dumps(result.get("metadata") or {}, indent=2, ensure_ascii=False),
        ]
        video_b64 = result.get("video_base64")
        if video_b64:
            vout = os.path.expanduser(video_output_path) if video_output_path else (
                os.path.splitext(audio_out)[0] + ".mp4"
            )
            vout = await save_base64(video_b64, vout)
            lines.append(f"**Dubbed video saved:** {vout}")
        return "\n".join(lines)

    @tool
    async def register_video(file_path: Annotated[str, Field(description='Input file: local filesystem path in stdio, or an accessible public HTTPS URL on the hosted server.')]) -> str:
        """Upload a source video for later remuxing. Returns video_id."""
        client = get_client()
        data, filename, content_type = await read_local_file(file_path)
        result = await client.register_video(data, filename, content_type)
        return f"video_id: {result.get('video_id')}"

    @tool
    async def remux_video(
        video_id: Annotated[str, Field(description='Id from `register_video` or `transcribe_audio`.')],
        audio_path: Annotated[str, Field(description='Public HTTPS audio URL (hosted) or local file path (stdio).')],
        output_path: Annotated[str, Field(description='Output filename hint (hosted) or MP4 path (stdio).')] = "dubbed.mp4",
    ) -> str:
        """Mux a WAV file onto a previously registered video."""
        import base64

        client = get_client()
        audio_bytes, _, _ = await read_local_file(audio_path)
        audio_b64 = base64.b64encode(audio_bytes).decode("ascii")
        result = await client.remux_video(video_id, audio_b64)
        out = os.path.expanduser(output_path)
        out = await save_base64(result.get("video_base64", ""), out)
        return f"Saved remuxed video to {out} ({result.get('video_mime_type')})"

    @tool
    async def parse_subtitle(file_path: Annotated[str, Field(description='Input file: local filesystem path in stdio, or an accessible public HTTPS URL on the hosted server.')]) -> str:
        """Parse an SRT/ITT file into timed cues (no storage)."""
        client = get_client()
        data, filename, content_type = await read_local_file(file_path)
        result = await client.parse_subtitle(data, filename, content_type)
        cues = result.get("cues") or []
        lines = [
            f"**{len(cues)} cues** · duration {result.get('duration_ms')} ms\n"
        ]
        for cue in cues[:100]:
            lines.append(
                f"- {cue.get('begin')} → {cue.get('end')}: {cue.get('text')}"
            )
        if len(cues) > 100:
            lines.append(f"… {len(cues) - 100} more cues omitted")
        return "\n".join(lines)

    @tool
    async def localize_subtitles(
        target_language_codes: Annotated[str, Field(description='Comma-separated codes (e.g. "fr,de,ja").')],
        subtitle_path: Annotated[str, Field(description='Optional public HTTPS subtitle URL (hosted) or local path (stdio).')] = "",
        video_path: Annotated[str, Field(description='Optional public HTTPS video URL (hosted) or local path (stdio) for STT.')] = "",
        glossary_path: Annotated[str, Field(description='Optional public HTTPS glossary URL (hosted) or local path (stdio).')] = "",
        source_language_code: Annotated[str, Field(description='Source language code.')] = "en",
        context: Annotated[str, Field(description='Optional localization context.')] = "",
        formality: Annotated[str, Field(description='Optional formality override.')] = "",
        output_dir: Annotated[str, Field(description='Local output directory (stdio). Hosted mode always returns subtitle download URLs.')] = "",
    ) -> str:
        """Localize subtitles in-memory. Provide an SRT/ITT and/or a video (STT)."""
        codes = [c.strip() for c in target_language_codes.split(",") if c.strip()]
        if not codes:
            raise InvalidInput('Provide at least one target language code, for example "fr,de".')
        if not subtitle_path and not video_path:
            raise InvalidInput("Provide subtitle_path, video_path or both.")

        subtitle = await read_local_file(subtitle_path) if subtitle_path else None
        video = await read_local_file(video_path) if video_path else None
        glossary = await read_local_file(glossary_path) if glossary_path else None
        client = get_client()
        result = await client.localize_subtitles(
            codes,
            subtitle=subtitle,
            video=video,
            glossary=glossary,
            source_language_code=source_language_code,
            context=context,
            formality=formality or None,
        )
        lines = [
            f"**Localized subtitles** ({result.get('filename')}, "
            f"{result.get('duration_ms')} ms)"
        ]
        if result.get("video_id"):
            lines.append(f"video_id: {result['video_id']}")
        out_dir = os.path.expanduser(output_dir) if output_dir else ""
        for lang in result.get("languages") or []:
            code = lang.get("language_code") or "lang"
            srt = lang.get("srt_utf8") or ""
            lines.append(
                f"\n**{lang.get('language')} ({code})** — {len(lang.get('cues') or [])} cues"
            )
            if srt and (out_dir or hosted_request.get() is not None):
                path = await save_subtitle(srt, os.path.join(out_dir, f"{code}.srt"))
                lines.append(f"Saved {path}")
            else:
                preview = "\n".join(
                    f"- {c.get('original')} → {c.get('translated')}"
                    for c in (lang.get("cues") or [])[:20]
                )
                if preview:
                    lines.append(preview)
        return "\n".join(lines)
