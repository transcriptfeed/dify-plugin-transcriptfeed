from collections.abc import Generator
from typing import Any

from dify_plugin import Tool
from dify_plugin.entities.tool import ToolInvokeMessage

from tools.utils import TranscriptFeedError, add_common_optional, require_text, run_endpoint


class GetChannelLatestTool(Tool):
    """Get Channel Latest Uploads via RSS (GET /v1/youtube/channel/latest, 0 credits)."""

    def _invoke(self, tool_parameters: dict[str, Any]) -> Generator[ToolInvokeMessage, None, None]:
        try:
            params: dict[str, str] = {"channel": require_text(tool_parameters.get("channel"), "Channel")}
            if tool_parameters.get("include_shorts") is False:
                params["include_shorts"] = "false"
            elif tool_parameters.get("include_shorts") is True:
                params["include_shorts"] = "true"
        except TranscriptFeedError as exc:
            yield self.create_text_message(str(exc))
            return
        add_common_optional(params, tool_parameters, cursor=False)
        yield from run_endpoint(self, "GET", "/v1/youtube/channel/latest", params=params)
