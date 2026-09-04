"""Library module -- project traversal with pattern-based include/exclude filtering."""

from __future__ import annotations

from pathlib import Path
from typing import List, Optional, Generator, TYPE_CHECKING
import logging

from .patterns import matches_any

if TYPE_CHECKING:
    from .config import ExportConfig

# Module-level logger - does not configure root logger
logger = logging.getLogger(__name__)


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


def should_exclude_path(path: Path, config: "ExportConfig", base_path: Path) -> bool:
    """Check if path should be excluded based on configuration.

    Args:
        path: Path to check
        config: Export configuration with exclude_patterns
        base_path: Base path for relative matching

    Returns:
        True if path should be excluded
    """
    return matches_any(path, config.exclude_patterns, base_path)


def should_include_path(path: Path, config: "ExportConfig", base_path: Path) -> bool:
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
    config: "ExportConfig",
    current_depth: int = 0,
    base_path: Optional[Path] = None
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
                    config,
                    current_depth + 1,
                    base_path
                )
        except (PermissionError, OSError) as e:
            logger.warning(f"Could not access {path}: {e}")
