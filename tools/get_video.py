from collections.abc import Generator
from typing import Any

from dify_plugin import Tool
from dify_plugin.entities.tool import ToolInvokeMessage

from tools.utils import TranscriptFeedError, add_common_optional, require_text, run_endpoint


class GetVideoTool(Tool):
    """Get Video Metadata (GET /v1/youtube/video)."""

    def _invoke(self, tool_parameters: dict[str, Any]) -> Generator[ToolInvokeMessage, None, None]:
        try:
            params = {"video": require_text(tool_parameters.get("video"), "Video")}
        except TranscriptFeedError as exc:
            yield self.create_text_message(str(exc))
            return
        add_common_optional(params, tool_parameters, cursor=False)
        yield from run_endpoint(self, "GET", "/v1/youtube/video", params=params)
