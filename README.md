# Annual Report NLP Pipeline

[![Tests](https://github.com/tanat0/annual-report-nlp-pipeline/actions/workflows/tests.yml/badge.svg)](https://github.com/tanat0/annual-report-nlp-pipeline/actions/workflows/tests.yml)
[![Python](https://img.shields.io/badge/Python-3.10%2B-blue.svg)](https://www.python.org/)
[![License](https://img.shields.io/badge/license-source--available-orange.svg)](LICENSE)

Reproducible research pipeline for analyzing annual reports and connecting
report-level language features with market reaction metrics.

This repository contains the reusable research code behind a 2025 thesis project.
It excludes raw annual reports, copyrighted PDFs, model checkpoints, proprietary
datasets, and generated thesis materials.

## Repository Scope

This repository is a sanitized public release of a larger private research
workspace.

The original workspace included raw annual reports, intermediate datasets, OCR
experiments, model checkpoints, notebooks, and thesis-specific materials. These
parts are intentionally excluded for copyright, reproducibility, and
maintainability reasons.

The public version focuses on the reusable engineering core: document parsing
structure, feature extraction, transparent baseline methods, and reproducible
pipeline components.

The commit history of this repository starts from the cleaned public release and
does not reflect the full private research iteration history.

## License And Citation

This is source-available research software, not a permissive open-source release.
Use is allowed for personal, academic, educational, and non-commercial research
purposes with attribution. Commercial use requires prior written permission.

If you use this repository in a public project, article, thesis, benchmark, or
presentation, cite Nikita Novikov's 2025 work using [CITATION.cff](CITATION.cff)
and keep the license notice intact.

## Architecture

```text
annual report text/PDF
        |
        v
 extraction adapters     txt/md baseline, optional pypdf PDF adapter
        |
        v
 segmentation            numbered/all-caps heading heuristics
        |
        v
 sentiment boundary      transparent RU/EN lexicon baseline
        |
        v
 report features         section count, word count, polarity, risk density

prices.csv + events.csv
        |
        v
 event study             returns, market model, abnormal returns, CAR windows
```

## What It Does

- Reads annual report text from `.txt`, `.md`, or optionally `.pdf`.
- Splits reports into sections using simple heading heuristics.
- Computes transparent sentiment and risk/opportunity features with a lexicon model.
- Builds report-level feature summaries.
- Computes market-model abnormal returns and CAR windows for event studies.
- Runs fully offline on synthetic sample data.

## Methodology

See [docs/methodology.md](docs/methodology.md) for the baseline methodology,
limitations, and extension points. The current implementation uses transparent
heuristics instead of hidden model checkpoints, so the project remains
reproducible without private data or large ML artifacts.

## Quick Start

Run from the repository root:

```bash
python -m annual_report_nlp_pipeline.cli analyze-report sample_data/sample_report.txt
python -m annual_report_nlp_pipeline.cli event-study sample_data/prices.csv sample_data/events.csv
python -m unittest discover -s tests
```

Expected `analyze-report` output shape:

```json
{
  "features": {
    "section_count": 3,
    "word_count": 60,
    "avg_polarity": 0.068254,
    "avg_risk_density": 0.096909
  },
  "sections": [
    {"title": "Management Discussion", "word_count": 20}
  ]
}
```

Expected `event-study` output shape:

```json
[
  {
    "event_id": "sample-report-2025",
    "event_date": "2025-01-20",
    "car": {"CAR_1d": 0.00329845, "CAR_3d": -0.00309837, "CAR_5d": -0.01365752}
  }
]
```

For editable package usage:

```bash
python -m venv .venv
.venv/bin/python -m pip install -e ".[dev]"
.venv/bin/annual-report-nlp analyze-report sample_data/sample_report.txt
```

For PDF extraction:

```bash
.venv/bin/python -m pip install -e ".[pdf]"
.venv/bin/annual-report-nlp analyze-report path/to/report.pdf
```

## Repository Layout

```text
src/annual_report_nlp_pipeline/
  extraction.py      document reader and extraction adapters
  segmentation.py    section detection and normalization
  sentiment.py       sentiment analyzer protocol and lexicon baseline
  events.py          market model, abnormal returns, CAR windows
  pipeline.py        report-level orchestration
  cli.py             command-line interface
sample_data/
  sample_report.txt  synthetic report excerpt
  prices.csv         synthetic stock/market prices
  events.csv         synthetic event dates
tests/
  test_*.py          dependency-light unit tests
```

## Input Contracts

- `analyze-report` accepts `.txt`, `.md`, and `.pdf` when installed with `.[pdf]`.
- `event-study` prices CSV requires `date`, `stock_close`, `market_close`.
- `event-study` events CSV requires `event_id`, `event_date`.
- Dates must use `YYYY-MM-DD`; prices must be positive finite numbers.
- Expected user errors are printed as concise CLI messages without Python tracebacks.

## Security And Data Policy

- The repository tracks source code, documentation, tests, and small synthetic
  sample data.
- Raw reports, private datasets, model checkpoints, `.env` files, and generated
  output directories are excluded from version control.
- Sample data is synthetic and should not be treated as empirical evidence.

## Limitations

- The lexicon sentiment model is an interpretable baseline, not a replacement for
  validated domain-specific transformer models.
- Section segmentation is heuristic and expects reasonably structured reports.
- Event-study date alignment is simple: non-trading-day handling and exchange
  calendars are planned extension points.
- This repo does not include OCR, raw annual reports, trained adapters, or thesis
  datasets.

## Roadmap

- Optional OCR adapter for scanned reports.
- Optional transformer sentiment adapter with explicit model provenance.
- CLI command for batch report processing.
- Export notebook-friendly CSV feature tables.
- More robust event date alignment for non-trading days.
