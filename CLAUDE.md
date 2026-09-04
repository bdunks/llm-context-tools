# CLAUDE.md

Guidance for Claude Code when working in this repository. For what the tool
does, CLI usage, and config format, see `README.md`.

## Project conventions

This is a personal, private project. Don't bump `__version__` / `pyproject.toml`,
add changelog entries, or worry about breaking changes and backward
compatibility — just make the change.

## Running it

```bash
python -m llm_context my_project/              # or `python main.py ...`
python -m py_compile llm_context/*.py main.py   # quick sanity check
python -m pytest tests/ -q                      # smoke tests
```

## Architecture

`llm_context/` is a small package; `main.py` and `python -m llm_context` are
thin shims into `cli.py`. Modules import in this order (leaf → root, no
cycles) — keep new imports pointing the same direction:

`patterns` → `config` → `errors` → `markdown` → `fs` → `walk` → `structure`
→ `code` → `document` → `cli`

Loggers are `logging.getLogger(__name__)` throughout; `cli._setup_logging()`
is the only `logging.basicConfig` call site — don't add another.

## Config priority

Highest to lowest: CLI flags > config file > defaults, resolved in
`cli.resolve_config()`.
