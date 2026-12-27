<!-- Written by scripts/update_docs.py. Change the text in src/nativ_mcp/catalog.py instead. -->
# Nativ MCP tools: inputs and examples

The [Nativ MCP server](https://github.com/Nativ-Technologies/nativ-mcp) has 55 tools for translating and localizing text, images, audio, video and subtitles in a team's brand voice. This page lists every input and shows an example call.

- Connect to `https://mcp.usenativ.com/mcp`, or run the server on your computer with `npx -y nativ-mcp` or `uvx nativ-mcp`. The steps for each AI client are in the [README](https://github.com/Nativ-Technologies/nativ-mcp#install).
- The hosted server reads files from public HTTPS links. The server on your computer, called stdio in the tables, takes the path of a file.
- Each example shows the name and arguments of a tool call. Capitals such as `VOICE_ID` stand for a value that another tool returns.

## Setup

Works without an API key and is always loaded.

### nativ_setup_guide

**Get Nativ setup help.** Explain how to connect and use Nativ: getting an API key, the exact configuration for a given AI client, which tools fit which job, supported inputs and limits, and how to fix common errors. Works without an API key, costs nothing and returns static text. Use it when a Nativ call asks for a key, or when the user asks how to set up translation, dubbing or subtitles with Nativ.

| Input | Type | Default | Description |
| --- | --- | --- | --- |
| `client` | string | empty | What to connect: claude-code, claude-desktop, chatgpt, codex, grok-build (Cursor), vscode, copilot-cli, antigravity, gemini-cli, devin-desktop (Windsurf), opencode, claude-api, openai-api, http-api, python or node. Leave empty for an overview. |

```json
{
  "name": "nativ_setup_guide",
  "arguments": {
    "client": "claude-code"
  }
}
```

## Text

Translate and localize text, search translation memory, read brand voice and languages.

To load only these tools, connect to `https://mcp.usenativ.com/mcp?toolsets=text`.

### translate

**Translate text.** Translate or localize (localise) one piece of text into another language in the team's brand voice: marketing copy, headlines, product text, emails, UI copy. The workspace's translation memory, glossary and style guides apply automatically. Optional: context, a glossary, formality, a character limit and a back-translation. Returns the translation with a short rationale and any translation-memory match. Uses credits. For several related strings, use `translate_batch`.

| Input | Type | Default | Description |
| --- | --- | --- | --- |
| `text` | string | required | The text to translate. |
| `target_language` | string | required | Full target language name (e.g. "French", "German", "Japanese"). |
| `target_language_code` | string | empty | Optional ISO language code (e.g. "fr", "de", "ja"). |
| `source_language` | string | `"English"` | Source language name. Defaults to English. |
| `source_language_code` | string | `"en"` | Source language code. Defaults to "en". |
| `context` | string | empty | Optional context to guide the translation (e.g. "marketing headline for Gen Z audience"). |
| `glossary` | string | empty | Optional inline glossary as CSV (e.g. "term,translation\nbrand,marque"). |
| `formality` | string | empty | Tone override — one of: very_informal, informal, neutral, formal, very_formal. |
| `max_characters` | integer | `0` | Optional strict character limit for the translation output. The result says if it is still too long. |
| `backtranslate` | boolean | `false` | If true, also returns a back-translation to verify intent. |

```json
{
  "name": "translate",
  "arguments": {
    "text": "Launch your product globally",
    "target_language": "French",
    "context": "Headline on the homepage"
  }
}
```

### translate_batch

**Translate several texts together.** Translate a list of related texts into one language in a single call: UI strings, i18n and locale files, app labels, ad variations, subtitle cues. Shared context keeps terms consistent across the list, and the order is preserved. Returns numbered source and translation pairs. Uses credits, but costs less than separate translate calls. Optional: context, a glossary, formality and a character limit for each text, for example 30 for ad headlines. If the call fails, nothing in the batch is returned. For a back-translation, use translate.

| Input | Type | Default | Description |
| --- | --- | --- | --- |
| `texts` | array of strings | required | List of texts to translate. |
| `target_language` | string | required | Full target language name (e.g. "French"). |
| `target_language_code` | string | empty | Optional ISO language code. |
| `source_language` | string | `"English"` | Source language name. Defaults to English. |
| `source_language_code` | string | `"en"` | Source language code. Defaults to "en". |
| `context` | string | empty | Optional context to guide all translations. |
| `formality` | string | empty | Tone override for all translations. |
| `output_format` | string | `"text"` | "text" returns a readable numbered list. "json" returns an array of source, translation and tm_score, which is easier to write back to a file. |
| `glossary` | string | empty | Optional inline glossary as CSV, used for every text (e.g. "term,translation\nbrand,marque"). |
| `max_characters` | integer | `0` | Optional character limit for each translation, for example 30 for ad headlines. Results that are still too long are marked. |

```json
{
  "name": "translate_batch",
  "arguments": {
    "texts": [
      "Sign up",
      "Log in",
      "Settings"
    ],
    "target_language": "French",
    "context": "Buttons in a mobile app"
  }
}
```

### search_translation_memory

**Search translation memory.** Find wording the team has already translated or approved, by fuzzy match on the source text. Use it to reuse existing translations, check terminology or keep a new translation consistent. Returns matches with a 0-100 score, the source and target text, and where each came from.

| Input | Type | Default | Description |
| --- | --- | --- | --- |
| `query` | string | required | Text to search for in the translation memory. |
| `source_language_code` | string | `"en"` | Source language code (default: "en"). |
| `target_language_code` | string | empty | Optional target language code to filter results. |
| `min_score` | number | `0.0` | Minimum fuzzy match score (0-100). The default, 0, returns every match above 0%. |
| `limit` | integer | `10` | Maximum number of results (default 10). |

```json
{
  "name": "search_translation_memory",
  "arguments": {
    "query": "Sign up"
  }
}
```

### add_translation_memory_entry

**Save an approved translation.** Save an approved source and translation pair to translation memory, so future translations reuse it. This changes shared workspace data. Use it once the user has approved this exact wording. Saves to the workspace.

| Input | Type | Default | Description |
| --- | --- | --- | --- |
| `source_text` | string | required | The original text. |
| `target_text` | string | required | The approved translation. |
| `source_language_code` | string | required | Source language code (e.g. "en"). |
| `target_language_code` | string | required | Target language code (e.g. "fr-FR"). |
| `name` | string | empty | Optional label for this entry (e.g. "homepage hero copy"). |

```json
{
  "name": "add_translation_memory_entry",
  "arguments": {
    "source_text": "Sign up",
    "target_text": "S'inscrire",
    "source_language_code": "en",
    "target_language_code": "fr-FR"
  }
}
```

### get_languages

**List workspace languages.** List the languages set up in this Nativ workspace, with their codes, formality and custom style notes. Use it to find valid target languages before translating.

No inputs.

```json
{
  "name": "get_languages",
  "arguments": {}
}
```

### get_brand_voice

**Read the brand voice.** Read the brand voice that shapes every translation in this workspace: tone, personality, terminology and localization rules. Long guides are shortened to 2,000 characters; `get_combined_prompt` returns the full text.

No inputs.

```json
{
  "name": "get_brand_voice",
  "arguments": {}
}
```

### get_style_guides

**Read style guides.** Read the workspace's style guides in summary: title, whether each is on, and the first 500 characters. Use `list_style_guides` for full text and IDs.

No inputs.

```json
{
  "name": "get_style_guides",
  "arguments": {}
}
```

### submit_translation_feedback

**Send translation feedback.** Record what the user thinks of a translation, as a comment, an approval or a rejection. This does not add the wording to translation memory; `add_translation_memory_entry` does that. Saves to the workspace.

| Input | Type | Default | Description |
| --- | --- | --- | --- |
| `source` | string | none | Original text associated with this translation feedback. |
| `result` | string | none | Translated text associated with this feedback. |
| `language` | string | none | Target language for this operation, for example "French". |
| `feedback` | string | none | User feedback about this translation. |
| `approved` | boolean | none | User approval state; saving approved memory requires explicit approval of the exact wording. |

```json
{
  "name": "submit_translation_feedback",
  "arguments": {
    "source": "Sign up",
    "result": "S'inscrire",
    "language": "French",
    "feedback": "Good for every button."
  }
}
```

## Images

Read and replace the words inside images, and check images for cultural problems.

To load only these tools, connect to `https://mcp.usenativ.com/mcp?toolsets=images`.

### extract_image_text

**Read text in an image.** Read the words in an image (OCR), in reading order. It is the first step in translating a banner, ad, poster, packaging shot or screenshot. Accepts PNG, JPEG or WebP up to 50 MB and returns a numbered list of text segments. Free.

| Input | Type | Default | Description |
| --- | --- | --- | --- |
| `image_path` | string | required | Public HTTPS URL (hosted) or local path (stdio) to a PNG, JPEG, or WebP image file. |

```json
{
  "name": "extract_image_text",
  "arguments": {
    "image_path": "https://example.com/banner.png"
  }
}
```

### localize_image

**Translate the text in an image.** Replace the words in an image with translations you supply, keeping the layout, colours and graphics. Needs the original wording from `extract_image_text` and a translation for each piece. Returns a new PNG, JPEG or WebP: a file on disk locally, or a download link that lasts one hour when hosted. The result is a flat image, not editable layers. Uses credits.

| Input | Type | Default | Description |
| --- | --- | --- | --- |
| `image_path` | string | required | Public HTTPS URL (hosted) or local path (stdio) to a PNG, JPEG, or WebP image to localize. |
| `replacements` | string | required | JSON array of {"original": "...", "translated": "..."} pairs, e.g. '[{"original": "Buy now", "translated": "Achetez maintenant"}]'. |
| `target_language_code` | string | required | Target language code (e.g. "fr-FR"), used for labelling output. |
| `output_path` | string | empty | Optional path to write the localized image to. Defaults to "<input>.<lang>.<format>" next to the source image. |
| `num_images` | integer | `1` | Number of variants to generate (1-5, default 1). |
| `output_format` | string | `"png"` | Output format — png, jpeg, or webp (default png). |

```json
{
  "name": "localize_image",
  "arguments": {
    "image_path": "https://example.com/banner.png",
    "replacements": "[{\"original\": \"Buy now\", \"translated\": \"Achetez maintenant\"}]",
    "target_language_code": "fr-FR"
  }
}
```

### check_image_cultural_fit

**Check an image for cultural issues.** Check whether an image could offend, confuse or break local norms in specific countries before a campaign launches there (cultural adaptation, or culturalization). Returns a safe or not safe verdict and, for each affected country, the issue and a suggested fix. Without a country list it checks large markets. Uses credits.

| Input | Type | Default | Description |
| --- | --- | --- | --- |
| `image_path` | string | required | Public HTTPS URL (hosted) or local path (stdio) to a PNG, JPEG, or WebP image. |
| `countries` | string | empty | Optional comma-separated list of countries to check against (e.g. "Saudi Arabia, Japan, France"). Defaults to the top markets by GDP. |

```json
{
  "name": "check_image_cultural_fit",
  "arguments": {
    "image_path": "https://example.com/banner.png",
    "countries": "Saudi Arabia, Japan, France"
  }
}
```

## Dubbing

Transcribe, translate, voice and dub audio and video, including cloned voices.

To load only these tools, connect to `https://mcp.usenativ.com/mcp?toolsets=dubbing`.

### get_audio_capabilities

**Check audio and video limits.** Get this account's limits for audio and video length, and whether long-form processing is available. Use it before transcribing or dubbing a long file.

No inputs.

```json
{
  "name": "get_audio_capabilities",
  "arguments": {}
}
```

### transcribe_audio

**Transcribe audio or video.** Turn speech in an audio or video file into a timed transcript. Shows up to 80 segments, a credit estimate for dubbing, and a video_id for video files. Free. Use `transcribe_audio_detailed` for several speakers or every segment.

| Input | Type | Default | Description |
| --- | --- | --- | --- |
| `file_path` | string | required | Public HTTPS URL (hosted) or local path (stdio) to audio (mp3, wav, m4a, …) or video (mp4, mov, …). |
| `source_language_code` | string | empty | Optional source language hint (e.g. "en"). |
| `keep_background_music` | boolean | `false` | If true, split a music bed for later remix. |

```json
{
  "name": "transcribe_audio",
  "arguments": {
    "file_path": "https://example.com/interview.mp3"
  }
}
```

### transcribe_audio_detailed

**Transcribe with speakers and timings.** Transcribe an audio or video file and return every timed segment with speaker labels, plus the video_id and stem_id that dubbing needs. Use it to start a dub or for long recordings; `transcribe_audio` is enough for a quick read of one speaker. Set speaker_count to 0 to detect speakers, or 1-8. Free. Length limits depend on the account: see `get_audio_capabilities`.

| Input | Type | Default | Description |
| --- | --- | --- | --- |
| `file_path` | string | required | Input file: local filesystem path in stdio, or an accessible public HTTPS URL on the hosted server. |
| `source_language_code` | string | empty | Language spoken in the file, for example "en". Leave empty to detect it. |
| `keep_background_music` | boolean | `false` | Whether to retain the original background music for the dubbing workflow. |
| `speaker_count` | integer | `1` | Expected number of speakers: 0 for automatic detection, or 1–8. |
| `enterprise_long_form` | boolean | `false` | Request enterprise long-form processing only when allowed by get_audio_capabilities. |

```json
{
  "name": "transcribe_audio_detailed",
  "arguments": {
    "file_path": "https://example.com/launch.mp4",
    "speaker_count": 0,
    "keep_background_music": true
  }
}
```

### parse_audio_script

**Read a voice-over script.** Read a voice-over script from a .txt, .docx, .pdf, .srt or .itt file and return timed segments. Use it in place of transcription when the script already exists.

| Input | Type | Default | Description |
| --- | --- | --- | --- |
| `file_path` | string | required | Input file: local filesystem path in stdio, or an accessible public HTTPS URL on the hosted server. |

```json
{
  "name": "parse_audio_script",
  "arguments": {
    "file_path": "https://example.com/voice-over.docx"
  }
}
```

### translate_dialogue

**Translate dialogue for dubbing.** Translate 1-500 lines of dialogue together, so speakers stay consistent and lines fit their timing. Takes segments from `transcribe_audio_detailed` and returns translated, timed lines to review before making audio. Uses credits. Does not create speech.

| Input | Type | Default | Description |
| --- | --- | --- | --- |
| `segments` | array of objects | required | 1–500 dialogue turns, each with id, text, target_language, target_language_code and optional start_ms, end_ms, speaker_id from detailed transcription. |
| `source_language` | string | `"English"` | Source language name, for example "English". |
| `source_language_code` | string | `"en"` | Source language code, for example "en"; empty omits the optional language hint/filter. |
| `context` | string | empty | Optional audience, purpose and surrounding context to guide localization. |
| `formality` | string | empty | Formality override: very_informal, informal, neutral, formal or very_formal. Empty uses workspace defaults. |
| `speakers` | array of objects | none | Optional speaker metadata from detailed transcription, supplied alongside the dialogue turns. |

```json
{
  "name": "translate_dialogue",
  "arguments": {
    "segments": [
      {
        "id": "1",
        "text": "Hello and welcome.",
        "target_language": "French",
        "target_language_code": "fr",
        "start_ms": 0,
        "end_ms": 1800,
        "speaker_id": "SPEAKER_ID"
      }
    ]
  }
}
```

### list_voices

**List available voices.** List the voices available for voice-overs and dubbing, including the workspace's saved clones. Filter by language code. Returns voice IDs for `preview_voice` and speech generation.

| Input | Type | Default | Description |
| --- | --- | --- | --- |
| `language_code` | string | empty | Optional filter (e.g. "fr", "ja-JP"). |

```json
{
  "name": "list_voices",
  "arguments": {
    "language_code": "fr"
  }
}
```

### preview_voice

**Preview a voice.** Generate a short free sample of a voice reading up to 200 characters. Use it to compare voices from `list_voices` before making the whole voice-over. Returns a WAV file or a download link.

| Input | Type | Default | Description |
| --- | --- | --- | --- |
| `voice_id` | string | required | Voice id from `list_voices`. |
| `output_path` | string | `"preview.wav"` | Output filename hint (hosted) or WAV path (stdio). |
| `language_code` | string | empty | Optional language of the sample, for example "fr". |
| `text` | string | empty | Optional preview line (max 200 chars). |

```json
{
  "name": "preview_voice",
  "arguments": {
    "voice_id": "VOICE_ID"
  }
}
```

### get_voice_consent_script

**Get the voice consent wording.** Get the exact sentence a speaker must record to consent to a Google voice clone, in the language you choose. Use it before `clone_voice`, and before `create_byo_voice` unless clip_reference is true.

| Input | Type | Default | Description |
| --- | --- | --- | --- |
| `language_code` | string | empty | Language the speaker will record in, for example "en" or "fr". Leave empty for US English. |

```json
{
  "name": "get_voice_consent_script",
  "arguments": {}
}
```

### clone_voice

**Clone a voice with recorded consent.** Create a Google voice clone from a speech sample and a recording of the speaker reading the consent wording from `get_voice_consent_script`. The user must confirm they own the voice or have permission. Returns a voice_id. To save a clone taken from an existing video, use `create_byo_voice`. Saves to the workspace.

| Input | Type | Default | Description |
| --- | --- | --- | --- |
| `reference_path` | string | required | Reference speech file: local path in stdio or public HTTPS URL when hosted. |
| `consent_path` | string | required | Spoken consent recording: local path in stdio or public HTTPS URL when hosted. Required for Google voice cloning. |
| `confirm_ownership` | boolean | `false` | True only after the user explicitly confirms ownership or the speaker’s permission to clone this voice. |
| `language_code` | string | empty | Language of the recordings, for example "en" or "fr". Leave empty for US English. |

```json
{
  "name": "clone_voice",
  "arguments": {
    "reference_path": "https://example.com/speaker.wav",
    "consent_path": "https://example.com/consent.wav"
  }
}
```

### create_byo_voice

**Save a cloned voice.** Clone a speaker's voice and save it in the workspace for reuse. With `clip_reference=true` it learns from speech in an existing audio or video file (ElevenLabs), and clip_ranges can pick one speaker's parts. Otherwise it makes a Google clone and needs a consent recording. The user must confirm they own the voice or have permission. Returns a voice_id. Saves to the workspace.

| Input | Type | Default | Description |
| --- | --- | --- | --- |
| `reference_path` | string | required | Reference speech file: local path in stdio or public HTTPS URL when hosted. |
| `confirm_ownership` | boolean | `false` | True only after the user explicitly confirms ownership or the speaker’s permission to clone this voice. |
| `name` | string | empty | Optional display name for the saved voice. |
| `language_code` | string | empty | Language of the recordings, for example "en" or "fr". Google clones use US English when it is empty. |
| `clip_reference` | boolean | `false` | True selects original-speech cloning with ElevenLabs; false selects Google cloning and requires consent_path. |
| `consent_path` | string | empty | Spoken consent recording: local path in stdio or public HTTPS URL when hosted. Required for Google voice cloning. |
| `clip_ranges` | array of objects | none | Optional speech-only ranges with integer start_ms >= 0 and end_ms > start_ms; 1–500 ranges, only with clip_reference=true. |

```json
{
  "name": "create_byo_voice",
  "arguments": {
    "reference_path": "https://example.com/speaker.wav"
  }
}
```

### delete_saved_voice

**Delete a saved voice.** Permanently delete one of the workspace's saved voice clones. It cannot be undone, so use it only when the user asks for it. Takes a voice ID from `list_voices`. Deletes saved data.

| Input | Type | Default | Description |
| --- | --- | --- | --- |
| `voice_id` | string | required | Voice identifier returned by list_voices or voice creation; reuse the exact identifier. |

```json
{
  "name": "delete_saved_voice",
  "arguments": {
    "voice_id": "VOICE_ID"
  }
}
```

### synthesize_audio

**Create a voice-over.** Turn translated lines into speech in one voice, and optionally place it on a video. Takes a JSON array of segments with text and timings. Returns a WAV and, with a video_id, an MP4, as files or one-hour download links. Uses credits. For several speakers, use `synthesize_audio_advanced`.

| Input | Type | Default | Description |
| --- | --- | --- | --- |
| `language` | string | required | Target language name (e.g. "French"). |
| `language_code` | string | required | Target language code (e.g. "fr"). |
| `voice_id` | string | required | Voice id from `list_voices`. |
| `segments` | string | required | JSON array of {text, start_ms, end_ms, original?} objects. |
| `output_path` | string | `"dubbed.wav"` | Output filename hint (hosted) or WAV path (stdio). |
| `keep_same_length` | boolean | `false` | Stretch/compress speech to source timings. |
| `keep_background_music` | boolean | `false` | Mix transcribed music bed when stem_id is set. |
| `stem_id` | string | empty | Optional bed stem from `transcribe_audio`. |
| `source_duration_ms` | integer | `0` | Length of the original in milliseconds, from transcribe_audio. |
| `source_transcript` | string | empty | Optional original transcript. |
| `video_id` | string | empty | Optional id from transcribe/register to mux MP4. |
| `video_output_path` | string | empty | Optional path for dubbed MP4 when video_id is set. |

```json
{
  "name": "synthesize_audio",
  "arguments": {
    "language": "French",
    "language_code": "fr",
    "voice_id": "VOICE_ID",
    "segments": "[{\"text\": \"Bonjour et bienvenue.\", \"start_ms\": 0, \"end_ms\": 1800}]"
  }
}
```

### synthesize_audio_advanced

**Dub with several voices.** Dub audio or video with a different voice for each speaker, matched timing and the original background music. Takes translated segments, a voice for each speaker_id, and the video_id and stem_id from `transcribe_audio_detailed`. Returns audio, video and review data as files or one-hour download links. Uses credits. It changes the soundtrack, not words visible on screen.

| Input | Type | Default | Description |
| --- | --- | --- | --- |
| `language` | string | required | Target language for this operation, for example "French". |
| `language_code` | string | required | Target language code, for example "fr". |
| `voice_id` | string | required | Voice identifier returned by list_voices or voice creation; reuse the exact identifier. |
| `segments` | array of objects | required | Non-empty array of translated segments with text, start_ms, end_ms and optional original, speaker_id, voice_id, language_code and review fields. |
| `output_path` | string | `"dubbed.wav"` | Output filename/path in stdio, or filename for the temporary hosted download. Use the matching file extension. |
| `video_output_path` | string | empty | Optional output MP4 filename/path; empty derives it from the audio output filename. |
| `speaker_voices` | object | none | Optional mapping from transcript speaker_id to a preset or saved voice_id. |
| `keep_same_length` | boolean | `false` | Whether synthesis should try to retain the original timing. |
| `keep_background_music` | boolean | `false` | Whether to retain the original background music for the dubbing workflow. |
| `stem_id` | string | empty | Background-music stem identifier returned by transcription; empty omits it. |
| `video_id` | string | empty | Video identifier returned by registration/transcription; empty omits video assembly. |
| `source_duration_ms` | integer | `0` | Actual processed source duration in milliseconds, from transcription. Zero leaves it unspecified. |
| `source_transcript` | string | empty | Original transcript text for synthesis context; empty omits it. |
| `speech_islands` | array of objects | none | Optional speech timing ranges using integer start_ms and end_ms from detailed transcription. |
| `document_translation` | boolean | `false` | Whether synthesis is for document-translation narration. |
| `enterprise_long_form` | boolean | `false` | Request enterprise long-form processing only when allowed by get_audio_capabilities. |

```json
{
  "name": "synthesize_audio_advanced",
  "arguments": {
    "language": "French",
    "language_code": "fr",
    "voice_id": "VOICE_ID",
    "segments": [
      {
        "text": "Bonjour et bienvenue.",
        "start_ms": 0,
        "end_ms": 1800,
        "speaker_id": "SPEAKER_ID"
      }
    ],
    "speaker_voices": {
      "SPEAKER_ID": "VOICE_ID"
    },
    "video_id": "VIDEO_ID"
  }
}
```

### register_video

**Upload a video for dubbing.** Store a source video so new audio can be added to it later. Returns a video_id for `remux_video` or speech generation. `transcribe_audio_detailed` already returns one for video files. Saves to the workspace.

| Input | Type | Default | Description |
| --- | --- | --- | --- |
| `file_path` | string | required | Input file: local filesystem path in stdio, or an accessible public HTTPS URL on the hosted server. |

```json
{
  "name": "register_video",
  "arguments": {
    "file_path": "https://example.com/launch.mp4"
  }
}
```

### remux_video

**Put new audio on a video.** Combine a finished audio track with a stored video. Use it when the audio already exists, such as a studio recording; `synthesize_audio` can make the speech and the video in one call. Takes a video_id and an audio file, and returns an MP4 as a file or one-hour download link.

| Input | Type | Default | Description |
| --- | --- | --- | --- |
| `video_id` | string | required | Id from `register_video` or `transcribe_audio`. |
| `audio_path` | string | required | Public HTTPS audio URL (hosted) or local file path (stdio). |
| `output_path` | string | `"dubbed.mp4"` | Output filename hint (hosted) or MP4 path (stdio). |

```json
{
  "name": "remux_video",
  "arguments": {
    "video_id": "VIDEO_ID",
    "audio_path": "https://example.com/voice-over.wav"
  }
}
```

### localize_video_dialogue

**Dub a video with several speakers.** Dub a video that has two or more speakers into one or more languages in a single call: transcribe, translate, give each speaker a voice and render. Keeps the background music by default. If a speaker has no voice yet it stops and lists who needs one. Returns a video per language and a job file, so an interrupted dub resumes without repeating finished work. Uses credits.

| Input | Type | Default | Description |
| --- | --- | --- | --- |
| `file_path` | string | required | Source video local path, or public HTTPS URL when hosted. |
| `target_languages` | array of objects | required | Target languages from get_languages, each with language and language_code. |
| `output_prefix` | string | `"localized-video"` | Prefix for the output audio, video and resumable job files. |
| `speaker_voices` | object | none | Mapping from detected speaker ID to a preset or saved voice ID. |
| `confirm_ownership` | boolean | `false` | True only if the user confirmed permission to clone every unmapped actor. |
| `context` | string | empty | Optional scene brief, including audience, register or character guidance. |
| `source_language_code` | string | empty | Optional source-language hint; empty uses automatic detection. |
| `keep_background_music` | boolean | `true` | Keep the original background bed in the export. |
| `enterprise_long_form` | boolean | `false` | Request the workspace's enterprise long-form duration limit. |
| `run_qc` | boolean | `false` | Run optional dialogue QC after each render. |
| `job_state_path` | string | empty | Job state path or hosted artifact URL for resuming an unfinished dub. |

```json
{
  "name": "localize_video_dialogue",
  "arguments": {
    "file_path": "https://example.com/launch.mp4",
    "target_languages": [
      {
        "language": "French",
        "language_code": "fr"
      }
    ]
  }
}
```

### review_video_dialogue

**Quality-check a dubbed video.** Check a video dubbed with `localize_video_dialogue` for timing, wording and voice problems, without rendering it again. Returns findings for each line and an updated review file.

| Input | Type | Default | Description |
| --- | --- | --- | --- |
| `review_state_path` | string | required | Review state from a dialogue dub or rerun, as a local path or hosted artifact URL. |
| `output_path` | string | `"video-qc.json"` | Filename for updated review state with QC findings. |

```json
{
  "name": "review_video_dialogue",
  "arguments": {
    "review_state_path": "REVIEW_STATE_PATH"
  }
}
```

### rerun_video_dialogue

**Redo lines in a dubbed video.** Regenerate only the chosen lines of a dubbed video and keep the rest. Use it for lines that `review_video_dialogue` flags or the user dislikes; `localize_video_dialogue` dubs the whole video. Takes the latest review file and the line IDs, and can keep the wording while retrying the delivery. Returns a new video and review file.

| Input | Type | Default | Description |
| --- | --- | --- | --- |
| `review_state_path` | string | required | Latest saved dialogue review state, as a local path or hosted artifact URL. |
| `selected_ids` | array of strings | required | Dialogue turn IDs to rerun from the latest draft or QC report. |
| `output_path` | string | `"video-rerun.wav"` | Output audio filename; the MP4 and next review state use the same stem. |
| `preserve_script` | boolean | `false` | Keep the selected dialogue wording while retrying the performance. |

```json
{
  "name": "rerun_video_dialogue",
  "arguments": {
    "review_state_path": "REVIEW_STATE_PATH",
    "selected_ids": [
      "3",
      "7"
    ]
  }
}
```

## Subtitles

Parse, translate, review and export subtitles and captions (SRT, ITT).

To load only these tools, connect to `https://mcp.usenativ.com/mcp?toolsets=subtitles`.

### localize_subtitles

**Translate subtitles.** Translate subtitles or captions into one or more languages and keep the cue timings. Takes an SRT or ITT file, or a video to transcribe first. Returns an SRT for each language. Uses credits. Nothing is saved in the workspace; use `upload_subtitle` when edits need saving and review.

| Input | Type | Default | Description |
| --- | --- | --- | --- |
| `target_language_codes` | string | required | Comma-separated codes (e.g. "fr,de,ja"). |
| `subtitle_path` | string | empty | Optional public HTTPS subtitle URL (hosted) or local path (stdio). |
| `video_path` | string | empty | Optional public HTTPS video URL (hosted) or local path (stdio) for STT. |
| `glossary_path` | string | empty | Optional public HTTPS glossary URL (hosted) or local path (stdio). |
| `source_language_code` | string | `"en"` | Source language code. |
| `context` | string | empty | Optional localization context. |
| `formality` | string | empty | Optional formality override. |
| `output_dir` | string | empty | Local output directory (stdio). Hosted mode always returns subtitle download URLs. |

```json
{
  "name": "localize_subtitles",
  "arguments": {
    "target_language_codes": "fr,de,ja",
    "subtitle_path": "https://example.com/launch.srt"
  }
}
```

### parse_subtitle

**Read a subtitle file.** Read an SRT or ITT file and return its cues with start and end times (up to 100 shown). Nothing is translated or saved.

| Input | Type | Default | Description |
| --- | --- | --- | --- |
| `file_path` | string | required | Input file: local filesystem path in stdio, or an accessible public HTTPS URL on the hosted server. |

```json
{
  "name": "parse_subtitle",
  "arguments": {
    "file_path": "https://example.com/launch.srt"
  }
}
```

### upload_subtitle

**Save a subtitle file.** Save an SRT or ITT file in the workspace so it can be reviewed and edited. With `auto_localize=true` and target languages it also translates the file, which uses credits. Returns storage paths for the other subtitle tools. Saves to the workspace.

| Input | Type | Default | Description |
| --- | --- | --- | --- |
| `file_path` | string | required | Input file: local filesystem path in stdio, or an accessible public HTTPS URL on the hosted server. |
| `auto_localize` | boolean | `false` | True also requests billed subtitle localization; requires target_languages. |
| `target_languages` | array of strings | none | Target language codes for subtitle localization, for example ["fr", "ja"]. |
| `context` | string | empty | Optional audience, purpose and surrounding context to guide localization. |
| `glossary` | string | empty | Optional glossary text to guide terminology for subtitle localization. |
| `source_language` | string | `"en"` | Source language code for subtitle processing, for example "en". |

```json
{
  "name": "upload_subtitle",
  "arguments": {
    "file_path": "https://example.com/launch.itt"
  }
}
```

### list_subtitles

**List saved subtitles.** List the subtitle files saved in this workspace, both sources and translations, with the storage path of each. The tools that open, export or delete a saved file need that path. To read a translation line by line, use `get_subtitle_review`.

No inputs.

```json
{
  "name": "list_subtitles",
  "arguments": {}
}
```

### localize_subtitle_file

**Translate a saved subtitle file.** Translate an ITT subtitle file that is already saved in the workspace. Takes its storage path from `list_subtitles`. Uses credits. For an SRT file, use `localize_subtitles`, or `upload_subtitle` with `auto_localize=true`. Saves to the workspace.

| Input | Type | Default | Description |
| --- | --- | --- | --- |
| `storage_path` | string | required | Exact saved subtitle storage key returned by upload_subtitle or list_subtitles; not a local path or HTTPS URL. |
| `target_languages` | array of strings | required | Target language codes for subtitle localization, for example ["fr", "ja"]. |
| `context` | string | empty | Optional audience, purpose and surrounding context to guide localization. |
| `glossary` | string | empty | Optional glossary text to guide terminology for subtitle localization. |

```json
{
  "name": "localize_subtitle_file",
  "arguments": {
    "storage_path": "STORAGE_PATH",
    "target_languages": [
      "fr",
      "ja"
    ]
  }
}
```

### get_subtitle_download_url

**Get a subtitle download link.** Get a temporary download link for a saved subtitle file. To include review edits, use `export_subtitle`.

| Input | Type | Default | Description |
| --- | --- | --- | --- |
| `storage_path` | string | required | Exact saved subtitle storage key returned by upload_subtitle or list_subtitles; not a local path or HTTPS URL. |

```json
{
  "name": "get_subtitle_download_url",
  "arguments": {
    "storage_path": "STORAGE_PATH"
  }
}
```

### get_subtitle_review

**Read subtitle review rows.** Read a translated subtitle file line by line for review: source, translation, rationale and approval status, with the row numbers that `update_subtitle_review` needs.

| Input | Type | Default | Description |
| --- | --- | --- | --- |
| `storage_path` | string | required | Exact saved subtitle storage key returned by upload_subtitle or list_subtitles; not a local path or HTTPS URL. |

```json
{
  "name": "get_subtitle_review",
  "arguments": {
    "storage_path": "STORAGE_PATH"
  }
}
```

### update_subtitle_review

**Save subtitle edits.** Save corrected wording, approvals or notes on a translated subtitle file. Takes row numbers from `get_subtitle_review` and overwrites those rows. Then call `export_subtitle` with `regenerate=true` to get a file with the edits in it. Changes saved data.

| Input | Type | Default | Description |
| --- | --- | --- | --- |
| `storage_path` | string | required | Exact saved subtitle storage key returned by upload_subtitle or list_subtitles; not a local path or HTTPS URL. |
| `updates` | array of objects | required | Review edits with row_index from get_subtitle_review and translation, approved and/or rationale fields. |

```json
{
  "name": "update_subtitle_review",
  "arguments": {
    "storage_path": "STORAGE_PATH",
    "updates": [
      {
        "row_index": 4,
        "translation": "Bienvenue",
        "approved": true
      }
    ]
  }
}
```

### export_subtitle

**Export subtitles.** Export a saved subtitle file in its original format, or a review spreadsheet with `qc=true`. Set `regenerate=true` to include saved edits. Returns a file or a one-hour download link. For a link to the file as it was saved, use `get_subtitle_download_url`.

| Input | Type | Default | Description |
| --- | --- | --- | --- |
| `storage_path` | string | required | Exact saved subtitle storage key returned by upload_subtitle or list_subtitles; not a local path or HTTPS URL. |
| `output_path` | string | required | Output filename/path in stdio, or filename for the temporary hosted download. Use the matching file extension. |
| `qc` | boolean | `false` | True exports the review XLSX; false exports the subtitle in its original format. |
| `regenerate` | boolean | `false` | True applies saved subtitle review edits before exporting. |
| `source_language` | string | `"en"` | Source language code for subtitle processing, for example "en". |

```json
{
  "name": "export_subtitle",
  "arguments": {
    "storage_path": "STORAGE_PATH",
    "output_path": "launch.fr.itt",
    "regenerate": true
  }
}
```

### delete_subtitle

**Delete a saved subtitle file.** Permanently delete a subtitle file saved in the workspace. Takes its storage path from `list_subtitles`. Deletes saved data.

| Input | Type | Default | Description |
| --- | --- | --- | --- |
| `storage_path` | string | required | Exact saved subtitle storage key returned by upload_subtitle or list_subtitles; not a local path or HTTPS URL. |

```json
{
  "name": "delete_subtitle",
  "arguments": {
    "storage_path": "STORAGE_PATH"
  }
}
```

## Workspace

Manage translation memory entries, style guides and per-language settings.

To load only these tools, connect to `https://mcp.usenativ.com/mcp?toolsets=workspace`.

### get_translation_memory_stats

**Count translation memory entries.** Get the size of the translation memory: total, active and inactive entries, and how many came from each source. To read the entries, use `list_translation_memory_entries`.

No inputs.

```json
{
  "name": "get_translation_memory_stats",
  "arguments": {}
}
```

### list_translation_memory_entries

**Browse translation memory.** List translation memory entries page by page, with the IDs needed to edit or delete them. Filter by language, source or text. To find the closest match for a phrase, use `search_translation_memory`.

| Input | Type | Default | Description |
| --- | --- | --- | --- |
| `source_language_code` | string | empty | Only entries in this source language, for example "en". Empty includes every language. |
| `target_language_code` | string | empty | Only entries translated into this language, for example "fr". Empty includes every language. |
| `information_source` | string | empty | Only entries from one source: approved, manual, user_glossary, brand_voice, phrase_tm or phrase_tb. Empty includes all. |
| `search` | string | empty | Text to find in the source or the translation. Empty lists every entry. |
| `enabled_only` | boolean | `false` | True lists only enabled translation-memory entries. |
| `limit` | integer | `100` | Maximum entries per page, 1–1000. |
| `offset` | integer | `0` | Number of entries to skip, zero or greater. |

```json
{
  "name": "list_translation_memory_entries",
  "arguments": {
    "target_language_code": "fr",
    "search": "Sign up"
  }
}
```

### update_translation_memory_entry

**Edit a translation memory entry.** Change the translation in a saved entry, or switch the entry on or off for future translations. New wording replaces the old. Takes an ID from `list_translation_memory_entries`. To save a new pair, use `add_translation_memory_entry`. Changes saved data.

| Input | Type | Default | Description |
| --- | --- | --- | --- |
| `entry_id` | string | required | Exact translation-memory entry ID returned by list_translation_memory_entries. |
| `target_text` | string | none | New translation. Leave it out to keep the current one. |
| `enabled` | boolean | none | True uses the entry in future translations, false switches it off. Leave it out to keep the current state. |

```json
{
  "name": "update_translation_memory_entry",
  "arguments": {
    "entry_id": "ENTRY_ID",
    "target_text": "Créer un compte"
  }
}
```

### delete_translation_memory_entry

**Delete a translation memory entry.** Permanently delete one translation memory entry. Takes an ID from `list_translation_memory_entries`. To stop using an entry but keep it, switch it off with `update_translation_memory_entry`. Deletes saved data.

| Input | Type | Default | Description |
| --- | --- | --- | --- |
| `entry_id` | string | required | Exact translation-memory entry ID returned by list_translation_memory_entries. |

```json
{
  "name": "delete_translation_memory_entry",
  "arguments": {
    "entry_id": "ENTRY_ID"
  }
}
```

### list_language_settings

**Read full language settings.** Get every workspace language with its full settings and the ID needed to change formality or style. For a short readable list, use `get_languages`.

No inputs.

```json
{
  "name": "list_language_settings",
  "arguments": {}
}
```

### get_language_formality_options

**List formality levels.** List the five formality levels, from very informal to very formal. Use it to pick a value for `update_language_formality` or translate. To see the level each language has now, use `list_language_settings`.

No inputs.

```json
{
  "name": "get_language_formality_options",
  "arguments": {}
}
```

### update_language_formality

**Change a language's formality.** Change the saved formality of a workspace language, from very informal to very formal. It affects every later translation into that language. For a single request, pass formality to translate. Changes saved data.

| Input | Type | Default | Description |
| --- | --- | --- | --- |
| `mapping_id` | integer | required | Exact workspace language mapping ID returned by list_language_settings. |
| `formality` | string | required | New saved formality: very_informal, informal, neutral, formal or very_formal. |

```json
{
  "name": "update_language_formality",
  "arguments": {
    "mapping_id": 12,
    "formality": "formal"
  }
}
```

### update_language_custom_style

**Change a language's style notes.** Set or clear the saved style instructions for one workspace language, such as regional spelling. It affects every later translation into that language. Changes saved data.

| Input | Type | Default | Description |
| --- | --- | --- | --- |
| `mapping_id` | integer | required | Exact workspace language mapping ID returned by list_language_settings. |
| `custom_style` | string | required | Style instructions to save for this language. Null clears them. |

```json
{
  "name": "update_language_custom_style",
  "arguments": {
    "mapping_id": 12,
    "custom_style": "Address the reader as vous. Use Canadian French spelling."
  }
}
```

### list_style_guides

**Read full style guides.** Get every style guide in full, with its ID, order and whether it is on. Use it before editing, deleting or reordering guides.

No inputs.

```json
{
  "name": "list_style_guides",
  "arguments": {}
}
```

### get_combined_prompt

**Read all active brand guidance.** Get the full guidance applied to translations: the brand voice together with every style guide that is switched on.

No inputs.

```json
{
  "name": "get_combined_prompt",
  "arguments": {}
}
```

### create_style_guide

**Create a style guide.** Add a style guide to the workspace, such as tone rules or words never to translate. Later translations follow it while it is on. To change a guide that exists, use `update_style_guide`; to import a document, use `upload_style_guide`. Saves to the workspace.

| Input | Type | Default | Description |
| --- | --- | --- | --- |
| `title` | string | required | Title of the new guide, for example "Tone of voice". |
| `content` | string | required | The instructions that translations should follow. |
| `is_enabled` | boolean | `true` | True switches the guide on at once, false saves it switched off. |

```json
{
  "name": "create_style_guide",
  "arguments": {
    "title": "Tone of voice",
    "content": "Friendly and direct. Short sentences. No exclamation marks."
  }
}
```

### update_style_guide

**Edit a style guide.** Change a style guide's title or text, or switch it on or off. Takes an ID from `list_style_guides`. Fields left out stay as they are, but new text replaces all of the old text. To add a guide, use `create_style_guide`. Changes saved data.

| Input | Type | Default | Description |
| --- | --- | --- | --- |
| `guide_id` | string | required | Exact style-guide ID returned by list_style_guides. |
| `title` | string | none | New title. Leave it out to keep the current one. |
| `content` | string | none | New instructions, replacing all of the current text. Leave it out to keep the text. |
| `is_enabled` | boolean | none | True switches the guide on, false switches it off. Leave it out to keep the current state. |

```json
{
  "name": "update_style_guide",
  "arguments": {
    "guide_id": "GUIDE_ID",
    "is_enabled": false
  }
}
```

### delete_style_guide

**Delete a style guide.** Permanently delete a style guide. Takes an ID from `list_style_guides`. To stop using a guide but keep it, switch it off with `update_style_guide`. Deletes saved data.

| Input | Type | Default | Description |
| --- | --- | --- | --- |
| `guide_id` | string | required | Exact style-guide ID returned by list_style_guides. |

```json
{
  "name": "delete_style_guide",
  "arguments": {
    "guide_id": "GUIDE_ID"
  }
}
```

### upload_style_guide

**Import a style guide.** Create a style guide from a .txt or .docx file, such as an existing brand or tone-of-voice document. It always adds a new guide and switches it on. To write one in the conversation, use `create_style_guide`. Saves to the workspace.

| Input | Type | Default | Description |
| --- | --- | --- | --- |
| `file_path` | string | required | Input file: local filesystem path in stdio, or an accessible public HTTPS URL on the hosted server. |
| `title` | string | empty | Title for the guide. Leave empty to use the file name. |

```json
{
  "name": "upload_style_guide",
  "arguments": {
    "file_path": "https://example.com/tone-of-voice.docx"
  }
}
```

### reorder_style_guides

**Reorder style guides.** Save a new order for the workspace's style guides. Takes every guide ID from `list_style_guides` in the order you want. Changes saved data.

| Input | Type | Default | Description |
| --- | --- | --- | --- |
| `guide_ids` | array of strings | required | Non-empty ordered list of unique style-guide IDs from list_style_guides. |

```json
{
  "name": "reorder_style_guides",
  "arguments": {
    "guide_ids": [
      "GUIDE_ID_1",
      "GUIDE_ID_2"
    ]
  }
}
```
