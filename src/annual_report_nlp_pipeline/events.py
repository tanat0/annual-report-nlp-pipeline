from __future__ import annotations

import csv
from dataclasses import dataclass
from datetime import date, datetime
import math
from pathlib import Path
from statistics import fmean

from annual_report_nlp_pipeline.errors import InputValidationError


PRICE_COLUMNS = frozenset({"date", "stock_close", "market_close"})
EVENT_COLUMNS = frozenset({"event_id", "event_date"})

@dataclass(frozen=True)
class PricePoint:
    date: date
    stock_close: float
    market_close: float


@dataclass(frozen=True)
class MarketModel:
    alpha: float
    beta: float
    observations: int


@dataclass(frozen=True)
class EventStudyResult:
    event_id: str
    event_date: date
    model: MarketModel
    abnormal_returns: list[float]
    car: dict[str, float]


def read_prices(path: str | Path) -> list[PricePoint]:
    source = _existing_file(path)
    with source.open(newline="", encoding="utf-8") as file:
        rows = csv.DictReader(file)
        _validate_columns(rows.fieldnames, PRICE_COLUMNS, source)
        prices = [
            PricePoint(
                date=_parse_date(row["date"], source),
                stock_close=_parse_positive_float(row["stock_close"], "stock_close", source),
                market_close=_parse_positive_float(row["market_close"], "market_close", source),
            )
            for row in rows
        ]
    if not prices:
        raise InputValidationError(f"Price CSV contains no rows: {source}")
    return prices


def read_events(path: str | Path) -> list[tuple[str, date]]:
    source = _existing_file(path)
    with source.open(newline="", encoding="utf-8") as file:
        rows = csv.DictReader(file)
        _validate_columns(rows.fieldnames, EVENT_COLUMNS, source)
        events = [
            (_parse_event_id(row["event_id"], source), _parse_date(row["event_date"], source))
            for row in rows
        ]
    if not events:
        raise InputValidationError(f"Events CSV contains no rows: {source}")
    return events


def calculate_returns(prices: list[PricePoint]) -> list[tuple[date, float, float]]:
    ordered = sorted(prices, key=lambda item: item.date)
    if len(ordered) < 2:
        raise InputValidationError("At least two price rows are required to calculate returns")

    returns: list[tuple[date, float, float]] = []
    for previous, current in zip(ordered, ordered[1:]):
        returns.append(
            (
                current.date,
                current.stock_close / previous.stock_close - 1.0,
                current.market_close / previous.market_close - 1.0,
            )
        )
    return returns


def estimate_market_model(rows: list[tuple[date, float, float]]) -> MarketModel:
    if len(rows) < 3:
        raise InputValidationError("At least three return observations are required")

    stock_returns = [row[1] for row in rows]
    market_returns = [row[2] for row in rows]
    market_mean = fmean(market_returns)
    stock_mean = fmean(stock_returns)
    variance = sum((value - market_mean) ** 2 for value in market_returns)
    if variance == 0:
        raise InputValidationError("Market return variance is zero")

    covariance = sum(
        (market - market_mean) * (stock - stock_mean)
        for stock, market in zip(stock_returns, market_returns)
    )
    beta = covariance / variance
    alpha = stock_mean - beta * market_mean
    return MarketModel(alpha=alpha, beta=beta, observations=len(rows))


def run_event_study(
    prices: list[PricePoint],
    events: list[tuple[str, date]],
    estimation_days: int = 20,
    event_days: int = 5,
) -> list[EventStudyResult]:
    if estimation_days < 3:
        raise InputValidationError("estimation_days must be at least 3")
    if event_days < 1:
        raise InputValidationError("event_days must be at least 1")

    returns = calculate_returns(prices)
    results: list[EventStudyResult] = []

    for event_id, event_date in events:
        before_event = [row for row in returns if row[0] < event_date]
        event_window = [row for row in returns if row[0] >= event_date][:event_days]
        estimation_window = before_event[-estimation_days:]
        if len(estimation_window) < 3 or not event_window:
            continue

        model = estimate_market_model(estimation_window)
        abnormal = [stock - (model.alpha + model.beta * market) for _, stock, market in event_window]
        results.append(
            EventStudyResult(
                event_id=event_id,
                event_date=event_date,
                model=model,
                abnormal_returns=abnormal,
                car={
                    "CAR_1d": round(sum(abnormal[:1]), 8),
                    "CAR_3d": round(sum(abnormal[:3]), 8),
                    "CAR_5d": round(sum(abnormal[:5]), 8),
                },
            )
        )

    return results


def _existing_file(path: str | Path) -> Path:
    source = Path(path).expanduser().resolve()
    if not source.is_file():
        raise InputValidationError(f"CSV file not found: {source}")
    return source


def _validate_columns(
    actual_columns: list[str] | None,
    required_columns: frozenset[str],
    source: Path,
) -> None:
    actual = set(actual_columns or [])
    missing = sorted(required_columns - actual)
    if missing:
        raise InputValidationError(
            f"{source} is missing required column(s): {', '.join(missing)}"
        )


def _parse_date(raw: str, source: Path) -> date:
    try:
        return datetime.strptime(raw, "%Y-%m-%d").date()
    except ValueError as exc:
        raise InputValidationError(
            f"Invalid date {raw!r} in {source}; expected YYYY-MM-DD"
        ) from exc


def _parse_positive_float(raw: str, column: str, source: Path) -> float:
    try:
        value = float(raw)
    except ValueError as exc:
        raise InputValidationError(f"Invalid numeric value {raw!r} in {source}:{column}") from exc

    if not math.isfinite(value) or value <= 0:
        raise InputValidationError(f"{source}:{column} must be a positive finite number")
    return value


def _parse_event_id(raw: str, source: Path) -> str:
    event_id = raw.strip()
    if not event_id:
        raise InputValidationError(f"{source}:event_id must not be empty")
    return event_id
