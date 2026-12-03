import base64
import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import httpx
from mcp import Client

from nativ_mcp.client import NativClient
from nativ_mcp.server import mcp


class SharedVideoWorkflowTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.file = self.root / "source.mp4"
        self.file.write_bytes(b"source")
        self.prefix = str(self.root / "dub")
        self.calls = []
        self.fail_pa = False
        self.reject_overlap = False
        self.source = dict(
            video_id="a" * 32,
            stem_id="b" * 32,
            duration_ms=4000,
            transcript="Source question. Source answer.",
            segments=[
                dict(
                    id="one",
                    text="Source question.",
                    speaker_id="s1",
                    start_ms=100,
                    end_ms=1200,
                ),
                dict(
                    id="two",
                    text="Source answer.",
                    speaker_id="s2",
                    start_ms=2000,
                    end_ms=3000,
                ),
            ],
            speakers=[],
        )
        self.env = patch.dict(os.environ, {"NATIV_API_KEY": "nativ_fixture"})
        self.env.start()

    async def asyncTearDown(self):
        self.env.stop()
        self.temp.cleanup()

    async def upstream(self, client, method, path, **kw):
        self.calls.append((path, kw.get("json_body")))
        if path == "/audio/capabilities":
            return {}
        if path == "/audio/video/workflow":
            return {"video_workflow": "dialogue_v1"}
        if path == "/audio/video/prepare":
            return dict(segments=self.source["segments"], video_workflow="dialogue_v1")
        if path == "/audio/video/translate":
            q = kw["json_body"]["translation"]
            return dict(
                segments=[
                    dict(t, translated_text=q["language_code"] + ":" + t["text"])
                    for t in self.source["segments"]
                ]
            )
        if path == "/audio/synthesize":
            q = kw["json_body"]
            assert q["video_workflow"] == "dialogue_v1"
            if self.fail_pa and q["language_code"] == "pa-IN":
                response = httpx.Response(
                    422,
                    json={"detail": "One complete take needs timing review."},
                    request=httpx.Request("POST", "https://api.test/audio/synthesize"),
                )
                raise httpx.HTTPStatusError(
                    "timing", request=response.request, response=response
                )
            return dict(
                audio_base64=base64.b64encode(b"audio").decode(),
                video_base64=base64.b64encode(b"video").decode(),
                voice_audio_base64=base64.b64encode(b"voice").decode(),
                bed_audio_base64=base64.b64encode(b"bed").decode(),
                metadata={"narration_timing": {"turns": []}},
            )
        if path == "/audio/video/review":
            return dict(reports=[{"stage": "linguistic", "lines": []}])
        if path == "/audio/video/rerun":
            if self.reject_overlap:
                response = httpx.Response(
                    422,
                    json={
                        "detail": "Select both overlapping utterances to rerun them together."
                    },
                    request=httpx.Request("POST", "https://api.test/audio/video/rerun"),
                )
                response.raise_for_status()
            q = kw["json_body"]
            return dict(
                audio_base64=base64.b64encode(b"new").decode(),
                video_download_url="https://media.example.test/fixed.mp4",
                voice_audio_base64=q["voice_audio_base64"],
                bed_audio_base64=q["bed_audio_base64"],
                render_request=q["render_request"],
                metadata={"narration_timing": q["timing"]},
            )
        raise AssertionError(path)

    async def multipart(self, client, path, **kw):
        self.calls.append((path, kw.get("data")))
        if path == "/audio/transcribe":
            self.assertEqual(kw["data"].get("video_workflow"), "dialogue_v1")
            return self.source
        if path == "/audio/voices/byo":
            return {"voice_id": "elevenlabs:" + kw["data"]["name"]}
        raise AssertionError(path)

    async def call(self, name, args, *, expect_error=False):
        owner = self

        async def request(client, *a, **kw):
            return await owner.upstream(client, *a, **kw)

        async def multipart(client, *a, **kw):
            return await owner.multipart(client, *a, **kw)

        with patch.object(NativClient, "_request", request), patch.object(
            NativClient, "_request_multipart", multipart
        ):
            async with Client(mcp) as client:
                r = await client.call_tool(name, args)
        self.assertEqual(r.is_error, expect_error, r)
        return r.content[0].text if expect_error else r.structured_content

    def args(self):
        return dict(
            file_path=str(self.file),
            target_languages=[
                {"language": "Gujarati", "language_code": "gu"},
                {"language": "Punjabi", "language_code": "pa-IN"},
            ],
            speaker_voices={"s1": "elevenlabs:a", "s2": "elevenlabs:b"},
            output_prefix=self.prefix,
        )

    async def test_one_call_uses_dashboard_stages_without_qc_and_saves_usable_state(
        self,
    ):
        r = await self.call("localize_video_dialogue", self.args())
        paths = [x[0] for x in self.calls]
        self.assertEqual(paths.count("/audio/video/prepare"), 1)
        self.assertEqual(paths.count("/audio/video/translate"), 2)
        self.assertEqual(paths.count("/audio/synthesize"), 2)
        self.assertNotIn("/audio/video/review", paths)
        self.assertNotIn("/audio/voices/byo", paths)
        self.assertEqual(set(r["languages"]), {"gu", "pa-IN"})
        state = json.loads(
            Path(r["languages"]["gu"]["review_state_url_or_path"]).read_text()
        )
        self.assertEqual(state["render_request"]["video_workflow"], "dialogue_v1")
        self.assertNotIn("voice_audio_base64", r["languages"]["gu"])

    async def test_failed_language_resume_does_not_retranslate_or_rerender_successes(
        self,
    ):
        self.fail_pa = True
        r = await self.call("localize_video_dialogue", self.args())
        self.assertIn("error", r["languages"]["pa-IN"])
        self.assertIn("video_url_or_path", r["languages"]["gu"])
        self.calls = []
        self.fail_pa = False
        r = await self.call(
            "localize_video_dialogue",
            {**self.args(), "job_state_path": r["job_state_url_or_path"]},
        )
        self.assertEqual(
            [p for p, q in self.calls], ["/audio/video/workflow", "/audio/synthesize"]
        )
        self.assertIn("video_url_or_path", r["languages"]["pa-IN"])

    async def test_original_actors_are_cloned_once_across_languages(self):
        args = self.args()
        args.pop("speaker_voices")
        args["confirm_ownership"] = True
        await self.call("localize_video_dialogue", args)
        self.assertEqual(sum(p == "/audio/voices/byo" for p, q in self.calls), 2)

    async def test_qc_and_selected_repairs_use_saved_state_and_discard_stale_reports(
        self,
    ):
        r = await self.call("localize_video_dialogue", self.args())
        state = r["languages"]["gu"]["review_state_url_or_path"]
        qc = await self.call(
            "review_video_dialogue",
            dict(review_state_path=state, output_path=str(self.root / "qc.json")),
        )
        rerun = await self.call(
            "rerun_video_dialogue",
            dict(
                review_state_path=qc["review_state_url_or_path"],
                selected_ids=["one"],
                output_path=str(self.root / "rerun.wav"),
            ),
        )
        self.assertEqual(self.calls[-1][0], "/audio/video/rerun")
        self.assertEqual(self.calls[-1][1]["selected_ids"], ["one"])
        self.assertEqual(
            rerun["video_url_or_path"], "https://media.example.test/fixed.mp4"
        )
        self.assertTrue(
            next(q for p, q in self.calls if p == "/audio/video/review")[
                "include_overall"
            ]
        )
        saved = json.loads(Path(rerun["review_state_url_or_path"]).read_text())
        self.assertEqual(saved["reports"], [])

    async def test_overlap_error_preserves_current_render_and_state(self):
        result = await self.call("localize_video_dialogue", self.args())
        output = result["languages"]["gu"]
        state = Path(output["review_state_url_or_path"])
        original = state.read_bytes()
        self.reject_overlap = True
        replacement = self.root / "rerun.wav"
        message = await self.call(
            "rerun_video_dialogue",
            dict(
                review_state_path=str(state),
                selected_ids=["one"],
                output_path=str(replacement),
            ),
            expect_error=True,
        )
        self.assertIn("Select both overlapping utterances", message)
        self.assertEqual(state.read_bytes(), original)
        self.assertTrue(Path(output["video_url_or_path"]).is_file())
        self.assertFalse(replacement.exists())

    async def test_missing_voices_can_resume_without_cloning_or_retranscribing(self):
        args = self.args()
        voices = args.pop("speaker_voices")
        result = await self.call("localize_video_dialogue", args)
        self.assertEqual(result["status"], "needs_voices")
        self.assertEqual(result["missing_speaker_ids"], ["s1", "s2"])
        self.calls.clear()
        result = await self.call(
            "localize_video_dialogue",
            {
                **args,
                "speaker_voices": voices,
                "job_state_path": result["job_state_url_or_path"],
            },
        )
        self.assertEqual(result["status"], "complete")
        paths = [path for path, _ in self.calls]
        self.assertNotIn("/audio/transcribe", paths)
        self.assertNotIn("/audio/voices/byo", paths)
