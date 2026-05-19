from __future__ import annotations

from dataclasses import dataclass
import re


_NUMBERED_HEADING_RE = re.compile(r"^\s*(?:\d+(?:\.\d+)*\.?\s+)(?P<title>\S.{2,120})$")
_ALL_CAPS_HEADING_RE = re.compile(r"^\s*(?P<title>[A-ZА-ЯЁ][A-ZА-ЯЁ0-9 ,:&()/.-]{4,120})\s*$")


@dataclass(frozen=True)
class Section:
    title: str
    text: str

    @property
    def word_count(self) -> int:
        return len(re.findall(r"\w+", self.text, flags=re.UNICODE))


def split_sections(text: str) -> list[Section]:
    lines = text.splitlines()
    sections: list[Section] = []
    current_title = "Document"
    current_lines: list[str] = []

    for line in lines:
        heading = detect_heading(line)
        if heading:
            _append_section(sections, current_title, current_lines)
            current_title = heading
            current_lines = []
            continue
        current_lines.append(line)

    _append_section(sections, current_title, current_lines)
    return sections or [Section(title="Document", text=text.strip())]


def detect_heading(line: str) -> str | None:
    stripped = line.strip()
    if not stripped:
        return None

    numbered = _NUMBERED_HEADING_RE.match(stripped)
    if numbered:
        return numbered.group("title").strip(" .")

    caps = _ALL_CAPS_HEADING_RE.match(stripped)
    if caps and len(stripped.split()) <= 8:
        return caps.group("title").title()

    return None


def _append_section(sections: list[Section], title: str, lines: list[str]) -> None:
    text = "\n".join(lines).strip()
    if text:
        sections.append(Section(title=title, text=text))
