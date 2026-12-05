.PHONY: clean clean-test clean-pyc clean-build docs help
.DEFAULT_GOAL := help
# the Python versions of test-all
PYTHON_VERSIONS = 3.11 3.12 3.13 3.14

define BROWSER_PYSCRIPT
import os, webbrowser, sys

from urllib.request import pathname2url

webbrowser.open("file://" + pathname2url(os.path.abspath(sys.argv[1])))
endef
export BROWSER_PYSCRIPT

define PRINT_HELP_PYSCRIPT
import re, sys

for line in sys.stdin:
	match = re.match(r'^([a-zA-Z_-]+):.*?## (.*)$$', line)
	if match:
		target, help = match.groups()
		print("%-20s %s" % (target, help))
endef
export PRINT_HELP_PYSCRIPT

BROWSER := uv run --no-project python -c "$$BROWSER_PYSCRIPT"

help:
	@uv run --no-project python -c "$$PRINT_HELP_PYSCRIPT" < $(MAKEFILE_LIST)

clean: clean-build clean-pyc clean-test ## remove all build, test, coverage and Python artifacts

clean-build: ## remove build artifacts
	rm -fr build/
	rm -fr site/
	rm -fr dist/
	rm -fr .eggs/
	find . -name '*.egg-info' -exec rm -fr {} +
	find . -name '*.egg' -exec rm -f {} +

clean-pyc: ## remove Python file artifacts
	find . -name '*.pyc' -exec rm -f {} +
	find . -name '*.pyo' -exec rm -f {} +
	find . -name '*~' -exec rm -f {} +
	find . -name '__pycache__' -exec rm -fr {} +

clean-test: ## remove test and coverage artifacts
	rm -f .coverage coverage.xml
	rm -fr htmlcov/
	rm -fr .pytest_cache

install-dev: ## create the development environment (.venv) with uv
	uv sync --extra dev

lint: ## check style with ruff
	uv run ruff check spade_pubsub tests examples
	uv run ruff format --check spade_pubsub tests examples

format: ## format code with ruff
	uv run ruff format spade_pubsub tests examples

test: ## run tests quickly with the default Python (they start their own XMPP server)
	uv run pytest

test-all: ## run tests on every Python version, in temporary environments
	@for version in $(PYTHON_VERSIONS); do \
		echo "== Python $$version"; \
		uv run --isolated --python $$version --extra dev pytest -q || exit 1; \
	done

coverage: ## check code coverage quickly with the default Python
	uv run coverage run --source spade_pubsub -m pytest
	uv run coverage report -m
	uv run coverage html
	$(BROWSER) htmlcov/index.html

docs: ## build the documentation (MkDocs, strict: a warning fails) into site/
	uv run --extra docs mkdocs build --strict

servedocs: ## serve the documentation at http://127.0.0.1:8000, rebuilding it on changes
	uv run --extra docs mkdocs serve

dist: clean ## builds source and wheel package
	uv build
	ls -l dist

install: clean ## install the package to the active Python's site-packages
	uv pip install .
