# LLM Context Export

Combined export of directory structure and code files.

*Generated on 2025-07-19 16:13:12*

## Path: `.`

### Directory Structure

- `/`
    - `config-examples/`
        - `large-codebase.json`
        - `python-project.json`
    - `output/`
    - `CODE_REVIEW.md`
    - `config.py`
    - `export_file_structure.py`
    - `export_to_md.py`
    - `llm_export.py`
    - `README.md`
    - `TASK_LIST.md`
    - `utils.py`

### Code Files

# Code Export

Exported 10 files for LLM analysis.

*Generated on 2025-07-19 16:13:12*


## File: `config-examples\large-codebase.json`

```json

{
  "file_extensions": [
    ".py",
    ".js",
    ".ts",
    ".java",
    ".cpp",
    ".c",
    ".h",
    ".hpp",
    ".rs",
    ".go",
    ".rb",
    ".php",
    ".cs",
    ".swift",
    ".kt",
    ".scala"
  ],
  "ignore_patterns": [
    ".git",
    "node_modules",
    "__pycache__",
    ".venv",
    "venv",
    "target",
    "dist",
    "build",
    "out",
    "bin",
    "obj",
    ".gradle",
    ".maven",
    "coverage",
    ".pytest_cache",
    ".mypy_cache",
    "*.log",
    "*.tmp",
    "*.cache",
    ".DS_Store",
    "Thumbs.db"
  ],
  "max_file_size_mb": 0.5,
  "include_hidden": false,
  "max_depth": 5,
  "verbose": true,
  "log_level": "DEBUG"
}

```

## File: `config-examples\python-project.json`

```json

{
  "file_extensions": [
    ".py",
    ".pyi",
    ".pyx",
    ".md",
    ".txt",
    ".yml",
    ".yaml",
    ".toml",
    ".cfg",
    ".ini"
  ],
  "ignore_patterns": [
    "__pycache__",
    ".git",
    ".venv",
    "venv",
    "env",
    ".pytest_cache",
    ".mypy_cache",
    ".coverage",
    "htmlcov",
    "dist",
    "build",
    "*.egg-info",
    ".tox",
    ".nox",
    ".DS_Store",
    "*.pyc",
    "*.pyo",
    "*.pyd",
    ".env",
    ".env.local"
  ],
  "max_file_size_mb": 2.0,
  "include_hidden": false,
  "max_depth": null,
  "verbose": false,
  "log_level": "INFO"
}

```

## File: `CODE_REVIEW.md`

```markdown

Here’s a comprehensive analysis with recommendations for refactoring and simplification.

### Overall Assessment

Your project is robust, clear, and highly functional. The use of `dataclasses` for configuration, `pathlib` for path manipulation, and `argparse` for the CLI demonstrates solid Python practices. The code is generally readable and well-documented.

My recommendations focus on reducing minor redundancies, simplifying the control flow in the main script, and slightly improving the path-matching logic for greater consistency.

-----

### Key Strengths 🏆

  * **Good Modularity**: Separating `config`, `utils`, and the export scripts (`export_file_structure`, `export_to_md`) makes the project easy to understand and maintain.
  * **Effective Configuration**: The `ConfigManager` provides a flexible way to handle settings from files, environment variables, and presets. The priority system is well-defined.
  * **Clear CLI**: The `llm_export.py` script has a comprehensive and well-documented command-line interface using `argparse`.
  * **Useful Presets**: The built-in presets (`python`, `javascript`, etc.) are a great feature that makes the tool immediately useful for common scenarios.

-----

### Refactoring Recommendations

Here are a few areas where the code could be simplified and made even more robust.

#### 1\. Consolidate Path and File Traversal Logic

Currently, `export_file_structure.py` and `utils.py` have separate logic for traversing directories and applying ignore patterns. This can be unified.

  * **Problem**:

      * `export_file_structure.py` iterates, filters hidden files, then filters by ignore patterns.
      * `utils.py` (`find_files_by_extensions`) uses `rglob` and applies filters inside the loop.
      * The `base_path` logic for ignore patterns is handled slightly differently in each, which could lead to inconsistencies.

  * **Recommendation**:
    Create a single, robust utility function in `utils.py` that recursively yields paths (both files and directories) while respecting all filtering rules (`ignore_patterns`, `include_hidden`, `max_depth`). Both `generate_tree` and `find_files_by_extensions` can then use this central function.

  * **Example (`utils.py`):**

    ```python
    # In utils.py

    def walk_project(
        path: Path, 
        config: 'ExportConfig', 
        current_depth: int = 0,
        base_path: Optional[Path] = None
    ) -> Generator[Path, None, None]:
        """
        Recursively walk a directory, yielding files and directories
        that match the configuration criteria.
        """
        base_path = base_path or path

        if config.max_depth is not None and current_depth >= config.max_depth:
            return

        if not config.include_hidden and path.name.startswith('.'):
            return
            
        if any(path_matches_pattern(path, pattern, base_path) for pattern in config.ignore_patterns):
            return

        yield path # Yield the directory itself

        if path.is_dir():
            try:
                # Sort items for consistent order
                items = sorted(list(path.iterdir()), key=lambda p: (p.is_file(), p.name.lower()))
                for item in items:
                    yield from walk_project(item, config, current_depth + 1, base_path)
            except (PermissionError, OSError) as e:
                logging.warning(f"Could not access {path}: {e}")
    ```

    You could then refactor `generate_tree` and `find_files_by_extensions` to be much simpler consumers of this generator.

#### 2\. Simplify `llm_export.py` Main Logic

The `main` function in `llm_export.py` is quite long because it handles configuration loading, command-line argument overrides, and execution flow. This can be broken down.

  * **Problem**: A large `main` function mixes several distinct responsibilities: parsing args, loading configs, merging configs, validating paths, and orchestrating the export.

  * **Recommendation**:

    1.  Create a helper function to manage the entire configuration loading and merging process, including presets and CLI overrides. This will significantly shorten the `main` function.
    2.  Move the validation of `preset_names` into `config.py`'s `merge_presets` or `parse_preset_chain` to keep configuration logic together.

  * **Example (`llm_export.py`):**

    ```python
    # In llm_export.py

    def get_final_config(args: argparse.Namespace) -> ExportConfig:
        """Loads, merges, and overrides configuration from all sources."""
        config_manager = ConfigManager()
        
        # 1. Load from preset if provided
        if args.preset:
            preset_names = parse_preset_chain(args.preset)
            # It's good practice to let the config module handle validation
            try:
                config = merge_presets(*preset_names)
                logging.info(f"Using merged preset configurations: {' + '.join(preset_names)}")
            except ValueError as e:
                logging.error(e)
                sys.exit(1)
        else:
            # 2. Load from file or environment
            config_file = Path(args.config) if args.config else None
            config = config_manager.load_config(config_file)

        # 3. Override with command-line arguments (could also be a method on ExportConfig)
        if args.extensions:
            config.file_extensions = config_manager._parse_extensions(args.extensions)
        if args.ignore:
            config.ignore_patterns.update(config_manager._parse_patterns(args.ignore))
        # ... other overrides ...
        if args.verbose:
            config.verbose = True
            
        return config

    def main() -> None:
        """Main function for the CLI tool."""
        parser = argparse.ArgumentParser(...)
        # ... (all your argument definitions) ...
        args = parser.parse_args()

        if args.list_presets:
            # ... (handle listing presets) ...
            sys.exit(0)

        if not args.paths:
            parser.error("the following arguments are required: paths")

        setup_logging(args.verbose)
        
        try:
            config = get_final_config(args)
            validated_paths = validate_paths(args.paths) # A function you already have in utils
            
            if args.save_config:
                ConfigManager().save_config(Path(args.save_config), config) # Pass config to save
                logging.info(f"Configuration saved to: {args.save_config}")

            # ... (rest of the export logic) ...
            
        except (ContextExportError, ValueError) as e:
            logging.error(f"Error: {e}")
            sys.exit(1)
        # ...
    ```

#### 3\. Streamline `ConfigManager`

The `ConfigManager` is solid, but the parsing methods can be slightly simplified.

  * **Problem**: The `_parse_extensions` method in `ConfigManager` manually ensures extensions start with a dot. This logic is also duplicated in the `main` function of `llm_export.py`.

  * **Recommendation**: Centralize this logic within `_parse_extensions` so it's applied consistently, whether the source is an environment variable or a command-line argument.

  * **Example (`config.py`):**

    ```python
    # In config.py, class ConfigManager

    @staticmethod
    def _parse_extensions(value: str) -> Set[str]:
        """Parse file extensions from a comma-separated string."""
        if not value:
            return set()
        extensions = [ext.strip() for ext in value.split(",")]
        # Ensure extensions start with a dot and filter out empty strings
        return {f".{ext}" if not ext.startswith(".") else ext for ext in extensions if ext}
    ```

    Now, in `llm_export.py`, you can reuse this method directly, eliminating duplicate code:

    ```python
    # In llm_export.py, inside the new get_final_config function

    if args.extensions:
        # Re-use the exact same parser as the environment variable loader
        config.file_extensions = config_manager._parse_extensions(args.extensions)
    ```

#### 4\. Remove Redundant `filter_files_by_size` Function

The function `filter_files_by_size` in `export_to_md.py` is called only once. Its logic can be integrated directly into `create_markdown_from_paths` for simplicity.

  * **Problem**: An extra function call and an intermediate list (`all_files`) add slight complexity for a single-use operation.

  * **Recommendation**: Merge the size-filtering logic directly into the file processing loop. This is more of a stylistic choice for conciseness.

  * **Example (`export_to_md.py`):**

    ```python
    # In export_to_md.py

    def create_markdown_from_paths(paths: List[Path], config: ExportConfig) -> str:
        # ...
        all_files_generator = find_files_by_extensions(
            paths, 
            config.file_extensions, 
            config.ignore_patterns,
            config.include_hidden
        )

        processed_files = []
        max_size_bytes = config.max_file_size_mb * 1024 * 1024

        for file_path in all_files_generator:
            try:
                if file_path.stat().st_size <= max_size_bytes:
                    processed_files.append(file_path)
                else:
                    # Your existing warning about skipping large files
                    logging.warning(...)
            except OSError as e:
                logging.warning(f"Could not check size of {file_path}: {e}")
        
        if not processed_files:
            logging.warning("No files found or all were filtered out.")
            return ""

        # Now continue with processed_files...
        # ...
    ```



```

## File: `config.py`

```python

#!/usr/bin/env python3
"""
Configuration management for LLM context export tools.

This module handles configuration loading from files, environment variables,
and command-line arguments with proper precedence.
"""

import os
import json
from pathlib import Path
from typing import Dict, Set, Optional, Any, List
from dataclasses import dataclass, field, asdict
import logging


@dataclass
class ExportConfig:
    """Configuration class for context export tools."""

    # File processing settings
    file_extensions: Set[str] = field(
        default_factory=lambda: {".py", ".js", ".ts", ".md"}
    )
    ignore_patterns: Set[str] = field(
        default_factory=lambda: {
            "__pycache__",
            ".git",
            ".venv",
            "node_modules",
            ".pytest_cache",
            ".mypy_cache",
            ".coverage",
            "dist",
            "build",
            ".DS_Store",
        }
    )
    max_file_size_mb: float = 10.0

    # Directory structure settings
    include_hidden: bool = False
    max_depth: Optional[int] = None

    # Logging and verbosity
    verbose: bool = False
    log_level: str = "INFO"

    def to_dict(self) -> Dict[str, Any]:
        """Convert config to dictionary, handling sets properly."""
        result = asdict(self)
        # Convert sets to lists for JSON serialization
        result["file_extensions"] = list(self.file_extensions)
        result["ignore_patterns"] = list(self.ignore_patterns)
        return result

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "ExportConfig":
        """Create config from dictionary, handling sets properly."""
        # Convert lists back to sets
        if "file_extensions" in data:
            data["file_extensions"] = set(data["file_extensions"])
        if "ignore_patterns" in data:
            data["ignore_patterns"] = set(data["ignore_patterns"])
        return cls(**data)


class ConfigManager:
    """Manages configuration loading and merging from multiple sources."""

    DEFAULT_CONFIG_NAMES = [
        ".llm-export-config.json",
        "llm-export-config.json",
        ".export-config.json",
    ]

    def __init__(self):
        self.config = ExportConfig()
        self._config_file_used: Optional[Path] = None

    def load_config(
        self,
        config_file: Optional[Path] = None,
        search_dirs: Optional[List[Path]] = None,
    ) -> ExportConfig:
        """
        Load configuration from file, environment, and defaults.

        Priority (highest to lowest):
        1. Explicitly provided config file
        2. Config file found in search directories
        3. Environment variables
        4. Default values

        Args:
            config_file: Explicit config file path
            search_dirs: Directories to search for config files

        Returns:
            Loaded and merged configuration
        """
        # Start with defaults
        self.config = ExportConfig()

        # Load from config file
        config_path = None
        if config_file:
            config_path = config_file
        else:
            config_path = self._find_config_file(search_dirs)

        if config_path:
            self._load_from_file(config_path)

        # Override with environment variables
        self._load_from_environment()

        return self.config

    def _find_config_file(
        self, search_dirs: Optional[List[Path]] = None
    ) -> Optional[Path]:
        """Find configuration file in search directories."""
        if search_dirs is None:
            search_dirs = [Path.cwd(), Path.home()]

        for directory in search_dirs:
            for config_name in self.DEFAULT_CONFIG_NAMES:
                config_path = directory / config_name
                if config_path.exists() and config_path.is_file():
                    logging.info(f"Found config file: {config_path}")
                    return config_path

        return None

    def _load_from_file(self, config_path: Path) -> None:
        """Load configuration from JSON file."""
        try:
            with open(config_path, "r", encoding="utf-8") as f:
                data = json.load(f)

            # Merge with existing config
            self._merge_config_data(data)
            self._config_file_used = config_path
            logging.info(f"Loaded configuration from: {config_path}")

        except (json.JSONDecodeError, IOError) as e:
            logging.warning(f"Failed to load config file {config_path}: {e}")

    def _load_from_environment(self) -> None:
        """Load configuration from environment variables."""
        env_mappings = {
            "LLM_EXPORT_EXTENSIONS": ("file_extensions", self._parse_extensions),
            "LLM_EXPORT_IGNORE": ("ignore_patterns", self._parse_patterns),
            "LLM_EXPORT_MAX_SIZE": ("max_file_size_mb", float),
            "LLM_EXPORT_VERBOSE": ("verbose", self._parse_bool),
            "LLM_EXPORT_LOG_LEVEL": ("log_level", str),
            "LLM_EXPORT_INCLUDE_HIDDEN": ("include_hidden", self._parse_bool),
            "LLM_EXPORT_MAX_DEPTH": ("max_depth", self._parse_optional_int),
        }

        for env_var, (attr_name, parser) in env_mappings.items():
            env_value = os.getenv(env_var)
            if env_value is not None:
                try:
                    parsed_value = parser(env_value)
                    setattr(self.config, attr_name, parsed_value)
                    logging.debug(f"Set {attr_name} from environment: {parsed_value}")
                except (ValueError, TypeError) as e:
                    logging.warning(f"Failed to parse {env_var}={env_value}: {e}")

    def _merge_config_data(self, data: Dict[str, Any]) -> None:
        """Merge configuration data into existing config."""
        for key, value in data.items():
            if hasattr(self.config, key):
                if key in ["file_extensions", "ignore_patterns"]:
                    # Convert lists to sets for these fields
                    if isinstance(value, list):
                        setattr(self.config, key, set(value))
                    else:
                        setattr(self.config, key, value)
                else:
                    setattr(self.config, key, value)
            else:
                logging.warning(f"Unknown configuration option: {key}")

    def save_config(self, config_path: Path, config: ExportConfig = None) -> None:
        """Save configuration to file."""
        try:
            config_to_save = config or self.config
            config_dict = config_to_save.to_dict()
            with open(config_path, "w", encoding="utf-8") as f:
                json.dump(config_dict, f, indent=2, sort_keys=True)
            logging.info(f"Saved configuration to: {config_path}")
        except IOError as e:
            logging.error(f"Failed to save config to {config_path}: {e}")

    @staticmethod
    def _parse_extensions(value: str) -> Set[str]:
        """Parse file extensions from string."""
        extensions = [ext.strip() for ext in value.split(",")]
        # Ensure extensions start with dot
        return {ext if ext.startswith(".") else f".{ext}" for ext in extensions if ext}

    @staticmethod
    def _parse_patterns(value: str) -> Set[str]:
        """Parse ignore patterns from string."""
        return {pattern.strip() for pattern in value.split(",") if pattern.strip()}

    @staticmethod
    def _parse_bool(value: str) -> bool:
        """Parse boolean from string."""
        return value.lower() in ("true", "1", "yes", "on")

    @staticmethod
    def _parse_optional_int(value: str) -> Optional[int]:
        """Parse optional integer from string."""
        if value.lower() in ("none", "null", ""):
            return None
        return int(value)

    def get_config_file_used(self) -> Optional[Path]:
        """Get the path of the config file that was loaded."""
        return self._config_file_used


# Preset configurations for common use cases
PRESET_CONFIGS = {
    "python": ExportConfig(
        file_extensions={".py", ".pyx", ".pyi"},
        ignore_patterns={
            "__pycache__",
            ".pytest_cache",
            ".mypy_cache",
            ".coverage",
            "dist",
            "build",
            ".venv",
            "venv",
        },
    ),
    "javascript": ExportConfig(
        file_extensions={".js", ".jsx", ".ts", ".tsx", ".mjs"},
        ignore_patterns={"node_modules", "dist", "build", ".next", ".nuxt", "coverage"},
    ),
    "web": ExportConfig(
        file_extensions={
            ".html",
            ".css",
            ".scss",
            ".sass",
            ".js",
            ".jsx",
            ".ts",
            ".tsx",
        },
        ignore_patterns={"node_modules", "dist", "build", ".next", ".nuxt", "coverage"},
    ),
    "elixir": ExportConfig(
        file_extensions={".ex", ".exs", ".heex", ".eex"},
        ignore_patterns={"_build", "deps", ".elixir_ls", "cover"},
    ),
    "docs": ExportConfig(
        file_extensions={".md", ".rst", ".txt", ".adoc"},
        ignore_patterns={".git", "_site", "_build", "node_modules"},
    ),
    "godot": ExportConfig(
        file_extensions={".gd", ".cs", ".tres", ".tscn", ".godot", ".cfg", ".import"},
        ignore_patterns={
            ".godot",
            ".import",
            ".tmp",
            "addons",
            "builds",
            "export_presets.cfg",
            "reports",
            ".mono",
            "bin",
            "obj",
            ".vs",
        },
        max_file_size_mb=5.0,
        include_hidden=False,
    ),
}


def merge_presets(*preset_names: str) -> ExportConfig:
    """
    Merge multiple preset configurations into a single configuration.

    Later presets override earlier ones for conflicting settings.
    File extensions and ignore patterns are combined (union).

    Args:
        *preset_names: Names of presets to merge

    Returns:
        Merged configuration

    Raises:
        ValueError: If any preset name is invalid
    """
    if not preset_names:
        return ExportConfig()

    # Validate all preset names first
    invalid_presets = [name for name in preset_names if name not in PRESET_CONFIGS]
    if invalid_presets:
        raise ValueError(f"Invalid preset names: {', '.join(invalid_presets)}")

    # Start with the first preset
    merged_config = ExportConfig()
    merged_extensions = set()
    merged_ignore_patterns = set()

    # Merge each preset in order
    for preset_name in preset_names:
        preset = PRESET_CONFIGS[preset_name]

        # Combine file extensions and ignore patterns
        merged_extensions.update(preset.file_extensions)
        merged_ignore_patterns.update(preset.ignore_patterns)

        # Override other settings with the latest preset's values
        merged_config.max_file_size_mb = preset.max_file_size_mb
        merged_config.include_hidden = preset.include_hidden
        merged_config.max_depth = preset.max_depth
        merged_config.verbose = preset.verbose
        merged_config.log_level = preset.log_level

    # Set the combined extensions and patterns
    merged_config.file_extensions = merged_extensions
    merged_config.ignore_patterns = merged_ignore_patterns

    return merged_config


def parse_preset_chain(preset_string: str) -> List[str]:
    """
    Parse a preset chain string into individual preset names.

    Supports both comma-separated and plus-separated chaining:
    - "python,docs" or "python+docs"

    Args:
        preset_string: String containing preset names

    Returns:
        List of individual preset names
    """
    # Support both comma and plus as separators
    if "+" in preset_string:
        return [name.strip() for name in preset_string.split("+") if name.strip()]
    else:
        return [name.strip() for name in preset_string.split(",") if name.strip()]


```

## File: `export_file_structure.py`

```python

#!/usr/bin/env python3
"""
Directory structure export tool with improved error handling and configuration support.

This tool generates visual tree structures for directories optimized for LLM consumption,
using a clean nested list format in Markdown.
"""

from pathlib import Path
from typing import Optional, TextIO
import logging

from utils import filter_hidden_items, path_matches_pattern, walk_project
from config import ExportConfig


def generate_tree(
    dir_path: Path, 
    output_file: TextIO, 
    config: ExportConfig,
    prefix: str = "", 
    current_depth: int = 0,
    base_path: Optional[Path] = None
) -> None:
    """
    Generates a visual tree structure for a directory using unified traversal.

    Args:
        dir_path: Directory path to process
        output_file: Output file handle
        config: Export configuration
        prefix: Current indentation prefix (for compatibility)
        current_depth: Current recursion depth (for compatibility)
        base_path: Base path for relative pattern matching (defaults to dir_path)
    """
    # Set base path if not provided (for root call)
    if base_path is None:
        base_path = dir_path
    
    try:
        # Use unified traversal to get all paths
        paths = list(walk_project(
            dir_path,
            config.ignore_patterns,
            config.include_hidden,
            config.max_depth,
            current_depth,
            base_path
        ))
        
        # Group paths by their depth relative to the starting directory
        for path in paths:
            if path == dir_path:
                continue  # Skip the root directory itself
                
            try:
                # Calculate relative path and depth
                rel_path = path.relative_to(dir_path)
                depth = len(rel_path.parts) - 1
                
                # Create indentation based on depth
                indent = "    " * depth
                
                # Format item name
                item_name = path.name
                if path.is_dir():
                    item_name += "/"
                
                output_file.write(f"{prefix}{indent}- `{item_name}`\n")
                
            except ValueError:
                # Path is not relative to dir_path, skip it
                continue
                
    except Exception as e:
        output_file.write(f"{prefix}- [Error: {e}]\n")
        logging.error(f"Error generating tree for {dir_path}: {e}")




```

## File: `export_to_md.py`

```python

#!/usr/bin/env python3
"""
Code file export tool with improved configuration and extensibility.

This tool exports source code files to a single Markdown document,
optimized for Large Language Model consumption.
"""

from pathlib import Path
from typing import List
import logging

from utils import (
    find_files_by_extensions, safe_read_file, get_language_from_extension,
    create_markdown_header, format_file_size
)
from config import ExportConfig



def create_markdown_from_paths(
    paths: List[Path], 
    config: ExportConfig
) -> str:
    """
    Generate a single Markdown string from a list of file/directory paths.
    
    Args:
        paths: List of paths to process
        config: Export configuration
        
    Returns:
        Generated markdown content
    """
    markdown_parts = []
    
    logging.info(f"Searching for files with extensions {config.file_extensions} in: {paths}")

    # Find all matching files
    all_files_generator = find_files_by_extensions(
        paths, 
        config.file_extensions, 
        config.ignore_patterns,
        config.include_hidden
    )

    processed_files = []
    max_size_bytes = config.max_file_size_mb * 1024 * 1024
    
    # Process files with size filtering
    for file_path in all_files_generator:
        try:
            if file_path.stat().st_size <= max_size_bytes:
                processed_files.append(file_path)
            else:
                logging.warning(
                    f"Skipping large file: {file_path} "
                    f"({format_file_size(file_path.stat().st_size)})"
                )
        except OSError as e:
            logging.warning(f"Could not check size of {file_path}: {e}")
    
    if not processed_files:
        logging.warning("No files found or all were filtered out.")
        return ""

    logging.info(f"Processing {len(processed_files)} files.")

    # Add header with timestamp
    title = "Code Export"
    description = f"Exported {len(processed_files)} files for LLM analysis."
    markdown_parts.append(create_markdown_header(title, description))

    for file_path in processed_files:
        content = safe_read_file(file_path)
        if content is None:
            continue
        
        # Determine language for syntax highlighting
        lang = get_language_from_extension(file_path)
        
        # Add file header
        file_header = f"## File: `{file_path}`"
        
        markdown_parts.append(f"{file_header}\n")
        
        # Add content in code block
        markdown_parts.append(f"```{lang}\n")
        markdown_parts.append(content)
        markdown_parts.append("\n```\n")

    return "\n".join(markdown_parts)




```

## File: `llm_export.py`

```python

#!/usr/bin/env python3
"""
LLM Context Export Tool

Export directory structures and/or code files to markdown format optimized
for Large Language Model consumption with advanced configuration management.
"""

import sys
import argparse
from pathlib import Path
from typing import List, Optional
import logging
from io import StringIO

from utils import (
    ContextExportError, setup_logging, safe_write_output, 
    create_markdown_header
)
from config import ConfigManager, ExportConfig, PRESET_CONFIGS, merge_presets, parse_preset_chain

# Import functionality from individual tools
from export_file_structure import generate_tree
from export_to_md import create_markdown_from_paths


def export_structure_and_code(
    paths: List[Path], 
    config: ExportConfig,
    include_structure: bool = True,
    include_code: bool = True
) -> str:
    """
    Export both directory structure and code files in a unified format.
    
    Args:
        paths: List of paths to process
        config: Export configuration
        include_structure: Whether to include directory structure
        include_code: Whether to include code files
        
    Returns:
        Generated markdown content
    """
    content_parts = []
    
    # Add main header with timestamp
    title = "LLM Context Export"
    description = f"Combined export of directory structure and code files."
    content_parts.append(create_markdown_header(title, description))
    
    # Process each path
    for path in paths:
        if path.is_dir():
            content_parts.append(f"## Path: `{path}`\n\n")
            
            # Add directory structure if requested
            if include_structure:
                content_parts.append("### Directory Structure\n\n")
                content_parts.append(f"- `{path.name}/`\n")
                
                tree_output = StringIO()
                generate_tree(path, tree_output, config, prefix="    ")
                content_parts.append(tree_output.getvalue())
                content_parts.append("\n")
            
            # Add code files if requested
            if include_code:
                content_parts.append("### Code Files\n\n")
                code_content = create_markdown_from_paths([path], config)
                if code_content:
                    content_parts.append(code_content)
                else:
                    content_parts.append("*No matching code files found.*\n")
                content_parts.append("\n")
        
        else:
            # Single file
            if include_code:
                code_content = create_markdown_from_paths([path], config)
                if code_content:
                    content_parts.append(code_content)
    
    return "".join(content_parts)


def get_final_config(args: argparse.Namespace) -> ExportConfig:
    """
    Load, merge, and override configuration from all sources.
    
    Args:
        args: Parsed command-line arguments
        
    Returns:
        Final merged configuration
        
    Raises:
        ContextExportError: If configuration loading fails
    """
    config_manager = ConfigManager()
    
    # 1. Load from preset if provided
    if args.preset:
        preset_names = parse_preset_chain(args.preset)
        
        # Validate all preset names
        invalid_presets = [name for name in preset_names if name not in PRESET_CONFIGS]
        if invalid_presets:
            raise ContextExportError(
                f"Invalid preset names: {', '.join(invalid_presets)}. "
                f"Available presets: {', '.join(PRESET_CONFIGS.keys())}"
            )
        
        if len(preset_names) == 1:
            config = PRESET_CONFIGS[preset_names[0]]
            logging.info(f"Using preset configuration: {preset_names[0]}")
        else:
            config = merge_presets(*preset_names)
            logging.info(f"Using merged preset configurations: {' + '.join(preset_names)}")
    else:
        # 2. Load from file or environment
        config_file = Path(args.config) if args.config else None
        config = config_manager.load_config(config_file)
    
    # 3. Override with command-line arguments
    if args.extensions:
        config.file_extensions = config_manager._parse_extensions(args.extensions)
    if args.ignore:
        additional_ignore = {
            pattern.strip() for pattern in args.ignore.split(',') if pattern.strip()
        }
        config.ignore_patterns.update(additional_ignore)
    if args.max_size is not None:
        config.max_file_size_mb = args.max_size
    if args.max_depth is not None:
        config.max_depth = args.max_depth
    if args.include_hidden:
        config.include_hidden = True
    if args.log_level:
        config.log_level = args.log_level
    if args.verbose:
        config.verbose = True
    
    # 4. Save config if requested
    if args.save_config:
        config_manager.save_config(Path(args.save_config), config)
        logging.info(f"Configuration saved to: {args.save_config}")
    
    return config


def main() -> None:
    """Main function for the CLI tool."""
    parser = argparse.ArgumentParser(
        description="""
        LLM Context Export Tool
        
        Export directory structures and/or code files to markdown format optimized
        for Large Language Model consumption. Supports multiple export modes,
        configurable filtering, and preset configurations for different languages.
        """,
        formatter_class=argparse.RawTextHelpFormatter
    )
    
    # Positional arguments
    parser.add_argument(
        'paths',
        nargs='*',
        help="List of files or directories to process."
    )
    
    # Export mode selection
    mode_group = parser.add_argument_group('Export Modes')
    mode_group.add_argument(
        '--structure-only',
        action='store_true',
        help="Export only directory structure (no code files)."
    )
    mode_group.add_argument(
        '--code-only',
        action='store_true',
        help="Export only code files (no directory structure)."
    )
    
    # Output options
    output_group = parser.add_argument_group('Output Options')
    output_group.add_argument(
        '-o', '--output',
        type=str,
        help="Output file path. If not provided, prints to stdout."
    )
    
    # Configuration options
    config_group = parser.add_argument_group('Configuration')
    config_group.add_argument(
        '-c', '--config',
        type=str,
        help="Path to configuration file."
    )
    config_group.add_argument(
        '--preset',
        type=str,
        help="Use a preset configuration. Supports chaining with '+' or ',' (e.g., 'python+docs' or 'web,javascript')."
    )
    config_group.add_argument(
        '--save-config',
        type=str,
        help="Save current configuration to specified file."
    )
    
    # File filtering options
    filter_group = parser.add_argument_group('File Filtering')
    filter_group.add_argument(
        '--extensions',
        type=str,
        help="Comma-separated list of file extensions (e.g., '.py,.js,.ts')."
    )
    filter_group.add_argument(
        '--ignore',
        type=str,
        help="Comma-separated list of patterns to ignore."
    )
    filter_group.add_argument(
        '--max-size',
        type=float,
        help="Maximum file size in MB."
    )
    filter_group.add_argument(
        '--max-depth',
        type=int,
        help="Maximum directory depth to traverse."
    )
    filter_group.add_argument(
        '--include-hidden',
        action='store_true',
        help="Include hidden files and directories (starting with '.')."
    )
    filter_group.add_argument(
        '--log-level',
        type=str,
        choices=['DEBUG', 'INFO', 'WARNING', 'ERROR'],
        help="Set logging level (DEBUG, INFO, WARNING, ERROR)."
    )
    
    # Utility options
    util_group = parser.add_argument_group('Utility Options')
    util_group.add_argument(
        '-v', '--verbose',
        action='store_true',
        help="Enable verbose logging."
    )
    util_group.add_argument(
        '--list-presets',
        action='store_true',
        help="List available preset configurations and exit."
    )
    
    args = parser.parse_args()
    
    # Handle list presets
    if args.list_presets:
        print("Available preset configurations:")
        for name, preset in PRESET_CONFIGS.items():
            print(f"  {name}: {', '.join(sorted(preset.file_extensions))}")
        sys.exit(0)
    
    # Validate that paths are provided when not listing presets
    if not args.paths:
        parser.error("the following arguments are required: paths")
    
    # Setup logging
    setup_logging(args.verbose)
    
    # Load and configure settings
    try:
        config = get_final_config(args)
    except ContextExportError as e:
        logging.error(f"Configuration error: {e}")
        sys.exit(1)
    
    # Validate paths
    try:
        validated_paths = []
        for path_str in args.paths:
            path = Path(path_str)
            if not path.exists():
                logging.error(f"Path does not exist: {path}")
                sys.exit(1)
            validated_paths.append(path)
    except Exception as e:
        logging.error(f"Path validation error: {e}")
        sys.exit(1)
    
    # Determine export modes
    include_structure = not args.code_only
    include_code = not args.structure_only
    
    if not include_structure and not include_code:
        logging.error("Cannot exclude both structure and code. Choose one mode.")
        sys.exit(1)
    
    # Prepare output
    output_path = Path(args.output) if args.output else None
    
    logging.info(f"Processing {len(validated_paths)} path(s)")
    logging.info(f"Export mode: structure={include_structure}, code={include_code}")
    if output_path:
        logging.info(f"Output will be written to: {output_path}")
    
    try:
        # Generate markdown content
        content = export_structure_and_code(
            validated_paths, 
            config, 
            include_structure, 
            include_code
        )
        
        if not content:
            logging.warning("No content generated")
            sys.exit(1)
        
        # Write output
        success = safe_write_output(content, output_path)
        
        if not success:
            sys.exit(1)
        
        if output_path:
            logging.info("Export completed successfully!")
        
    except ContextExportError as e:
        logging.error(f"Export error: {e}")
        sys.exit(1)
    except Exception as e:
        logging.error(f"Unexpected error: {e}")
        if config.verbose:
            import traceback
            traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()

```

## File: `README.md`

```markdown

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

```

## File: `TASK_LIST.md`

```markdown

Here is the objective-based task list for your AI coding agent.

## AI Agent Task List: Refactor LLM Export Tools

This plan outlines the necessary steps to refactor the codebase for better modularity, simplicity, and consistency.

---

### Objective 1: Unify Directory Traversal Logic 🌳

**Goal**: Create a single utility for recursively walking directories and filtering paths to eliminate redundant logic.

-   [ ] **Create `walk_project` Utility**:
    -   [ ] In `utils.py`, implement a new generator function `walk_project(path, config, ...)`.
    -   [ ] This function should handle recursion and incorporate all filtering logic: `max_depth`, `include_hidden`, and `ignore_patterns`.
    -   [ ] Ensure it yields both directories and files that meet the criteria.

-   [ ] **Refactor `export_file_structure.py`**:
    -   [ ] Modify the `generate_tree` function to use the new `utils.walk_project` generator instead of `dir_path.iterdir()`.
    -   [ ] Remove the now-redundant manual filtering logic from `generate_tree`.

-   [ ] **Refactor `export_to_md.py`**:
    -   [ ] Modify `find_files_by_extensions` in `utils.py` to become a simple filter that consumes the `utils.walk_project` generator. It should only check if a yielded path is a file and has the correct extension.
    -   [ ] Confirm `create_markdown_from_paths` works correctly with the refactored utility.

---

### Objective 2: Simplify Main Application Control Flow ⚙️

**Goal**: Decompose the `main` function in `llm_export.py` by extracting configuration management into a dedicated function.

-   [ ] **Implement `get_final_config` Function**:
    -   [ ] In `llm_export.py`, create a new function `get_final_config(args) -> ExportConfig`.
    -   [ ] Move all logic for loading presets, loading from files/env, and overriding with CLI arguments into this function.
    -   [ ] The function should return a single, fully merged `ExportConfig` object.

-   [ ] **Refactor `main` Function**:
    -   [ ] In `llm_export.py`, simplify the `main` function by replacing the configuration logic with a single call to `get_final_config(args)`.
    -   [ ] The `main` function should now primarily be responsible for parsing args, calling the config helper, validating paths, and orchestrating the final export.

---

### Objective 3: Centralize Configuration Value Parsing 🧩

**Goal**: Ensure that configuration values are parsed consistently by a single, authoritative method.

-   [ ] **Update `_parse_extensions` Method**:
    -   [ ] In `config.py`, modify the `ConfigManager._parse_extensions` method to be the sole source of truth for parsing comma-separated extension strings.
    -   [ ] Ensure it correctly handles adding a leading dot (`.`) and filters empty entries.

-   [ ] **Update `llm_export.py`**:
    -   [ ] In the new `get_final_config` function, ensure the override for `--extensions` calls the centralized `config_manager._parse_extensions` method instead of implementing its own logic.

---

### Objective 4: Streamline File Processing Logic 📄

**Goal**: Reduce complexity in `export_to_md.py` by merging a single-use function into its caller.

-   [ ] **Refactor `create_markdown_from_paths`**:
    -   [ ] In `export_to_md.py`, remove the `filter_files_by_size` function.
    -   [ ] Integrate its size-checking logic directly into the loop within `create_markdown_from_paths` that iterates over the files found by the traversal utility.

---

### Objective 5: Final Verification ✅

**Goal**: Ensure all changes are integrated correctly and the tool's behavior is unchanged.

-   [ ] **Review and Test**:
    -   [ ] Manually run the `llm_export.py` script with several different arguments (`--preset`, `--structure-only`, `--ignore`, etc.) to confirm that the refactored code produces the same output as the original.
    -   [ ] Verify that all parts of the project still work together as expected.

```

## File: `utils.py`

```python

#!/usr/bin/env python3
"""
Shared utilities for LLM context export tools.

This module provides common functionality for file processing, error handling,
and output management used across the context export tools.
"""

import sys
from pathlib import Path
from typing import List, Set, Optional, Generator, TextIO, Union
import logging


class ContextExportError(Exception):
    """Custom exception for context export operations."""
    pass


def setup_logging(verbose: bool = False) -> None:
    """Configure logging for the application."""
    level = logging.DEBUG if verbose else logging.INFO
    logging.basicConfig(
        level=level,
        format='%(levelname)s: %(message)s',
        stream=sys.stderr
    )


def validate_paths(paths: List[str]) -> List[Path]:
    """
    Validate and convert string paths to Path objects.
    
    Args:
        paths: List of path strings to validate
        
    Returns:
        List of validated Path objects
        
    Raises:
        ContextExportError: If any path is invalid
    """
    validated_paths = []
    for path_str in paths:
        path = Path(path_str)
        if not path.exists():
            raise ContextExportError(f"Path does not exist: {path}")
        validated_paths.append(path)
    return validated_paths


def is_hidden_file_or_dir(path: Path) -> bool:
    """
    Check if any part of the path represents a hidden file or directory.
    
    Hidden files/directories are those that start with a dot (.).
    
    Args:
        path: Path to check
        
    Returns:
        True if any part of the path is hidden (starts with '.')
    """
    return any(part.startswith('.') for part in path.parts)


def path_matches_pattern(file_path: Path, pattern: str, base_path: Path) -> bool:
    """
    Check if a file path matches an ignore pattern using proper path matching.
    
    Args:
        file_path: The file path to check
        pattern: The ignore pattern (e.g., "config-examples/file.json")
        base_path: Base path to make file_path relative to
        
    Returns:
        True if the path matches the pattern
    """
    try:
        relative_path = file_path.relative_to(base_path)
        return relative_path.match(pattern)
    except ValueError:
        # file_path is not relative to base_path
        return False


def filter_hidden_items(items: List[Path], include_hidden: bool) -> List[Path]:
    """
    Filter out hidden files and directories if not configured to show them.
    
    Args:
        items: List of paths to filter
        include_hidden: Whether to include hidden files and directories (starting with '.')
        
    Returns:
        Filtered list of paths
    """
    if include_hidden:
        return items
    return [item for item in items if not item.name.startswith('.')]


def walk_project(
    path: Path, 
    ignore_patterns: Optional[Set[str]] = None,
    include_hidden: bool = True,
    max_depth: Optional[int] = None,
    current_depth: int = 0,
    base_path: Optional[Path] = None
) -> Generator[Path, None, None]:
    """
    Recursively walk a directory, yielding files and directories that match criteria.
    
    This unified function consolidates directory traversal logic used by both
    structure export and file finding operations.
    
    Args:
        path: Path to walk (file or directory)
        ignore_patterns: Set of patterns to ignore
        include_hidden: Whether to include hidden files and directories
        max_depth: Maximum directory depth (None for unlimited)
        current_depth: Current recursion depth (internal use)
        base_path: Base path for relative pattern matching
        
    Yields:
        Path objects for files and directories that meet the criteria
    """
    ignore_patterns = ignore_patterns or set()
    base_path = base_path or path
    
    # Check depth limit
    if max_depth is not None and current_depth >= max_depth:
        return
    
    # Check if this path should be ignored
    if any(path_matches_pattern(path, pattern, base_path) for pattern in ignore_patterns):
        return
        
    # Check hidden file filtering
    if not include_hidden and is_hidden_file_or_dir(path):
        return
    
    # Yield the current path
    yield path
    
    # If it's a directory, recurse into it
    if path.is_dir():
        try:
            # Get directory contents
            items = list(path.iterdir())
            
            # Sort items for consistent order: directories first, then files
            items.sort(key=lambda p: (p.is_file(), p.name.lower()))
            
            # Recursively walk each item
            for item in items:
                yield from walk_project(
                    item,
                    ignore_patterns,
                    include_hidden,
                    max_depth,
                    current_depth + 1,
                    base_path
                )
        except (PermissionError, OSError) as e:
            logging.warning(f"Could not access {path}: {e}")


def find_files_by_extensions(
    paths: List[Path], 
    extensions: Set[str],
    ignore_patterns: Optional[Set[str]] = None,
    include_hidden: bool = True
) -> Generator[Path, None, None]:
    """
    Find files with specified extensions in given paths using unified traversal.
    
    Args:
        paths: List of paths to search (files or directories)
        extensions: Set of file extensions to match (e.g., {'.py', '.md'})
        ignore_patterns: Optional set of patterns to ignore
        include_hidden: Whether to include hidden files and directories (starting with '.')
        
    Yields:
        Path objects for matching files
    """
    for path in paths:
        # For individual files, check if they match criteria directly
        if path.is_file():
            base_path = path.parent if path.parent != path else Path('.')
            # Use walk_project for consistent filtering, even for single files
            for found_path in walk_project(path, ignore_patterns, include_hidden, base_path=base_path):
                if found_path.is_file() and found_path.suffix.lower() in extensions:
                    yield found_path
        elif path.is_dir():
            # Use unified traversal for directories
            for found_path in walk_project(path, ignore_patterns, include_hidden):
                if found_path.is_file() and found_path.suffix.lower() in extensions:
                    yield found_path


def safe_read_file(file_path: Path) -> Optional[str]:
    """
    Safely read a file with error handling.
    
    Args:
        file_path: Path to the file to read
        
    Returns:
        File contents as string, or None if read failed
    """
    try:
        return file_path.read_text(encoding='utf-8')
    except (IOError, OSError, UnicodeDecodeError) as e:
        logging.error(f"Error reading file {file_path}: {e}")
        return None


def safe_write_output(
    content: str, 
    output_path: Optional[Path] = None
) -> bool:
    """
    Safely write content to file or stdout.
    
    Args:
        content: Content to write
        output_path: Optional output file path. If None, writes to stdout
        
    Returns:
        True if successful, False otherwise
    """
    try:
        if output_path:
            output_path.write_text(content, encoding='utf-8')
            logging.info(f"Successfully wrote output to: {output_path}")
            return True
        else:
            print(content)
            return True
    except (IOError, OSError) as e:
        logging.error(f"Error writing output: {e}")
        return False


def get_language_from_extension(file_path: Path) -> str:
    """
    Determine the programming language from file extension for markdown code blocks.
    
    Args:
        file_path: Path to the file
        
    Returns:
        Language identifier for markdown code blocks
    """
    extension_map = {
        '.py': 'python',
        '.js': 'javascript',
        '.ts': 'typescript',
        '.jsx': 'jsx',
        '.tsx': 'tsx',
        '.ex': 'elixir',
        '.exs': 'elixir',
        '.heex': 'html-eex',
        '.eex': 'html-eex',
        '.html': 'html',
        '.css': 'css',
        '.scss': 'scss',
        '.sass': 'sass',
        '.java': 'java',
        '.cpp': 'cpp',
        '.c': 'c',
        '.h': 'c',
        '.hpp': 'cpp',
        '.rs': 'rust',
        '.go': 'go',
        '.rb': 'ruby',
        '.php': 'php',
        '.sql': 'sql',
        '.sh': 'bash',
        '.yml': 'yaml',
        '.yaml': 'yaml',
        '.json': 'json',
        '.xml': 'xml',
        '.md': 'markdown',
        '.txt': 'text',
        '.gd': 'gdscript',
        '.cs': 'csharp',
        '.tres': 'text',
        '.tscn': 'text',
        '.godot': 'text',
        '.cfg': 'ini',
        '.import': 'text'
    }
    
    return extension_map.get(file_path.suffix.lower(), 'text')


def format_file_size(size_bytes: int) -> str:
    """
    Format file size in human-readable format.
    
    Args:
        size_bytes: Size in bytes
        
    Returns:
        Formatted size string
    """
    for unit in ['B', 'KB', 'MB', 'GB']:
        if size_bytes < 1024.0:
            return f"{size_bytes:.1f} {unit}"
        size_bytes /= 1024.0
    return f"{size_bytes:.1f} TB"


def create_markdown_header(title: str, description: str = "") -> str:
    """
    Create a standardized markdown header for exported files.
    
    Args:
        title: Title for the document
        description: Optional description
        
    Returns:
        Formatted markdown header
    """
    header = f"# {title}\n\n"
    if description:
        header += f"{description}\n\n"
    
    from datetime import datetime
    header += f"*Generated on {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}*\n\n"
    
    return header

```

