from pathlib import Path
import tempfile
import unittest

from annual_report_nlp_pipeline.errors import InputValidationError
from annual_report_nlp_pipeline.events import (
    PricePoint,
    calculate_returns,
    estimate_market_model,
    read_events,
    read_prices,
    run_event_study,
)


ROOT = Path(__file__).resolve().parents[1]


class EventStudyTests(unittest.TestCase):
    def test_market_model_estimation(self) -> None:
        prices = read_prices(ROOT / "sample_data" / "prices.csv")
        returns = calculate_returns(prices)
        model = estimate_market_model(returns[:10])

        self.assertEqual(model.observations, 10)
        self.assertIsInstance(model.alpha, float)
        self.assertIsInstance(model.beta, float)

    def test_run_event_study_returns_car_windows(self) -> None:
        prices = read_prices(ROOT / "sample_data" / "prices.csv")
        events = read_events(ROOT / "sample_data" / "events.csv")
        results = run_event_study(prices, events)

        self.assertEqual(len(results), 1)
        self.assertIn("CAR_1d", results[0].car)
        self.assertIn("CAR_3d", results[0].car)
        self.assertIn("CAR_5d", results[0].car)

    def test_read_prices_rejects_missing_headers(self) -> None:
        path = _write_temp_csv("date,stock_close\n2025-01-01,100\n")

        with self.assertRaisesRegex(InputValidationError, "market_close"):
            read_prices(path)

    def test_read_prices_rejects_non_positive_prices(self) -> None:
        path = _write_temp_csv("date,stock_close,market_close\n2025-01-01,0,200\n")

        with self.assertRaisesRegex(InputValidationError, "positive finite"):
            read_prices(path)

    def test_read_events_rejects_invalid_date(self) -> None:
        path = _write_temp_csv("event_id,event_date\nreport,bad-date\n")

        with self.assertRaisesRegex(InputValidationError, "YYYY-MM-DD"):
            read_events(path)

    def test_estimate_market_model_rejects_zero_market_variance(self) -> None:
        rows = [
            (_date("2025-01-01"), 0.01, 0.02),
            (_date("2025-01-02"), 0.02, 0.02),
            (_date("2025-01-03"), 0.03, 0.02),
        ]

        with self.assertRaisesRegex(InputValidationError, "variance is zero"):
            estimate_market_model(rows)

    def test_run_event_study_skips_events_outside_available_range(self) -> None:
        prices = read_prices(ROOT / "sample_data" / "prices.csv")
        results = run_event_study(prices, [("outside", _date("2030-01-01"))])

        self.assertEqual(results, [])

    def test_calculate_returns_requires_two_prices(self) -> None:
        with self.assertRaisesRegex(InputValidationError, "At least two"):
            calculate_returns([PricePoint(_date("2025-01-01"), 100, 200)])


def _write_temp_csv(content: str) -> Path:
    file = tempfile.NamedTemporaryFile("w", suffix=".csv", delete=False, encoding="utf-8")
    with file:
        file.write(content)
    return Path(file.name)


def _date(raw: str):
    from datetime import datetime

    return datetime.strptime(raw, "%Y-%m-%d").date()


if __name__ == "__main__":
    unittest.main()
