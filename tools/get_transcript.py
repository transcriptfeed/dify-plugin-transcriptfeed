from collections.abc import Generator
from typing import Any

from dify_plugin import Tool
from dify_plugin.entities.tool import ToolInvokeMessage

from tools.utils import (
    TranscriptFeedError,
    collect_transcript_options,
    options_to_query,
    require_text,
    run_endpoint,
)


class GetTranscriptTool(Tool):
    """Get Transcript (GET /v1/youtube/transcript)."""

    def _invoke(self, tool_parameters: dict[str, Any]) -> Generator[ToolInvokeMessage, None, None]:
        try:
            params = {"video": require_text(tool_parameters.get("video"), "Video")}
            params.update(options_to_query(collect_transcript_options(tool_parameters)))
        except TranscriptFeedError as exc:
            yield self.create_text_message(str(exc))
            return
        yield from run_endpoint(self, "GET", "/v1/youtube/transcript", params=params)
