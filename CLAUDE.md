# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

LLM Context Export Tools - Python utilities for exporting project context (directory structures and code files) to markdown format optimized for LLM consumption. Uses only Python standard library (no dependencies).

**Version 2.0** introduces pattern-based filtering with glob and regex support, replacing the previous file extension-based approach.

## Common Commands

```bash
# Export with preset (most common usage)
python llm_export.py --preset python my_project/

# Export only directory structure
python llm_export.py --structure-only my_project/

# Export only code files with pattern matching
python llm_export.py --code-only --include "**/*.py" --include "**/*.pyx" my_project/

# Exclude test files using regex
python llm_export.py --include "**/*.py" --exclude-regex ".*_test\.py$" src/

# Chain multiple presets
python llm_export.py --preset "python+docs" my_project/

# List available presets
python llm_export.py --list-presets

# Save to file
python llm_export.py --preset python -o output.md src/

# Migrate v1 config to v2
python migrate_config.py old-config.json -o new-config.json
```

## Architecture (v2.0)

The tool follows a modular pipeline architecture with pattern-based filtering:

- **`patterns.py`**: Pattern matching infrastructure. Defines `Pattern` class supporting both glob and regex patterns. Provides `matches_glob()`, `matches_regex()`, and `matches_any()` functions for filtering.
- **`config.py`**: Configuration management via `ExportConfig` dataclass. Uses `include_patterns` and `exclude_patterns` (List[Pattern]) instead of v1's `file_extensions`/`ignore_patterns`. Handles JSON config files, environment variables (`LLM_EXPORT_INCLUDE`, `LLM_EXPORT_EXCLUDE`), and preset configurations. Presets defined in `PRESET_CONFIGS` dict. Supports preset chaining via `merge_presets()`.
- **`utils.py`**: Core shared utilities including `walk_project()` for unified directory traversal with pattern-based filtering. New helper functions: `should_exclude_path()` and `should_include_path()`. Removed: `find_files_by_extensions()` (filtering now integrated into `walk_project()`).
- **`export_file_structure.py`**: Generates directory tree output using `generate_tree()` which wraps `walk_project()` with full `ExportConfig`.
- **`export_to_md.py`**: Exports code files to markdown with syntax highlighting via `create_markdown_from_paths()`. Uses `walk_project()` directly for file discovery.
- **`llm_export.py`**: Main CLI entry point. New arguments: `--include`, `--include-regex`, `--exclude`, `--exclude-regex`. Parses arguments, orchestrates configuration loading, and combines structure/code exports.
- **`builder.py`**: High-level builder module combining structure and code exports into unified markdown output.
- **`migrate_config.py`**: Standalone script for migrating v1 configs to v2 pattern-based format.

## Configuration Priority

1. Command-line arguments (highest) - `--include`, `--exclude`, etc.
2. Preset configurations (`--preset`) - Pattern-based
3. Config file (`-c/--config` or auto-discovered `.llm-export-config.json`)
4. Environment variables (`LLM_EXPORT_INCLUDE`, `LLM_EXPORT_EXCLUDE`)
5. Default values (lowest)

## Available Presets

`python`, `javascript`, `web`, `elixir`, `docs`, `godot` - defined in `config.py:PRESET_CONFIGS`

All presets now use pattern-based configuration (v2.0).

## Key Data Flow

1. Configuration loaded from multiple sources → merged into `ExportConfig` object
2. `ExportConfig` contains `include_patterns` (List[Pattern]) and `exclude_patterns` (List[Pattern])
3. `walk_project(path, config)` traverses directories, yielding paths that pass filtering:
   - Checks exclude patterns first (highest priority)
   - Then checks include patterns
   - Only yields files/dirs matching include AND not matching exclude
4. Pattern matching delegated to `patterns.py` module (glob or regex)
5. Export functions receive filtered paths and format as markdown

## Pattern Evaluation Order

1. Hidden file check (if `include_hidden=false`) → EXCLUDE
2. Exclude patterns → EXCLUDE if match
3. Include patterns → INCLUDE if match
4. Default → EXCLUDE (if include_patterns specified but no match)

## v1 to v2 Migration

**Key Changes:**
- `file_extensions: Set[str]` → `include_patterns: List[Pattern]`
- `ignore_patterns: Set[str]` → `exclude_patterns: List[Pattern]`
- Pattern objects support both glob (default) and regex (opt-in)
- More powerful: can combine glob and regex in single config
- CLI: `--extensions` → `--include`, `--ignore` → `--exclude`

**Auto-Migration:**
Config files with v1 format are automatically converted on load with deprecation warnings. Use `migrate_config.py` for permanent migration.
