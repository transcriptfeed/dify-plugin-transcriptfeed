from collections.abc import Generator
from typing import Any

from dify_plugin import Tool
from dify_plugin.entities.tool import ToolInvokeMessage

from tools.utils import (
    BATCH_REQUEST_TIMEOUT,
    TranscriptFeedError,
    collect_transcript_options,
    optional_int,
    optional_text,
    parse_video_ids,
    run_endpoint,
)


class BatchTranscriptsTool(Tool):
    """Batch Transcripts (POST /v1/youtube/transcripts/batch)."""

    def _invoke(self, tool_parameters: dict[str, Any]) -> Generator[ToolInvokeMessage, None, None]:
        try:
            raw_video_ids = optional_text(tool_parameters.get("video_ids"))
            playlist = optional_text(tool_parameters.get("playlist"))
            channel = optional_text(tool_parameters.get("channel"))

            sources = [bool(raw_video_ids), bool(playlist), bool(channel)]
            if sum(sources) != 1:
                raise TranscriptFeedError("Provide exactly one source: video_ids, playlist, or channel.")

            body: dict[str, Any] = {}
            if raw_video_ids is not None:
                body["video_ids"] = parse_video_ids(raw_video_ids)
            elif playlist is not None:
                body["playlist"] = playlist
                limit = optional_int(tool_parameters.get("limit"), "limit", minimum=1, maximum=100)
                if limit is not None:
                    body["limit"] = limit
            else:
                body["channel"] = channel
                tab = optional_text(tool_parameters.get("tab"))
                if tab is not None:
                    body["tab"] = tab
                sort = optional_text(tool_parameters.get("sort"))
                if sort is not None:
                    body["sort"] = sort
                limit = optional_int(tool_parameters.get("limit"), "limit", minimum=1, maximum=100)
                if limit is not None:
                    body["limit"] = limit

            body.update(collect_transcript_options(tool_parameters))
        except TranscriptFeedError as exc:
            yield self.create_text_message(str(exc))
            return

        yield from run_endpoint(
            self,
            "POST",
            "/v1/youtube/transcripts/batch",
            json_body=body,
            timeout=BATCH_REQUEST_TIMEOUT,
        )
