# ==============================================================================
#  NIVA · Makefile · one command per job. Owner: @Aashish (Part 4), used by all.
#  Windows: run these inside WSL or Git Bash (make is not in plain PowerShell).
# ==============================================================================
PY      ?= python3
VENV    ?= .venv
BIN     := $(VENV)/bin
export PYTHONPATH := $(CURDIR)
export NIVA_LLM   ?= fake

.PHONY: help install check system-test cli run web clean-data

help:            ## list commands
	@grep -E '^[a-z-]+:.*##' $(MAKEFILE_LIST) | awk -F':.*## ' '{printf "  make %-12s %s\n", $$1, $$2}'

install:         ## create .venv and install Python deps (+ web deps if npm exists)
	$(PY) -m venv $(VENV)
	$(BIN)/pip install -U pip
	$(BIN)/pip install -r requirements.txt
	@command -v npm >/dev/null && (cd src/interface/web && npm install) || echo "npm not found: skipping web"

check:           ## enforce module boundaries + byte-compile everything
	$(BIN)/python scripts/check_boundaries.py
	$(BIN)/python -m compileall -q src scripts

system-test:     ## THE gate: run all stages end to end (see scripts/system_test.py)
	$(BIN)/python scripts/system_test.py

cli:             ## talk to Niva in the terminal (LANG=hi or LANG=kn for other languages)
	$(BIN)/python -m src.interface.text_cli --lang $(or $(LANG_CODE),en)

run:             ## start the API on :8000 (dashboard WebSocket + voice signalling)
	$(BIN)/uvicorn src.interface.api:create_app --factory --reload --port 8000

web:             ## start the Next.js app on :3000
	cd src/interface/web && npm run dev

clean-data:      ## delete local journeys + mock hospital DB (never do this on the demo laptop mid-demo)
	rm -rf data/*.wal data/*.sqlite3*
