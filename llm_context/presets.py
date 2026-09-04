"""Library module -- the named preset catalog and preset-chain merging."""

from typing import List

from .patterns import Pattern
from .config import ExportConfig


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
