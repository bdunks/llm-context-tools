"""Library module -- project traversal with pattern-based include/exclude filtering."""

import logging
from collections.abc import Generator
from pathlib import Path

from .config import ExportConfig
from .patterns import Pattern, matches_any

# Module-level logger - does not configure root logger
logger = logging.getLogger(__name__)

# Dependency, build, cache, and tooling directories that are noise in an LLM
# context export. These are ALWAYS excluded, on top of whatever the config or
# command line specify; they are not serialized into saved configs. Many are
# hidden and thus already skipped unless --include-hidden is set, but listing
# them here keeps them out even in that case.
_DEFAULT_EXCLUDE_GLOBS = (
    # package / dependency directories
    "node_modules",
    "bower_components",
    "jspm_packages",
    "vendor",
    "deps",
    ".venv",
    "venv",
    "env",
    "virtualenv",
    ".bundle",
    # python tooling / caches
    "__pycache__",
    ".pytest_cache",
    ".mypy_cache",
    ".ruff_cache",
    ".tox",
    ".nox",
    ".eggs",
    "*.egg-info",
    # build / output directories
    "dist",
    "build",
    "_build",
    "out",
    "target",
    "bin",
    "obj",
    ".next",
    ".nuxt",
    ".svelte-kit",
    ".output",
    "_site",
    # test / coverage artifacts
    "coverage",
    "htmlcov",
    ".nyc_output",
    # tooling caches / state
    ".cache",
    ".gradle",
    ".terraform",
    ".parcel-cache",
    ".turbo",
    # version control
    ".git",
    ".hg",
    ".svn",
    # editor / OS cruft
    ".idea",
    ".vs",
    ".DS_Store",
    "Thumbs.db",
    # transient files
    "*.log",
    "*.tmp",
)

DEFAULT_EXCLUDE_PATTERNS: list[Pattern] = [
    Pattern(glob, "glob") for glob in _DEFAULT_EXCLUDE_GLOBS
]

# How many bytes to sample when deciding whether a file is text or binary.
_TEXT_SNIFF_BYTES = 8192


def is_probably_text_file(path: Path) -> bool:
    """Return True if ``path`` looks like a text file, False if it looks binary.

    Uses the classic heuristic: read a leading chunk and treat the file as
    binary if it contains a NUL byte. Unreadable files are treated as binary
    (they cannot be rendered anyway). Empty files count as text.
    """
    try:
        with open(path, "rb") as f:
            chunk = f.read(_TEXT_SNIFF_BYTES)
    except OSError as e:
        logger.warning(f"Could not read {path} for text detection: {e}")
        return False
    return b"\x00" not in chunk


def is_hidden_file_or_dir(path: Path) -> bool:
    """
    Check if any part of the path represents a hidden file or directory.

    Hidden files/directories are those that start with a dot (.).

    Args:
        path: Path to check

    Returns:
        True if any part of the path is hidden (starts with '.')
    """
    return any(part.startswith(".") for part in path.parts)


def should_exclude_path(path: Path, config: ExportConfig, base_path: Path) -> bool:
    """Check if path should be excluded based on configuration.

    Args:
        path: Path to check
        config: Export configuration with exclude_patterns
        base_path: Base path for relative matching

    Returns:
        True if path should be excluded
    """
    return matches_any(path, DEFAULT_EXCLUDE_PATTERNS, base_path) or matches_any(
        path, config.exclude_patterns, base_path
    )


def should_include_path(path: Path, config: ExportConfig, base_path: Path) -> bool:
    """Check if path should be included based on configuration.

    Args:
        path: Path to check
        config: Export configuration with include_patterns
        base_path: Base path for relative matching

    Returns:
        True if path should be included (or if no include patterns defined)
    """
    # If no include patterns, include everything (except what's excluded)
    if not config.include_patterns:
        return True
    return matches_any(path, config.include_patterns, base_path)


def filter_hidden_items(items: list[Path], include_hidden: bool) -> list[Path]:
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
    return [item for item in items if not item.name.startswith(".")]


def walk_project(
    path: Path,
    config: ExportConfig,
    current_depth: int = 0,
    base_path: Path | None = None,
) -> Generator[Path, None, None]:
    """
    Recursively walk a directory, yielding files and directories that match criteria.

    This unified function consolidates directory traversal logic using pattern-based
    filtering (v2.0+).

    Args:
        path: Path to walk (file or directory)
        config: Export configuration with include/exclude patterns and other settings
        current_depth: Current recursion depth (internal use)
        base_path: Base path for relative pattern matching

    Yields:
        Path objects for files and directories that meet the criteria

    Examples:
        >>> from llm_context.config import ExportConfig
        >>> from llm_context.patterns import Pattern
        >>> cfg = ExportConfig(
        ...     include_patterns=[Pattern("**/*.py", "glob")],
        ...     exclude_patterns=[Pattern("**/__pycache__", "glob")]
        ... )
        >>> for p in walk_project(Path("src"), cfg):
        ...     print(p)
    """
    base_path = base_path or path

    # Check depth limit
    if config.max_depth is not None and current_depth >= config.max_depth:
        return

    # Check if this path should be excluded (highest priority)
    if should_exclude_path(path, config, base_path):
        return

    # Check hidden file filtering
    if not config.include_hidden and is_hidden_file_or_dir(path):
        return

    # For files, check if they should be included
    if path.is_file():
        if not should_include_path(path, config, base_path):
            return  # File doesn't match any include pattern
        if not is_probably_text_file(path):
            logger.debug(f"Skipping binary file: {path}")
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
                yield from walk_project(item, config, current_depth + 1, base_path)
        except (PermissionError, OSError) as e:
            logger.warning(f"Could not access {path}: {e}")
