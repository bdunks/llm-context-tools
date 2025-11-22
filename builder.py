#!/usr/bin/env python3
"""
Core markdown building functionality for LLM context export.

This module contains the business logic for assembling markdown output,
separated from the CLI interface for reusability as a library.
"""

import os
from pathlib import Path
from typing import List
import logging

from utils import create_markdown_header
from config import ExportConfig
from export_file_structure import generate_tree
from export_to_md import create_markdown_from_paths

# Module-level logger - does not configure root logger
logger = logging.getLogger("llm_export")


def get_relative_paths(file_paths: List[Path]) -> List[Path]:
    """
    Convert absolute file paths to relative paths from their common parent.

    Args:
        file_paths: List of file paths

    Returns:
        List of relative paths from common parent, or original paths if no common parent
    """
    if not file_paths:
        return []

    if len(file_paths) == 1:
        # For single file, use current directory as base if file is in subdirectory
        file_path = file_paths[0].resolve()
        try:
            return [file_path.relative_to(Path.cwd())]
        except ValueError:
            # File is outside current directory, use absolute path
            return [file_path]

    # Find common parent for multiple files using os.path.commonpath
    resolved_paths = [p.resolve() for p in file_paths]

    try:
        # Use standard library to find common ancestor
        common = Path(os.path.commonpath(resolved_paths))

        # If common path is root or empty, return resolved absolute paths
        if str(common) == "/" or str(common) == ".":
            return resolved_paths

        # Convert all paths to relative from common parent
        return [p.relative_to(common) for p in resolved_paths]
    except (ValueError, OSError):
        # Fallback to absolute paths (e.g., paths on different drives on Windows)
        return resolved_paths


def export_structure_and_code(
    paths: List[Path],
    config: ExportConfig,
    include_structure: bool = True,
    include_code: bool = True
) -> str:
    """
    Export both directory structure and code files in a unified format.

    This is the main entry point for programmatic use of the export functionality.

    Args:
        paths: List of paths to process
        config: Export configuration
        include_structure: Whether to include directory structure
        include_code: Whether to include code files

    Returns:
        Generated markdown content
    """
    content_parts = []

    # Add main header with timestamp and custom context if provided
    title = "Context"
    if config.context:
        description = config.context
    else:
        description = "Review this export of project's directory structure and code files.  It may only be a partial export of relevant elements.  After the context, I will provide requests."
    content_parts.append(create_markdown_header(title, description))

    # Separate directories and files
    dir_paths = [p for p in paths if p.is_dir()]
    file_paths = [p for p in paths if p.is_file()]

    # Pre-compute relative paths for directories
    dir_rel_paths = []
    for path in dir_paths:
        try:
            rel_path = path.resolve().relative_to(Path.cwd())
        except ValueError:
            rel_path = path
        dir_rel_paths.append((path, rel_path))

    # FIRST: Output all directory structures as a map at the top
    if include_structure and dir_paths:
        content_parts.append("## Directory Structure\n\n")
        for path, rel_path in dir_rel_paths:
            content_parts.append(f"### Path: `{rel_path}`\n\n")
            content_parts.append(f"- `{rel_path}/`\n")
            tree_lines = list(generate_tree(path, config, prefix="    "))
            content_parts.append("\n".join(tree_lines))
            content_parts.append("\n\n")

    # Include individual file listing in the structure section
    if include_structure and file_paths:
        content_parts.append("### Individual Files\n\n")
        relative_paths = get_relative_paths(file_paths)
        for rel_path in relative_paths:
            content_parts.append(f"- `{rel_path}`\n")
        content_parts.append("\n")

    # SECOND: Output all code files
    if include_code:
        content_parts.append("## Code Files\n\n")

        has_code = False
        # Code from directories
        for path, rel_path in dir_rel_paths:
            code_content = create_markdown_from_paths([path], config, include_header=False)
            if code_content:
                has_code = True
                content_parts.append(code_content)
                content_parts.append("\n")

        # Code from individual files
        if file_paths:
            code_content = create_markdown_from_paths(file_paths, config, include_header=False)
            if code_content:
                has_code = True
                content_parts.append(code_content)
                content_parts.append("\n")

        # If no code was found at all
        if not has_code:
            content_parts.append("*No matching code files found.*\n")

    # Add custom request section if provided
    if config.request:
        content_parts.append(f"\n# Request\n\n{config.request}\n")

    return "".join(content_parts)
