.PHONY: registry registry-check test lint format format-check typecheck all

# RUN wraps every command; PYTHON is the interpreter. Defaults run through uv for
# local dev. In an environment without uv (e.g. the Prow test image, where deps are
# pip-installed), call e.g. `make all RUN= PYTHON=python3.12`.
RUN ?= uv run --extra dev
PYTHON ?= python

# Compile the YAML registry into the descriptor every publication carries (OCPCRT-1031).
registry:
	$(RUN) $(PYTHON) -m scripts.registry

registry-check:
	$(RUN) $(PYTHON) -m scripts.registry --check

# Tools are invoked as `python -m <tool>` so they work without the console scripts
# being on PATH (e.g. in the Prow test image).
test:
	$(RUN) $(PYTHON) -m pytest

lint:
	$(RUN) $(PYTHON) -m ruff check .

format:
	$(RUN) $(PYTHON) -m ruff format .

format-check:
	$(RUN) $(PYTHON) -m ruff format --check .

typecheck:
	$(RUN) $(PYTHON) -m mypy

all: lint format-check typecheck test registry-check
