ifeq ($(OS),Windows_NT)
PYTHON ?= py -3.11
VENV_PYTHON := .venv/Scripts/python.exe
else
PYTHON ?= python3.11
VENV_PYTHON := .venv/bin/python
endif

.PHONY: setup check bench demo

setup:
	$(PYTHON) -m venv --upgrade-deps .venv
	$(VENV_PYTHON) -m pip install -e ".[dev]"

check:
	$(VENV_PYTHON) -m ruff check .
	$(VENV_PYTHON) -m mypy
	$(VENV_PYTHON) -m pytest

bench:
	@echo Benchmark pending.

demo:
	@echo Demo pending.
