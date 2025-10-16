# LLM Context Export Tools

Python tools for exporting project context to formats optimized for Large Language Model consumption. These tools help developers prepare codebases and directory structures for analysis by LLMs like Gemini, Claude, GPT-4, etc.

## Features

- **Directory Structure Export**: Generate clean, hierarchical views of project structures
- **Code File Export**: Bundle source code files into markdown documents with syntax highlighting
- **Configuration Management**: JSON-based configuration with environment variable support
- **Preset Configurations**: Ready-made configs for popular languages and frameworks
- **Advanced Filtering**: Size limits, ignore patterns, file extension filtering
- **Extensible Design**: Modular architecture for easy customization

## Installation

```bash
# Clone or download the tools
git clone <repository-url>
cd llm-context-tools

# No dependencies required - uses only Python standard library
```

## Quick Start

```bash
# Export both structure and code for a Python project
python llm_export.py --preset python my_project/

# Export only directory structure
python llm_export.py --structure-only my_project/

# Export only code files
python llm_export.py --code-only --extensions ".py,.pyx" my_project/

# Save to file with custom configuration
python llm_export.py --preset javascript --max-size 5 -o project_export.md src/
```


## Configuration

### Configuration Files

Create `.llm-export-config.json` in your project root or home directory:

```json
{
  "file_extensions": [".py", ".js", ".ts", ".md"],
  "ignore_patterns": ["__pycache__", ".git", "node_modules", "dist"],
  "max_file_size_mb": 10.0,
  "max_depth": null,
  "include_hidden": false
}
```

### Environment Variables

```bash
export LLM_EXPORT_EXTENSIONS=".py,.js,.ts"
export LLM_EXPORT_IGNORE="__pycache__,.git,node_modules"
export LLM_EXPORT_MAX_SIZE=5.0
export LLM_EXPORT_MAX_DEPTH=3
export LLM_EXPORT_INCLUDE_HIDDEN=true
export LLM_EXPORT_VERBOSE=true
export LLM_EXPORT_LOG_LEVEL=DEBUG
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
python llm_export.py --list-presets

# Use a preset
python llm_export.py --preset python my_project/

# Chain multiple presets
python llm_export.py --preset "python+docs" my_project/
python llm_export.py --preset "godot,docs" game_project/
```

## Command Line Reference

### Unified Tool (`llm_export.py`)

```
usage: llm_export.py [-h] [--structure-only] [--code-only] [-o OUTPUT]
                     [-c CONFIG]
                     [--preset {python,javascript,web,elixir,docs}]
                     [--save-config SAVE_CONFIG] [--extensions EXTENSIONS]
                     [--ignore IGNORE] [--max-size MAX_SIZE]
                     [--max-depth MAX_DEPTH] [--include-hidden] [--log-level LEVEL]
                     [-v] [--list-presets]
                     paths [paths ...]

Export Modes:
  --structure-only      Export only directory structure
  --code-only          Export only code files

Output Options:
  -o, --output OUTPUT  Output file path (default: stdout)

Configuration:
  -c, --config CONFIG  Path to configuration file
  --preset PRESET      Use preset configuration
  --save-config FILE   Save current config to file

File Filtering:
  --extensions EXTS    File extensions (.py,.js,.ts)
  --ignore PATTERNS    Ignore patterns (comma-separated)
  --max-size MB        Maximum file size in MB
  --max-depth N        Maximum directory depth
  --include-hidden     Include hidden files (starting with '.')
  --log-level LEVEL    Set logging level (DEBUG, INFO, WARNING, ERROR)
```

## Examples

### Basic Usage

```bash
# Export everything from current directory
python llm_export.py .

# Export specific directories
python llm_export.py src/ tests/ docs/

# Save to file
python llm_export.py --output project_context.md src/
```

### Language-Specific Exports

```bash
# Python project
python llm_export.py --preset python --max-depth 3 my_python_project/

# JavaScript/React project
python llm_export.py --preset javascript --ignore "coverage,build" frontend/

# Elixir/Phoenix project
python llm_export.py --preset elixir lib/ web/

# Godot game project  
python llm_export.py --preset godot game_project/

# Mixed project with code and docs
python llm_export.py --preset "python+docs" my_project/
```

### Advanced Filtering

```bash
# Large files only
python llm_export.py --extensions ".py" --max-size 0.1 --code-only src/

# Specific patterns
python llm_export.py --ignore "__pycache__,*.pyc,.pytest_cache" --preset python .

# Structure with size info
python llm_export.py --structure-only --include-hidden --max-depth 2 .
```

### Configuration Management

```bash
# Save current settings as config
python llm_export.py --preset python --max-size 5 --save-config my-config.json .

# Use custom config
python llm_export.py --config my-config.json src/

# Override config settings
python llm_export.py --config base.json --extensions ".py,.pyx" --verbose src/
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

The tool is built with a modular architecture:

- **`utils.py`**: Shared utilities for file operations, error handling, and formatting
- **`config.py`**: Configuration management with JSON files and environment variables
- **`export_file_structure.py`**: Directory structure export functions
- **`export_to_md.py`**: Code file export functions  
- **`llm_export.py`**: Main CLI tool providing unified interface

## Contributing

1. Follow the existing code style and patterns
2. Add type hints for new functions
3. Update configuration presets for new language support
4. Test with various project structures

## License

MIT License - see LICENSE file for details.