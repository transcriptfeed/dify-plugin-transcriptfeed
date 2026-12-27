# Privacy Policy

This privacy policy describes how the **TranscriptFeed** plugin for Dify handles data.

## What the plugin sends

When a Dify Workflow, Chatflow, or Agent invokes a TranscriptFeed tool (or validates credentials), the plugin sends HTTPS requests solely to `https://transcriptfeed.com/v1/*` containing:

- Tool input parameters: YouTube video IDs/URLs, channel IDs/@handles/URLs, playlist IDs/URLs, search queries, language preferences, formatting/chunking options, sort/filter options, and optional `cursor` / `fresh` / `stt_fallback` flags
- Your TranscriptFeed API key in the `Authorization: Bearer` HTTP header

Credential validation sends `GET https://transcriptfeed.com/v1/account` (0 credits) with the `Authorization: Bearer` header. No other third party receives data from this plugin.

## What the plugin collects, stores, or logs

The plugin itself does not collect, store, persist, or log any user queries, transcripts, or personal data. It holds no local database and writes no files between invocations. Your API key is stored by Dify as an encrypted provider credential and is redacted from error messages.

## How TranscriptFeed processes requests

TranscriptFeed processes API requests to return public YouTube data and records operational account and usage metadata (endpoint, timestamp, credits used, request ID, and rate-limit counters) for billing and abuse prevention. See the full hosted privacy policy at https://transcriptfeed.com/privacy.

## Contact

Questions about this privacy policy: legal@transcriptfeed.com
