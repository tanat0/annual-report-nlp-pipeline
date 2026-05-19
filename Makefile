.PHONY: test smoke compile

test:
	PYTHONPATH=src python3 -m unittest discover -s tests

smoke:
	PYTHONPATH=src python3 -m annual_report_nlp_pipeline.cli analyze-report sample_data/sample_report.txt
	PYTHONPATH=src python3 -m annual_report_nlp_pipeline.cli event-study sample_data/prices.csv sample_data/events.csv

compile:
	PYTHONPYCACHEPREFIX=/tmp/annual-report-nlp-pipeline-pycache PYTHONPATH=src python3 -m compileall -q src tests
