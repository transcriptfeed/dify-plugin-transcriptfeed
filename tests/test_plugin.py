"""Mocked-HTTP unit tests for the TranscriptFeed Dify plugin."""

from __future__ import annotations

import json
import sys
import types
import unittest
from pathlib import Path
from unittest import mock

PLUGIN_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PLUGIN_ROOT))


def _install_stubs() -> None:
    dify_plugin = types.ModuleType("dify_plugin")

    class ToolProvider:
        pass

    class Tool:
        def __init__(self, api_key: str = "tf_test_secret_key") -> None:
            self.runtime = types.SimpleNamespace(credentials={"transcriptfeed_api_key": api_key})

        def create_json_message(self, payload):
            return ("json", payload)

        def create_text_message(self, text):
            return ("text", text)

    dify_plugin.ToolProvider = ToolProvider
    dify_plugin.Tool = Tool

    errors_mod = types.ModuleType("dify_plugin.errors")
    errors_tool_mod = types.ModuleType("dify_plugin.errors.tool")

    class ToolProviderCredentialValidationError(Exception):
        pass

    errors_tool_mod.ToolProviderCredentialValidationError = ToolProviderCredentialValidationError

    entities_mod = types.ModuleType("dify_plugin.entities")
    entities_tool_mod = types.ModuleType("dify_plugin.entities.tool")
    entities_tool_mod.ToolInvokeMessage = object

    sys.modules["dify_plugin"] = dify_plugin
    sys.modules["dify_plugin.errors"] = errors_mod
    sys.modules["dify_plugin.errors.tool"] = errors_tool_mod
    sys.modules["dify_plugin.entities"] = entities_mod
    sys.modules["dify_plugin.entities.tool"] = entities_tool_mod


if "dify_plugin" not in sys.modules:
    _install_stubs()

from provider.transcriptfeed import TranscriptFeedProvider  # noqa: E402
from tools.batch_transcripts import BatchTranscriptsTool  # noqa: E402
from tools.get_channel_latest import GetChannelLatestTool  # noqa: E402
from tools.get_comments import GetCommentsTool  # noqa: E402
from tools.get_playlist import GetPlaylistTool  # noqa: E402
from tools.get_transcript import GetTranscriptTool  # noqa: E402
from tools.get_video import GetVideoTool  # noqa: E402
from tools.list_channel_videos import ListChannelVideosTool  # noqa: E402
from tools.search_videos import SearchVideosTool  # noqa: E402


class FakeResponse:
    def __init__(self, status_code: int, body, content_type: str = "application/json; charset=utf-8") -> None:
        self.status_code = status_code
        self.headers = {"Content-Type": content_type}
        if isinstance(body, (dict, list)):
            self._json = body
            self.text = json.dumps(body)
        else:
            self._json = None
            self.text = str(body)

    def json(self):
        if self._json is None:
            raise ValueError("not json")
        return self._json


class TranscriptFeedPluginTests(unittest.TestCase):
    def test_validate_credentials_uses_zero_credit_account_endpoint(self) -> None:
        captured = {}

        def fake_request(**kwargs):
            captured.update(kwargs)
            return FakeResponse(200, {"tier": "Trial", "balance_credits": 100})

        with mock.patch("tools.utils.requests.request", side_effect=fake_request):
            TranscriptFeedProvider()._validate_credentials({"transcriptfeed_api_key": "tf_key_123"})

        self.assertEqual(captured["method"], "GET")
        self.assertEqual(captured["url"], "https://transcriptfeed.com/v1/account")
        self.assertEqual(captured["headers"]["Authorization"], "Bearer tf_key_123")
        self.assertEqual(captured["timeout"], 20)

    def test_validate_credentials_redacts_api_key_on_error(self) -> None:
        def fake_request(**_kwargs):
            return FakeResponse(
                401,
                {"error": {"code": "unauthorized", "message": "bad key tf_secret_xyz", "request_id": "req_1"}},
            )

        from dify_plugin.errors.tool import ToolProviderCredentialValidationError

        with mock.patch("tools.utils.requests.request", side_effect=fake_request):
            with self.assertRaises(ToolProviderCredentialValidationError) as ctx:
                TranscriptFeedProvider()._validate_credentials({"transcriptfeed_api_key": "tf_secret_xyz"})

        msg = str(ctx.exception)
        self.assertNotIn("tf_secret_xyz", msg)
        self.assertIn("[REDACTED]", msg)
        self.assertIn("unauthorized", msg)
        self.assertIn("req_1", msg)

    def test_get_transcript_json_chunking_and_markdown_text(self) -> None:
        captured = {}

        def fake_request(**kwargs):
            captured.update(kwargs)
            return FakeResponse(200, {"video_id": "M7lc1UVf-VE", "chunks": []})

        with mock.patch("tools.utils.requests.request", side_effect=fake_request):
            out = list(
                GetTranscriptTool()._invoke(
                    {
                        "video": "M7lc1UVf-VE",
                        "lang": "en,auto",
                        "format": "json",
                        "strip_noise": True,
                        "include_timestamps": "default",
                        "chunk_tokens": 512,
                        "overlap_tokens": 64,
                        "include_segments": False,
                        "fresh": True,
                    }
                )
            )

        self.assertEqual(out[0][0], "json")
        self.assertEqual(captured["url"], "https://transcriptfeed.com/v1/youtube/transcript")
        self.assertEqual(
            captured["params"],
            {
                "video": "M7lc1UVf-VE",
                "lang": "en,auto",
                "format": "json",
                "strip_noise": "true",
                "chunk_tokens": "512",
                "overlap_tokens": "64",
                "include_segments": "false",
                "fresh": "true",
            },
        )

        # Markdown response returns full text message without JSON truncation
        long_md = "# Transcript\n" + ("00:00 Hello world\n" * 40)

        def fake_md(**kwargs):
            captured.update(kwargs)
            return FakeResponse(200, long_md, content_type="text/markdown; charset=utf-8")

        with mock.patch("tools.utils.requests.request", side_effect=fake_md):
            out_md = list(
                GetTranscriptTool()._invoke(
                    {"video": "M7lc1UVf-VE", "format": "markdown", "include_timestamps": "false"}
                )
            )

        self.assertEqual(out_md[0], ("text", long_md))
        self.assertEqual(captured["params"]["include_timestamps"], "false")

    def test_get_transcript_rejects_invalid_combinations(self) -> None:
        with mock.patch("tools.utils.requests.request") as mocked:
            out1 = list(
                GetTranscriptTool()._invoke(
                    {"video": "M7lc1UVf-VE", "format": "json", "include_timestamps": "true"}
                )
            )
            out2 = list(
                GetTranscriptTool()._invoke(
                    {"video": "M7lc1UVf-VE", "format": "json", "chunk_tokens": 200, "overlap_tokens": 100}
                )
            )
            out3 = list(
                GetTranscriptTool()._invoke(
                    {"video": "M7lc1UVf-VE", "format": "json", "include_segments": False}
                )
            )
            mocked.assert_not_called()

        self.assertEqual(out1[0][0], "text")
        self.assertEqual(out2[0][0], "text")
        self.assertEqual(out3[0][0], "text")

    def test_batch_transcripts_sources_and_mutual_exclusion(self) -> None:
        captured = {}

        def fake_request(**kwargs):
            captured.update(kwargs)
            return FakeResponse(200, {"items": []})

        with mock.patch("tools.utils.requests.request", side_effect=fake_request):
            list(
                BatchTranscriptsTool()._invoke(
                    {
                        "video_ids": "M7lc1UVf-VE, jNQXAC9IVRw\nabc12345678",
                        "limit": 25,
                        "tab": "shorts",
                        "sort": "popular",
                        "lang": "en,auto",
                        "format": "json",
                        "strip_noise": True,
                        "chunk_tokens": 512,
                        "include_segments": False,
                    }
                )
            )

        self.assertEqual(captured["method"], "POST")
        self.assertEqual(captured["url"], "https://transcriptfeed.com/v1/youtube/transcripts/batch")
        self.assertEqual(
            captured["json"],
            {
                "video_ids": ["M7lc1UVf-VE", "jNQXAC9IVRw", "abc12345678"],
                "lang": "en,auto",
                "format": "json",
                "strip_noise": True,
                "chunk_tokens": 512,
                "include_segments": False,
            },
        )

        with mock.patch("tools.utils.requests.request", side_effect=fake_request):
            list(
                BatchTranscriptsTool()._invoke(
                    {"channel": "@GoogleDevelopers", "tab": "videos", "sort": "latest", "limit": 10}
                )
            )
        self.assertEqual(
            captured["json"],
            {
                "channel": "@GoogleDevelopers",
                "tab": "videos",
                "sort": "latest",
                "limit": 10,
                "format": "json",
            },
        )

        with mock.patch("tools.utils.requests.request") as mocked:
            err = list(BatchTranscriptsTool()._invoke({"video_ids": "M7lc1UVf-VE", "playlist": "PL123"}))
            mocked.assert_not_called()
        self.assertIn("exactly one source", err[0][1])

    def test_remaining_six_tools_endpoints_and_params(self) -> None:
        cases = [
            (
                GetVideoTool(),
                {"video": "M7lc1UVf-VE", "fresh": True},
                "/v1/youtube/video",
                {"video": "M7lc1UVf-VE", "fresh": "true"},
            ),
            (
                ListChannelVideosTool(),
                {"channel": "@GoogleDevelopers", "tab": "videos", "sort": "popular", "limit": 25, "cursor": "c1"},
                "/v1/youtube/channel/videos",
                {"channel": "@GoogleDevelopers", "tab": "videos", "sort": "popular", "limit": "25", "cursor": "c1"},
            ),
            (
                GetChannelLatestTool(),
                {"channel": "@GoogleDevelopers", "include_shorts": False},
                "/v1/youtube/channel/latest",
                {"channel": "@GoogleDevelopers", "include_shorts": "false"},
            ),
            (
                GetPlaylistTool(),
                {"playlist": "PL123", "limit": 50, "cursor": "p2"},
                "/v1/youtube/playlist",
                {"playlist": "PL123", "limit": "50", "cursor": "p2"},
            ),
            (
                SearchVideosTool(),
                {"q": "rag chunking", "type": "video", "sort": "views", "upload_date": "any", "duration": "long", "limit": 20},
                "/v1/youtube/search",
                {"q": "rag chunking", "type": "video", "sort": "views", "duration": "long", "limit": "20"},
            ),
            (
                GetCommentsTool(),
                {"video": "M7lc1UVf-VE", "sort": "newest", "limit": 20, "cursor": "k1"},
                "/v1/youtube/comments",
                {"video": "M7lc1UVf-VE", "sort": "newest", "limit": "20", "cursor": "k1"},
            ),
        ]

        for tool, tool_params, expected_path, expected_query in cases:
            captured = {}

            def fake_request(**kwargs):
                captured.update(kwargs)
                return FakeResponse(200, {"ok": True})

            with mock.patch("tools.utils.requests.request", side_effect=fake_request):
                out = list(tool._invoke(tool_params))

            self.assertEqual(out[0], ("json", {"ok": True}))
            self.assertEqual(captured["method"], "GET")
            self.assertEqual(captured["url"], f"https://transcriptfeed.com{expected_path}")
            self.assertEqual(captured["params"], expected_query)
            self.assertEqual(captured["headers"]["Authorization"], "Bearer tf_test_secret_key")


if __name__ == "__main__":
    unittest.main()
