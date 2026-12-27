from collections.abc import Generator
from typing import Any

from dify_plugin import Tool
from dify_plugin.entities.tool import ToolInvokeMessage

from tools.utils import (
    TranscriptFeedError,
    add_common_optional,
    optional_int,
    optional_text,
    require_text,
    run_endpoint,
)


class GetCommentsTool(Tool):
    """Get Video Comments (GET /v1/youtube/comments)."""

    def _invoke(self, tool_parameters: dict[str, Any]) -> Generator[ToolInvokeMessage, None, None]:
        try:
            params: dict[str, str] = {"video": require_text(tool_parameters.get("video"), "Video")}
            sort = optional_text(tool_parameters.get("sort"))
            if sort is not None:
                params["sort"] = sort
            limit = optional_int(tool_parameters.get("limit"), "limit", minimum=1, maximum=50)
            if limit is not None:
                params["limit"] = str(limit)
        except TranscriptFeedError as exc:
            yield self.create_text_message(str(exc))
            return
        add_common_optional(params, tool_parameters, cursor=True)
        yield from run_endpoint(self, "GET", "/v1/youtube/comments", params=params)
