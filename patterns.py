"""
Pattern matching utilities for file filtering.

Supports both glob patterns (using pathlib.match()) and regex patterns
for flexible file inclusion/exclusion.
"""

import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import List, Optional


@dataclass
class Pattern:
    """Represents a file matching pattern.

    Attributes:
        pattern: The pattern string (glob or regex syntax)
        type: Pattern type - "glob" (default) or "regex"
    """
    pattern: str
    type: str = "glob"
    _compiled_regex: Optional[re.Pattern] = field(default=None, init=False, repr=False)

    def __post_init__(self):
        """Validate pattern type and pre-compile regex patterns."""
        if self.type == "regex":
            try:
                self._compiled_regex = re.compile(self.pattern)
            except re.error as e:
                raise ValueError(f"Invalid regex pattern '{self.pattern}': {e}")
        elif self.type == "glob":
            # Validate glob pattern by testing it (pathlib will raise on invalid syntax)
            try:
                # Test pattern against a dummy path to validate syntax
                Path("test.txt").match(self.pattern)
            except Exception as e:
                raise ValueError(f"Invalid glob pattern '{self.pattern}': {e}")
        else:
            raise ValueError(f"Unknown pattern type: {self.type}. Must be 'glob' or 'regex'")

    def matches(self, path: Path, base_path: Path) -> bool:
        """Check if the given path matches this pattern.

        Args:
            path: The path to check
            base_path: The base directory path (patterns are matched against relative paths)

        Returns:
            True if the path matches this pattern, False otherwise
        """
        if self.type == "glob":
            return matches_glob(self.pattern, path, base_path)
        elif self.type == "regex":
            return matches_regex(self.pattern, path, base_path, self._compiled_regex)
        else:
            # Should never reach here due to __post_init__ validation
            return False

    def to_dict(self) -> dict:
        """Convert pattern to dictionary for serialization."""
        return {
            "pattern": self.pattern,
            "type": self.type
        }

    @classmethod
    def from_dict(cls, data: dict) -> "Pattern":
        """Create Pattern from dictionary.

        Args:
            data: Dictionary with 'pattern' and optionally 'type' keys

        Returns:
            Pattern instance
        """
        if isinstance(data, str):
            # Support simplified format: bare strings are treated as glob patterns
            return cls(pattern=data, type="glob")
        return cls(
            pattern=data["pattern"],
            type=data.get("type", "glob")
        )


def matches_glob(pattern: str, path: Path, base_path: Path) -> bool:
    """Check if path matches glob pattern.

    Uses pathlib's match() method which supports:
    - * (matches anything except path separators)
    - ** (matches anything including path separators)
    - ? (matches any single character)
    - [seq] (matches any character in seq)
    - [!seq] (matches any character not in seq)

    Args:
        pattern: Glob pattern string
        path: Path to check
        base_path: Base directory (patterns match against relative paths)

    Returns:
        True if path matches the glob pattern

    Examples:
        >>> matches_glob("*.py", Path("/proj/test.py"), Path("/proj"))
        True
        >>> matches_glob("**/*.py", Path("/proj/src/utils.py"), Path("/proj"))
        True
        >>> matches_glob("src/**/*.js", Path("/proj/src/app/main.js"), Path("/proj"))
        True
    """
    try:
        # Get relative path from base
        relative_path = path.relative_to(base_path)

        # pathlib.match() matches against the whole path or any parent
        # We use PurePath for matching to ensure consistent behavior
        return relative_path.match(pattern)
    except ValueError:
        # path is not relative to base_path
        return False


def matches_regex(pattern: str, path: Path, base_path: Path,
                  compiled: Optional[re.Pattern] = None) -> bool:
    """Check if path matches regex pattern.

    Regex patterns are matched against the relative path string (using forward
    slashes as separators, even on Windows).

    Args:
        pattern: Regex pattern string
        path: Path to check
        base_path: Base directory (patterns match against relative paths)
        compiled: Pre-compiled regex pattern (if None, will compile on the fly)

    Returns:
        True if path matches the regex pattern

    Examples:
        >>> matches_regex(r".*\\.test\\.py$", Path("/proj/utils.test.py"), Path("/proj"))
        True
        >>> matches_regex(r"src/.*\\.js$", Path("/proj/src/app.js"), Path("/proj"))
        True
    """
    try:
        # Get relative path from base
        relative_path = path.relative_to(base_path)

        # Convert to forward-slash string for consistent matching across platforms
        path_str = relative_path.as_posix()

        # Use pre-compiled regex if available, otherwise compile on the fly
        if compiled is None:
            compiled = re.compile(pattern)

        # Search for pattern match (allows partial matches)
        return bool(compiled.search(path_str))
    except ValueError:
        # path is not relative to base_path
        return False


def matches_any(path: Path, patterns: List[Pattern], base_path: Path) -> bool:
    """Check if path matches any pattern in the list.

    Args:
        path: Path to check
        patterns: List of Pattern objects
        base_path: Base directory for relative path matching

    Returns:
        True if path matches at least one pattern, False otherwise
    """
    return any(p.matches(path, base_path) for p in patterns)


def pattern_list_from_strings(patterns: List[str], pattern_type: str = "glob") -> List[Pattern]:
    """Convert a list of pattern strings to Pattern objects.

    Convenience function for creating pattern lists.

    Args:
        patterns: List of pattern strings
        pattern_type: Type to use for all patterns ("glob" or "regex")

    Returns:
        List of Pattern objects

    Example:
        >>> patterns = pattern_list_from_strings(["*.py", "*.js"])
        >>> len(patterns)
        2
    """
    return [Pattern(pattern=p, type=pattern_type) for p in patterns]


def pattern_list_from_mixed(data: List) -> List[Pattern]:
    """Convert mixed list of strings and dicts to Pattern objects.

    Supports both simplified format (bare strings) and explicit format (dicts).

    Args:
        data: List containing strings and/or dicts with pattern specifications

    Returns:
        List of Pattern objects

    Example:
        >>> patterns = pattern_list_from_mixed([
        ...     "*.py",
        ...     {"pattern": r".*\\.test\\.js$", "type": "regex"}
        ... ])
        >>> len(patterns)
        2
    """
    result = []
    for item in data:
        if isinstance(item, str):
            result.append(Pattern(pattern=item, type="glob"))
        elif isinstance(item, dict):
            result.append(Pattern.from_dict(item))
        elif isinstance(item, Pattern):
            result.append(item)
        else:
            raise ValueError(f"Invalid pattern data: {item}. Must be string, dict, or Pattern")
    return result
