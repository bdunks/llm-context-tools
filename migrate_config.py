#!/usr/bin/env python3
"""
Migration script for converting v1 config format to v2 pattern-based format.

Usage:
    python migrate_config.py old-config.json > new-config.json
    python migrate_config.py old-config.json -o new-config.json
"""

import sys
import json
import argparse
from pathlib import Path
from typing import Dict, Any, List


def migrate_config(old_config: Dict[str, Any]) -> Dict[str, Any]:
    """Convert v1 config to v2 pattern-based format.

    Args:
        old_config: Configuration dict in v1 format

    Returns:
        Configuration dict in v2 format
    """
    new_config = {}

    # Convert file_extensions to include_patterns
    if "file_extensions" in old_config:
        include_patterns = []
        for ext in old_config["file_extensions"]:
            # Convert ".py" to "**/*.py"
            pattern = f"**/*{ext}" if ext.startswith(".") else f"**/*.{ext}"
            include_patterns.append(pattern)
        new_config["include_patterns"] = include_patterns

    # Convert ignore_patterns to exclude_patterns
    if "ignore_patterns" in old_config:
        exclude_patterns = []
        for pattern in old_config["ignore_patterns"]:
            # If pattern already has wildcards, keep as-is
            # Otherwise, prepend with **/
            if "*" in pattern or "?" in pattern or "[" in pattern:
                exclude_patterns.append(pattern if pattern.startswith("**/") else f"**/{pattern}")
            else:
                # Simple directory/file name - add **/ prefix
                exclude_patterns.append(f"**/{pattern}")
        new_config["exclude_patterns"] = exclude_patterns

    # Copy other fields as-is
    for key in ["max_file_size_mb", "include_hidden", "max_depth",
                "context", "request", "verbose", "log_level"]:
        if key in old_config:
            new_config[key] = old_config[key]

    return new_config


def is_v1_config(config: Dict[str, Any]) -> bool:
    """Check if config is v1 format (has file_extensions or ignore_patterns).

    Args:
        config: Configuration dict

    Returns:
        True if v1 format, False otherwise
    """
    return "file_extensions" in config or "ignore_patterns" in config


def is_v2_config(config: Dict[str, Any]) -> bool:
    """Check if config is v2 format (has include_patterns or exclude_patterns).

    Args:
        config: Configuration dict

    Returns:
        True if v2 format, False otherwise
    """
    return "include_patterns" in config or "exclude_patterns" in config


def main():
    """Main entry point for migration script."""
    parser = argparse.ArgumentParser(
        description="Migrate LLM export config from v1 to v2 pattern-based format",
        formatter_class=argparse.RawTextHelpFormatter
    )
    parser.add_argument(
        "config_file",
        type=str,
        help="Path to v1 config file to migrate"
    )
    parser.add_argument(
        "-o", "--output",
        type=str,
        help="Output file path (default: stdout)"
    )
    parser.add_argument(
        "-f", "--force",
        action="store_true",
        help="Force migration even if config appears to be v2 format"
    )
    parser.add_argument(
        "--indent",
        type=int,
        default=2,
        help="JSON indentation spaces (default: 2)"
    )

    args = parser.parse_args()

    # Load old config
    config_path = Path(args.config_file)
    if not config_path.exists():
        print(f"Error: Config file not found: {config_path}", file=sys.stderr)
        sys.exit(1)

    try:
        with open(config_path, "r", encoding="utf-8") as f:
            old_config = json.load(f)
    except json.JSONDecodeError as e:
        print(f"Error: Invalid JSON in config file: {e}", file=sys.stderr)
        sys.exit(1)
    except Exception as e:
        print(f"Error reading config file: {e}", file=sys.stderr)
        sys.exit(1)

    # Check if already v2 format
    if is_v2_config(old_config) and not args.force:
        if is_v1_config(old_config):
            print("Warning: Config appears to have both v1 and v2 fields. "
                  "Use --force to migrate anyway.", file=sys.stderr)
        else:
            print("Warning: Config appears to already be v2 format. "
                  "Use --force to migrate anyway.", file=sys.stderr)
        sys.exit(1)

    # Migrate
    try:
        new_config = migrate_config(old_config)
    except Exception as e:
        print(f"Error during migration: {e}", file=sys.stderr)
        sys.exit(1)

    # Output
    try:
        new_json = json.dumps(new_config, indent=args.indent, ensure_ascii=False)

        if args.output:
            output_path = Path(args.output)
            with open(output_path, "w", encoding="utf-8") as f:
                f.write(new_json)
                f.write("\n")
            print(f"Migrated config written to: {output_path}", file=sys.stderr)
        else:
            print(new_json)

    except Exception as e:
        print(f"Error writing output: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
