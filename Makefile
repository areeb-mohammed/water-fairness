ifeq ($(OS),Windows_NT)
PYTHON ?= py -3.11
VENV_PYTHON := .venv/Scripts/python.exe
else
PYTHON ?= python3.11
VENV_PYTHON := .venv/bin/python
endif

.PHONY: setup check bench demo demo-check profiles results

setup:
	$(PYTHON) -m venv --upgrade-deps .venv
	$(VENV_PYTHON) -m pip install -e ".[dev]"

check:
	$(VENV_PYTHON) -m ruff check .
	$(VENV_PYTHON) -m mypy
	$(VENV_PYTHON) -m pytest

bench:
	$(VENV_PYTHON) -m scripts.bench

demo:
	$(VENV_PYTHON) -m scripts.demo

demo-check:
	$(VENV_PYTHON) -m scripts.demo --check

profiles:
	$(PYTHON) -m scripts.install_profiles

results:
	$(VENV_PYTHON) -m scripts.results
