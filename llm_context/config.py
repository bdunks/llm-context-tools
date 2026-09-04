"""Library module -- the ExportConfig dataclass and multi-source config loading."""

import os
import json
from pathlib import Path
from typing import Dict, Optional, Any, List
from dataclasses import dataclass, field, asdict
import logging

from .patterns import Pattern, pattern_list_from_mixed

# Module-level logger - does not configure root logger
logger = logging.getLogger(__name__)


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
                "Config uses deprecated 'file_extensions' field; use 'include_patterns' "
                "with bare glob patterns like '*.py'."
            )
            # Convert extensions to include patterns
            extensions = data.pop("file_extensions")
            if isinstance(extensions, (list, set)):
                legacy_includes = [Pattern(f"**/*{ext}", "glob") for ext in extensions]
                data.setdefault("include_patterns", []).extend(legacy_includes)

        # Handle legacy v1 format: ignore_patterns -> exclude_patterns
        if "ignore_patterns" in data:
            logger.warning(
                "Config uses deprecated 'ignore_patterns' field; use 'exclude_patterns'."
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
        ".llm-context-config.json",
        "llm-context-config.json",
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
            "LLM_CONTEXT_INCLUDE": ("include_patterns", self._parse_include_patterns),
            "LLM_CONTEXT_EXCLUDE": ("exclude_patterns", self._parse_exclude_patterns),
            "LLM_CONTEXT_MAX_SIZE": ("max_file_size_mb", float),
            "LLM_CONTEXT_VERBOSE": ("verbose", self._parse_bool),
            "LLM_CONTEXT_LOG_LEVEL": ("log_level", str),
            "LLM_CONTEXT_INCLUDE_HIDDEN": ("include_hidden", self._parse_bool),
            "LLM_CONTEXT_MAX_DEPTH": ("max_depth", self._parse_optional_int),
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


def load_config(
    config_file: Optional[Path] = None,
    search_dirs: Optional[List[Path]] = None,
) -> ExportConfig:
    """Load an :class:`ExportConfig` from a file, environment, and defaults.

    Thin convenience wrapper around :class:`ConfigManager` for programmatic use.
    """
    return ConfigManager().load_config(config_file, search_dirs)
