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


class SearchVideosTool(Tool):
    """Search Videos (GET /v1/youtube/search)."""

    def _invoke(self, tool_parameters: dict[str, Any]) -> Generator[ToolInvokeMessage, None, None]:
        try:
            params: dict[str, str] = {"q": require_text(tool_parameters.get("q"), "Query")}
            res_type = optional_text(tool_parameters.get("type"))
            if res_type is not None:
                params["type"] = res_type
            sort = optional_text(tool_parameters.get("sort"))
            if sort is not None:
                params["sort"] = sort
            upload_date = optional_text(tool_parameters.get("upload_date"))
            if upload_date is not None and upload_date.lower() != "any":
                params["upload_date"] = upload_date
            duration = optional_text(tool_parameters.get("duration"))
            if duration is not None and duration.lower() != "any":
                params["duration"] = duration
            limit = optional_int(tool_parameters.get("limit"), "limit", minimum=1, maximum=25)
            if limit is not None:
                params["limit"] = str(limit)
        except TranscriptFeedError as exc:
            yield self.create_text_message(str(exc))
            return
        add_common_optional(params, tool_parameters, cursor=True)
        yield from run_endpoint(self, "GET", "/v1/youtube/search", params=params)
