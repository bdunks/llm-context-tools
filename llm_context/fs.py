"""Library module -- safe filesystem reads, writes, and path validation."""

from pathlib import Path
from typing import List, Optional
import logging

from .errors import ContextExportError

# Module-level logger - does not configure root logger
logger = logging.getLogger(__name__)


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
