"""Strict block parser for UTF-8 SRT and WebVTT text tracks."""

import html
import re
from pathlib import Path

from .models import TranscriptSegment


def _seconds(value: str, vtt: bool) -> float:
    pattern = (
        r"(?:(\d{2,}):)?([0-5]\d):([0-5]\d)\.(\d{3})"
        if vtt
        else r"(\d{2,}):([0-5]\d):([0-5]\d),(\d{3})"
    )
    match = re.fullmatch(pattern, value, re.ASCII)
    if not match:
        raise ValueError(f"Invalid timestamp {value!r}")
    h, m, s, ms = map(int, match.groups("0"))
    return h * 3600 + m * 60 + s + ms / 1000


def _clean(text: str) -> tuple[str, str | None]:
    """Remove inline markup. Return the text and the speaker if exactly one is named."""
    speakers = {s.strip() for s in re.findall(r"<v(?:\.[^\s>]*)?\s+([^>]+)>", text)}
    text = re.sub(r"</?[A-Za-z][^<>]*>|<[\d:.]+>|\{\\[^}]*\}", "", text)
    text = " ".join(html.unescape(text).split())
    speaker = html.unescape(speakers.pop()) if len(speakers) == 1 else None
    return text, speaker


def parse_transcript(
    path: str | Path, video_id: str, language: str | None = None
) -> list[TranscriptSegment]:
    path = Path(path)
    suffix = path.suffix.lower()
    if suffix not in {".srt", ".vtt"}:
        raise ValueError("Expected an .srt or .vtt file")
    vtt = suffix == ".vtt"
    raw = path.read_text(encoding="utf-8-sig").strip()
    if not raw:
        raise ValueError("Empty transcript")
    blocks = re.split(r"\n(?:[ \t]*\n)+", raw)
    if vtt:
        header = blocks.pop(0)
        if not re.match(r"WEBVTT(?:\s|$)", header) or "-->" in header:
            raise ValueError("Invalid WebVTT header or missing blank line")
    segments = []
    for block in blocks:
        lines = block.split("\n")
        if vtt and re.match(r"^(?:NOTE(?:\s|$)|(?:STYLE|REGION)$)", lines[0]):
            continue
        if "-->" not in lines[0] and (vtt or lines[0].strip().isdecimal()):
            lines.pop(0)
        if len(lines) < 2 or any("-->" in line for line in lines[1:]):
            raise ValueError(f"Invalid subtitle block: {block[:60]!r}")
        timing = lines[0].split()
        if len(timing) < 3 or timing[1] != "-->" or (not vtt and len(timing) != 3):
            raise ValueError(f"Invalid cue timing: {lines[0]!r}")
        start, end = _seconds(timing[0], vtt), _seconds(timing[2], vtt)
        text, speaker = _clean(" ".join(lines[1:]))
        if not text:
            continue
        segments.append(
            TranscriptSegment(
                video_id=video_id,
                segment_id=len(segments) + 1,
                start_time=start,
                end_time=end,
                text=text,
                language=language,
                speaker=speaker,
            )
        )
    if not segments:
        raise ValueError("Empty transcript")
    return segments
