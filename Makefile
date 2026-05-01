.PHONY: setup fetch smoke analyse docs docs-check test lint typecheck clean help

PY := uv run python

help:
	@echo "Targets:"
	@echo "  setup      : create venv and install dependencies via uv"
	@echo "  fetch      : print Hansard transcript retrieval instructions"
	@echo "  smoke      : run the full end to end smoke test"
	@echo "  analyse    : recompute analysis on the latest runs/ output (no API calls)"
	@echo "  docs       : regenerate docs/methods.md and docs/glossary.md from code"
	@echo "  docs-check : fail if docs are out of date with code"
	@echo "  test       : run pytest"
	@echo "  lint       : run ruff"
	@echo "  typecheck  : run mypy"
	@echo "  clean      : remove caches"

setup:
	uv sync --extra dev

fetch:
	$(PY) scripts/fetch_smoke_transcript.py

smoke:
	$(PY) scripts/run_smoke_test.py

analyse:
	$(PY) scripts/run_smoke_test.py --analysis-only

docs:
	$(PY) scripts/generate_docs.py

docs-check:
	$(PY) scripts/generate_docs.py --check

test:
	uv run pytest

lint:
	uv run ruff check src scripts tests
	uv run ruff format --check src scripts tests

typecheck:
	uv run mypy src

clean:
	rm -rf .pytest_cache .mypy_cache .ruff_cache
	find . -type d -name __pycache__ -prune -exec rm -rf {} +
