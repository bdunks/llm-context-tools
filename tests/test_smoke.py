"""End-to-end smoke test for llm_context.

Runnable two ways:
    python tests/test_smoke.py      # plain, no dependencies
    pytest tests/test_smoke.py
"""

import subprocess
import sys
import tempfile
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT))

from llm_context import ExportConfig, build_context
from llm_context.patterns import Pattern


def _fixture(root: Path) -> None:
    (root / "src" / "util").mkdir(parents=True)
    (root / "__pycache__").mkdir()
    (root / "src" / "app.py").write_text("def main():\n    return 1\n")
    (root / "src" / "util" / "helpers.py").write_text("x = 2\n")
    (root / "notes.md").write_text("root note\n")
    (root / "__pycache__" / "stale.pyc").write_text("junk\n")


def test_build_context_library_api():
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        _fixture(root)
        config = ExportConfig(
            include_patterns=[Pattern("*.py", "glob")],
            exclude_patterns=[Pattern("__pycache__", "glob")],
        )
        out = build_context([root], config, include_structure=True, include_code=True)

        assert "## Directory Structure" in out
        assert "## Code Files" in out
        assert "app.py" in out
        assert "helpers.py" in out
        assert "def main():" in out
        assert "__pycache__" not in out
        assert "stale.pyc" not in out
        assert "notes.md" not in out  # not matched by include patterns


def test_default_excludes_and_binary_sniff_apply_without_config():
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        (root / "src").mkdir()
        (root / "node_modules" / "left-pad").mkdir(parents=True)
        (root / "src" / "app.py").write_text("print('hi')\n")
        (root / "node_modules" / "left-pad" / "index.js").write_text("module.exports\n")
        (root / "src" / "logo.png").write_bytes(b"\x89PNG\r\n\x1a\n\x00\x00binary")

        # No include patterns -> "everything that is text", minus default excludes.
        config = ExportConfig()
        out = build_context([root], config, include_structure=True, include_code=True)

        assert "app.py" in out
        assert "node_modules" not in out
        assert "index.js" not in out
        assert "logo.png" not in out  # binary: skipped from tree and code alike


def test_cli_runs_and_selects_sections():
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        _fixture(root)
        base = [sys.executable, "-m", "llm_context", "-c", "/dev/null"]

        both = subprocess.run(
            base + [str(root)],
            capture_output=True,
            text=True,
            cwd=REPO_ROOT,
            check=True,
        ).stdout
        assert "## Directory Structure" in both and "## Code Files" in both

        struct = subprocess.run(
            base + ["--structure", str(root)],
            capture_output=True,
            text=True,
            cwd=REPO_ROOT,
            check=True,
        ).stdout
        assert "## Directory Structure" in struct and "## Code Files" not in struct

        code = subprocess.run(
            base + ["--code", "--include", "*.py", str(root)],
            capture_output=True,
            text=True,
            cwd=REPO_ROOT,
            check=True,
        ).stdout
        assert "## Code Files" in code and "## Directory Structure" not in code

        missing = subprocess.run(
            base + [str(root / "nope")],
            capture_output=True,
            text=True,
            cwd=REPO_ROOT,
            check=False,
        )
        assert missing.returncode == 1


def _main() -> int:
    failures = 0
    for name, fn in sorted(globals().items()):
        if name.startswith("test_") and callable(fn):
            try:
                fn()
                print(f"PASS  {name}")
            except AssertionError as exc:
                failures += 1
                print(f"FAIL  {name}: {exc}")
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(_main())
