# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

LLM Context Export Tools - Python utilities for exporting project context (directory
structures and code files) to markdown format optimized for LLM consumption. Standard
library only (no runtime dependencies).

**Version 2.0** uses pattern-based filtering with glob and regex support, replacing the
earlier file-extension approach.

See `README.md` for CLI usage, flags, configuration format, and presets. This file
covers only what is useful when editing the code.

## Running it

```bash
python -m llm_context --preset python my_project/   # or `python main.py ...`
pip install -e .            # then: llm-context --preset python my_project/
python -m py_compile llm_context/*.py main.py       # quick sanity check
```

## Architecture

Everything is in the `llm_context/` package. `main.py` (repo root) and
`python -m llm_context` are thin shims into `llm_context/cli.py`.

Dependency order (leaf → root), which is also the acyclic import order:

- **`patterns.py`** - `Pattern` dataclass + `matches_glob()` / `matches_regex()` /
  `matches_any()`. No internal imports.
- **`config.py`** - `ExportConfig` dataclass, `ConfigManager` (JSON file discovery +
  `LLM_CONTEXT_*` env vars), and a module-level `load_config()` wrapper.
- **`presets.py`** - `PRESET_CONFIGS` catalog, `merge_presets()`, `parse_preset_chain()`.
- **`errors.py`** - `ContextExportError`.
- **`markdown.py`** - `create_markdown_header()`, `get_language_from_extension()`,
  `format_file_size()`.
- **`fs.py`** - `safe_read_file()`, `safe_write_output()`, `validate_paths()`.
- **`walk.py`** - `walk_project()` unified traversal + `should_include_path()` /
  `should_exclude_path()` / `is_hidden_file_or_dir()` / `filter_hidden_items()`.
  Imports `patterns` and `config` at top level (no cycle: `config` imports only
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
2. Preset (`--preset`) - short-circuits file/env loading entirely
3. Config file (`-c/--config`, else auto-discovered `.llm-context-config.json`)
4. Environment variables (`LLM_CONTEXT_*`)
5. Defaults

## Key data flow

1. `cli.resolve_config()` merges all sources into one `ExportConfig`.
2. `ExportConfig` holds `include_patterns` / `exclude_patterns` (`List[Pattern]`).
3. `walk.walk_project(path, config)` yields paths that pass filtering, in this order:
   hidden check → exclude patterns → include patterns → default-exclude when
   include patterns exist but none match.
4. Pattern matching is delegated to `patterns.py` (glob via `PurePath.match`, regex via
   `re.search` on the posix relative path).
5. `structure.generate_tree()` and `code.render_code()` format the filtered paths;
   `document.build_context()` stitches the sections together.

## v1 config compatibility

`ExportConfig.from_dict` still converts legacy `file_extensions` / `ignore_patterns`
keys to `include_patterns` / `exclude_patterns` on load, emitting a warning. There is
no separate migration script.
