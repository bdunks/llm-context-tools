"""LLM Context Export Tools -- export directory structure and code to Markdown for LLMs.

Public API:
    build_context(paths, config, include_structure=True, include_code=True) -> str
    ExportConfig            -- configuration dataclass
    load_config(path=None)  -- load an ExportConfig from file / env / defaults
    ContextExportError      -- raised on export failures
"""

__version__ = "2.0.0"

from .errors import ContextExportError
from .config import ExportConfig, load_config
from .document import build_context

__all__ = [
    "__version__",
    "ContextExportError",
    "ExportConfig",
    "load_config",
    "build_context",
]
