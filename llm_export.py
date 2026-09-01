#!/usr/bin/env python3
"""
LLM Context Export Tool - CLI Entry Point

Export directory structures and/or code files to markdown format optimized
for Large Language Model consumption with advanced configuration management.

This module provides the command-line interface. For programmatic use,
import from the builder module instead.
"""

import sys
import argparse
from pathlib import Path
import logging

# Module-level logger - does not configure root logger
logger = logging.getLogger("llm_export")

from utils import ContextExportError, setup_logging, safe_write_output
from config import ConfigManager, ExportConfig, PRESET_CONFIGS, merge_presets, parse_preset_chain
from patterns import Pattern
from builder import export_structure_and_code


def get_final_config(args: argparse.Namespace) -> ExportConfig:
    """
    Load, merge, and override configuration from all sources.
    
    Args:
        args: Parsed command-line arguments
        
    Returns:
        Final merged configuration
        
    Raises:
        ContextExportError: If configuration loading fails
    """
    config_manager = ConfigManager()
    
    # 1. Load from preset if provided
    if args.preset:
        preset_names = parse_preset_chain(args.preset)
        
        # Validate all preset names
        invalid_presets = [name for name in preset_names if name not in PRESET_CONFIGS]
        if invalid_presets:
            raise ContextExportError(
                f"Invalid preset names: {', '.join(invalid_presets)}. "
                f"Available presets: {', '.join(PRESET_CONFIGS.keys())}"
            )
        
        if len(preset_names) == 1:
            config = PRESET_CONFIGS[preset_names[0]]
            logger.info(f"Using preset configuration: {preset_names[0]}")
        else:
            config = merge_presets(*preset_names)
            logger.info(f"Using merged preset configurations: {' + '.join(preset_names)}")
    else:
        # 2. Load from file or environment
        config_file = Path(args.config) if args.config else None
        config = config_manager.load_config(config_file)
    
    # 3. Override with command-line arguments

    # Pattern-based filtering (v2.0+)
    if hasattr(args, 'include') and args.include:
        for pattern_str in args.include:
            config.include_patterns.append(Pattern(pattern=pattern_str, type="glob"))

    if hasattr(args, 'include_regex') and args.include_regex:
        for pattern_str in args.include_regex:
            config.include_patterns.append(Pattern(pattern=pattern_str, type="regex"))

    if hasattr(args, 'exclude') and args.exclude:
        for pattern_str in args.exclude:
            config.exclude_patterns.append(Pattern(pattern=pattern_str, type="glob"))

    if hasattr(args, 'exclude_regex') and args.exclude_regex:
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
    
    # 4. Save config if requested
    if args.save_config:
        config_manager.save_config(Path(args.save_config), config)
        logger.info(f"Configuration saved to: {args.save_config}")
    
    return config


def main() -> None:
    """Main function for the CLI tool."""
    parser = argparse.ArgumentParser(
        description="""
        LLM Context Export Tool
        
        Export directory structures and/or code files to markdown format optimized
        for Large Language Model consumption. Supports multiple export modes,
        configurable filtering, and preset configurations for different languages.
        """,
        formatter_class=argparse.RawTextHelpFormatter
    )
    
    # Positional arguments
    parser.add_argument(
        'paths',
        nargs='*',
        help="List of files or directories to process."
    )
    
    # Export mode selection
    mode_group = parser.add_argument_group('Export Modes')
    mode_group.add_argument(
        '--structure-only',
        action='store_true',
        help="Export only directory structure (no code files)."
    )
    mode_group.add_argument(
        '--code-only',
        action='store_true',
        help="Export only code files (no directory structure)."
    )
    
    # Output options
    output_group = parser.add_argument_group('Output Options')
    output_group.add_argument(
        '-o', '--output',
        type=str,
        help="Output file path. If not provided, prints to stdout."
    )
    
    # Configuration options
    config_group = parser.add_argument_group('Configuration')
    config_group.add_argument(
        '-c', '--config',
        type=str,
        help="Path to configuration file."
    )
    config_group.add_argument(
        '--preset',
        type=str,
        help="Use a preset configuration. Supports chaining with '+' or ',' (e.g., 'python+docs' or 'web,javascript')."
    )
    config_group.add_argument(
        '--save-config',
        type=str,
        help="Save current configuration to specified file."
    )
    
    # File filtering options (v2.0 - pattern-based)
    filter_group = parser.add_argument_group('File Filtering')
    filter_group.add_argument(
        '--include',
        action='append',
        help="Include files matching glob pattern (can be specified multiple times). Example: --include '**/*.py'"
    )
    filter_group.add_argument(
        '--include-regex',
        action='append',
        help="Include files matching regex pattern (can be specified multiple times). Example: --include-regex '.*\\.test\\.py$'"
    )
    filter_group.add_argument(
        '--exclude',
        action='append',
        help="Exclude files matching glob pattern (can be specified multiple times). Example: --exclude '**/__pycache__'"
    )
    filter_group.add_argument(
        '--exclude-regex',
        action='append',
        help="Exclude files matching regex pattern (can be specified multiple times). Example: --exclude-regex '.*\\.min\\.js$'"
    )
    filter_group.add_argument(
        '--max-size',
        type=float,
        help="Maximum file size in MB."
    )
    filter_group.add_argument(
        '--max-depth',
        type=int,
        help="Maximum directory depth to traverse."
    )
    filter_group.add_argument(
        '--include-hidden',
        action='store_true',
        help="Include hidden files and directories (starting with '.')."
    )
    filter_group.add_argument(
        '--log-level',
        type=str,
        choices=['DEBUG', 'INFO', 'WARNING', 'ERROR'],
        help="Set logging level (DEBUG, INFO, WARNING, ERROR)."
    )
    
    # Utility options
    util_group = parser.add_argument_group('Utility Options')
    util_group.add_argument(
        '-v', '--verbose',
        action='store_true',
        help="Enable verbose logging."
    )
    util_group.add_argument(
        '--list-presets',
        action='store_true',
        help="List available preset configurations and exit."
    )
    
    args = parser.parse_args()
    
    # Handle list presets
    if args.list_presets:
        print("Available preset configurations:")
        for name, preset in PRESET_CONFIGS.items():
            # Show include patterns instead of file_extensions
            patterns = [p.pattern for p in preset.include_patterns]
            print(f"  {name}: {', '.join(sorted(patterns))}")
        sys.exit(0)
    
    # Validate that paths are provided when not listing presets
    if not args.paths:
        parser.error("the following arguments are required: paths")
    
    # Setup logging
    setup_logging(args.verbose)
    
    # Load and configure settings
    try:
        config = get_final_config(args)
    except ContextExportError as e:
        logger.error(f"Configuration error: {e}")
        sys.exit(1)
    
    # Validate paths
    try:
        validated_paths = []
        for path_str in args.paths:
            path = Path(path_str)
            if not path.exists():
                logger.error(f"Path does not exist: {path}")
                sys.exit(1)
            validated_paths.append(path)
    except Exception as e:
        logger.error(f"Path validation error: {e}")
        sys.exit(1)
    
    # Determine export modes
    include_structure = not args.code_only
    include_code = not args.structure_only
    
    if not include_structure and not include_code:
        logger.error("Cannot exclude both structure and code. Choose one mode.")
        sys.exit(1)
    
    # Prepare output
    output_path = Path(args.output) if args.output else None
    
    logger.info(f"Processing {len(validated_paths)} path(s)")
    logger.info(f"Export mode: structure={include_structure}, code={include_code}")
    if output_path:
        logger.info(f"Output will be written to: {output_path}")
    
    try:
        # Generate markdown content
        content = export_structure_and_code(
            validated_paths, 
            config, 
            include_structure, 
            include_code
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
    except Exception as e:
        logger.error(f"Unexpected error: {e}")
        if config.verbose:
            import traceback
            traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()
