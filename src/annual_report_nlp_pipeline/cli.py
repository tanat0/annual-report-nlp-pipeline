from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys

from annual_report_nlp_pipeline.errors import PipelineError
from annual_report_nlp_pipeline.events import read_events, read_prices, run_event_study
from annual_report_nlp_pipeline.pipeline import analyze_report


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Annual report NLP research utilities.")
    subparsers = parser.add_subparsers(dest="command", required=True)

    analyze_parser = subparsers.add_parser("analyze-report", help="Analyze one report file.")
    analyze_parser.add_argument("path", type=Path)

    event_parser = subparsers.add_parser("event-study", help="Run event study on CSV inputs.")
    event_parser.add_argument("prices_csv", type=Path)
    event_parser.add_argument("events_csv", type=Path)

    args = parser.parse_args(argv)
    try:
        if args.command == "analyze-report":
            result = analyze_report(args.path)
            payload = {
                "source": str(result.source),
                "features": result.features,
                "sections": [
                    {
                        "title": item.section.title,
                        "word_count": item.section.word_count,
                        "polarity": item.sentiment.polarity,
                        "risk_density": item.sentiment.risk_density,
                    }
                    for item in result.sections
                ],
            }
            print(json.dumps(payload, ensure_ascii=False, indent=2))
            return 0

        if args.command == "event-study":
            results = run_event_study(read_prices(args.prices_csv), read_events(args.events_csv))
            payload = [
                {
                    "event_id": result.event_id,
                    "event_date": result.event_date.isoformat(),
                    "alpha": round(result.model.alpha, 8),
                    "beta": round(result.model.beta, 8),
                    "car": result.car,
                }
                for result in results
            ]
            print(json.dumps(payload, ensure_ascii=False, indent=2))
            return 0
    except PipelineError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1

    parser.error(f"Unknown command: {args.command}")
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
