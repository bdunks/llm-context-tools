# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

LLM Context Export Tools - Python utilities for exporting project context (directory
structures and code files) to markdown format optimized for LLM consumption. Standard
library only (no runtime dependencies).

This is a personal, private project. Version numbers do not matter -- don't bump
`__version__` / `pyproject.toml`, add changelog entries, or worry about breaking
changes and backward compatibility. Just make the change.

**Version 2.0** uses pattern-based filtering with glob and regex support, replacing the
earlier file-extension approach. A run is normally driven by a
`.llm-context-config.json` file (think `prettier`); CLI flags are one-off overrides.
There are no environment variables and no named presets.

See `README.md` for CLI usage, flags, and configuration format. This file
covers only what is useful when editing the code.

## Running it

```bash
python -m llm_context my_project/                   # or `python main.py ...`
pip install -e .            # then: llm-context my_project/
python -m py_compile llm_context/*.py main.py       # quick sanity check
python -m pytest tests/ -q                          # smoke tests
```

## Architecture

Everything is in the `llm_context/` package. `main.py` (repo root) and
`python -m llm_context` are thin shims into `llm_context/cli.py`.

Dependency order (leaf → root), which is also the acyclic import order:

- **`patterns.py`** - `Pattern` dataclass + `matches_glob()` / `matches_regex()` /
  `matches_any()`. No internal imports.
- **`config.py`** - `ExportConfig` dataclass, `ConfigManager` (JSON file discovery
  + merge), and a module-level `load_config()` wrapper.
- **`errors.py`** - `ContextExportError`.
- **`markdown.py`** - `create_markdown_header()`, `get_language_from_extension()`,
  `format_file_size()`.
- **`fs.py`** - `safe_read_file()`, `safe_write_output()`, `validate_paths()`.
- **`walk.py`** - `walk_project()` unified traversal + `should_include_path()` /
  `should_exclude_path()` / `is_hidden_file_or_dir()` / `filter_hidden_items()` /
  `is_probably_text_file()`, plus the module-level `DEFAULT_EXCLUDE_PATTERNS`
  (dependency/build/cache dirs, always applied on top of config). Imports
  `patterns` and `config` at top level (no cycle: `config` imports only
  `patterns`).
- **`structure.py`** - `generate_tree()` generator (directory-structure section).
- **`code.py`** - `render_code()` (code-files section).
- **`document.py`** - `build_context()` assembles the whole document; the library
  entry point. Also `get_relative_paths()`.
- **`cli.py`** - argparse + `main()` + `resolve_config()` + private `_setup_logging()`
  (the only `logging.basicConfig` call site).

Loggers are `logging.getLogger(__name__)` throughout; nothing configures logging at
import time.

## Configuration priority (highest → lowest)

1. Command-line arguments (`--include`, `--exclude`, `--max-size`, ...)
2. Config file (`-c/--config`, else auto-discovered `.llm-context-config.json`)
3. Defaults

`walk.DEFAULT_EXCLUDE_PATTERNS` and the binary-file sniff sit outside this
priority stack - they always apply and cannot be overridden from config or CLI.

## Key data flow

1. `cli.resolve_config()` loads the config file, then applies CLI overrides, into one `ExportConfig`.
2. `ExportConfig` holds `include_patterns` / `exclude_patterns` (`List[Pattern]`).
3. `walk.walk_project(path, config)` yields paths that pass filtering, in this order:
   hidden check → `DEFAULT_EXCLUDE_PATTERNS` → config `exclude_patterns` →
   `include_patterns` (files excluded when patterns exist but none match) →
   `is_probably_text_file()` (files with a NUL byte in the first 8 KB are dropped).
4. Pattern matching is delegated to `patterns.py` (glob via `PurePath.match`, regex via
   `re.search` on the posix relative path).
5. `structure.generate_tree()` and `code.render_code()` format the filtered paths;
   `document.build_context()` stitches the sections together.

## v1 config compatibility

`ExportConfig.from_dict` still converts legacy `file_extensions` / `ignore_patterns`
keys to `include_patterns` / `exclude_patterns` on load, emitting a warning. There is
no separate migration script.
