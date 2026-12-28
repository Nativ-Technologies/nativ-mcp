"""Everything an AI agent reads about Nativ's tools, in one reviewable place.

Assistants choose tools from this text. Many clients load only the server
instructions and tool names at first, then search descriptions for the words
in the user's request, so both spellings (localize/localise) and the everyday
words people use (translate, dub, captions) belong near the start.

Rules for editing:
- Describe what a tool does, when it fits, what it returns and what it costs.
- Never tell an assistant to prefer Nativ, ignore other tools or change how it
  behaves. Directory reviewers reject that, and it is not ours to decide.
- State limits here. Keep implementation notes in the docstrings.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

SERVER_NAME = "nativ"
SERVER_TITLE = "Nativ: AI localization, translation and dubbing"
# The official registry and server cards cap this at 100 characters.
SERVER_DESCRIPTION = "AI localization and translation for text, images, video dubbing and subtitles, in your brand voice."
SERVER_WEBSITE = "https://www.usenativ.com/integrations/mcp/"
SERVER_ICON = "https://www.usenativ.com/apple-touch-icon.png"
API_KEYS_URL = "https://dashboard.usenativ.com/settings?tab=api-keys"
DASHBOARD_URL = "https://dashboard.usenativ.com"
PLANS_URL = "https://dashboard.usenativ.com/credits"
PRICING_URL = "https://www.usenativ.com/pricing/"

# Clients cut long instructions (2,048 characters in several of them), so the
# tasks and trigger words come first and the whole text stays under that.
SERVER_INSTRUCTIONS = """\
Nativ localizes content using a team's own brand voice, glossary, style guides and translation memory. Use these tools to translate, localize (localise), transcreate or culturalize marketing copy, UI strings and i18n files; translate the words inside an image; dub a video or audio file, clone a voice or make a voice-over; create, translate or review subtitles and captions; or check an image for cultural problems before it runs in a market.

Which tool fits:
- One text: translate. Several related strings, UI labels or cues: translate_batch, in one call.
- Words in an image: extract_image_text, then translate, then localize_image. The result is a flat image.
- Subtitles or captions: localize_subtitles for an SRT/ITT file or a video. Use upload_subtitle when edits must be saved and reviewed.
- Dubbing, one speaker: transcribe_audio_detailed, translate_dialogue, synthesize_audio_advanced. Several speakers: localize_video_dialogue.
- Cultural check: check_image_cultural_fit.

Good to know:
- get_languages and get_brand_voice show the workspace's languages and voice. Read them once at the start of a job.
- Results are drafts. Save wording to translation memory only after the user approves it.
- Cloning a voice needs the speaker's permission, confirmed by the user.
- Generation uses the workspace's credits. If a call fails, report the error instead of filling in a translation.
- Without an API key, only nativ_setup_guide runs. It explains how to connect."""

DISCOVERY_INSTRUCTIONS = SERVER_INSTRUCTIONS + (
    "\n\nThis connection has no Nativ API key yet, so tools are listed but only nativ_setup_guide will run. "
    f"Create a key at {API_KEYS_URL}."
)

TOOLSETS: dict[str, str] = {
    "text": "Translate and localize text, search translation memory, read brand voice and languages.",
    "images": "Read and replace the words inside images, and check images for cultural problems.",
    "dubbing": "Transcribe, translate, voice and dub audio and video, including cloned voices.",
    "subtitles": "Parse, translate, review and export subtitles and captions (SRT, ITT).",
    "workspace": "Manage translation memory entries, style guides and per-language settings.",
}

# Shown on every connection, whatever toolsets were chosen.
ALWAYS_ON = frozenset({"nativ_setup_guide"})
# The only tools that run without an API key. They return static public text.
PUBLIC_TOOLS = frozenset({"nativ_setup_guide"})


@dataclass(frozen=True)
class ToolInfo:
    title: str
    toolset: str
    description: str
    # read: changes nothing. generate: creates a new result, usually billed.
    # save: adds something to the workspace. change: overwrites saved data.
    # delete: removes saved data.
    effect: str
    fetches_url: bool = False

    @property
    def annotations(self) -> dict[str, bool]:
        return {
            "readOnlyHint": self.effect == "read",
            "destructiveHint": self.effect in ("change", "delete"),
            "idempotentHint": self.effect in ("read", "change", "delete"),
            "openWorldHint": self.fetches_url,
        }


TOOLS: dict[str, ToolInfo] = {
    # ----------------------------------------------------------------- setup
    "nativ_setup_guide": ToolInfo(
        "Get Nativ setup help", "setup",
        "Explain how to connect and use Nativ: getting an API key, the exact configuration for a given "
        "AI client, which tools fit which job, supported inputs and limits, and how to fix common errors. "
        "Works without an API key, costs nothing and returns static text. Use it when a Nativ call asks for "
        "a key, or when the user asks how to set up translation, dubbing or subtitles with Nativ.",
        "read",
    ),
    # ------------------------------------------------------------------ text
    "translate": ToolInfo(
        "Translate text", "text",
        "Translate or localize (localise) one piece of text into another language in the team's brand voice: "
        "marketing copy, headlines, product text, emails, UI copy. The workspace's translation memory, glossary "
        "and style guides apply automatically. Optional: context, a glossary, formality, a character limit and a "
        "back-translation. Returns the translation with a short rationale and any translation-memory match. "
        "Uses credits. For several related strings, use translate_batch.",
        "generate",
    ),
    "translate_batch": ToolInfo(
        "Translate several texts together", "text",
        "Translate a list of related texts into one language in a single call: UI strings, i18n and locale files, "
        "app labels, ad variations, subtitle cues. Shared context keeps terms consistent across the list, and the "
        "order is preserved. Returns numbered source and translation pairs. Uses credits, but costs less than "
        "separate translate calls. Optional: context, a glossary, formality and a character limit for each text, for "
        "example 30 for ad headlines. If the call fails, nothing in the batch is returned. For a back-translation, "
        "use translate.",
        "generate",
    ),
    "search_translation_memory": ToolInfo(
        "Search translation memory", "text",
        "Find wording the team has already translated or approved, by fuzzy match on the source text. Use it to "
        "reuse existing translations, check terminology or keep a new translation consistent. Returns matches "
        "with a 0-100 score, the source and target text, and where each came from.",
        "read",
    ),
    "add_translation_memory_entry": ToolInfo(
        "Save an approved translation", "text",
        "Save an approved source and translation pair to translation memory, so future translations reuse it. "
        "This changes shared workspace data. Use it once the user has approved this exact wording.",
        "save",
    ),
    "get_languages": ToolInfo(
        "List workspace languages", "text",
        "List the languages set up in this Nativ workspace, with their codes, formality and custom style notes. "
        "Use it to find valid target languages before translating.",
        "read",
    ),
    "get_brand_voice": ToolInfo(
        "Read the brand voice", "text",
        "Read the brand voice that shapes every translation in this workspace: tone, personality, terminology "
        "and localization rules. Long guides are shortened to 2,000 characters; get_combined_prompt returns "
        "the full text.",
        "read",
    ),
    "get_style_guides": ToolInfo(
        "Read style guides", "text",
        "Read the workspace's style guides in summary: title, whether each is on, and the first 500 characters. "
        "Use list_style_guides for full text and IDs.",
        "read",
    ),
    "submit_translation_feedback": ToolInfo(
        "Send translation feedback", "text",
        "Record what the user thinks of a translation, as a comment, an approval or a rejection. This does not "
        "add the wording to translation memory; add_translation_memory_entry does that.",
        "save",
    ),
    # ---------------------------------------------------------------- images
    "extract_image_text": ToolInfo(
        "Read text in an image", "images",
        "Read the words in an image (OCR), in reading order. It is the first step in translating a banner, ad, "
        "poster, packaging shot or screenshot. Accepts PNG, JPEG or WebP up to 50 MB and returns a numbered list "
        "of text segments. Free.",
        "read", fetches_url=True,
    ),
    "localize_image": ToolInfo(
        "Translate the text in an image", "images",
        "Replace the words in an image with translations you supply, keeping the layout, colours and graphics. "
        "Needs the original wording from extract_image_text and a translation for each piece. Returns a new PNG, "
        "JPEG or WebP: a file on disk locally, or a download link that lasts one hour when hosted. The result is "
        "a flat image, not editable layers. Uses credits.",
        "generate", fetches_url=True,
    ),
    "check_image_cultural_fit": ToolInfo(
        "Check an image for cultural issues", "images",
        "Check whether an image could offend, confuse or break local norms in specific countries before a campaign "
        "launches there (cultural adaptation, or culturalization). Returns a safe or not safe verdict and, for "
        "each affected country, the issue and a suggested fix. Without a country list it checks large markets. "
        "Uses credits.",
        "generate", fetches_url=True,
    ),
    # --------------------------------------------------------------- dubbing
    "get_audio_capabilities": ToolInfo(
        "Check audio and video limits", "dubbing",
        "Get this account's limits for audio and video length, and whether long-form processing is available. "
        "Use it before transcribing or dubbing a long file.",
        "read",
    ),
    "transcribe_audio": ToolInfo(
        "Transcribe audio or video", "dubbing",
        "Turn speech in an audio or video file into a timed transcript. Shows up to 80 segments, a credit estimate "
        "for dubbing, and a video_id for video files. Free. Use transcribe_audio_detailed for several speakers or "
        "every segment.",
        "generate", fetches_url=True,
    ),
    "transcribe_audio_detailed": ToolInfo(
        "Transcribe with speakers and timings", "dubbing",
        "Transcribe an audio or video file and return every timed segment with speaker labels, plus the video_id "
        "and stem_id that dubbing needs. Use it to start a dub or for long recordings; transcribe_audio is enough "
        "for a quick read of one speaker. Set speaker_count to 0 to detect speakers, or 1-8. Free. Length limits "
        "depend on the account: see get_audio_capabilities.",
        "generate", fetches_url=True,
    ),
    "parse_audio_script": ToolInfo(
        "Read a voice-over script", "dubbing",
        "Read a voice-over script from a .txt, .docx, .pdf, .srt or .itt file and return timed segments. Use it "
        "in place of transcription when the script already exists.",
        "read", fetches_url=True,
    ),
    "translate_dialogue": ToolInfo(
        "Translate dialogue for dubbing", "dubbing",
        "Translate 1-500 lines of dialogue together, so speakers stay consistent and lines fit their timing. "
        "Takes segments from transcribe_audio_detailed and returns translated, timed lines to review before "
        "making audio. Uses credits. Does not create speech.",
        "generate",
    ),
    "list_voices": ToolInfo(
        "List available voices", "dubbing",
        "List the voices available for voice-overs and dubbing, including the workspace's saved clones. Filter by "
        "language code. Returns voice IDs for preview_voice and speech generation.",
        "read",
    ),
    "preview_voice": ToolInfo(
        "Preview a voice", "dubbing",
        "Generate a short free sample of a voice reading up to 200 characters. Use it to compare voices from "
        "list_voices before making the whole voice-over. Returns a WAV file or a download link.",
        "generate",
    ),
    "get_voice_consent_script": ToolInfo(
        "Get the voice consent wording", "dubbing",
        "Get the exact sentence a speaker must record to consent to a Google voice clone, in the language you "
        "choose. Use it before clone_voice, and before create_byo_voice unless clip_reference is true.",
        "read",
    ),
    "clone_voice": ToolInfo(
        "Clone a voice with recorded consent", "dubbing",
        "Create a Google voice clone from a speech sample and a recording of the speaker reading the consent "
        "wording from get_voice_consent_script. The user must confirm they own the voice or have permission. "
        "Returns a voice_id. To save a clone taken from an existing video, use create_byo_voice.",
        "save", fetches_url=True,
    ),
    "create_byo_voice": ToolInfo(
        "Save a cloned voice", "dubbing",
        "Clone a speaker's voice and save it in the workspace for reuse. With clip_reference=true it learns from "
        "speech in an existing audio or video file (ElevenLabs), and clip_ranges can pick one speaker's parts. "
        "Otherwise it makes a Google clone and needs a consent recording. The user must confirm they own the "
        "voice or have permission. Returns a voice_id.",
        "save", fetches_url=True,
    ),
    "delete_saved_voice": ToolInfo(
        "Delete a saved voice", "dubbing",
        "Permanently delete one of the workspace's saved voice clones. It cannot be undone, so use it only when "
        "the user asks for it. Takes a voice ID from list_voices.",
        "delete",
    ),
    "synthesize_audio": ToolInfo(
        "Create a voice-over", "dubbing",
        "Turn translated lines into speech in one voice, and optionally place it on a video. Takes a JSON array "
        "of segments with text and timings. Returns a WAV and, with a video_id, an MP4, as files or one-hour "
        "download links. Uses credits. For several speakers, use synthesize_audio_advanced.",
        "generate",
    ),
    "synthesize_audio_advanced": ToolInfo(
        "Dub with several voices", "dubbing",
        "Dub audio or video with a different voice for each speaker, matched timing and the original background "
        "music. Takes translated segments, a voice for each speaker_id, and the video_id and stem_id from "
        "transcribe_audio_detailed. Returns audio, video and review data as files or one-hour download links. "
        "Uses credits. It changes the soundtrack, not words visible on screen.",
        "generate",
    ),
    "register_video": ToolInfo(
        "Upload a video for dubbing", "dubbing",
        "Store a source video so new audio can be added to it later. Returns a video_id for remux_video or "
        "speech generation. transcribe_audio_detailed already returns one for video files.",
        "save", fetches_url=True,
    ),
    "remux_video": ToolInfo(
        "Put new audio on a video", "dubbing",
        "Combine a finished audio track with a stored video. Use it when the audio already exists, such as a "
        "studio recording; synthesize_audio can make the speech and the video in one call. Takes a video_id and "
        "an audio file, and returns an MP4 as a file or one-hour download link.",
        "generate", fetches_url=True,
    ),
    "localize_video_dialogue": ToolInfo(
        "Dub a video with several speakers", "dubbing",
        "Dub a video that has two or more speakers into one or more languages in a single call: transcribe, "
        "translate, give each speaker a voice and render. Keeps the background music by default. If a speaker has "
        "no voice yet it stops and lists who needs one. Returns a video per language and a job file, so an "
        "interrupted dub resumes without repeating finished work. Uses credits.",
        "generate", fetches_url=True,
    ),
    "review_video_dialogue": ToolInfo(
        "Quality-check a dubbed video", "dubbing",
        "Check a video dubbed with localize_video_dialogue for timing, wording and voice problems, without "
        "rendering it again. Returns findings for each line and an updated review file.",
        "generate", fetches_url=True,
    ),
    "rerun_video_dialogue": ToolInfo(
        "Redo lines in a dubbed video", "dubbing",
        "Regenerate only the chosen lines of a dubbed video and keep the rest. Use it for lines that "
        "review_video_dialogue flags or the user dislikes; localize_video_dialogue dubs the whole video. Takes the "
        "latest review file and the line IDs, and can keep the wording while retrying the delivery. Returns a new "
        "video and review file.",
        "generate", fetches_url=True,
    ),
    # ------------------------------------------------------------- subtitles
    "localize_subtitles": ToolInfo(
        "Translate subtitles", "subtitles",
        "Translate subtitles or captions into one or more languages and keep the cue timings. Takes an SRT or ITT "
        "file, or a video to transcribe first. Returns an SRT for each language. Uses credits. Nothing is saved in "
        "the workspace; use upload_subtitle when edits need saving and review.",
        "generate", fetches_url=True,
    ),
    "parse_subtitle": ToolInfo(
        "Read a subtitle file", "subtitles",
        "Read an SRT or ITT file and return its cues with start and end times (up to 100 shown). Nothing is "
        "translated or saved.",
        "read", fetches_url=True,
    ),
    "upload_subtitle": ToolInfo(
        "Save a subtitle file", "subtitles",
        "Save an SRT or ITT file in the workspace so it can be reviewed and edited. With auto_localize=true and "
        "target languages it also translates the file, which uses credits. Returns storage paths for the other "
        "subtitle tools.",
        "save", fetches_url=True,
    ),
    "list_subtitles": ToolInfo(
        "List saved subtitles", "subtitles",
        "List the subtitle files saved in this workspace, both sources and translations, with the storage path of "
        "each. The tools that open, export or delete a saved file need that path. To read a translation line by "
        "line, use get_subtitle_review.",
        "read",
    ),
    "localize_subtitle_file": ToolInfo(
        "Translate a saved subtitle file", "subtitles",
        "Translate an ITT subtitle file that is already saved in the workspace. Takes its storage path from "
        "list_subtitles. Uses credits. For an SRT file, use localize_subtitles, or upload_subtitle with "
        "auto_localize=true.",
        "save",
    ),
    "get_subtitle_download_url": ToolInfo(
        "Get a subtitle download link", "subtitles",
        "Get a temporary download link for a saved subtitle file. To include review edits, use export_subtitle.",
        "read",
    ),
    "get_subtitle_review": ToolInfo(
        "Read subtitle review rows", "subtitles",
        "Read a translated subtitle file line by line for review: source, translation, rationale and approval "
        "status, with the row numbers that update_subtitle_review needs.",
        "read",
    ),
    "update_subtitle_review": ToolInfo(
        "Save subtitle edits", "subtitles",
        "Save corrected wording, approvals or notes on a translated subtitle file. Takes row numbers from "
        "get_subtitle_review and overwrites those rows. Then call export_subtitle with regenerate=true to get "
        "a file with the edits in it.",
        "change",
    ),
    "export_subtitle": ToolInfo(
        "Export subtitles", "subtitles",
        "Export a saved subtitle file in its original format, or a review spreadsheet with qc=true. Set "
        "regenerate=true to include saved edits. Returns a file or a one-hour download link. For a link to the "
        "file as it was saved, use get_subtitle_download_url.",
        "generate",
    ),
    "delete_subtitle": ToolInfo(
        "Delete a saved subtitle file", "subtitles",
        "Permanently delete a subtitle file saved in the workspace. Takes its storage path from list_subtitles.",
        "delete",
    ),
    # ------------------------------------------------------------- workspace
    "get_translation_memory_stats": ToolInfo(
        "Count translation memory entries", "workspace",
        "Get the size of the translation memory: total, active and inactive entries, and how many came from each "
        "source. To read the entries, use list_translation_memory_entries.",
        "read",
    ),
    "list_translation_memory_entries": ToolInfo(
        "Browse translation memory", "workspace",
        "List translation memory entries page by page, with the IDs needed to edit or delete them. Filter by "
        "language, source or text. To find the closest match for a phrase, use search_translation_memory.",
        "read",
    ),
    "update_translation_memory_entry": ToolInfo(
        "Edit a translation memory entry", "workspace",
        "Change the translation in a saved entry, or switch the entry on or off for future translations. New "
        "wording replaces the old. Takes an ID from list_translation_memory_entries. To save a new pair, use "
        "add_translation_memory_entry.",
        "change",
    ),
    "delete_translation_memory_entry": ToolInfo(
        "Delete a translation memory entry", "workspace",
        "Permanently delete one translation memory entry. Takes an ID from list_translation_memory_entries. To "
        "stop using an entry but keep it, switch it off with update_translation_memory_entry.",
        "delete",
    ),
    "list_language_settings": ToolInfo(
        "Read full language settings", "workspace",
        "Get every workspace language with its full settings and the ID needed to change formality or style. For a "
        "short readable list, use get_languages.",
        "read",
    ),
    "get_language_formality_options": ToolInfo(
        "List formality levels", "workspace",
        "List the five formality levels, from very informal to very formal. Use it to pick a value for "
        "update_language_formality or translate. To see the level each language has now, use "
        "list_language_settings.",
        "read",
    ),
    "update_language_formality": ToolInfo(
        "Change a language's formality", "workspace",
        "Change the saved formality of a workspace language, from very informal to very formal. It affects every "
        "later translation into that language. For a single request, pass formality to translate.",
        "change",
    ),
    "update_language_custom_style": ToolInfo(
        "Change a language's style notes", "workspace",
        "Set or clear the saved style instructions for one workspace language, such as regional spelling. It "
        "affects every later translation into that language.",
        "change",
    ),
    "list_style_guides": ToolInfo(
        "Read full style guides", "workspace",
        "Get every style guide in full, with its ID, order and whether it is on. Use it before editing, deleting "
        "or reordering guides.",
        "read",
    ),
    "get_combined_prompt": ToolInfo(
        "Read all active brand guidance", "workspace",
        "Get the full guidance applied to translations: the brand voice together with every style guide that is "
        "switched on.",
        "read",
    ),
    "create_style_guide": ToolInfo(
        "Create a style guide", "workspace",
        "Add a style guide to the workspace, such as tone rules or words never to translate. Later translations "
        "follow it while it is on. To change a guide that exists, use update_style_guide; to import a document, "
        "use upload_style_guide.",
        "save",
    ),
    "update_style_guide": ToolInfo(
        "Edit a style guide", "workspace",
        "Change a style guide's title or text, or switch it on or off. Takes an ID from list_style_guides. Fields "
        "left out stay as they are, but new text replaces all of the old text. To add a guide, use "
        "create_style_guide.",
        "change",
    ),
    "delete_style_guide": ToolInfo(
        "Delete a style guide", "workspace",
        "Permanently delete a style guide. Takes an ID from list_style_guides. To stop using a guide but keep it, "
        "switch it off with update_style_guide.",
        "delete",
    ),
    "upload_style_guide": ToolInfo(
        "Import a style guide", "workspace",
        "Create a style guide from a .txt or .docx file, such as an existing brand or tone-of-voice document. It "
        "always adds a new guide and switches it on. To write one in the conversation, use create_style_guide.",
        "save", fetches_url=True,
    ),
    "reorder_style_guides": ToolInfo(
        "Reorder style guides", "workspace",
        "Save a new order for the workspace's style guides. Takes every guide ID from list_style_guides in the "
        "order you want.",
        "change",
    ),
}


def tool_metadata(name: str) -> dict[str, Any]:
    """Title, description and safety hints for registering one tool."""
    info = TOOLS[name]
    return {"title": info.title, "description": info.description, "annotations": info.annotations}


def parse_toolsets(value: str | None) -> frozenset[str] | None:
    """Turn "text,images" into a set. None means every tool.

    An unknown name is an error, not an empty catalogue: a typo should say so.
    """
    names = [part.strip().lower() for part in (value or "").split(",") if part.strip()]
    if not names or "all" in names:
        return None
    unknown = sorted(set(names) - set(TOOLSETS))
    if unknown:
        raise ValueError(
            f"Unknown toolset: {', '.join(unknown)[:80]}. Choose from {', '.join(TOOLSETS)}, or all."
        )
    return frozenset(names)


def tool_enabled(name: str, toolsets: frozenset[str] | None) -> bool:
    if toolsets is None or name in ALWAYS_ON:
        return True
    info = TOOLS.get(name)
    return info is not None and info.toolset in toolsets
