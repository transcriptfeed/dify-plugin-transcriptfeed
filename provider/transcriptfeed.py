from typing import Any

from dify_plugin import ToolProvider
from dify_plugin.errors.tool import ToolProviderCredentialValidationError

from tools.utils import TranscriptFeedError, validate_api_key


class TranscriptFeedProvider(ToolProvider):
    """Credential validator for the TranscriptFeed Dify tool plugin."""

    def _validate_credentials(self, credentials: dict[str, Any]) -> None:
        api_key = str(credentials.get("transcriptfeed_api_key") or "").strip()
        if not api_key:
            raise ToolProviderCredentialValidationError("TranscriptFeed API key is required.")
        try:
            validate_api_key(api_key)
        except TranscriptFeedError as exc:
            raise ToolProviderCredentialValidationError(str(exc)) from exc
