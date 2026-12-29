# TranscriptFeed Dify Plugin

Official Dify tool plugin for **[TranscriptFeed](https://transcriptfeed.com)** — structured YouTube transcripts, batch RAG chunking, video metadata, 0-credit channel RSS monitoring, paginated channel/playlist listings, filtered search, and comments.

## Included Tools

All 8 tools are read-only against fixed `https://transcriptfeed.com/v1/youtube/*` HTTPS endpoints:

| Tool | Endpoint | Pricing | Cursor |
| --- | --- | --- | --- |
| **Get Transcript** (`get_transcript`) | `GET /v1/youtube/transcript` | 1 cr live / 0.5 cr cached (opt-in STT: 6 cr/min, 10s min) | — |
| **Batch Transcripts** (`batch_transcripts`) | `POST /v1/youtube/transcripts/batch` | Per unique video: 1 cr live / 0.5 cr cached (0 cr discovery) | — |
| **Get Video Metadata** (`get_video`) | `GET /v1/youtube/video` | 1 cr live / 0.5 cr cached | — |
| **List Channel Videos** (`list_channel_videos`) | `GET /v1/youtube/channel/videos` | 1 cr live / 0.5 cr cached | yes |
| **Get Channel Latest (RSS)** (`get_channel_latest`) | `GET /v1/youtube/channel/latest` | 0 cr direct lookup (daily cap applies) | — |
| **Get Playlist Videos** (`get_playlist`) | `GET /v1/youtube/playlist` | 1 cr live / 0.5 cr cached | yes |
| **Search Videos** (`search_videos`) | `GET /v1/youtube/search` | 1 cr live / 0.5 cr cached | yes |
| **Get Video Comments** (`get_comments`) | `GET /v1/youtube/comments` | 1 cr live / 0.5 cr cached (0 cr when disabled) | yes |

Every tool supports `fresh` (boolean) to bypass cached snapshots. `get_transcript` supports `json`, `markdown`, `srt`, and `text` outputs, `strip_noise`, `include_timestamps` (for `text`/`markdown`), chapter-aware RAG chunking (`chunk_tokens`, `overlap_tokens`, `include_segments`), and opt-in `stt_fallback` (paid packs only, single explicit language code).

## Setup & Authentication

1. Install **TranscriptFeed** from the [Dify Marketplace](https://marketplace.dify.ai/plugin/transcriptfeed/transcriptfeed) (or upload the `.difypkg` in Dify Studio -> Plugins).
2. Create an account at [transcriptfeed.com/sign-up](https://transcriptfeed.com/sign-up) and generate a `tf_...` API key in [Dashboard -> Keys](https://transcriptfeed.com/dashboard/keys). New accounts receive **100 free trial credits for 90 days** (no credit card required).
3. Open **Authorize** on the TranscriptFeed plugin in Dify and paste your `tf_...` API key.
4. Dify validates the key against **`GET https://transcriptfeed.com/v1/account`**, which costs **0 credits**.

## Connection Requirements

Outbound HTTPS access from the Dify plugin runtime to `https://transcriptfeed.com` (port 443). No other external hosts are contacted.

## Usage Notes

- **RAG chunking:** Set `format=json`, `chunk_tokens=512`, `overlap_tokens=64`, and `include_segments=false` to receive compact chapter-aware chunks ready for Knowledge Pipelines and LLM context windows.
- **Batch sources:** In `batch_transcripts`, supply exactly one of `video_ids` (comma/newline-separated, up to 100), `playlist`, or `channel`. The `tab`, `sort`, and `limit` options apply only to expansion sources (`limit` applies to `playlist`/`channel`; `tab`/`sort` apply to `channel`).
- **0-credit monitoring:** Use `get_channel_latest` to poll the latest 15 public uploads via Atom RSS (exact UTC timestamps + Shorts detection) before spending transcript credits.
- **Non-JSON outputs:** When `get_transcript` requests `format=markdown`, `srt`, or `text`, the plugin returns the full response body as a text message; `json` responses are returned as structured JSON messages.

## Links

- Dify Marketplace: https://marketplace.dify.ai/plugin/transcriptfeed/transcriptfeed
- Website: https://transcriptfeed.com
- Documentation: https://transcriptfeed.com/docs
- Pricing: https://transcriptfeed.com/pricing
- Privacy Policy: https://transcriptfeed.com/privacy
- Source Repository: https://github.com/transcriptfeed/dify-plugin-transcriptfeed

## Independence & License

TranscriptFeed is an independent API project unaffiliated with Google LLC or YouTube.

Licensed under the [MIT License](LICENSE).
