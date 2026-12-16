PYTHON		:= python3
VENV		:= .venv
PY			:= $(VENV)/bin/python
PIP			:= $(VENV)/bin/pip
MAIN		:= main.py
MAP			?= maps/easy/01_linear_path.txt
ARGS		?=
MYPY_FLAGS	:= --warn-return-any --warn-unused-ignores \
			   --ignore-missing-imports --disallow-untyped-defs \
			   --check-untyped-defs

.PHONY: all install run visual debug test bench lint lint-strict clean fclean re

all: install

install:
	$(PYTHON) -m venv $(VENV)
	$(PIP) install --upgrade pip
	$(PIP) install -e ".[dev]"

run:
	$(PY) $(MAIN) $(MAP) $(ARGS)

visual:
	$(PY) $(MAIN) $(MAP) --visual $(ARGS)

debug:
	$(PY) -m pdb $(MAIN) $(MAP) $(ARGS)

test:
	$(PY) -m pytest

bench:
	$(PY) -m pytest tests/test_benchmarks.py -v --durations=0

lint:
	$(PY) -m flake8 .
	$(PY) -m mypy . $(MYPY_FLAGS)

lint-strict:
	$(PY) -m flake8 .
	$(PY) -m mypy . --strict

clean:
	find . -type d -name "__pycache__" -not -path "./$(VENV)/*" -prune -exec rm -rf {} +
	rm -rf .mypy_cache .pytest_cache build dist *.egg-info

fclean: clean
	rm -rf $(VENV)

re: fclean install
