# LLM Context Export Tools

Python tools for exporting project context to formats optimized for Large Language Model consumption. These tools help developers prepare codebases and directory structures for analysis by LLMs like Gemini, Claude, GPT-4, etc.

## Features

- **Directory Structure Export**: Generate clean, hierarchical views of project structures
- **Code File Export**: Bundle source code files into markdown documents with syntax highlighting
- **Pattern-Based Filtering**: Powerful glob and regex pattern matching for precise file selection
- **JSON Configuration**: A single `.llm-context-config.json` file drives a run, like `prettier`
- **Sensible Defaults**: Common dependency, build, and cache directories are excluded automatically; binary files are skipped
- **Advanced Filtering**: Include/exclude patterns, size limits, depth control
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
# Export both structure and code for a project (config file auto-discovered)
python -m llm_context my_project/

# Export only the directory structure
python -m llm_context --structure my_project/

# Export only code files with pattern matching
python -m llm_context --code --include "*.py" --include "*.pyx" my_project/

# Exclude test files using regex
python -m llm_context --include "*.py" --exclude-regex ".*\.test\.py$" src/

# Use an explicit config file and save the result
python -m llm_context -c my-config.json --max-size 5 -o project_export.md src/
```

> The `--structure` and `--code` flags each turn on one section. Pass **neither**
> (the common case) and you get both.
>
> After `pip install -e .` every `python -m llm_context` below can be written as
> just `llm-context`.


## Configuration

### Configuration Files

Create `.llm-context-config.json` in your project root or home directory. This is
the normal way to drive the tool — command-line flags are for one-off overrides.

```json
{
  "include_patterns": [
    "*.py",
    "*.js",
    "*.ts",
    "*.md"
  ],
  "exclude_patterns": [
    "fixtures",
    "*.generated.py"
  ],
  "max_file_size_mb": 10.0,
  "max_depth": null,
  "include_hidden": false
}
```

`exclude_patterns` is for project-specific extras only — the common dependency,
build, and cache directories are already excluded by default (see
[Built-in default excludes](#built-in-default-excludes)). Leaving
`include_patterns` empty means "every text file", again minus the default
excludes.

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

**Pattern Evaluation Order (per path):**
1. Check if path is hidden (if `include_hidden=false`) → EXCLUDE
2. Check the built-in default excludes (see below) → EXCLUDE if match
3. Check `exclude_patterns` → EXCLUDE if match
4. Check `include_patterns` → EXCLUDE if none match (when any are specified)
5. For files: sniff the first 8 KB → EXCLUDE if it looks binary (contains a NUL byte)

### Built-in default excludes

These directories and file globs are **always** skipped, on top of anything in
your config or on the command line, and are not written out by `--save-config`.
They cover the usual dependency, build, cache, and VCS noise:

```
node_modules  bower_components  jspm_packages  vendor  deps
.venv  venv  env  virtualenv  .bundle
__pycache__  .pytest_cache  .mypy_cache  .ruff_cache  .tox  .nox  .eggs  *.egg-info
dist  build  _build  out  target  bin  obj  .next  .nuxt  .svelte-kit  .output  _site
coverage  htmlcov  .nyc_output
.cache  .gradle  .terraform  .parcel-cache  .turbo
.git  .hg  .svn  .idea  .vs  .DS_Store  Thumbs.db
*.log  *.tmp
```

Binary files (anything with a NUL byte in the first 8 KB — images, compiled
artifacts, archives) are skipped from both the structure tree and the code
section. So the "include everything" default really means "every text file that
survives the excludes above".

## Command Line Reference

Invoke as `python -m llm_context ...` (or `llm-context ...` after `pip install -e .`).

```
usage: llm-context [-h] [--structure] [--code] [-o OUTPUT]
                   [-c CONFIG]
                   [--save-config SAVE_CONFIG]
                   [--include PATTERN] [--include-regex PATTERN]
                   [--exclude PATTERN] [--exclude-regex PATTERN]
                   [--max-size MAX_SIZE] [--max-depth MAX_DEPTH]
                   [--include-hidden] [--log-level LEVEL]
                   [-v]
                   paths [paths ...]

Export Sections:
  --structure           Include the directory-structure section
  --code                Include the code-files section
                        (pass neither to emit both)

Output Options:
  -o, --output OUTPUT  Output file path (default: stdout)

Configuration:
  -c, --config CONFIG  Path to configuration file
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

Point `include_patterns` at the extensions you care about — in the config file
or with repeated `--include` flags. The built-in default excludes already handle
`node_modules`, `dist`, `_build`, `deps`, `__pycache__`, and friends.

```bash
# Python only
python -m llm_context --include "*.py" --max-depth 3 my_python_project/

# JavaScript/TypeScript
python -m llm_context --include "*.js" --include "*.ts" --include "*.tsx" frontend/

# Elixir/Phoenix
python -m llm_context --include "*.ex" --include "*.exs" --include "*.heex" lib/

# Code plus docs
python -m llm_context --include "*.py" --include "*.md" my_project/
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
# Save current settings as a config file
python -m llm_context --include "*.py" --max-size 5 --save-config my-config.json .

# Use a custom config
python -m llm_context --config my-config.json src/

# Override config settings with additional patterns
python -m llm_context --config base.json --include "*.pyx" --verbose src/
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
- **`config.py`** — `ExportConfig` dataclass, `ConfigManager` (JSON file loading), `load_config()`
- **`walk.py`** — `walk_project()` traversal with include/exclude filtering, the
  built-in `DEFAULT_EXCLUDE_PATTERNS`, and the binary-file sniff
- **`markdown.py`** — header / language / file-size formatting helpers
- **`fs.py`** — safe file read/write + path validation
- **`errors.py`** — `ContextExportError`
- **`structure.py`** — `generate_tree()` (directory-structure section)
- **`code.py`** — `render_code()` (code-files section)
- **`document.py`** — `build_context()` — assembles the full document (the library entry point)
- **`cli.py`** — argument parsing and `main()`

**Key Data Flow:**
1. Configuration loaded from the JSON config file, then overridden by CLI flags → `ExportConfig` object
2. `walk_project()` traverses directories with pattern-based filtering
3. Pattern matching uses `Pattern` objects (glob or regex)
4. Files/directories yielded only if they pass the hidden, default-exclude, exclude, include, and binary checks
5. Export functions format output as markdown

## Contributing

1. Follow the existing code style and patterns
2. Add type hints for new functions
3. Test with various project structures

## License

MIT License - see LICENSE file for details.