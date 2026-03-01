"""
Claude-powered message analyzer.
Uses Claude Agent SDK to translate, categorize, and summarize Telegram messages.
Produces rich structured analysis with sentiment, urgency, source mapping, and key actors.
"""

import asyncio
import logging
import re
from dataclasses import dataclass, field
from datetime import datetime, timezone

from claude_agent_sdk import AssistantMessage, ClaudeAgentOptions, TextBlock, query

from telegram_monitor.config import (
    ANALYSIS_HISTORY_MAX,
    ANALYSIS_PROMPT_TEMPLATE,
    ANALYSIS_SYSTEM_PROMPT,
    CAPTION_PROMPT_TEMPLATE,
    CAPTION_SYSTEM_PROMPT,
    MSG_NO_SUMMARY,
    SECTION_ALIASES,
    SECTION_CONTRADICTIONS,
    SECTION_KEY_ACTORS,
    SECTION_MEDIA_CONTENT,
    SECTION_RHETORIC,
    SECTION_SOURCE_ANALYSIS,
    SECTION_SUMMARY,
    SECTION_TIMELINE,
    SECTION_TOPIC_DIVE,
    SECTION_TRANSLATIONS,
    SECTION_URGENCY,
    URGENCY_DEFAULT,
    URGENCY_LEVELS,
)

logger = logging.getLogger(__name__)


@dataclass
class AnalysisResult:
    timestamp: datetime
    raw_text: str                                  # full Claude response
    translations: list[dict] = field(default_factory=list)
    summary: str = ""
    topic_summaries: dict[str, str] = field(default_factory=dict)
    # Rich analysis fields
    urgency: str = URGENCY_DEFAULT                   # CRITICAL / HIGH / NORMAL / LOW
    urgency_reason: str = ""
    key_actors: list[dict] = field(default_factory=list)     # [{name, role, sentiment}]
    source_breakdown: dict[str, int] = field(default_factory=dict)  # channel -> msg count
    sentiment_map: dict[str, str] = field(default_factory=dict)     # channel -> sentiment
    timeline: list[dict] = field(default_factory=list)       # [{time, event}]
    rhetoric_shifts: list[str] = field(default_factory=list)
    media_mentions: list[dict] = field(default_factory=list) # [{channel, type, description}]
    contradictions: list[str] = field(default_factory=list)
    msg_count: int = 0


class MessageAnalyzer:
    """Uses Claude to translate and summarize batches of Telegram messages."""

    def __init__(self, topics: list[str]):
        self.topics = topics
        self._history: list[AnalysisResult] = []
        self._lock = asyncio.Lock()
        self._total_analyzed = 0

    async def analyze_batch(self, messages: list) -> AnalysisResult | None:
        """Translate and summarize a batch of messages using Claude."""
        if not messages:
            return None

        # Build source breakdown
        source_counts = {}
        for m in messages:
            source_counts[m.channel_name] = source_counts.get(m.channel_name, 0) + 1

        # Format messages for Claude
        msg_lines = []
        for m in messages:
            media_tag = ""
            if m.has_media and m.media_type:
                media_tag = f" [{m.media_type.upper()}"
                if m.media_size_kb:
                    media_tag += f" {m.media_size_kb}KB"
                media_tag += "]"
            msg_lines.append(
                f"[{m.timestamp.strftime('%H:%M:%S')}] [{m.channel_name}]{media_tag}: {m.text}"
            )
        msg_block = "\n".join(msg_lines)

        topics_str = ", ".join(self.topics)

        prompt = ANALYSIS_PROMPT_TEMPLATE.format(
            n_messages=len(messages),
            n_sources=len(source_counts),
            msg_block=msg_block,
            topics_str=topics_str,
            topics_str_newlined=topics_str.replace(", ", "\n### "),
        )

        async with self._lock:
            try:
                response_text = await self._call_claude(prompt)
                if not response_text:
                    return None

                logger.info(f"[analyze_batch] parsing response ({len(response_text)} chars)...")
                result = self._parse_response(response_text, messages, source_counts)
                logger.info("[analyze_batch] parsing done")
                self._history.append(result)
                self._total_analyzed += len(messages)
                if len(self._history) > ANALYSIS_HISTORY_MAX:
                    self._history = self._history[-ANALYSIS_HISTORY_MAX:]
                return result

            except Exception as e:
                logger.error(f"Analysis failed: {e}")
                return None

    async def _call_claude(self, prompt: str) -> str | None:
        """Call Claude via the Agent SDK."""
        full_response = []
        logger.info(f"[_call_claude] sending prompt ({len(prompt)} chars)")

        try:
            async for message in query(
                prompt=prompt,
                options=ClaudeAgentOptions(
                    max_turns=1,
                    model="sonnet",
                    system_prompt=ANALYSIS_SYSTEM_PROMPT,
                ),
            ):
                if isinstance(message, AssistantMessage):
                    for block in message.content:
                        if isinstance(block, TextBlock):
                            full_response.append(block.text)

        except Exception as e:
            logger.error(f"Claude SDK error: {e}")
            return None

        result = "\n".join(full_response) if full_response else None
        logger.info(f"[_call_claude] response: {len(result) if result else 0} chars")
        return result

    @staticmethod
    def _get_section(sections: dict, canonical: str, default: str = "") -> str:
        """Look up a section by canonical key, falling back to SECTION_ALIASES."""
        if canonical in sections:
            return sections[canonical]
        for alias, target in SECTION_ALIASES.items():
            if target == canonical and alias in sections:
                return sections[alias]
        return default

    def _parse_response(self, text: str, messages: list, source_counts: dict) -> AnalysisResult:
        """Parse Claude's structured response into an AnalysisResult."""
        result = AnalysisResult(
            timestamp=datetime.now(timezone.utc),
            raw_text=text,
            source_breakdown=source_counts,
            msg_count=len(messages),
        )

        sections = self._split_sections(text)

        # Urgency
        urgency_text = self._get_section(sections, SECTION_URGENCY)
        urgency_words = urgency_text.upper().split()
        for level in URGENCY_LEVELS:
            if level in urgency_words:
                result.urgency = level
                lines = urgency_text.strip().split("\n")
                result.urgency_reason = lines[-1].strip() if len(lines) > 1 else ""
                break

        # Executive summary
        result.summary = self._get_section(sections, SECTION_SUMMARY, MSG_NO_SUMMARY).strip()

        # Translations
        trans_text = self._get_section(sections, SECTION_TRANSLATIONS)
        for line in trans_text.split("\n"):
            line = line.strip()
            if line.startswith("- "):
                result.translations.append({"raw": line[2:]})

        # Key actors
        actors_text = self._get_section(sections, SECTION_KEY_ACTORS)
        for line in actors_text.split("\n"):
            line = line.strip()
            if line.startswith("- ") and "|" in line:
                parts = [p.strip() for p in line[2:].split("|")]
                actor = {"name": parts[0]}
                if len(parts) > 1:
                    actor["role"] = parts[1]
                if len(parts) > 2:
                    actor["context"] = parts[2]
                if len(parts) > 3:
                    actor["sentiment"] = parts[3].replace("Sentiment:", "").strip()
                result.key_actors.append(actor)

        # Timeline
        timeline_text = self._get_section(sections, SECTION_TIMELINE)
        for line in timeline_text.split("\n"):
            line = line.strip()
            if line.startswith("- "):
                content = line[2:]
                time_match = re.match(r"(\d{1,2}:\d{2})\s+(.*)", content)
                if time_match:
                    result.timeline.append({"time": time_match.group(1), "event": time_match.group(2)})
                else:
                    result.timeline.append({"time": "", "event": content})

        # Source analysis -> sentiment map
        source_text = self._get_section(sections, SECTION_SOURCE_ANALYSIS)
        for line in source_text.split("\n"):
            line = line.strip()
            if line.startswith("- ") and "|" in line:
                parts = [p.strip() for p in line[2:].split("|")]
                if parts:
                    ch_name = parts[0]
                    stance = ""
                    tone = ""
                    for p in parts[1:]:
                        if p.startswith("Stance:"):
                            stance = p.replace("Stance:", "").strip()
                        elif p.startswith("Tone:"):
                            tone = p.replace("Tone:", "").strip()
                    result.sentiment_map[ch_name] = f"{stance} ({tone})" if tone else stance

        # Rhetoric shifts
        rhetoric_text = self._get_section(sections, SECTION_RHETORIC)
        for line in rhetoric_text.split("\n"):
            line = line.strip()
            if line.startswith("- "):
                result.rhetoric_shifts.append(line[2:])

        # Media content
        media_text = self._get_section(sections, SECTION_MEDIA_CONTENT)
        for line in media_text.split("\n"):
            line = line.strip()
            if line.startswith("- "):
                result.media_mentions.append({"raw": line[2:]})

        # Contradictions
        contra_text = self._get_section(sections, SECTION_CONTRADICTIONS)
        for line in contra_text.split("\n"):
            line = line.strip()
            if line.startswith("- "):
                result.contradictions.append(line[2:])

        # Topic deep dives
        topic_text = self._get_section(sections, SECTION_TOPIC_DIVE)
        current_topic = None
        topic_lines = []
        for line in topic_text.split("\n"):
            stripped = line.strip()
            if stripped.startswith("### "):
                if current_topic and topic_lines:
                    result.topic_summaries[current_topic] = " ".join(topic_lines).strip()
                current_topic = stripped[4:].strip()
                topic_lines = []
            elif stripped and current_topic:
                topic_lines.append(stripped)
        if current_topic and topic_lines:
            result.topic_summaries[current_topic] = " ".join(topic_lines).strip()

        return result

    def _split_sections(self, text: str) -> dict[str, str]:
        """Split response text by ## headers into a dict.

        Claude's response uses '## HEADER' markdown sections that map 1:1
        to the SECTION_* constants defined in config.py and the prompt template."""
        sections = {}
        current_key = None
        current_lines = []

        for line in text.split("\n"):
            if line.strip().startswith("## "):
                if current_key is not None:
                    sections[current_key] = "\n".join(current_lines)
                current_key = line.strip()[3:].strip()
                current_lines = []
            else:
                current_lines.append(line)

        if current_key is not None:
            sections[current_key] = "\n".join(current_lines)

        return sections

    async def translate_captions(self, captions: list[str]) -> list[str]:
        """Translate a batch of media captions to English.
        Returns a list of translated strings, same order as input.
        Non-English captions are translated; English ones pass through."""
        if not captions:
            return []

        logger.info(f"[translate_captions] translating {len(captions)} captions")
        numbered = "\n".join(f"{i+1}. {c}" for i, c in enumerate(captions))
        prompt = CAPTION_PROMPT_TEMPLATE.format(
            n_captions=len(captions),
            numbered_captions=numbered,
        )

        try:
            full_response = []
            async for message in query(
                prompt=prompt,
                options=ClaudeAgentOptions(
                    max_turns=1,
                    model="haiku",
                    system_prompt=CAPTION_SYSTEM_PROMPT,
                ),
            ):
                if isinstance(message, AssistantMessage):
                    for block in message.content:
                        if isinstance(block, TextBlock):
                            full_response.append(block.text)

            response = "\n".join(full_response)
            logger.info(f"[translate_captions] got response ({len(response)} chars)")

            # Parse numbered lines back (e.g. "1. translation" or "1) translation")
            translations = [""] * len(captions)
            for line in response.split("\n"):
                line = line.strip()
                if not line:
                    continue
                m = re.match(r"^(\d+)[.)]\s*(.*)", line)
                if m:
                    idx = int(m.group(1)) - 1
                    if 0 <= idx < len(captions):
                        translations[idx] = m.group(2).strip()

            # Fall back to original for any that didn't parse
            for i in range(len(captions)):
                if not translations[i]:
                    translations[i] = captions[i]

            logger.info(f"[translate_captions] parsed {sum(1 for t in translations if t)} translations")
            return translations

        except Exception as e:
            logger.error(f"Caption translation failed: {e}")
            return list(captions)

    @property
    def latest(self) -> AnalysisResult | None:
        return self._history[-1] if self._history else None

    @property
    def history(self) -> list[AnalysisResult]:
        return list(self._history)

    @property
    def total_analyzed(self) -> int:
        return self._total_analyzed
