from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import re
from typing import Protocol, Sequence

from annual_report_nlp_pipeline.errors import InputValidationError


@dataclass(frozen=True)
class Document:
    source: Path
    text: str


class UnsupportedDocumentError(InputValidationError):
    """Raised when a file cannot be handled by the extraction boundary."""


class DocumentExtractor(Protocol):
    supported_suffixes: frozenset[str]

    def extract(self, path: Path) -> str:
        """Extract raw text from a supported document path."""
        ...


class PlainTextExtractor:
    supported_suffixes = frozenset({".txt", ".md"})

    def extract(self, path: Path) -> str:
        return path.read_text(encoding="utf-8")


class PdfExtractor:
    supported_suffixes = frozenset({".pdf"})

    def extract(self, path: Path) -> str:
        try:
            from pypdf import PdfReader
        except ImportError as exc:
            raise UnsupportedDocumentError(
                "PDF extraction requires the optional dependency: pip install '.[pdf]'"
            ) from exc

        reader = PdfReader(str(path))
        pages = [(page.extract_text() or "") for page in reader.pages]
        return "\n\n".join(pages)


class DocumentReader:
    def __init__(self, extractors: Sequence[DocumentExtractor] | None = None) -> None:
        self._extractors = _index_extractors(extractors or (PlainTextExtractor(), PdfExtractor()))

    def read(self, path: str | Path) -> Document:
        source = Path(path).expanduser().resolve()
        if not source.is_file():
            raise InputValidationError(f"Document not found: {source}")

        suffix = source.suffix.lower()
        extractor = self._extractors.get(suffix)
        if extractor is None:
            raise UnsupportedDocumentError(f"Unsupported document type: {suffix or '<none>'}")

        normalized = normalize_text(extractor.extract(source))
        if not normalized:
            raise InputValidationError(f"Document is empty after text extraction: {source}")
        return Document(source=source, text=normalized)


def normalize_text(text: str) -> str:
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def _index_extractors(extractors: Sequence[DocumentExtractor]) -> dict[str, DocumentExtractor]:
    indexed: dict[str, DocumentExtractor] = {}
    for extractor in extractors:
        for suffix in extractor.supported_suffixes:
            normalized = suffix.lower()
            if normalized in indexed:
                raise ValueError(f"Duplicate extractor for suffix: {normalized}")
            indexed[normalized] = extractor
    return indexed


DEFAULT_READER = DocumentReader()


def read_document(path: str | Path) -> Document:
    return DEFAULT_READER.read(path)
