"""
Telegram Monitor configuration.
Configurable values are loaded from a JSON file.
Set TELEGRAM_MONITOR_CONFIG env var or use --config to choose a config file.
If no config is specified and no default.json exists, you will be prompted to pick one.
"""

import json
import os
import sys
from pathlib import Path

# ─── Project root (parent of this package directory) ────────────────────────

_PROJECT_ROOT = Path(__file__).resolve().parent.parent
PROJECT_ROOT = _PROJECT_ROOT


def _pick_config() -> str:
    """Discover available configs and prompt the user to choose if needed."""
    configs_dir = _PROJECT_ROOT / "configs"

    # 1. configs/default.json — explicit default, no prompting needed
    default = configs_dir / "default.json"
    if default.exists():
        return str(default)

    # 2. Legacy root config.json — backward compat
    legacy = _PROJECT_ROOT / "config.json"
    if legacy.exists():
        return str(legacy)

    # 3. Scan configs/ for available .json files
    available = sorted(configs_dir.glob("*.json")) if configs_dir.is_dir() else []

    if not available:
        print(f"Error: No config files found in {configs_dir}/")
        print("Run: python configure.py   OR   create a config JSON in configs/")
        sys.exit(1)

    if len(available) == 1:
        return str(available[0])

    # Multiple configs — ask the user
    print("No default config specified. Available configs:\n")
    for i, path in enumerate(available, 1):
        # Try to read app_title for a helpful label
        label = path.stem
        try:
            with open(path) as f:
                title = json.load(f).get("app_title", "")
            if title:
                label = f"{path.name}  ({title})"
            else:
                label = path.name
        except (json.JSONDecodeError, OSError):
            label = path.name
        print(f"  [{i}] {label}")

    print()
    while True:
        try:
            choice = input(f"Select config [1-{len(available)}]: ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nAborted.")
            sys.exit(0)
        if choice.isdigit() and 1 <= int(choice) <= len(available):
            selected = str(available[int(choice) - 1])
            print(f"Using: {Path(selected).name}\n")
            return selected
        print(f"  Enter a number between 1 and {len(available)}.")


# ─── Load configurable values from JSON ──────────────────────────────────────

_config_env = os.environ.get("TELEGRAM_MONITOR_CONFIG", "")

if _config_env:
    # Explicit config path from env var / --config flag
    _config_path = str(Path(_config_env).expanduser())
    # If relative, resolve against project root
    if not os.path.isabs(_config_path):
        _config_path = str(_PROJECT_ROOT / _config_path)
else:
    _config_path = _pick_config()

try:
    with open(_config_path) as _f:
        _cfg = json.load(_f)
except FileNotFoundError:
    print(f"Error: Config file not found: {_config_path}")
    print("Run: python configure.py   OR   create a config JSON in configs/")
    sys.exit(1)
except json.JSONDecodeError as e:
    print(f"Error: Invalid JSON in {_config_path}: {e}")
    sys.exit(1)

# Flatten categorized channel dict to list of username strings
CHANNELS = [
    ch["username"]
    for channels in _cfg["channels"].values()
    for ch in channels
]

TOPICS = list(_cfg["topics"])

SUMMARY_BATCH_SIZE = int(_cfg["summary_batch_size"])
SUMMARY_INTERVAL_SECONDS = int(_cfg["summary_interval_seconds"])

STANCES = tuple(_cfg["stances"])
TONES = tuple(_cfg["tones"])
STANCE_COLOR_RULES = [
    (tuple(rule["keywords"]), rule["color"])
    for rule in _cfg["stance_color_rules"]
]

ANALYSIS_SYSTEM_PROMPT = _cfg["analysis_system_prompt"]
CAPTION_SYSTEM_PROMPT = _cfg["caption_system_prompt"]

APP_TITLE = _cfg["app_title"]


# ─── Timing & Performance (framework constants) ─────────────────────────────

MAX_MESSAGES_PER_CHANNEL = 200
MAX_BATCH_MULTIPLIER = 2
HISTORY_CHUNK_SIZE = 20


# ─── Media Type Contract ─────────────────────────────────────────────────────
# Valid media type strings used by client.py, tui.py, and the prompt template.

MEDIA_EXTENSIONS = {"photo": ".jpg", "video": ".mp4", "gif": ".gif", "document": ""}
MEDIA_DISPLAY_COLORS = {"photo": "yellow", "video": "magenta", "gif": "cyan", "document": "dim"}


# ─── Urgency Levels ──────────────────────────────────────────────────────────

URGENCY_LEVELS = ("CRITICAL", "HIGH", "NORMAL", "LOW")
URGENCY_DEFAULT = "NORMAL"
URGENCY_RICH_COLORS = {
    "CRITICAL": "black on red",
    "HIGH": "yellow on black",
    "NORMAL": "green on black",
    "LOW": "blue on white",
}


# ─── Analysis Section Headers (prompt ↔ parser contract) ─────────────────────

SECTION_URGENCY = "URGENCY ASSESSMENT"
SECTION_SUMMARY = "EXECUTIVE SUMMARY"
SECTION_TRANSLATIONS = "TRANSLATIONS"
SECTION_KEY_ACTORS = "KEY ACTORS & ENTITIES"
SECTION_TIMELINE = "TIMELINE OF EVENTS"
SECTION_SOURCE_ANALYSIS = "SOURCE ANALYSIS"
SECTION_RHETORIC = "RHETORIC & NARRATIVE SHIFTS"
SECTION_MEDIA_CONTENT = "MEDIA CONTENT"
SECTION_CONTRADICTIONS = "CONTRADICTIONS & CROSS-REFERENCES"
SECTION_TOPIC_DIVE = "TOPIC DEEP DIVE"
SECTION_ALIASES = {
    "KEY ACTORS": SECTION_KEY_ACTORS,
    "TIMELINE": SECTION_TIMELINE,
    "RHETORIC": SECTION_RHETORIC,
    "CONTRADICTIONS": SECTION_CONTRADICTIONS,
}


# ─── Stance defaults ─────────────────────────────────────────────────────────

STANCE_DEFAULT_COLOR = "gray"


# ─── AI Prompts ──────────────────────────────────────────────────────────────

# Pre-resolve section headers into the template so prompt and parser stay in sync.
# Runtime values use {n_messages}, {n_sources}, {msg_block}, {topics_str}, {topics_str_newlined}.
# The intro line is configurable per-region (falls back to a generic default).
_analysis_intro = _cfg.get(
    "analysis_prompt_intro",
    "You are a senior intelligence analyst. "
    "You are monitoring {n_messages} new messages from {n_sources} Telegram channels.",
)
ANALYSIS_PROMPT_TEMPLATE = (
    _analysis_intro + "\n\n"
    "MESSAGES:\n{msg_block}\n\n"
    "Produce a comprehensive intelligence briefing in EXACTLY this format "
    "(use these exact headers):\n\n"
    f"## {SECTION_URGENCY}\n"
    f"State one of: {' / '.join(URGENCY_LEVELS)}\n"
    "CRITICAL = Immediate threat to life, active military operation, confirmed major attack, "
    "leadership death/coup, nuclear incident, or mass-casualty event IN PROGRESS.\n"
    "HIGH = Significant escalation, credible threat of imminent conflict, major policy shift, "
    "large-scale protests, or confirmed high-profile assassination/arrest.\n"
    "NORMAL = Ongoing developments worth tracking — diplomatic moves, troop movements, "
    "rhetoric shifts, sanctions, or localized incidents without immediate escalation.\n"
    "LOW = Routine updates, background context, minor incidents, or restatements "
    "of known positions with no new developments.\n"
    "Then one line explaining why.\n\n"
    f"## {SECTION_SUMMARY}\n"
    "3-5 sentences. What is happening RIGHT NOW? What is the most important "
    "development? What should a policymaker know immediately?\n\n"
    f"## {SECTION_TRANSLATIONS}\n"
    "For each non-English message:\n"
    "- [channel] EN: <accurate English translation preserving nuance> | TOPIC: <topic>\n"
    "For English messages:\n"
    "- [channel] ORIG: <first 100 chars> | TOPIC: <topic>\n\n"
    "Use these topics: {topics_str}\n\n"
    f"## {SECTION_KEY_ACTORS}\n"
    "List people, organizations, or entities mentioned. One per line:\n"
    "- <Name> | <Role/Title> | <Context in these messages> | Sentiment: <positive/negative/neutral>\n\n"
    f"## {SECTION_TIMELINE}\n"
    "Reconstruct the chronological sequence of events referenced in these messages:\n"
    "- <HH:MM> <Event description>\n\n"
    f"## {SECTION_SOURCE_ANALYSIS}\n"
    "For each source channel that posted, rate its apparent stance:\n"
    f"- <channel_name> | Messages: <count> | Stance: <{'/'.join(STANCES)}> | Tone: <{'/'.join(TONES)}>\n\n"
    f"## {SECTION_RHETORIC}\n"
    "Note any changes in tone, new narratives emerging, propaganda patterns, "
    "or contradictions between sources:\n"
    "- <observation>\n\n"
    f"## {SECTION_MEDIA_CONTENT}\n"
    "For any messages with [PHOTO], [VIDEO], or [GIF], note what was shared:\n"
    "- [channel] <media_type>: <likely content based on caption/context>\n\n"
    f"## {SECTION_CONTRADICTIONS}\n"
    "Note where different channels report contradictory information:\n"
    "- <contradiction or notable cross-reference>\n\n"
    f"## {SECTION_TOPIC_DIVE}\n"
    "### {topics_str_newlined}\n"
    "For each topic, provide 2-3 sentences of analysis.\n"
)

# Inject caption_language_line from JSON into the template
_caption_language_line = _cfg.get("caption_language_line", "Some may be in languages other than English")
CAPTION_PROMPT_TEMPLATE = (
    "Translate each of the following {n_captions} media captions to English. "
    f"{_caption_language_line}. If already in English, keep as-is. "
    "Respond with ONLY the numbered translations, one per line, same numbering. "
    "Keep translations concise (1-2 sentences max). "
    "Preserve names, places, and political context.\n\n"
    "{numbered_captions}"
)


# ─── UI Labels ───────────────────────────────────────────────────────────────

PANEL_TITLE_FEED = "◈ LIVE FEED"
PANEL_TITLE_MEDIA = "◈ MEDIA WALL"
PANEL_TITLE_BRIEFING = "◈ INTELLIGENCE BRIEFING"
PANEL_TITLE_STATUS = "STATUS"
DISPLAY_LABEL_SUMMARY = "◈ EXECUTIVE SUMMARY"
DISPLAY_LABEL_TIMELINE = "◈ TIMELINE"
DISPLAY_LABEL_KEY_ACTORS = "◈ KEY ACTORS"
DISPLAY_LABEL_SOURCES = "◈ SOURCES"
DISPLAY_LABEL_RHETORIC = "◈ RHETORIC"
DISPLAY_LABEL_CONTRADICTIONS = "◈ CONTRADICTIONS"
DISPLAY_LABEL_TRANSLATIONS = "◈ TRANSLATIONS"
DISPLAY_LABEL_TOPIC_ANALYSIS = "◈ TOPIC ANALYSIS"
DISPLAY_LABEL_MEDIA_REFS = "◈ MEDIA REFS"


# ─── Status / Notification Messages ─────────────────────────────────────────

MSG_CONNECTING = "Connecting to Telegram..."
MSG_CONNECTED = "Connected! Monitoring {n} channels."
MSG_DISCONNECTED = "Disconnected."
MSG_NO_CREDENTIALS = "Error: TELEGRAM_API_ID and TELEGRAM_API_HASH must be set."
MSG_RUN_SETUP = "Run: python monitor.py --setup"
MSG_LOADING_HISTORY = "Loading recent messages..."
MSG_WAITING_MEDIA = "Waiting for media..."
MSG_COLLECTING = "Collecting messages for first intelligence briefing..."
MSG_ANALYSIS_TRIGGER = "Analysis triggers at {batch_size} messages or every {interval}s"
MSG_TRANSLATING = "Translating media captions..."
MSG_GENERATING_BRIEFING = "Generating initial briefing from {n} messages..."
MSG_NO_RECENT = "No recent messages found."
MSG_ANALYZING = "Analyzing {n} messages..."
MSG_NO_RESULT = "Analysis returned no result."
MSG_NO_BRIEFING = "No briefing to copy yet."
MSG_COPIED = "Briefing copied to clipboard."
MSG_NO_MEDIA = "No media to display yet."
MSG_NO_SUMMARY = "No summary available."


# ─── Display Constants ───────────────────────────────────────────────────────

# Max lines retained in each TUI RichLog panel before oldest are dropped
FEED_MAX_LINES = 150
MEDIA_MAX_LINES = 80
BRIEFING_MAX_LINES = 100
ANALYSIS_HISTORY_MAX = 30

# Character limits for text truncation in TUI panels
CHANNEL_NAME_TRUNCATE = 18
TEXT_TRUNCATE = 100
CAPTION_TRUNCATE = 120
BRIEFING_TEXT_TRUNCATE = 600
SUMMARY_TRUNCATE = 1000


# ─── File Paths & Session ────────────────────────────────────────────────────

MEDIA_DIR_PATH = str(_PROJECT_ROOT / "data" / "media")
SESSION_NAME = "telegram_monitor"
LOG_FILE = str(_PROJECT_ROOT / "monitor.log")

# ─── Clean up module namespace ──────────────────────────────────────────────

del _cfg, _config_path, _config_env, _caption_language_line, _analysis_intro
