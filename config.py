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

# Module-level logger - does not configure root logger
logger = logging.getLogger("llm_export")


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

    # Content customization settings
    context: Optional[str] = None
    request: Optional[str] = None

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
                    logger.debug(f"Set {attr_name} from environment: {parsed_value}")
                except (ValueError, TypeError) as e:
                    logger.warning(f"Failed to parse {env_var}={env_value}: {e}")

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
