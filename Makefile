SHELL := /bin/bash

PYTHON ?= python

red := \033[31m
green := \033[32m
gray := \033[90m
reset := \033[0m

.PHONY: help
help:
	@echo "Alarm Clock CLI"
	@echo ""
	@echo "Targets:"
	@echo "  make run        Start the interactive alarm clock"
	@echo "  make test       Run the unit test suite"
	@echo "  make build      Build package artifacts"
	@echo "  make clean      Remove generated files"
	@echo "  make precommit  Run checks before committing"
	@echo "  make commit     Create a conventional commit interactively"
	@echo ""
	@echo "Commit shortcuts:"
	@echo "  make commit TYPE=feat SCOPE=cli MSG='add interactive alarm commands'"
	@echo "  make do-commit STAGE=N TYPE=docs MSG='document usage'"

.PHONY: run
run:
	$(PYTHON) -m alarm_clock

.PHONY: test
test:
	$(PYTHON) -m unittest discover -s tests

.PHONY: build
build:
	$(PYTHON) -m venv .venv-build
	. .venv-build/bin/activate && python -m pip install --upgrade pip build
	. .venv-build/bin/activate && python -m build

.PHONY: clean
clean:
	rm -rf build dist *.egg-info .venv-build
	find . -type d -name __pycache__ -prune -exec rm -rf {} +
	find . -type f \( -name '*.pyc' -o -name '*.pyo' \) -delete

.PHONY: precommit
precommit:
	$(PYTHON) -m unittest
	$(PYTHON) -m unittest discover -s tests
	$(PYTHON) -m compileall -q alarm_clock tests

.PHONY: commit
commit: do-commit

.PHONY: do-commit
do-commit:
	@set -euo pipefail; \
	if ! git rev-parse --git-dir >/dev/null 2>&1; then echo -e "$(red)Not a git repo$(reset)"; exit 1; fi; \
	if [ -z "$${STAGE:-}" ]; then read -p "Stage all changes now? [Y/n] " STAGE; STAGE=$${STAGE:-Y}; fi; \
	case "$$STAGE" in y|Y|yes|YES) git add -A;; *) echo "Skipping auto-stage."; esac; \
	TYPES="feat fix chore docs refactor perf test build ci revert hotfix"; \
	if [ -z "$${TYPE:-}" ]; then \
	  echo "Select commit type:"; i=1; for t in $$TYPES; do echo "  $$i) $$t"; i=$$((i+1)); done; \
	  read -p "Choose number: " N; TYPE=$$(echo $$TYPES | awk -v n=$$N '{split($$0,a," "); print a[n]}'); \
	fi; \
	if [ -z "$$TYPE" ]; then echo -e "$(red)Commit type required$(reset)"; exit 1; fi; \
	if [ -z "$${SCOPE:-}" ]; then read -p "Optional scope (e.g., core/sdk/docs): " SCOPE || true; fi; \
	if [ -z "$${MSG:-}" ]; then while true; do read -p "Short description (<=72 chars): " MSG; [ -n "$$MSG" ] && break; done; fi; \
	if [ -z "$${BODY:-}" ]; then read -p "Body (optional): " BODY || true; fi; \
	if [ -z "$${BREAKING:-}" ]; then \
	  read -p "Breaking change? [y/N]: " BR || true; \
	  BR=$${BR:-N}; \
	  if [[ "$$BR" =~ ^(y|Y)$$ ]]; then \
	    read -p "Describe breaking change: " BREAKING || true; \
	  else \
	    BREAKING=""; \
	  fi; \
	fi; \
	if [ -z "$${FOOTER:-}" ]; then read -p "Footer (e.g., Closes #123): " FOOTER || true; fi; \
	: "$${SCOPE:=}"; \
	: "$${MSG:=}"; \
	: "$${BODY:=}"; \
	: "$${BREAKING:=}"; \
	: "$${FOOTER:=}"; \
	HEADER="$$TYPE"; [ -n "$$SCOPE" ] && HEADER="$$HEADER($$SCOPE)"; [ -n "$$BREAKING" ] && HEADER="$$HEADER!"; HEADER="$$HEADER: $$MSG"; \
	MSGFILE=$$(mktemp); echo "$$HEADER" > $$MSGFILE; \
	[ -n "$$BODY" ] && { echo; echo "$$BODY"; } >> $$MSGFILE; \
	[ -n "$$BREAKING" ] && { echo; echo "BREAKING CHANGE: $$BREAKING"; } >> $$MSGFILE; \
	[ -n "$$FOOTER" ] && { echo; echo "$$FOOTER"; } >> $$MSGFILE; \
	echo -e "\n$(gray)--- Commit message preview ---$(reset)\n$$(cat $$MSGFILE)\n$(gray)-----------------------------$(reset)\n"; \
	if command -v commitlint >/dev/null 2>&1; then \
	  if ! commitlint -x @commitlint/config-conventional -f $$MSGFILE; then \
	    read -p "commitlint failed. Proceed anyway? [y/N] " CONT; CONT=$${CONT:-N}; \
	    if [[ ! "$$CONT" =~ ^(y|Y)$$ ]]; then rm -f $$MSGFILE; exit 1; fi; \
	  fi; \
	fi; \
	if git commit -F $$MSGFILE; then echo -e "$(green)✓ Commit created$(reset)"; else echo -e "$(red)✗ Commit failed$(reset)"; fi; \
	rm -f $$MSGFILE
