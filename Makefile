# Define the virtual environment directory
VENV = .venv
UV = uv

.PHONY: all sync clean test lint format format-check typecheck precommit-install

$(VENV):
	$(UV) venv $(VENV)

sync: $(VENV)
	$(UV) sync

precommit-install: sync
	$(UV) run pre-commit install

lint:
	$(UV) run ruff check .

format:
	$(UV) run isort .
	$(UV) run black .

format-check:
	$(UV) run isort . --check
	$(UV) run black . --check

typecheck:
	$(UV) run mypy

test: lint format-check typecheck
	COVERAGE_PROCESS_START=pyproject.toml $(UV) run pytest

clean:
	rm -rf $(VENV)
