"""Library module -- markdown and formatting helpers for export output."""

# Module-level logger - does not configure root logger
import logging
from datetime import datetime
from pathlib import Path

logger = logging.getLogger(__name__)


def get_language_from_extension(file_path: Path) -> str:
    """
    Determine the programming language from file extension for markdown code blocks.

    Args:
        file_path: Path to the file

    Returns:
        Language identifier for markdown code blocks
    """
    extension_map = {
        ".py": "python",
        ".js": "javascript",
        ".ts": "typescript",
        ".jsx": "jsx",
        ".tsx": "tsx",
        ".ex": "elixir",
        ".exs": "elixir",
        ".heex": "html-eex",
        ".eex": "html-eex",
        ".html": "html",
        ".css": "css",
        ".scss": "scss",
        ".sass": "sass",
        ".java": "java",
        ".cpp": "cpp",
        ".c": "c",
        ".h": "c",
        ".hpp": "cpp",
        ".rs": "rust",
        ".go": "go",
        ".rb": "ruby",
        ".php": "php",
        ".sql": "sql",
        ".sh": "bash",
        ".yml": "yaml",
        ".yaml": "yaml",
        ".json": "json",
        ".xml": "xml",
        ".md": "markdown",
        ".txt": "text",
        ".gd": "gdscript",
        ".cs": "csharp",
        ".tres": "text",
        ".tscn": "text",
        ".godot": "text",
        ".cfg": "ini",
        ".import": "text",
    }

    return extension_map.get(file_path.suffix.lower(), "text")


def format_file_size(size_bytes: int) -> str:
    """
    Format file size in human-readable format.

    Args:
        size_bytes: Size in bytes

    Returns:
        Formatted size string
    """
    for unit in ["B", "KB", "MB", "GB"]:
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

    generated_at = datetime.now().astimezone().strftime("%Y-%m-%d %H:%M:%S %Z")
    header += f"*Generated on {generated_at}*\n\n"

    return header
