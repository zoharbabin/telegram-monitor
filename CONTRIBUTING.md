# Contributing

Thanks for your interest in contributing to Telegram Monitor!

## Quick Start

```bash
git clone https://github.com/zoharbabin/telegram-monitor.git
cd telegram-monitor
pip install -e ".[dev]"
```

## Development Workflow

1. Create a branch from `main`
2. Make your changes
3. Run checks:

```bash
# Lint
ruff check telegram_monitor/ tests/

# Tests
TELEGRAM_MONITOR_CONFIG=tests/fixtures/test_config.json pytest tests/ -v
```

4. Open a pull request

## Adding a Config Profile

Config profiles live in `configs/`. Each JSON file is a self-contained monitoring profile. Required keys:

| Key | Type | Description |
|-----|------|-------------|
| `channels` | `dict[str, list]` | Channel usernames grouped by category |
| `topics` | `list[str]` | Intelligence topics for deep-dive analysis |
| `stances` | `list[str]` | Source stance labels |
| `tones` | `list[str]` | Tone classification labels |
| `stance_color_rules` | `list[dict]` | Keyword-to-color mapping for TUI |
| `analysis_prompt_intro` | `str` | Opening line for analysis prompt (must include `{n_messages}` and `{n_sources}`) |
| `analysis_system_prompt` | `str` | Claude system prompt for the analyst persona |
| `caption_system_prompt` | `str` | Claude system prompt for caption translation |
| `caption_language_line` | `str` | Language hint for the translation prompt |
| `app_title` | `str` | TUI title bar text |
| `summary_batch_size` | `int` | Messages before triggering analysis |
| `summary_interval_seconds` | `int` | Max seconds between analyses |

See existing configs for examples. The CI validates all configs on every PR.

## Code Style

- Python 3.10+ syntax
- Ruff for linting (config in `pyproject.toml`)
- No type stubs required, but type hints appreciated
- Keep changes focused — one feature or fix per PR
