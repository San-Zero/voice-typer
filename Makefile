.PHONY: format check test build

format:
	uv run ruff format src/

check:
	uv run pyrefly check src/ --summarize-errors
	uv run ruff check src/

test:
	uv run pytest

build:
	uv run pyinstaller voice_typer.spec --noconfirm