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

from patterns import Pattern, pattern_list_from_mixed

# Module-level logger - does not configure root logger
logger = logging.getLogger("llm_export")


@dataclass
class ExportConfig:
    """Configuration class for context export tools.

    v2.0 uses pattern-based filtering instead of file_extensions and ignore_patterns.
    """

    # Pattern-based file filtering (v2.0+)
    include_patterns: List[Pattern] = field(default_factory=list)
    exclude_patterns: List[Pattern] = field(default_factory=list)

    # File processing settings
    max_file_size_mb: float = 10.0

    # Directory structure settings
    include_hidden: bool = False
    max_depth: Optional[int] = None

    # Content customization settings
    context: Optional[str] = None
    request: Optional[str] = None

    # Logging and verbosity
    verbose: bool = False
    log_level: str = "INFO"

    def to_dict(self) -> Dict[str, Any]:
        """Convert config to dictionary for JSON serialization."""
        result = {}
        for key, value in asdict(self).items():
            if key in ("include_patterns", "exclude_patterns"):
                # Serialize Pattern objects
                result[key] = [p.to_dict() if hasattr(p, 'to_dict') else p for p in value]
            else:
                result[key] = value
        return result

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "ExportConfig":
        """Create config from dictionary, supporting both v1 and v2 formats."""
        # Convert pattern lists (support both strings and dicts)
        if "include_patterns" in data:
            data["include_patterns"] = pattern_list_from_mixed(data["include_patterns"])
        if "exclude_patterns" in data:
            data["exclude_patterns"] = pattern_list_from_mixed(data["exclude_patterns"])

        # Handle legacy v1 format: file_extensions -> include_patterns
        if "file_extensions" in data:
            logger.warning(
                "Config uses deprecated 'file_extensions' field. "
                "Please migrate to 'include_patterns'. Run: python migrate_config.py"
            )
            # Convert extensions to include patterns
            extensions = data.pop("file_extensions")
            if isinstance(extensions, (list, set)):
                legacy_includes = [Pattern(f"**/*{ext}", "glob") for ext in extensions]
                data.setdefault("include_patterns", []).extend(legacy_includes)

        # Handle legacy v1 format: ignore_patterns -> exclude_patterns
        if "ignore_patterns" in data:
            logger.warning(
                "Config uses deprecated 'ignore_patterns' field. "
                "Please migrate to 'exclude_patterns'. Run: python migrate_config.py"
            )
            # Convert ignore patterns to exclude patterns
            patterns = data.pop("ignore_patterns")
            if isinstance(patterns, (list, set)):
                legacy_excludes = [
                    Pattern(f"**/{p}" if not p.startswith("*") else p, "glob")
                    for p in patterns
                ]
                data.setdefault("exclude_patterns", []).extend(legacy_excludes)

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
                    logger.info(f"Found config file: {config_path}")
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
            logger.info(f"Loaded configuration from: {config_path}")

        except (json.JSONDecodeError, IOError) as e:
            logger.warning(f"Failed to load config file {config_path}: {e}")

    def _load_from_environment(self) -> None:
        """Load configuration from environment variables."""
        env_mappings = {
            "LLM_EXPORT_INCLUDE": ("include_patterns", self._parse_include_patterns),
            "LLM_EXPORT_EXCLUDE": ("exclude_patterns", self._parse_exclude_patterns),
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
                    if attr_name in ("include_patterns", "exclude_patterns"):
                        # Extend existing patterns instead of replacing
                        getattr(self.config, attr_name).extend(parsed_value)
                    else:
                        setattr(self.config, attr_name, parsed_value)
                    logger.debug(f"Set {attr_name} from environment: {parsed_value}")
                except (ValueError, TypeError) as e:
                    logger.warning(f"Failed to parse {env_var}={env_value}: {e}")

    def _merge_config_data(self, data: Dict[str, Any]) -> None:
        """Merge configuration data into existing config."""
        for key, value in data.items():
            if hasattr(self.config, key):
                if key in ["include_patterns", "exclude_patterns"]:
                    # Convert to Pattern objects if needed
                    if isinstance(value, list):
                        patterns = pattern_list_from_mixed(value)
                        setattr(self.config, key, patterns)
                    else:
                        setattr(self.config, key, value)
                else:
                    setattr(self.config, key, value)
            else:
                logger.warning(f"Unknown configuration option: {key}")

    def save_config(self, config_path: Path, config: ExportConfig = None) -> None:
        """Save configuration to file."""
        try:
            config_to_save = config or self.config
            config_dict = config_to_save.to_dict()
            with open(config_path, "w", encoding="utf-8") as f:
                json.dump(config_dict, f, indent=2, sort_keys=True)
            logger.info(f"Saved configuration to: {config_path}")
        except IOError as e:
            logger.error(f"Failed to save config to {config_path}: {e}")

    @staticmethod
    def _parse_include_patterns(value: str) -> List[Pattern]:
        """Parse include patterns from comma-separated string."""
        pattern_strings = [p.strip() for p in value.split(",") if p.strip()]
        return [Pattern(pattern=p, type="glob") for p in pattern_strings]

    @staticmethod
    def _parse_exclude_patterns(value: str) -> List[Pattern]:
        """Parse exclude patterns from comma-separated string."""
        pattern_strings = [p.strip() for p in value.split(",") if p.strip()]
        return [Pattern(pattern=p, type="glob") for p in pattern_strings]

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


# Preset configurations for common use cases (v2.0 - pattern-based)
PRESET_CONFIGS = {
    "python": ExportConfig(
        include_patterns=[
            Pattern("**/*.py", "glob"),
            Pattern("**/*.pyx", "glob"),
            Pattern("**/*.pyi", "glob"),
        ],
        exclude_patterns=[
            Pattern("**/__pycache__", "glob"),
            Pattern("**/.pytest_cache", "glob"),
            Pattern("**/.mypy_cache", "glob"),
            Pattern("**/.coverage", "glob"),
            Pattern("**/dist", "glob"),
            Pattern("**/build", "glob"),
            Pattern("**/.venv", "glob"),
            Pattern("**/venv", "glob"),
        ],
    ),
    "javascript": ExportConfig(
        include_patterns=[
            Pattern("**/*.js", "glob"),
            Pattern("**/*.jsx", "glob"),
            Pattern("**/*.ts", "glob"),
            Pattern("**/*.tsx", "glob"),
            Pattern("**/*.mjs", "glob"),
        ],
        exclude_patterns=[
            Pattern("**/node_modules", "glob"),
            Pattern("**/dist", "glob"),
            Pattern("**/build", "glob"),
            Pattern("**/.next", "glob"),
            Pattern("**/.nuxt", "glob"),
            Pattern("**/coverage", "glob"),
        ],
    ),
    "web": ExportConfig(
        include_patterns=[
            Pattern("**/*.html", "glob"),
            Pattern("**/*.css", "glob"),
            Pattern("**/*.scss", "glob"),
            Pattern("**/*.sass", "glob"),
            Pattern("**/*.js", "glob"),
            Pattern("**/*.jsx", "glob"),
            Pattern("**/*.ts", "glob"),
            Pattern("**/*.tsx", "glob"),
        ],
        exclude_patterns=[
            Pattern("**/node_modules", "glob"),
            Pattern("**/dist", "glob"),
            Pattern("**/build", "glob"),
            Pattern("**/.next", "glob"),
            Pattern("**/.nuxt", "glob"),
            Pattern("**/coverage", "glob"),
        ],
    ),
    "elixir": ExportConfig(
        include_patterns=[
            Pattern("**/*.ex", "glob"),
            Pattern("**/*.exs", "glob"),
            Pattern("**/*.heex", "glob"),
            Pattern("**/*.eex", "glob"),
        ],
        exclude_patterns=[
            Pattern("**/_build", "glob"),
            Pattern("**/deps", "glob"),
            Pattern("**/.elixir_ls", "glob"),
            Pattern("**/cover", "glob"),
        ],
    ),
    "docs": ExportConfig(
        include_patterns=[
            Pattern("**/*.md", "glob"),
            Pattern("**/*.rst", "glob"),
            Pattern("**/*.txt", "glob"),
            Pattern("**/*.adoc", "glob"),
        ],
        exclude_patterns=[
            Pattern("**/.git", "glob"),
            Pattern("**/_site", "glob"),
            Pattern("**/_build", "glob"),
            Pattern("**/node_modules", "glob"),
        ],
    ),
    "godot": ExportConfig(
        include_patterns=[
            Pattern("**/*.gd", "glob"),
            Pattern("**/*.cs", "glob"),
            Pattern("**/*.tres", "glob"),
            Pattern("**/*.tscn", "glob"),
            Pattern("**/*.godot", "glob"),
            Pattern("**/*.cfg", "glob"),
            Pattern("**/*.import", "glob"),
        ],
        exclude_patterns=[
            Pattern("**/.godot", "glob"),
            Pattern("**/.import", "glob"),
            Pattern("**/.tmp", "glob"),
            Pattern("**/addons", "glob"),
            Pattern("**/builds", "glob"),
            Pattern("**/export_presets.cfg", "glob"),
            Pattern("**/reports", "glob"),
            Pattern("**/.mono", "glob"),
            Pattern("**/bin", "glob"),
            Pattern("**/obj", "glob"),
            Pattern("**/.vs", "glob"),
        ],
        max_file_size_mb=5.0,
        include_hidden=False,
    ),
}


def merge_presets(*preset_names: str) -> ExportConfig:
    """
    Merge multiple preset configurations into a single configuration.

    Later presets override earlier ones for conflicting settings.
    Include and exclude patterns are combined (all patterns from all presets).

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

    # Start with empty config
    merged_config = ExportConfig()
    merged_include_patterns = []
    merged_exclude_patterns = []

    # Merge each preset in order
    for preset_name in preset_names:
        preset = PRESET_CONFIGS[preset_name]

        # Combine include and exclude patterns
        merged_include_patterns.extend(preset.include_patterns)
        merged_exclude_patterns.extend(preset.exclude_patterns)

        # Override other settings with the latest preset's values
        merged_config.max_file_size_mb = preset.max_file_size_mb
        merged_config.include_hidden = preset.include_hidden
        merged_config.max_depth = preset.max_depth
        merged_config.verbose = preset.verbose
        merged_config.log_level = preset.log_level

    # Set the combined patterns
    merged_config.include_patterns = merged_include_patterns
    merged_config.exclude_patterns = merged_exclude_patterns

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
