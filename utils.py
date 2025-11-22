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
            logger.warning(f"Could not access {path}: {e}")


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