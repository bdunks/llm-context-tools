#!/usr/bin/env python3
"""
Shared utilities for LLM context export tools.

This module provides common functionality for file processing, error handling,
and output management used across the context export tools.
"""

import sys
from pathlib import Path
from typing import List, Set, Optional, Generator, TextIO, Union, TYPE_CHECKING
import logging

if TYPE_CHECKING:
    from config import ExportConfig
    from patterns import Pattern

# Module-level logger - does not configure root logger
logger = logging.getLogger("llm_export")


class ContextExportError(Exception):
    """Custom exception for context export operations."""
    pass


def setup_logging(verbose: bool = False) -> None:
    """
    Configure logging for the CLI application.

    This should only be called from the CLI entry point, not when
    importing as a library.
    """
    level = logging.DEBUG if verbose else logging.INFO
    logging.basicConfig(
        level=level,
        format='%(levelname)s: %(message)s',
        stream=sys.stderr
    )
    # Also set level on our module logger
    logger.setLevel(level)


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


def should_exclude_path(path: Path, config: "ExportConfig", base_path: Path) -> bool:
    """Check if path should be excluded based on configuration.

    Args:
        path: Path to check
        config: Export configuration with exclude_patterns
        base_path: Base path for relative matching

    Returns:
        True if path should be excluded
    """
    from patterns import matches_any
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
    from patterns import matches_any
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
        >>> from config import ExportConfig
        >>> from patterns import Pattern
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


# Removed: find_files_by_extensions()
# File filtering is now handled entirely within walk_project() using pattern-based
# configuration. Use walk_project() directly with include_patterns set in ExportConfig.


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
        logger.error(f"Error reading file {file_path}: {e}")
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
            logger.info(f"Successfully wrote output to: {output_path}")
            return True
        else:
            print(content)
            return True
    except (IOError, OSError) as e:
        logger.error(f"Error writing output: {e}")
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