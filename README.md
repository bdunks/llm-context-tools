# LLM Context Export Tools

Python tools for exporting project context to formats optimized for Large Language Model consumption. These tools help developers prepare codebases and directory structures for analysis by LLMs like Gemini, Claude, GPT-4, etc.

## Features

- **Directory Structure Export**: Generate clean, hierarchical views of project structures
- **Code File Export**: Bundle source code files into markdown documents with syntax highlighting
- **Pattern-Based Filtering**: Powerful glob and regex pattern matching for precise file selection
- **Configuration Management**: JSON-based configuration with environment variable support
- **Preset Configurations**: Ready-made configs for popular languages and frameworks
- **Advanced Filtering**: Include/exclude patterns, size limits, depth control
- **Extensible Design**: Modular architecture for easy customization
- **Zero Dependencies**: Uses only Python standard library

## Installation

```bash
# Clone or download the tools
git clone <repository-url>
cd llm-context-tools

# No dependencies required - uses only Python standard library.
# Run it directly:
python -m llm_context --help

# ...or install it to get the `llm-context` command on your PATH:
pip install -e .
```

## Quick Start

```bash
# Export both structure and code for a Python project using preset
python -m llm_context --preset python my_project/

# Export only the directory structure
python -m llm_context --structure my_project/

# Export only code files with pattern matching
python -m llm_context --code --include "*.py" --include "*.pyx" my_project/

# Exclude test files using regex
python -m llm_context --include "*.py" --exclude-regex ".*\.test\.py$" src/

# Save to file with custom configuration
python -m llm_context --preset javascript --max-size 5 -o project_export.md src/
```

> The `--structure` and `--code` flags each turn on one section. Pass **neither**
> (the common case) and you get both.
>
> After `pip install -e .` every `python -m llm_context` below can be written as
> just `llm-context`.


## Configuration

### Configuration Files

Create `.llm-context-config.json` in your project root or home directory:

```json
{
  "include_patterns": [
    "*.py",
    "*.js",
    "*.ts",
    "*.md"
  ],
  "exclude_patterns": [
    "__pycache__",
    "node_modules",
    "dist"
  ],
  "max_file_size_mb": 10.0,
  "max_depth": null,
  "include_hidden": false
}
```

**Pattern Format:**
- **Simplified format:** Bare strings are treated as glob patterns
  ```json
  "include_patterns": ["*.py", "*.js"]
  ```

- **Explicit format:** Specify pattern type (glob or regex)
  ```json
  "include_patterns": [
    {"pattern": "*.py", "type": "glob"},
    {"pattern": ".*\\.test\\.js$", "type": "regex"}
  ]
  ```

### Pattern Syntax

**Glob Patterns (default):**

Glob patterns are matched with Python's `PurePath.match()`, which is
**right-anchored**: a slash-free pattern matches its target at *any* depth,
including the project root. You almost never need a `**/` prefix.

- `*.py` - Match any `.py` file at any depth (project root included)
- `__pycache__` - Match `__pycache__` directories at any depth
- `test_*.py` - Match files starting with `test_` at any depth
- `src/**/*.js` - Match `.js` files anywhere below a `src/` directory
- `**/*.py` - Also matches `.py` files, **but** the leading `**/` requires at
  least one parent directory, so it silently **misses** root-level files such as
  `setup.py`. Prefer the bare `*.py` form.

> **Note:** hidden files and directories (any path segment starting with `.`,
> e.g. `.git`, `.venv`) are already skipped unless `include_hidden` is `true`,
> so they do not need to be listed in `exclude_patterns`.

**Regex Patterns (opt-in):**
- `.*\.test\.(js|ts)$` - Match `.test.js` and `.test.ts` files
- `.*\.config\..*` - Match files with `.config.` in the name
- `file[0-9]+\.py` - Match `file0.py`, `file1.py`, etc.

**Pattern Evaluation Order:**
1. Check if path is hidden (if `include_hidden=false`) → EXCLUDE
2. Check `exclude_patterns` → EXCLUDE if match
3. Check `include_patterns` → INCLUDE if match
4. Default → EXCLUDE (if include_patterns specified but no match)

### Environment Variables

```bash
export LLM_CONTEXT_INCLUDE="*.py,*.js"
export LLM_CONTEXT_EXCLUDE="__pycache__,node_modules"
export LLM_CONTEXT_MAX_SIZE=5.0
export LLM_CONTEXT_MAX_DEPTH=3
export LLM_CONTEXT_INCLUDE_HIDDEN=true
export LLM_CONTEXT_VERBOSE=true
export LLM_CONTEXT_LOG_LEVEL=DEBUG
```

### Preset Configurations

Available presets:
- `python`: Python projects (.py, .pyx, .pyi)
- `javascript`: JavaScript/TypeScript projects
- `web`: Web development files (HTML, CSS, JS)
- `elixir`: Elixir/Phoenix projects (.ex, .exs, .heex, .eex)
- `docs`: Documentation files (.md, .rst, .txt)
- `godot`: Godot game engine projects (.gd, .cs, .tres, .tscn)

```bash
# List all available presets
python -m llm_context --list-presets

# Use a preset
python -m llm_context --preset python my_project/

# Chain multiple presets
python -m llm_context --preset "python+docs" my_project/
python -m llm_context --preset "godot,docs" game_project/
```

## Command Line Reference

Invoke as `python -m llm_context ...` (or `llm-context ...` after `pip install -e .`).

```
usage: llm-context [-h] [--structure] [--code] [-o OUTPUT]
                   [-c CONFIG]
                   [--preset PRESET]
                   [--save-config SAVE_CONFIG]
                   [--include PATTERN] [--include-regex PATTERN]
                   [--exclude PATTERN] [--exclude-regex PATTERN]
                   [--max-size MAX_SIZE] [--max-depth MAX_DEPTH]
                   [--include-hidden] [--log-level LEVEL]
                   [-v] [--list-presets]
                   paths [paths ...]

Export Sections:
  --structure           Include the directory-structure section
  --code                Include the code-files section
                        (pass neither to emit both)

Output Options:
  -o, --output OUTPUT  Output file path (default: stdout)

Configuration:
  -c, --config CONFIG  Path to configuration file
  --preset PRESET      Use preset configuration (supports chaining with '+' or ',')
  --save-config FILE   Save current config to file

File Filtering (Pattern-Based):
  --include PATTERN           Include files matching glob pattern (repeatable)
                              Example: --include '*.py'
  --include-regex PATTERN     Include files matching regex pattern (repeatable)
                              Example: --include-regex '.*\.test\.py$'
  --exclude PATTERN           Exclude files matching glob pattern (repeatable)
                              Example: --exclude '__pycache__'
  --exclude-regex PATTERN     Exclude files matching regex pattern (repeatable)
                              Example: --exclude-regex '.*\.min\.js$'
  --max-size MB               Maximum file size in MB
  --max-depth N               Maximum directory depth
  --include-hidden            Include hidden files (starting with '.')
  --log-level LEVEL           Set logging level (DEBUG, INFO, WARNING, ERROR)

Utility Options:
  -v, --verbose         Enable verbose logging
  --list-presets        List available preset configurations
```

## Examples

### Basic Usage

```bash
# Export everything from current directory
python -m llm_context .

# Export specific directories
python -m llm_context src/ tests/ docs/

# Save to file
python -m llm_context --output project_context.md src/
```

### Language-Specific Exports

```bash
# Python project
python -m llm_context --preset python --max-depth 3 my_python_project/

# JavaScript/React project
python -m llm_context --preset javascript --exclude coverage --exclude build frontend/

# Elixir/Phoenix project
python -m llm_context --preset elixir lib/ web/

# Godot game project
python -m llm_context --preset godot game_project/

# Mixed project with code and docs
python -m llm_context --preset "python+docs" my_project/
```

### Advanced Filtering

```bash
# Include only Python files, exclude tests
python -m llm_context --include "*.py" --exclude "*test*.py" --code src/

# Combine glob and regex patterns
python -m llm_context --include "*.js" --exclude-regex ".*\.min\.js$" frontend/

# Complex filtering with multiple patterns
python -m llm_context \
  --include "*.py" --include "*.pyx" \
  --exclude "__pycache__" --exclude ".pytest_cache" \
  --exclude-regex ".*_pb2\.py$" \
  src/

# Structure with depth limit
python -m llm_context --structure --include-hidden --max-depth 2 .
```

### Configuration Management

```bash
# Save current settings as config
python -m llm_context --preset python --max-size 5 --save-config my-config.json .

# Use custom config
python -m llm_context --config my-config.json src/

# Override config settings with additional patterns
python -m llm_context --config base.json --include "**/*.pyx" --verbose src/
```

### v1 config files

Old configs that use `file_extensions` / `ignore_patterns` are converted
automatically on load (with a warning). Update them to `include_patterns` /
`exclude_patterns` with bare glob patterns:

```json
{ "file_extensions": [".py", ".js"], "ignore_patterns": ["__pycache__"] }
```
becomes
```json
{ "include_patterns": ["*.py", "*.js"], "exclude_patterns": ["__pycache__"] }
```

## Output Examples

### Directory Structure Output

```markdown
# Directory Structure for `my_project`

*Generated on 2024-01-15 10:30:45*

- `my_project/`
    - `src/`
        - `__init__.py`
        - `main.py` (1.2 KB)
        - `utils/`
            - `__init__.py`
            - `helpers.py` (856 B)
    - `tests/`
        - `test_main.py` (2.1 KB)
    - `README.md` (3.4 KB)
```

### Code Export Output

```markdown
# Code Export

*Generated on 2024-01-15 10:30:45*

## File: `src/main.py` (1.2 KB)

```python
def main():
    print("Hello, World!")

if __name__ == "__main__":
    main()
```

## File: `src/utils/helpers.py` (856 B)

```python
def helper_function():
    return "This is a helper"
```
```

## Architecture

Everything lives in the `llm_context/` package; `main.py` and `python -m llm_context`
are thin entry points into `llm_context/cli.py`.

- **`patterns.py`** — `Pattern` class + glob/regex matching (dependency leaf)
- **`config.py`** — `ExportConfig` dataclass, `ConfigManager` (file/env loading), `load_config()`
- **`presets.py`** — the named preset catalog + preset-chain merging
- **`walk.py`** — `walk_project()` traversal with include/exclude filtering
- **`markdown.py`** — header / language / file-size formatting helpers
- **`fs.py`** — safe file read/write + path validation
- **`errors.py`** — `ContextExportError`
- **`structure.py`** — `generate_tree()` (directory-structure section)
- **`code.py`** — `render_code()` (code-files section)
- **`document.py`** — `build_context()` — assembles the full document (the library entry point)
- **`cli.py`** — argument parsing and `main()`

**Key Data Flow:**
1. Configuration loaded from file/env/CLI → `ExportConfig` object
2. `walk_project()` traverses directories with pattern-based filtering
3. Pattern matching uses `Pattern` objects (glob or regex)
4. Files/directories yielded only if they pass include/exclude checks
5. Export functions format output as markdown

## Contributing

1. Follow the existing code style and patterns
2. Add type hints for new functions
3. Update configuration presets for new language support
4. Test with various project structures

## License

MIT License - see LICENSE file for details.