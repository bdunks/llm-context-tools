#!/usr/bin/env python3
"""
Directory structure export tool with improved error handling and configuration support.

This tool generates visual tree structures for directories optimized for LLM consumption,
using a clean nested list format in Markdown.
"""

from pathlib import Path
from typing import Optional, Generator
import logging

# Module-level logger - does not configure root logger
logger = logging.getLogger("llm_export")

from utils import filter_hidden_items, path_matches_pattern, walk_project
from config import ExportConfig


def generate_tree(
    dir_path: Path,
    config: ExportConfig,
    prefix: str = "",
    current_depth: int = 0,
    base_path: Optional[Path] = None
) -> Generator[str, None, None]:
    """
    Generates a visual tree structure for a directory using unified traversal.

    This is a generator that yields lines of the tree structure, allowing for
    streaming output and flexible composition.

    Args:
        dir_path: Directory path to process
        config: Export configuration
        prefix: Current indentation prefix
        current_depth: Current recursion depth
        base_path: Base path for relative pattern matching (defaults to dir_path)

    Yields:
        Formatted tree lines as strings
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

                yield f"{prefix}{indent}- `{item_name}`"

            except ValueError:
                # Path is not relative to dir_path, skip it
                continue

    except Exception as e:
        yield f"{prefix}- [Error: {e}]"
        logger.error(f"Error generating tree for {dir_path}: {e}")


