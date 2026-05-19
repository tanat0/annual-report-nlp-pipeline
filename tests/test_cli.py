from io import StringIO
from pathlib import Path
import contextlib
import tempfile
import unittest

from annual_report_nlp_pipeline.cli import main


ROOT = Path(__file__).resolve().parents[1]


class CliTests(unittest.TestCase):
    def test_analyze_report_success(self) -> None:
        stdout = StringIO()

        with contextlib.redirect_stdout(stdout):
            status = main(["analyze-report", str(ROOT / "sample_data" / "sample_report.txt")])

        self.assertEqual(status, 0)
        self.assertIn('"features"', stdout.getvalue())

    def test_event_study_success(self) -> None:
        stdout = StringIO()

        with contextlib.redirect_stdout(stdout):
            status = main(
                [
                    "event-study",
                    str(ROOT / "sample_data" / "prices.csv"),
                    str(ROOT / "sample_data" / "events.csv"),
                ]
            )

        self.assertEqual(status, 0)
        self.assertIn('"CAR_1d"', stdout.getvalue())

    def test_expected_user_error_has_no_traceback(self) -> None:
        bad_prices = _write_temp_csv("date,stock_close\n2025-01-01,100\n")
        stderr = StringIO()

        with contextlib.redirect_stderr(stderr):
            status = main(["event-study", str(bad_prices), str(ROOT / "sample_data" / "events.csv")])

        self.assertEqual(status, 1)
        self.assertIn("error:", stderr.getvalue())
        self.assertNotIn("Traceback", stderr.getvalue())


def _write_temp_csv(content: str) -> Path:
    file = tempfile.NamedTemporaryFile("w", suffix=".csv", delete=False, encoding="utf-8")
    with file:
        file.write(content)
    return Path(file.name)
