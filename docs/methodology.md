# Methodology

This repository implements a small, reproducible baseline for annual report
analysis. It is designed to be auditable and runnable without private datasets,
OCR artifacts, or model checkpoints.

## Report Processing

1. **Extraction** uses a small adapter boundary. `.txt` and `.md` are handled by
   the baseline plain-text adapter. PDF extraction is optional and isolated behind
   the `.[pdf]` dependency.
2. **Segmentation** detects numbered headings (`1. Risk Factors`) and short
   all-caps headings (`RISK FACTORS`). If no headings are found, the report is
   treated as a single `Document` section.
3. **Feature aggregation** computes section count, word count, average polarity,
   and average risk density.

## Sentiment Baseline

The baseline sentiment model is a transparent RU/EN lexicon:

- positive term count
- negative term count
- total token count
- risk term count
- polarity: `(positive - negative) / total_terms`
- risk density: `risk_terms / total_terms`

This baseline is deliberately simple. It provides deterministic measurements
through the same sentiment boundary that future FinBERT-style classifiers can
implement.

## Event Study

The event-study module expects synthetic or user-provided CSV files:

- prices: `date`, `stock_close`, `market_close`
- events: `event_id`, `event_date`

It calculates daily stock and market returns, estimates a market model on the
estimation window, then calculates abnormal returns and cumulative abnormal
returns for `CAR_1d`, `CAR_3d`, and `CAR_5d`.

## Extension Points

- **Scanned PDF OCR adapter**: add an extractor that receives a file path and
  returns text, while keeping OCR binaries and generated artifacts out of the
  baseline install.
- **Transformer sentiment adapter**: implement the sentiment scoring boundary with
  explicit model provenance and no committed checkpoints.
- **Batch processing/export adapter**: run the existing report analysis over a
  directory or manifest and write feature tables for notebooks or statistical
  software.

## Limitations

- No exchange calendar is bundled; event windows are based on available rows.
- The baseline skips events that do not have enough estimation or event-window
  observations.
- OCR and transformer sentiment are out of scope for the lightweight baseline
  runtime.
- The sample data is synthetic and should not be used as empirical evidence.
