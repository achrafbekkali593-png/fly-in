PYTHON = python3
MAP    ?= map.txt
MYPY   = --warn-return-any --warn-unused-ignores \
          --ignore-missing-imports --disallow-untyped-defs \
          --check-untyped-defs

.PHONY: install run debug clean lint lint-strict

install:
	$(PYTHON) -m pip install flake8 mypy

run:
	$(PYTHON) main.py $(MAP)

debug:
	$(PYTHON) -m pdb main.py $(MAP)

clean:
	rm -rf __pycache__ .mypy_cache .pytest_cache
	find . -name '*.pyc' -delete

lint:
	flake8 .
	mypy . $(MYPY)

lint-strict:
	flake8 .
	mypy . --strict