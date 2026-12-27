from collections.abc import Generator
import re
from typing import Any

import requests
from dify_plugin import Tool
from dify_plugin.entities.tool import ToolInvokeMessage

API_BASE_URL = "https://transcriptfeed.com"
REQUEST_TIMEOUT = 60
BATCH_REQUEST_TIMEOUT = 90
VALIDATION_TIMEOUT = 20
ID_SPLIT_RE = re.compile(r"[\s,]+")
MAX_BATCH_VIDEO_IDS = 100
VALID_FORMATS = {"json", "markdown", "srt", "text"}


class TranscriptFeedError(Exception):
    """Raised when TranscriptFeed returns an error, rejects input, or cannot be reached."""


def _redact(text: str, api_key: str) -> str:
    cleaned = api_key.strip()
    if cleaned and cleaned in text:
        return text.replace(cleaned, "[REDACTED]")
    return text


def _headers(api_key: str) -> dict[str, str]:
    return {
        "Authorization": f"Bearer {api_key.strip()}",
        "Accept": "application/json, text/markdown, text/plain, application/x-subrip",
        "User-Agent": "dify-plugin-transcriptfeed/0.1.0",
    }


def _extract_error(status_code: int, response_text: str, payload: Any, api_key: str) -> str:
    code = ""
    message = ""
    request_id = ""
    if isinstance(payload, dict):
        err = payload.get("error")
        if isinstance(err, dict):
            code = str(err.get("code") or "").strip()
            message = str(err.get("message") or "").strip()
            request_id = str(err.get("request_id") or "").strip()
        else:
            code = str(payload.get("code") or "").strip()
            message = str(payload.get("message") or payload.get("msg") or "").strip()
            request_id = str(payload.get("request_id") or "").strip()
    if not message:
        message = response_text.strip()[:300] or f"HTTP {status_code}"
    prefix = f"{code}: " if code else ""
    suffix = f" (request_id={request_id})" if request_id else ""
    return _redact(f"TranscriptFeed error ({status_code}): {prefix}{message}{suffix}", api_key)


def request_api(
    api_key: str,
    method: str,
    path: str,
    *,
    params: dict[str, str] | None = None,
    json_body: dict[str, Any] | None = None,
    timeout: int = REQUEST_TIMEOUT,
) -> tuple[str, Any]:
    """Execute an HTTPS request against TranscriptFeed and return ('json', dict) or ('text', str)."""
    key = api_key.strip()
    if not key:
        raise TranscriptFeedError("TranscriptFeed API key is missing.")

    url = f"{API_BASE_URL}{path}"
    try:
        response = requests.request(
            method=method.upper(),
            url=url,
            params=params,
            json=json_body,
            headers=_headers(key),
            timeout=timeout,
        )
    except requests.RequestException as exc:
        raise TranscriptFeedError(_redact(f"Request to TranscriptFeed failed: {exc}", key)) from exc

    content_type = (response.headers.get("Content-Type") or "").lower()
    is_json_ct = "application/json" in content_type or "+json" in content_type

    payload: Any = None
    if is_json_ct or response.status_code >= 400:
        try:
            payload = response.json()
        except ValueError:
            payload = None

    if response.status_code >= 400:
        raise TranscriptFeedError(_extract_error(response.status_code, response.text, payload, key))

    if payload is not None:
        if not isinstance(payload, dict):
            payload = {"data": payload}
        return ("json", payload)

    if response.text:
        return ("text", response.text)
    return ("json", {})


def validate_api_key(api_key: str) -> dict[str, Any]:
    """Validate an API key against GET /v1/account (0 credits)."""
    kind, data = request_api(api_key, "GET", "/v1/account", timeout=VALIDATION_TIMEOUT)
    if kind != "json" or not isinstance(data, dict):
        raise TranscriptFeedError("Unexpected response from /v1/account during credential validation.")
    return data


def require_text(raw: Any, label: str) -> str:
    value = str(raw or "").strip()
    if not value:
        raise TranscriptFeedError(f"{label} must not be empty.")
    return value


def optional_text(raw: Any) -> str | None:
    value = str(raw or "").strip()
    return value or None


def optional_int(raw: Any, label: str, *, minimum: int, maximum: int) -> int | None:
    if raw is None or isinstance(raw, bool):
        return None
    if isinstance(raw, str) and not raw.strip():
        return None
    try:
        if isinstance(raw, float) and not raw.is_integer():
            raise ValueError("not an integer")
        value = int(raw)
    except (TypeError, ValueError) as exc:
        raise TranscriptFeedError(f"{label} must be an integer between {minimum} and {maximum}.") from exc
    if value < minimum or value > maximum:
        raise TranscriptFeedError(f"{label} must be between {minimum} and {maximum}.")
    return value


def parse_video_ids(raw: Any) -> list[str]:
    ids = [token for token in ID_SPLIT_RE.split(str(raw or "").strip()) if token]
    if not ids:
        raise TranscriptFeedError("Provide at least one YouTube video ID or URL.")
    if len(ids) > MAX_BATCH_VIDEO_IDS:
        raise TranscriptFeedError(
            f"At most {MAX_BATCH_VIDEO_IDS} video IDs are allowed per batch (received {len(ids)})."
        )
    return ids


def add_common_optional(
    params: dict[str, str],
    tool_parameters: dict[str, Any],
    *,
    cursor: bool = False,
) -> dict[str, str]:
    if cursor:
        value = optional_text(tool_parameters.get("cursor"))
        if value is not None:
            params["cursor"] = value
    if tool_parameters.get("fresh") is True:
        params["fresh"] = "true"
    return params


def collect_transcript_options(tool_parameters: dict[str, Any]) -> dict[str, Any]:
    """Validate and normalize shared transcript formatting, RAG chunking, and STT options."""
    opts: dict[str, Any] = {}

    lang = optional_text(tool_parameters.get("lang"))
    if lang is not None:
        opts["lang"] = lang

    fmt = optional_text(tool_parameters.get("format")) or "json"
    fmt = fmt.lower()
    if fmt not in VALID_FORMATS:
        raise TranscriptFeedError("format must be one of: json, markdown, srt, text.")
    opts["format"] = fmt

    if tool_parameters.get("strip_noise") is True:
        opts["strip_noise"] = True

    include_ts_raw = tool_parameters.get("include_timestamps")
    if isinstance(include_ts_raw, bool):
        include_ts: bool | None = include_ts_raw
    else:
        ts_str = optional_text(include_ts_raw)
        if ts_str is None or ts_str.lower() == "default":
            include_ts = None
        elif ts_str.lower() == "true":
            include_ts = True
        elif ts_str.lower() == "false":
            include_ts = False
        else:
            raise TranscriptFeedError("include_timestamps must be default, true, or false.")

    if include_ts is not None:
        if fmt in ("json", "srt"):
            raise TranscriptFeedError("include_timestamps is only supported for format=text or format=markdown.")
        opts["include_timestamps"] = include_ts

    chunk_tokens = optional_int(tool_parameters.get("chunk_tokens"), "chunk_tokens", minimum=64, maximum=4096)
    overlap_tokens = optional_int(tool_parameters.get("overlap_tokens"), "overlap_tokens", minimum=0, maximum=512)

    if chunk_tokens is not None:
        if fmt != "json":
            raise TranscriptFeedError("chunk_tokens is only supported with format=json.")
        opts["chunk_tokens"] = chunk_tokens

    if overlap_tokens is not None:
        if chunk_tokens is None:
            raise TranscriptFeedError("overlap_tokens requires chunk_tokens.")
        if 2 * overlap_tokens >= chunk_tokens:
            raise TranscriptFeedError("overlap_tokens must satisfy 2 * overlap_tokens < chunk_tokens.")
        opts["overlap_tokens"] = overlap_tokens

    if tool_parameters.get("include_segments") is False:
        if fmt != "json" or chunk_tokens is None:
            raise TranscriptFeedError("include_segments=false requires format=json and chunk_tokens.")
        opts["include_segments"] = False

    if tool_parameters.get("stt_fallback") is True:
        opts["stt_fallback"] = True

    if tool_parameters.get("fresh") is True:
        opts["fresh"] = True

    return opts


def options_to_query(opts: dict[str, Any]) -> dict[str, str]:
    params: dict[str, str] = {}
    for key, value in opts.items():
        if isinstance(value, bool):
            params[key] = "true" if value else "false"
        else:
            params[key] = str(value)
    return params


def run_endpoint(
    tool: Tool,
    method: str,
    path: str,
    *,
    params: dict[str, str] | None = None,
    json_body: dict[str, Any] | None = None,
    timeout: int = REQUEST_TIMEOUT,
) -> Generator[ToolInvokeMessage, None, None]:
    api_key = str(tool.runtime.credentials.get("transcriptfeed_api_key") or "")
    try:
        kind, data = request_api(
            api_key,
            method,
            path,
            params=params,
            json_body=json_body,
            timeout=timeout,
        )
        if kind == "text":
            yield tool.create_text_message(str(data))
        else:
            yield tool.create_json_message(data)
    except TranscriptFeedError as exc:
        yield tool.create_text_message(str(exc))
