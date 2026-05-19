import builtins
from pathlib import Path
import tempfile
import unittest

from annual_report_nlp_pipeline.errors import InputValidationError
from annual_report_nlp_pipeline.extraction import (
    Document,
    DocumentReader,
    PdfExtractor,
    UnsupportedDocumentError,
    read_document,
)
from annual_report_nlp_pipeline.pipeline import analyze_report
from annual_report_nlp_pipeline.segmentation import detect_heading, split_sections
from annual_report_nlp_pipeline.sentiment import LexiconSentimentAnalyzer, SentimentScore


ROOT = Path(__file__).resolve().parents[1]


class PipelineTests(unittest.TestCase):
    def test_split_sections_detects_numbered_headings(self) -> None:
        sections = split_sections("1. Intro\nGood growth.\n\n2. Risks\nLiquidity risk.")
        self.assertEqual([section.title for section in sections], ["Intro", "Risks"])

    def test_split_sections_detects_all_caps_headings(self) -> None:
        sections = split_sections("RISK FACTORS\nLiquidity risk and sanctions exposure.")
        self.assertEqual(sections[0].title, "Risk Factors")

    def test_split_sections_without_headings_returns_document_section(self) -> None:
        sections = split_sections("Plain report text with no explicit headings.")
        self.assertEqual(len(sections), 1)
        self.assertEqual(sections[0].title, "Document")

    def test_split_sections_empty_text_preserves_empty_document_section(self) -> None:
        sections = split_sections("")
        self.assertEqual(sections[0].title, "Document")
        self.assertEqual(sections[0].word_count, 0)

    def test_detect_heading_ignores_long_regular_sentences(self) -> None:
        self.assertIsNone(detect_heading("This is a normal sentence about operations."))

    def test_analyze_report_returns_features(self) -> None:
        result = analyze_report(ROOT / "sample_data" / "sample_report.txt")

        self.assertGreaterEqual(result.features["section_count"], 3)
        self.assertGreater(result.features["word_count"], 20)
        self.assertIn("avg_polarity", result.features)
        self.assertIn("avg_risk_density", result.features)

    def test_sentiment_scores_positive_negative_and_risk_terms(self) -> None:
        analyzer = LexiconSentimentAnalyzer()

        positive = analyzer.score("growth profit stable")
        negative = analyzer.score("risk loss weak")
        mixed_ru_en = analyzer.score("рост profit риск volatility")

        self.assertGreater(positive.polarity, 0)
        self.assertLess(negative.polarity, 0)
        self.assertGreater(mixed_ru_en.risk_density, 0)

    def test_sentiment_empty_text_is_neutral(self) -> None:
        score = LexiconSentimentAnalyzer().score("")

        self.assertEqual(score.polarity, 0.0)
        self.assertEqual(score.risk_density, 0.0)

    def test_read_document_rejects_empty_text(self) -> None:
        path = _write_temp_file("", suffix=".txt")

        with self.assertRaisesRegex(InputValidationError, "empty"):
            read_document(path)

    def test_read_document_rejects_unsupported_extension(self) -> None:
        path = _write_temp_file("content", suffix=".docx")

        with self.assertRaises(UnsupportedDocumentError):
            read_document(path)

    def test_document_reader_reads_markdown(self) -> None:
        path = _write_temp_file("# Report\n\nStrong growth.", suffix=".md")

        document = DocumentReader().read(path)

        self.assertEqual(document.source, path.resolve())
        self.assertIn("Strong growth", document.text)

    def test_pdf_extractor_reports_missing_optional_dependency(self) -> None:
        path = _write_temp_file("%PDF synthetic placeholder", suffix=".pdf")
        original_import = builtins.__import__

        def import_without_pypdf(name: str, *args: object, **kwargs: object) -> object:
            if name == "pypdf":
                raise ImportError("pypdf intentionally hidden for test")
            return original_import(name, *args, **kwargs)

        try:
            builtins.__import__ = import_without_pypdf
            with self.assertRaisesRegex(UnsupportedDocumentError, r"\.\[pdf\]"):
                PdfExtractor().extract(path)
        finally:
            builtins.__import__ = original_import

    def test_analyze_report_accepts_injected_reader_and_analyzer(self) -> None:
        reader = StaticReader("1. Summary\nNeutral text.")
        analyzer = StaticAnalyzer()

        result = analyze_report("ignored.txt", reader=reader, analyzer=analyzer)

        self.assertEqual(result.source, Path("memory-report.txt"))
        self.assertEqual(result.features["section_count"], 1)
        self.assertEqual(result.sections[0].sentiment.positive, 2)


class StaticReader:
    def __init__(self, text: str) -> None:
        self._text = text

    def read(self, path: str | Path) -> Document:
        return Document(source=Path("memory-report.txt"), text=self._text)


class StaticAnalyzer:
    def score(self, text: str) -> SentimentScore:
        return SentimentScore(positive=2, negative=1, total_terms=4, risk_terms=1)


def _write_temp_file(content: str, suffix: str) -> Path:
    file = tempfile.NamedTemporaryFile("w", suffix=suffix, delete=False, encoding="utf-8")
    with file:
        file.write(content)
    return Path(file.name)


if __name__ == "__main__":
    unittest.main()
