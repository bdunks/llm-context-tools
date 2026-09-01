#!/usr/bin/env python3
"""
Code file export tool with improved configuration and extensibility.

This tool exports source code files to a single Markdown document,
optimized for Large Language Model consumption.
"""

from pathlib import Path
from typing import List
import logging

# Module-level logger - does not configure root logger
logger = logging.getLogger("llm_export")

from utils import (
    walk_project, safe_read_file, get_language_from_extension,
    create_markdown_header, format_file_size
)
from config import ExportConfig



def create_markdown_from_paths(
    paths: List[Path],
    config: ExportConfig,
    include_header: bool = True
) -> str:
    """
    Generate a single Markdown string from a list of file/directory paths.

    Args:
        paths: List of paths to process
        config: Export configuration
        include_header: Whether to include the "Code Export" header (default True)

    Returns:
        Generated markdown content
    """
    markdown_parts = []

    pattern_summary = f"{len(config.include_patterns)} include patterns" if config.include_patterns else "all files"
    logger.info(f"Searching for files matching {pattern_summary} in: {paths}")

    # Find all matching files using walk_project with pattern-based filtering
    processed_files = []
    max_size_bytes = config.max_file_size_mb * 1024 * 1024

    # Process each path
    for path in paths:
        # Use walk_project which handles pattern filtering internally
        for found_path in walk_project(path, config):
            # Only process files (not directories)
            if not found_path.is_file():
                continue

            try:
                if found_path.stat().st_size <= max_size_bytes:
                    processed_files.append(found_path)
                else:
                    logger.warning(
                        f"Skipping large file: {found_path} "
                        f"({format_file_size(found_path.stat().st_size)})"
                    )
            except OSError as e:
                logger.warning(f"Could not check size of {found_path}: {e}")
    
    if not processed_files:
        logger.warning("No files found or all were filtered out.")
        return ""

    logger.info(f"Processing {len(processed_files)} files.")

    # Add header with timestamp (optional)
    if include_header:
        title = "Code Export"
        description = f"Exported {len(processed_files)} files for LLM analysis."
        markdown_parts.append(create_markdown_header(title, description))

    for file_path in processed_files:
        content = safe_read_file(file_path)
        if content is None:
            continue
        
        # Determine language for syntax highlighting
        lang = get_language_from_extension(file_path)
        
        # Add file header
        file_header = f"## File: `{file_path}`"
        
        markdown_parts.append(f"{file_header}\n")
        
        # Add content in code block
        markdown_parts.append(f"```{lang}\n")
        markdown_parts.append(content)
        markdown_parts.append("\n```\n")

    return "\n".join(markdown_parts)


