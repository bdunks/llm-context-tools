"""Command-line interface for the LLM context export tool.

This module provides the CLI. For programmatic use, import ``build_context``
(and ``ExportConfig`` / ``load_config``) from the package root instead.
"""

import argparse
import logging
import sys
from pathlib import Path

from .config import ConfigManager, ExportConfig
from .document import build_context
from .errors import ContextExportError
from .fs import safe_write_output, validate_paths
from .patterns import Pattern

# Module-level logger - does not configure root logger
logger = logging.getLogger(__name__)


def _setup_logging(verbose: bool = False) -> None:
    """Configure logging for the CLI application.

    Only the CLI entry point should call this -- it configures the package's
    top-level logger and touches the root logger via ``basicConfig``.
    """
    level = logging.DEBUG if verbose else logging.INFO
    logging.basicConfig(
        level=level, format="%(levelname)s: %(message)s", stream=sys.stderr
    )
    logging.getLogger("llm_context").setLevel(level)


def resolve_config(args: argparse.Namespace) -> ExportConfig:
    """
    Load configuration from the config file and apply command-line overrides.

    Args:
        args: Parsed command-line arguments

    Returns:
        Final merged configuration

    Raises:
        ContextExportError: If configuration loading fails
    """
    config_manager = ConfigManager()

    # 1. Load from config file (explicit --config, else auto-discovered)
    config_file = Path(args.config) if args.config else None
    config = config_manager.load_config(config_file)

    # 2. Override with command-line arguments

    # Pattern-based filtering (v2.0+)
    if hasattr(args, "include") and args.include:
        for pattern_str in args.include:
            config.include_patterns.append(Pattern(pattern=pattern_str, type="glob"))

    if hasattr(args, "include_regex") and args.include_regex:
        for pattern_str in args.include_regex:
            config.include_patterns.append(Pattern(pattern=pattern_str, type="regex"))

    if hasattr(args, "exclude") and args.exclude:
        for pattern_str in args.exclude:
            config.exclude_patterns.append(Pattern(pattern=pattern_str, type="glob"))

    if hasattr(args, "exclude_regex") and args.exclude_regex:
        for pattern_str in args.exclude_regex:
            config.exclude_patterns.append(Pattern(pattern=pattern_str, type="regex"))

    # Other configuration overrides
    if args.max_size is not None:
        config.max_file_size_mb = args.max_size
    if args.max_depth is not None:
        config.max_depth = args.max_depth
    if args.include_hidden:
        config.include_hidden = True
    if args.log_level:
        config.log_level = args.log_level
    if args.verbose:
        config.verbose = True

    # 3. Save config if requested
    if args.save_config:
        config_manager.save_config(Path(args.save_config), config)
        logger.info(f"Configuration saved to: {args.save_config}")

    return config


def main() -> None:
    """Main function for the CLI tool."""
    parser = argparse.ArgumentParser(
        prog="llm-context",
        description="""
        LLM Context Export Tool

        Export directory structures and/or code files to markdown format optimized
        for Large Language Model consumption. Filtering is configured with a JSON
        config file and/or pattern-based command-line flags.
        """,
        formatter_class=argparse.RawTextHelpFormatter,
    )

    # Positional arguments
    parser.add_argument(
        "paths", nargs="*", help="List of files or directories to process."
    )

    # Section selection
    mode_group = parser.add_argument_group("Export Sections")
    mode_group.add_argument(
        "--structure",
        action="store_true",
        help="Include the directory-structure section.\n"
        "Omit both --structure and --code to emit both sections.",
    )
    mode_group.add_argument(
        "--code",
        action="store_true",
        help="Include the code-files section.\n"
        "Omit both --structure and --code to emit both sections.",
    )

    # Output options
    output_group = parser.add_argument_group("Output Options")
    output_group.add_argument(
        "-o",
        "--output",
        type=str,
        help="Output file path. If not provided, prints to stdout.",
    )

    # Configuration options
    config_group = parser.add_argument_group("Configuration")
    config_group.add_argument(
        "-c", "--config", type=str, help="Path to configuration file."
    )
    config_group.add_argument(
        "--save-config", type=str, help="Save current configuration to specified file."
    )

    # File filtering options (v2.0 - pattern-based)
    filter_group = parser.add_argument_group("File Filtering")
    filter_group.add_argument(
        "--include",
        action="append",
        help="Include files matching glob pattern (can be specified multiple times). Example: --include '**/*.py'",
    )
    filter_group.add_argument(
        "--include-regex",
        action="append",
        help="Include files matching regex pattern (can be specified multiple times). Example: --include-regex '.*\\.test\\.py$'",
    )
    filter_group.add_argument(
        "--exclude",
        action="append",
        help="Exclude files matching glob pattern (can be specified multiple times). Example: --exclude '**/__pycache__'",
    )
    filter_group.add_argument(
        "--exclude-regex",
        action="append",
        help="Exclude files matching regex pattern (can be specified multiple times). Example: --exclude-regex '.*\\.min\\.js$'",
    )
    filter_group.add_argument("--max-size", type=float, help="Maximum file size in MB.")
    filter_group.add_argument(
        "--max-depth", type=int, help="Maximum directory depth to traverse."
    )
    filter_group.add_argument(
        "--include-hidden",
        action="store_true",
        help="Include hidden files and directories (starting with '.').",
    )
    filter_group.add_argument(
        "--log-level",
        type=str,
        choices=["DEBUG", "INFO", "WARNING", "ERROR"],
        help="Set logging level (DEBUG, INFO, WARNING, ERROR).",
    )

    # Utility options
    util_group = parser.add_argument_group("Utility Options")
    util_group.add_argument(
        "-v", "--verbose", action="store_true", help="Enable verbose logging."
    )

    args = parser.parse_args()

    # Validate that paths are provided
    if not args.paths:
        parser.error("the following arguments are required: paths")

    # Setup logging
    _setup_logging(args.verbose)

    # Load and configure settings
    try:
        config = resolve_config(args)
    except ContextExportError as e:
        logger.error(f"Configuration error: {e}")
        sys.exit(1)

    # Validate paths
    try:
        validated_paths = validate_paths(args.paths)
    except ContextExportError as e:
        logger.error(str(e))
        sys.exit(1)

    # Determine which sections to emit (omitting both flags = emit both)
    include_structure = args.structure or not (args.structure or args.code)
    include_code = args.code or not (args.structure or args.code)

    # Prepare output
    output_path = Path(args.output) if args.output else None

    logger.info(f"Processing {len(validated_paths)} path(s)")
    logger.info(f"Export mode: structure={include_structure}, code={include_code}")
    if output_path:
        logger.info(f"Output will be written to: {output_path}")

    try:
        # Generate markdown content
        content = build_context(
            validated_paths, config, include_structure, include_code
        )

        if not content:
            logger.warning("No content generated")
            sys.exit(1)

        # Write output
        success = safe_write_output(content, output_path)

        if not success:
            sys.exit(1)

        if output_path:
            logger.info("Export completed successfully!")

    except ContextExportError as e:
        logger.error(f"Export error: {e}")
        sys.exit(1)
    except Exception as e:  # noqa: BLE001 - top-level CLI guard: log and exit non-zero
        logger.error(f"Unexpected error: {e}")
        if config.verbose:
            import traceback

            traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()
