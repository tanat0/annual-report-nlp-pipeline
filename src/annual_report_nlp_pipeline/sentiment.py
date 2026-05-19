from __future__ import annotations

from dataclasses import dataclass
import re
from typing import Protocol


_TOKEN_RE = re.compile(r"[A-Za-zА-Яа-яЁё]+", re.UNICODE)

POSITIVE_TERMS = frozenset(
    {
        "growth",
        "profit",
        "improved",
        "increase",
        "stable",
        "strong",
        "efficiency",
        "sustainable",
        "record",
        "positive",
        "рост",
        "прибыль",
        "улучшение",
        "увеличение",
        "стабильный",
        "сильный",
        "эффективность",
        "устойчивый",
        "рекордный",
        "позитивный",
    }
)

NEGATIVE_TERMS = frozenset(
    {
        "risk",
        "loss",
        "decline",
        "decrease",
        "weak",
        "uncertain",
        "pressure",
        "impairment",
        "negative",
        "риск",
        "убыток",
        "снижение",
        "падение",
        "слабый",
        "неопределенность",
        "давление",
        "обесценение",
        "негативный",
    }
)

RISK_TERMS = frozenset(
    {
        "risk",
        "uncertainty",
        "litigation",
        "sanctions",
        "volatility",
        "debt",
        "liquidity",
        "риск",
        "неопределенность",
        "санкции",
        "волатильность",
        "долг",
        "ликвидность",
    }
)


@dataclass(frozen=True)
class SentimentScore:
    positive: int
    negative: int
    total_terms: int
    risk_terms: int

    @property
    def polarity(self) -> float:
        if self.total_terms == 0:
            return 0.0
        return (self.positive - self.negative) / self.total_terms

    @property
    def risk_density(self) -> float:
        if self.total_terms == 0:
            return 0.0
        return self.risk_terms / self.total_terms


class SentimentAnalyzer(Protocol):
    def score(self, text: str) -> SentimentScore:
        """Return sentiment features for a text fragment."""
        ...


class LexiconSentimentAnalyzer:
    def __init__(
        self,
        positive_terms: frozenset[str] = POSITIVE_TERMS,
        negative_terms: frozenset[str] = NEGATIVE_TERMS,
        risk_terms: frozenset[str] = RISK_TERMS,
    ) -> None:
        self._positive_terms = positive_terms
        self._negative_terms = negative_terms
        self._risk_terms = risk_terms

    def score(self, text: str) -> SentimentScore:
        tokens = [token.lower() for token in _TOKEN_RE.findall(text)]
        positive = sum(token in self._positive_terms for token in tokens)
        negative = sum(token in self._negative_terms for token in tokens)
        risk = sum(token in self._risk_terms for token in tokens)
        return SentimentScore(
            positive=positive,
            negative=negative,
            total_terms=len(tokens),
            risk_terms=risk,
        )
