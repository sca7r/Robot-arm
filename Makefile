.PHONY: install dev run test lint format clean

install:
	pip install -e .

dev:
	pip install -e ".[dev]"

run:
	python -m robot_arm

test:
	pytest -q

lint:
	ruff check .

format:
	ruff format .

clean:
	rm -rf build dist *.egg-info .pytest_cache .ruff_cache
	find . -type d -name __pycache__ -exec rm -rf {} +
