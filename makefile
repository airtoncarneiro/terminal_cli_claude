.PHONY: install dev-install test lint format clean run setup help

help:
	@echo "LLM Terminal Agent - Makefile Commands"
	@echo ""
	@echo "  make setup         - Complete setup (install Ollama, dependencies, etc)"
	@echo "  make install       - Install package"
	@echo "  make dev-install   - Install package with dev dependencies"
	@echo "  make test          - Run tests"
	@echo "  make lint          - Run linters"
	@echo "  make format        - Format code"
	@echo "  make clean         - Clean build artifacts"
	@echo "  make run TASK='...'- Run agent with task"

setup:
	@echo "Running complete setup..."
	@bash setup.sh

install:
	pip install -e .

dev-install:
	pip install -e ".[dev]"

test:
	pytest tests/ -v --cov=llm_terminal_agent --cov-report=html --cov-report=term

lint:
	@echo "Running ruff..."
	ruff check src/
	@echo "Running mypy..."
	mypy src/

format:
	@echo "Formatting with black..."
	black src/ tests/
	@echo "Auto-fixing with ruff..."
	ruff check src/ tests/ --fix

clean:
	@echo "Cleaning build artifacts..."
	rm -rf build/
	rm -rf dist/
	rm -rf *.egg-info
	rm -rf .pytest_cache/
	rm -rf .mypy_cache/
	rm -rf htmlcov/
	rm -rf .coverage
	find . -type d -name __pycache__ -exec rm -rf {} +
	find . -type f -name "*.pyc" -delete

run:
ifndef TASK
	@echo "Usage: make run TASK='your task here'"
	@exit 1
endif
	llm-agent run "$(TASK)"

# Quick test commands
test-simple:
	llm-agent run "list files in current directory"

test-docker:
	llm-agent run "check if docker is installed"

check-health:
	llm-agent check

list-models:
	llm-agent models
