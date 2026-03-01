# Telegram Monitor — Configuration Reference

Complete reference for every configurable option, environment variable, command-line flag, and tunable constant in the project.

---

## Table of Contents

- [1. Command-Line Arguments](#1-command-line-arguments)
- [2. Environment Variables (.env)](#2-environment-variables-env)
- [3. Config File (JSON)](#3-config-file-json)
  - [3.1 Channel List](#31-channel-list)
  - [3.2 Analysis Topics](#32-analysis-topics)
  - [3.3 Timing & Performance](#33-timing--performance)
- [4. Hardcoded Runtime Constants](#4-hardcoded-runtime-constants)
  - [4.1 Telegram Client (telegram_monitor/client.py)](#41-telegram-client-telegram_monitorclientpy)
  - [4.2 AI Analyzer (telegram_monitor/analyzer.py)](#42-ai-analyzer-telegram_monitoranalyzerpy)
  - [4.3 TUI Application (telegram_monitor/tui.py)](#43-tui-application-telegram_monitortuipy)
  - [4.4 iTerm2 Images (telegram_monitor/iterm_images.py)](#44-iterm2-images-telegram_monitoriterm_imagespy)
  - [4.5 Channel Joiner (telegram_monitor/join.py)](#45-channel-joiner-telegram_monitorjoinpy)
- [5. Terminal Environment Detection](#5-terminal-environment-detection)
- [6. External Tool Dependencies](#6-external-tool-dependencies)
- [7. File System Paths](#7-file-system-paths)
- [8. Quick-Start Defaults Summary](#8-quick-start-defaults-summary)

---

## 1. Command-Line Arguments

Defined in `telegram_monitor/cli.py` via `argparse`.

| Flag | Type | Default | Description |
|------|------|---------|-------------|
| `--config`, `-c` | string | *(auto-detected)* | Path to JSON config file. If omitted, uses `configs/default.json`, falls back to the only available config, or prompts interactively. Also supported by `join_channels.py` and `configure.py`. |
| `--setup` | boolean | `false` | Print the first-time setup guide and exit. Does not start monitoring. |
| `--log-only` | boolean | `false` | Run in headless log mode (no TUI). Messages and analysis are written to `monitor.log` and stdout. |
| `--debug` | boolean | `false` | Set logging level to `DEBUG` (default is `INFO`). Produces verbose output including Telethon internals. |

**Usage examples:**

```bash
python monitor.py                # TUI mode (default)
python monitor.py --log-only     # Headless logging mode
python monitor.py --debug        # TUI mode with debug logging
python monitor.py --log-only --debug  # Headless + debug
python monitor.py --setup        # Print setup guide, then exit
```

**Mode behavior:**

| Mode | Logging Handlers | UI |
|------|------------------|----|
| TUI (default) | File only (`monitor.log`) | Multi-pane Textual terminal UI |
| `--log-only` | File (`monitor.log`) + stderr stream | No UI; plain text log output |
| `--setup` | None | Prints setup instructions, exits immediately |

---

## 2. Environment Variables (.env)

Loaded from `.env` in the project root via `python-dotenv`. Template provided in `.env.example`.

| Variable | Required | Default | Description |
|----------|----------|---------|-------------|
| `TELEGRAM_API_ID` | **Yes** | — | Your Telegram API ID (integer). Obtain from [my.telegram.org](https://my.telegram.org) → API development tools. |
| `TELEGRAM_API_HASH` | **Yes** | — | Your Telegram API hash (string). Obtained alongside the API ID. |
| `TELEGRAM_PHONE` | No | *(prompt at runtime)* | Your phone number in international format (e.g., `+14155551234`). If omitted, Telethon will prompt interactively on first run. |
| `ANTHROPIC_API_KEY` | **Yes** | — | Your Anthropic API key for Claude. Required by `claude-agent-sdk` at runtime. Obtain from [console.anthropic.com](https://console.anthropic.com). |

**Notes:**
- On first authentication, Telethon sends a verification code to your Telegram app. You enter it at the terminal prompt.
- After successful auth, a session file (`telegram_monitor.session`) is created. Subsequent runs reconnect automatically without re-authentication.
- The `.env` file should never be committed to version control.

---

## 3. Config File (JSON)

Each config file is a complete region profile loaded at import time by `telegram_monitor/config.py` and exposed as Python constants. The examples below use `configs/iran.json` as a reference.

### 3.1 Channel List

```python
CHANNELS = [
    "Tasnimnews",
    "farsna",
    ...
]
```

| Constant | Type | Current Count | Description |
|----------|------|---------------|-------------|
| `CHANNELS` | `list[str]` | 99 | Telegram channel usernames (without `@`). You must already be a member of each channel for monitoring to work. |

**Channel categories currently configured:**

| Category | Count | Examples |
|----------|-------|---------|
| Iranian State / Official Media | 12 | Tasnimnews, farsna, irna_1313, presstv, sepah_pasdaran |
| Iranian Newspapers & News Portals | 13 | sharghdaily, EtemadOnline, hamshahrinews, khabaronline_ir |
| Iranian Economy & Finance | 5 | eghtesadonline, tejaratnews, boursenews |
| Political Commentary & Reformists | 3 | MostafaTajzadeh, azarijahromi, sedayemardomdotnet |
| Labor, Workers & Unions | 3 | kanoonbazneshasteha, kparastar, FarhangianNews1 |
| Analysts & Economists | 2 | hosseinabdohtabrizi, NagidNagoftim |
| Universities | 1 | sharifdaily |
| Persian-Language International / Diaspora | 5 | BBCPersian, Farsi_Iranwire, farsivoa, IranintlTV, ManotoTV |
| Proxy Network: Hezbollah / Lebanon | 3 | almanarnews, Eng_ahed, almayadeenenglish |
| Proxy Network: Iraqi Militias / PMF | 6 | teamsmediawar_1, centerkaf, SabrenNewss, elamharbi |
| Proxy Network: Houthis / Ansar Allah | 2 | ansarollah1, Almasirah_En |
| Palestine / Resistance Axis | 1 | QudsNen |
| Citizen Journalism & Protest Documentation | 8 | Tasvir_1500, hranews, ir_Protests, hadafAzadi2022 |
| Human Rights Organizations | 4 | Iranhrdc, Hengaw_Org, Kolbarnews, KurdistanHRN |
| City & Street-Level News | 16 | akhbartehran, khabar_isf, tabrizonline, akhbar19 |
| Breaking News Aggregators | 6 | irannews, Khabar_Fouri, radiofarda, RadioZamaneh |
| Journalists & Activists | 1 | pouriazeraati |
| Emergency & Official Response | 1 | Iranian_IRCS |
| OSINT & Geopolitical Analysis | 5 | ourwarstoday, IranObserver1, TankerTrackers, terroralarm |
| Regional / Syria | 1 | ALBADIA_24 |

**To add or remove channels:** Edit the `channels` object in `configs/iran.json`, then run `python join_channels.py` to join any new ones.

### 3.2 Analysis Topics

```python
TOPICS = [
    "Ali Khamenei Health, Succession & Death Confirmations",
]
```

| Constant | Type | Description |
|----------|------|-------------|
| `TOPICS` | `list[str]` | Focus topics for the AI analysis. Each topic gets a dedicated "deep dive" section in the intelligence briefing. Also used as the categorization labels for translated messages. |

**How topics are used:**
- Injected into the Claude prompt as categorization labels for the `## TRANSLATIONS` section (each message gets tagged with a topic).
- Each topic generates a `### <topic>` subsection under `## TOPIC DEEP DIVE` with 2-3 sentences of focused analysis.
- Multiple topics are comma-joined and passed as a string to the prompt.

### 3.3 Timing & Performance

| Constant | Type | Default | Description |
|----------|------|---------|-------------|
| `SUMMARY_BATCH_SIZE` | `int` | `20` | Number of pending messages that triggers an analysis cycle. When the message buffer reaches this count, analysis runs immediately. |
| `SUMMARY_INTERVAL_SECONDS` | `int` | `300` (5 min) | Maximum seconds between analysis cycles. If at least 1 message is pending and this time has elapsed since the last analysis, a cycle triggers regardless of batch size. |
| `MAX_MESSAGES_PER_CHANNEL` | `int` | `200` | Maximum messages kept in the per-channel in-memory buffer (FIFO deque). Oldest messages are dropped when the limit is exceeded. |

**Analysis trigger logic (both TUI and log-only modes):**

```
trigger = (pending_count >= SUMMARY_BATCH_SIZE)
       OR (pending_count > 0 AND elapsed >= SUMMARY_INTERVAL_SECONDS)
```

When triggered, the batch sent to Claude is capped at `SUMMARY_BATCH_SIZE * 2` (i.e., 40 messages max per analysis call).

---

## 4. Hardcoded Runtime Constants

These values are not loaded from the JSON config file. They are Python constants in `config.py` or set directly in other source files. Changing them requires editing the source.

### 4.1 Telegram Client (telegram_monitor/client.py)

| Constant / Parameter | Location | Default | Description |
|----------------------|----------|---------|-------------|
| `download_media` | `TelegramMonitor.__init__()` | `True` | Whether to download media files (photos, videos, GIFs, documents) from messages. Passed from `monitor.py`. |
| `max_media_mb` | `TelegramMonitor.__init__()` | `20.0` | Maximum file size in MB for media downloads. Videos exceeding this are skipped. Photos are always downloaded regardless of size. |
| `MEDIA_DIR` | Module-level | `Path("data/media")` | Local directory for downloaded media files. Created automatically if `download_media=True`. |
| Session name | `TelegramClient()` constructor | `"telegram_monitor"` | Telethon session file name. Produces `telegram_monitor.session` in the working directory. |
| `per_channel` (history) | `fetch_history()` | `3` | Number of recent messages fetched per channel at startup (called from TUI's `load_history`). With ~99 channels, this fetches ~297 messages on startup. |
| Message queue timeout | `get_new_messages()` | `1.0` s | Timeout in seconds when waiting for the next message from the async queue. |
| Media filename format | `_download_media()` | `{YYYYMMDD_HHMMSS}_{channel}_{msg_id}{ext}` | Downloaded files are named with timestamp, sanitized channel name (max 30 chars), message ID, and extension. |
| Media extensions | `_download_media()` | `.jpg`, `.mp4`, `.gif` | File extensions mapped from media type. Documents get no extension. |
| Channel name sanitization | `_download_media()` | Alphanumeric only, max 30 chars | Non-alphanumeric characters in channel names are replaced with `_`, truncated to 30 characters. |

**Media download decision tree:**

```
Is download_media enabled?
├─ No → skip
└─ Yes
   ├─ Photo → always download
   ├─ Video → download only if size <= max_media_bytes (20MB)
   ├─ GIF → download only if size <= max_media_bytes
   └─ Document → download only if size <= max_media_bytes
```

### 4.2 AI Analyzer (telegram_monitor/analyzer.py)

| Constant / Parameter | Location | Value | Description |
|----------------------|----------|-------|-------------|
| Analysis model | `_call_claude()` | `"sonnet"` | Claude model used for intelligence briefing generation. |
| Caption translation model | `translate_captions()` | `"haiku"` | Claude model used for media caption translation (faster/cheaper). |
| `max_turns` | Both `query()` calls | `1` | Maximum conversation turns with Claude per request. Single-turn only. |
| System prompt (analysis) | `_call_claude()` | *(see below)* | Establishes the analyst persona, language capabilities, and urgency criteria. |
| System prompt (captions) | `translate_captions()` | *(see below)* | Translation-focused persona for caption batch translation. |
| Max analysis history | `analyze_batch()` | `30` | Maximum number of `AnalysisResult` objects retained in memory. Oldest are dropped. |
| Max batch multiplier | `run_log_only()` / `poll_messages()` | `2x` | When analysis triggers, up to `SUMMARY_BATCH_SIZE * 2` messages are sent (40 by default). |

**Analysis prompt intro** (configurable per-region in JSON as `analysis_prompt_intro`):

> You are a senior intelligence analyst specializing in Iran. You are monitoring {n_messages} new messages from {n_sources} Iranian/Middle Eastern Telegram channels.

**Analysis system prompt** (configurable per-region in JSON as `analysis_system_prompt`):

> You are a senior Iran-focused intelligence analyst producing structured briefings. You are fluent in Farsi/Persian, Arabic, Kurdish (Sorani & Kurmanji), and English. Translate accurately preserving political nuance and subtext. Be precise, analytical, and concise. Identify what matters most. Always respond using the exact section headers requested. When assessing urgency, consider: confirmed deaths, military mobilization, leadership health/succession, nuclear developments, mass protests, cross-border attacks as CRITICAL or HIGH.

**Caption translation system prompt** (configurable per-region in JSON as `caption_system_prompt`):

> You are a translator fluent in Farsi/Persian, Arabic, Kurdish, and English. Translate accurately and concisely. Output only the numbered translations.

**Briefing output sections (10 sections, all required in Claude response):**

| Section Header | Parsed Into | Description |
|----------------|-------------|-------------|
| `## URGENCY ASSESSMENT` | `urgency`, `urgency_reason` | One of CRITICAL / HIGH / NORMAL / LOW + rationale |
| `## EXECUTIVE SUMMARY` | `summary` | 3-5 sentence overview for policymakers |
| `## TRANSLATIONS` | `translations` | Per-message English translations with topic tags |
| `## KEY ACTORS & ENTITIES` | `key_actors` | Name, role, context, sentiment per entity |
| `## TIMELINE OF EVENTS` | `timeline` | Chronological event reconstruction (HH:MM format) |
| `## SOURCE ANALYSIS` | `sentiment_map` | Per-channel stance and tone classification |
| `## RHETORIC & NARRATIVE SHIFTS` | `rhetoric_shifts` | Propaganda patterns, tone changes |
| `## MEDIA CONTENT` | `media_mentions` | Descriptions of photo/video/GIF content |
| `## CONTRADICTIONS & CROSS-REFERENCES` | `contradictions` | Conflicting reports between sources |
| `## TOPIC DEEP DIVE` | `topic_summaries` | 2-3 sentences per configured topic |

**Source stance categories** (configurable per-profile via `stances` in JSON, example from `configs/iran.json`):

`pro-regime`, `anti-regime`, `opposition`, `neutral`, `IRGC-aligned`, `reformist`, `independent`, `diaspora`

**Source tone categories** (configurable per-profile via `tones` in JSON, example from `configs/iran.json`):

`urgent`, `measured`, `inflammatory`, `factual`, `emotional`

### 4.3 TUI Application (telegram_monitor/tui.py)

| Constant / Parameter | Location | Value | Description |
|----------------------|----------|-------|-------------|
| Feed panel max lines | `compose()` | `150` | Maximum lines retained in the live feed `RichLog`. Oldest lines are dropped. |
| Media panel max lines | `compose()` | `80` | Maximum lines retained in the media wall `RichLog`. |
| Briefing panel max lines | `compose()` | `100` | Maximum lines retained in the briefing `RichLog`. |
| Feed panel wrap | `compose()` | `False` | Feed lines are not word-wrapped (horizontal scroll). |
| Briefing panel wrap | `compose()` | `True` | Briefing text is word-wrapped. |
| Media panel wrap | `compose()` | `False` | Media entries are not word-wrapped. |
| Message poll interval | `poll_messages()` | `0.5` s | Timeout for `get_new_messages()` in the TUI polling loop. |
| Status bar update interval | `update_status_bar()` | `1` s | How often the status bar refreshes. |
| History chunk size | `load_history()` | `20` | Messages are written to the feed panel in batches of 20 with 50ms pauses between chunks to keep the UI responsive. |
| History chunk pause | `load_history()` | `0.05` s | Sleep between history render chunks. |
| Yield interval (polling) | `poll_messages()` | Every 5 messages | During live polling, the loop yields (`asyncio.sleep(0.01)`) every 5 messages for UI responsiveness. |
| Channel name truncation (feed) | `FeedPanel.add_message()` | 18 chars | Channel names are truncated to 18 characters in the feed. |
| Channel name truncation (media) | `MediaPanel.add_media()` | 18 chars | Channel names are truncated to 18 characters in the media wall. |
| Message text truncation (feed) | `FeedPanel.add_message()` | 100 chars | Message text is truncated to 100 characters in the feed. |
| Caption truncation (media) | `MediaPanel.add_media()` | 120 chars | Media captions are truncated to 120 characters. |
| Briefing text truncation | `BriefingPanel._t()` | 600 chars (default), 1000 chars (summary) | Safety cap on individual text fields rendered in the briefing panel. |
| Max timeline entries shown | `BriefingPanel.add_analysis()` | 6 | Only the first 6 timeline events are displayed. |
| Max actors shown | `BriefingPanel.add_analysis()` | 5 | Only the first 5 key actors are displayed. |
| Max sources shown | `BriefingPanel.add_analysis()` | 6 | Only the top 6 sources (by message count) are shown. |
| Max rhetoric entries shown | `BriefingPanel.add_analysis()` | 3 | Only the first 3 rhetoric observations are displayed. |
| Max contradictions shown | `BriefingPanel.add_analysis()` | 2 | Only the first 2 contradictions are displayed. |
| Max translations shown | `BriefingPanel.add_analysis()` | 8 | Only the first 8 translations are shown (remainder counted). |
| Max topic entries shown | `BriefingPanel.add_analysis()` | 3 | Only the first 3 topic analyses are displayed. |
| Max media refs shown | `BriefingPanel.add_analysis()` | 3 | Only the first 3 media references are displayed. |

**TUI grid layout (CSS):**

```
grid-size: 2 columns × 3 rows
grid-columns: 2fr  3fr
grid-rows:    1fr  1fr  auto

┌──────────────(2fr)──────────┬────────────(3fr)────────────┐
│  LIVE FEED (row 1, col 1)   │  MEDIA WALL (row 1, col 2) │
├─────────────────────────────┴─────────────────────────────┤
│  INTELLIGENCE BRIEFING (row 2, col-span 2)                │
├───────────────────────────────────────────────────────────┤
│  STATUS BAR (row 3, col-span 2, height: 3 lines)         │
├───────────────────────────────────────────────────────────┤
│  FOOTER (Textual built-in keybinding bar)                 │
└───────────────────────────────────────────────────────────┘
```

**Keyboard shortcuts:**

| Key | Action | Description |
|-----|--------|-------------|
| `q` | `quit` | Exit the application |
| `f` | `toggle_feed` | Show/hide the live feed panel |
| `b` | `toggle_briefing` | Show/hide the briefing panel |
| `m` | `toggle_media` | Show/hide the media wall panel |
| `c` | `copy_briefing` | Copy latest briefing raw text to system clipboard |
| `v` | `view_media` | View most recent media file (iTerm2 inline or system viewer) |
| `Ctrl+C` | `exit` | Force quit (caught at event level) |

### 4.4 iTerm2 Images (telegram_monitor/iterm_images.py)

| Constant / Parameter | Location | Value | Description |
|----------------------|----------|-------|-------------|
| Default image width | `display_image()` | `"40"` | Default width in character cells for inline image display. |
| Default image height | `display_image()` | `"auto"` | Height auto-calculated to preserve aspect ratio. |
| `preserve_aspect` | `display_image()` | `True` | Whether to preserve image aspect ratio. |
| Video thumbnail seek | `get_video_thumbnail()` | `00:00:01` | Timestamp in the video to extract the thumbnail frame (1 second in). |
| Video thumbnail width | `get_video_thumbnail()` | `320` px | Thumbnail is scaled to 320 pixels wide (height auto). |
| Video thumbnail format | `get_video_thumbnail()` | JPEG (mjpeg) | Thumbnail output format. |
| ffmpeg timeout | `get_video_thumbnail()` | `10` s | Maximum time allowed for ffmpeg to extract a thumbnail. |
| Default video thumb display width | `display_video_thumbnail()` | `"30"` | Character cell width for video thumbnail inline display. |

### 4.5 Channel Joiner (telegram_monitor/join.py)

| Constant / Parameter | Location | Value | Description |
|----------------------|----------|-------|-------------|
| Join delay | `main()` loop | `1.5` s | Sleep between each channel join request to avoid rate limits. |
| Flood wait retry | `main()` FloodWaitError handler | `e.seconds + 1` | Wait duration after a flood error, then retry once. |

---

## 5. Terminal Environment Detection

These environment variables are read at import time and affect runtime behavior.

| Variable | Checked In | Effect |
|----------|-----------|--------|
| `TERM_PROGRAM` | `iterm_images.py` | If set to `"iTerm.app"`, enables inline image display via OSC 1337 protocol. |
| `TMUX` | `iterm_images.py` | If set (any value), wraps OSC sequences in DCS passthrough (`\033Ptmux;\033`) for tmux compatibility. |

**Detection logic:**

```python
IS_ITERM2 = os.environ.get("TERM_PROGRAM") == "iTerm.app"
IS_TMUX   = bool(os.environ.get("TMUX"))
```

**Behavior matrix:**

| Terminal | `IS_ITERM2` | `IS_TMUX` | Inline Images | Media View (`v` key) |
|----------|-------------|-----------|---------------|----------------------|
| iTerm2 (direct) | `True` | `False` | Yes (OSC 1337) | Inline display |
| iTerm2 + tmux | `True` | `True` | Yes (DCS-wrapped OSC 1337) | Inline display |
| Other terminal | `False` | — | No (text placeholders) | System viewer (`open` on macOS, `xdg-open` on Linux) |

---

## 6. External Tool Dependencies

| Tool | Required | Used By | Purpose |
|------|----------|---------|---------|
| Python 3.10+ | **Yes** | All modules | Runtime. Uses `str \| None` union syntax (PEP 604), `dataclass`, `asyncio`. |
| ffmpeg | No | `iterm_images.py` | Video thumbnail extraction. Falls back gracefully if not installed — video thumbnails are simply not displayed. |

**Python packages (pyproject.toml):**

| Package | Minimum Version | Purpose |
|---------|----------------|---------|
| `telethon` | `>=1.42.0` | Telegram MTProto client for user-account access |
| `cryptg` | `>=0.5` | Accelerated encryption for Telethon (optional but recommended for performance) |
| `claude-agent-sdk` | `>=0.1.33` | Claude AI integration for translation and analysis |
| `python-dotenv` | `>=1.0.0` | Load `.env` file into environment |
| `textual` | `>=1.0.0` | Terminal UI framework (TUI mode) |
| `rich` | `>=13.0.0` | Terminal text formatting and markup |

---

## 7. File System Paths

All paths are relative to the project root (working directory).

| Path | Created By | Description |
|------|-----------|-------------|
| `.env` | User (manual) | Environment variables for Telegram API credentials. |
| `configs/iran.json` | Repository / `configure.py` | Channel list, topics, timing, prompts, and UI configuration (JSON). Default config. |
| `configs/israel.json` | Repository | Israel/Palestine config profile. |
| `telegram_monitor/config.py` | Repository | Loads JSON config and exposes values as Python constants. |
| `monitor.log` | `telegram_monitor/cli.py` (at startup) | Log file. All log output goes here. Appended across runs. |
| `telegram_monitor.session` | Telethon (at first auth) | Telegram session authentication data. Contains auth keys. Do not share. |
| `telegram_monitor.session-journal` | Telethon | SQLite WAL journal for the session file. |
| `data/media/` | `telegram_monitor/client.py` (auto-created) | Downloaded media files. Grows unbounded — no automatic cleanup. |
| `data/media/{timestamp}_{channel}_{msgid}.{ext}` | `telegram_monitor/client.py` | Individual media files. Named with download timestamp, sanitized channel name, message ID. |

---

## 8. Quick-Start Defaults Summary

Running `python monitor.py` with only the required `.env` variables set uses these defaults (values shown are from the `configs/iran.json` profile):

| Setting | Default Value | Source |
|---------|---------------|--------|
| UI mode | TUI (Textual multi-pane) | `telegram_monitor/cli.py` |
| Log level | INFO | `telegram_monitor/cli.py` |
| Channels monitored | 99 | `configs/iran.json` |
| Analysis topics | 1 ("Ali Khamenei Health, Succession & Death Confirmations") | `telegram_monitor/config.py` |
| Analysis trigger (batch) | 20 messages | `telegram_monitor/config.py` |
| Analysis trigger (time) | 300 seconds (5 min) | `telegram_monitor/config.py` |
| Max messages per channel | 200 | `telegram_monitor/config.py` |
| Max batch to Claude | 40 messages (2x batch size) | `telegram_monitor/cli.py` / `telegram_monitor/tui.py` |
| Analysis model | Claude Sonnet | `telegram_monitor/analyzer.py` |
| Translation model | Claude Haiku | `telegram_monitor/analyzer.py` |
| Media downloads | Enabled | `telegram_monitor/cli.py` |
| Max media file size | 20 MB | `telegram_monitor/cli.py` |
| History per channel | 3 messages | `telegram_monitor/tui.py` |
| Analysis history retained | 30 briefings | `telegram_monitor/analyzer.py` |
| Inline images | Auto (iTerm2 only) | `telegram_monitor/iterm_images.py` |
| Status bar refresh | 1 second | `telegram_monitor/tui.py` |
| Message poll interval | 0.5 seconds | `telegram_monitor/tui.py` |
