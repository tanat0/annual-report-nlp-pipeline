from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Protocol

from annual_report_nlp_pipeline.extraction import DEFAULT_READER, Document
from annual_report_nlp_pipeline.segmentation import Section, split_sections
from annual_report_nlp_pipeline.sentiment import (
    LexiconSentimentAnalyzer,
    SentimentAnalyzer,
    SentimentScore,
)


class ReportReader(Protocol):
    def read(self, path: str | Path) -> Document:
        """Read and normalize a report document."""
        ...


@dataclass(frozen=True)
class SectionAnalysis:
    section: Section
    sentiment: SentimentScore


@dataclass(frozen=True)
class ReportAnalysis:
    source: Path
    sections: list[SectionAnalysis]

    @property
    def features(self) -> dict[str, float | int]:
        section_count = len(self.sections)
        word_count = sum(item.section.word_count for item in self.sections)
        if not self.sections:
            return {
                "section_count": 0,
                "word_count": 0,
                "avg_polarity": 0.0,
                "avg_risk_density": 0.0,
            }

        return {
            "section_count": section_count,
            "word_count": word_count,
            "avg_polarity": round(
                sum(item.sentiment.polarity for item in self.sections) / section_count,
                6,
            ),
            "avg_risk_density": round(
                sum(item.sentiment.risk_density for item in self.sections) / section_count,
                6,
            ),
        }


def analyze_report(
    path: str | Path,
    analyzer: SentimentAnalyzer | None = None,
    reader: ReportReader | None = None,
) -> ReportAnalysis:
    analyzer = analyzer or LexiconSentimentAnalyzer()
    document = (reader or DEFAULT_READER).read(path)
    sections = [
        SectionAnalysis(section=section, sentiment=analyzer.score(section.text))
        for section in split_sections(document.text)
    ]
    return ReportAnalysis(source=document.source, sections=sections)
