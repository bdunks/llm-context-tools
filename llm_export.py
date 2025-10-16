#!/usr/bin/env python3
"""
LLM Context Export Tool

Export directory structures and/or code files to markdown format optimized
for Large Language Model consumption with advanced configuration management.
"""

import sys
import argparse
from pathlib import Path
from typing import List, Optional
import logging
from io import StringIO

from utils import (
    ContextExportError, setup_logging, safe_write_output, 
    create_markdown_header
)
from config import ConfigManager, ExportConfig, PRESET_CONFIGS, merge_presets, parse_preset_chain

# Import functionality from individual tools
from export_file_structure import generate_tree
from export_to_md import create_markdown_from_paths


def export_structure_and_code(
    paths: List[Path], 
    config: ExportConfig,
    include_structure: bool = True,
    include_code: bool = True
) -> str:
    """
    Export both directory structure and code files in a unified format.
    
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
        description = f"Review this export of project's directory structure and code files.  It may only be a partial export of relevant elements.  After the context, I will provide requests."
    content_parts.append(create_markdown_header(title, description))
    
    # Process each path
    for path in paths:
        if path.is_dir():
            content_parts.append(f"## Path: `{path}`\n\n")
            
            # Add directory structure if requested
            if include_structure:
                content_parts.append("### Directory Structure\n\n")
                content_parts.append(f"- `{path.name}/`\n")
                
                tree_output = StringIO()
                generate_tree(path, tree_output, config, prefix="    ")
                content_parts.append(tree_output.getvalue())
                content_parts.append("\n")
            
            # Add code files if requested
            if include_code:
                content_parts.append("### Code Files\n\n")
                code_content = create_markdown_from_paths([path], config)
                if code_content:
                    content_parts.append(code_content)
                else:
                    content_parts.append("*No matching code files found.*\n")
                content_parts.append("\n")
        
        else:
            # Single file
            if include_code:
                code_content = create_markdown_from_paths([path], config)
                if code_content:
                    content_parts.append(code_content)
    
    # Add custom request section if provided
    if config.request:
        content_parts.append(f"\n# Request\n\n{config.request}\n")
    
    return "".join(content_parts)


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
            logging.info(f"Using preset configuration: {preset_names[0]}")
        else:
            config = merge_presets(*preset_names)
            logging.info(f"Using merged preset configurations: {' + '.join(preset_names)}")
    else:
        # 2. Load from file or environment
        config_file = Path(args.config) if args.config else None
        config = config_manager.load_config(config_file)
    
    # 3. Override with command-line arguments
    if args.extensions:
        config.file_extensions = config_manager._parse_extensions(args.extensions)
    if args.ignore:
        additional_ignore = {
            pattern.strip() for pattern in args.ignore.split(',') if pattern.strip()
        }
        config.ignore_patterns.update(additional_ignore)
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
        logging.info(f"Configuration saved to: {args.save_config}")
    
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
    
    # File filtering options
    filter_group = parser.add_argument_group('File Filtering')
    filter_group.add_argument(
        '--extensions',
        type=str,
        help="Comma-separated list of file extensions (e.g., '.py,.js,.ts')."
    )
    filter_group.add_argument(
        '--ignore',
        type=str,
        help="Comma-separated list of patterns to ignore."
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
            print(f"  {name}: {', '.join(sorted(preset.file_extensions))}")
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
        logging.error(f"Configuration error: {e}")
        sys.exit(1)
    
    # Validate paths
    try:
        validated_paths = []
        for path_str in args.paths:
            path = Path(path_str)
            if not path.exists():
                logging.error(f"Path does not exist: {path}")
                sys.exit(1)
            validated_paths.append(path)
    except Exception as e:
        logging.error(f"Path validation error: {e}")
        sys.exit(1)
    
    # Determine export modes
    include_structure = not args.code_only
    include_code = not args.structure_only
    
    if not include_structure and not include_code:
        logging.error("Cannot exclude both structure and code. Choose one mode.")
        sys.exit(1)
    
    # Prepare output
    output_path = Path(args.output) if args.output else None
    
    logging.info(f"Processing {len(validated_paths)} path(s)")
    logging.info(f"Export mode: structure={include_structure}, code={include_code}")
    if output_path:
        logging.info(f"Output will be written to: {output_path}")
    
    try:
        # Generate markdown content
        content = export_structure_and_code(
            validated_paths, 
            config, 
            include_structure, 
            include_code
        )
        
        if not content:
            logging.warning("No content generated")
            sys.exit(1)
        
        # Write output
        success = safe_write_output(content, output_path)
        
        if not success:
            sys.exit(1)
        
        if output_path:
            logging.info("Export completed successfully!")
        
    except ContextExportError as e:
        logging.error(f"Export error: {e}")
        sys.exit(1)
    except Exception as e:
        logging.error(f"Unexpected error: {e}")
        if config.verbose:
            import traceback
            traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()