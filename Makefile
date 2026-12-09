.PHONY: install test pipeline pipeline-live lint

install:
	pip install -r requirements.txt

test:
	pytest tests/ -v

pipeline:
	PYTHONPATH=src python3 -m amazon_earphones.pipeline --source sample

pipeline-live:
	PYTHONPATH=src python3 -m amazon_earphones.pipeline --source live

sample-data:
	python3 scripts/generate_sample_data.py
