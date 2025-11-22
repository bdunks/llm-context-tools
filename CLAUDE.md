# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

LLM Context Export Tools - Python utilities for exporting project context (directory structures and code files) to markdown format optimized for LLM consumption. Uses only Python standard library (no dependencies).

## Common Commands

```bash
# Export with preset (most common usage)
python llm_export.py --preset python my_project/

# Export only directory structure
python llm_export.py --structure-only my_project/

# Export only code files
python llm_export.py --code-only --extensions ".py,.pyx" my_project/

# Chain multiple presets
python llm_export.py --preset "python+docs" my_project/

# List available presets
python llm_export.py --list-presets

# Save to file
python llm_export.py --preset python -o output.md src/
```

## Architecture

The tool follows a modular pipeline architecture:

- **`llm_export.py`**: Main CLI entry point. Parses arguments, orchestrates configuration loading, and combines structure/code exports into unified output.
- **`config.py`**: Configuration management via `ExportConfig` dataclass. Handles JSON config files, environment variables (`LLM_EXPORT_*`), and preset configurations. Presets are defined in `PRESET_CONFIGS` dict. Supports preset chaining via `merge_presets()`.
- **`utils.py`**: Core shared utilities including `walk_project()` for unified directory traversal, file filtering (`find_files_by_extensions`), and safe I/O operations.
- **`export_file_structure.py`**: Generates directory tree output using `generate_tree()` which wraps `walk_project()`.
- **`export_to_md.py`**: Exports code files to markdown with syntax highlighting via `create_markdown_from_paths()`.

## Configuration Priority

1. Command-line arguments (highest)
2. Preset configurations (`--preset`)
3. Config file (`-c/--config` or auto-discovered `.llm-export-config.json`)
4. Environment variables (`LLM_EXPORT_*`)
5. Default values (lowest)

## Available Presets

`python`, `javascript`, `web`, `elixir`, `docs`, `godot` - defined in `config.py:PRESET_CONFIGS`

## Key Data Flow

`ExportConfig` is the central configuration object passed through all modules. The `walk_project()` generator in `utils.py` provides unified directory traversal with filtering (ignore patterns, hidden files, max depth) used by both structure and code export.
