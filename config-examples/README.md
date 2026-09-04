# Configuration Examples

This directory contains sample configuration files for different project types and use cases.

## Usage

```bash
# Use a specific configuration file
python -m llm_context --config config-examples/python-project.json src/

# Export only the directory structure with a given config
python -m llm_context --config config-examples/minimal.json --structure src/
```

## Available Configurations

### `python-project.json`
Optimized for Python projects with common Python-specific ignore patterns and file extensions.

**Features:**
- Includes `.py`, `.pyi`, `.pyx` files
- Ignores Python build artifacts (`__pycache__`, `.pytest_cache`, etc.)
- 2MB file size limit
- Includes documentation files

**Best for:** Python packages, Django/Flask apps, data science projects

### `javascript-project.json`
Configured for modern JavaScript/TypeScript projects including React, Vue, Angular.

**Features:**
- Supports JS/TS/JSX/TSX and web files
- Ignores `node_modules`, build directories
- 3MB file size limit
- Includes CSS/SCSS files

**Best for:** Frontend projects, Node.js applications, full-stack web apps

### `minimal.json`
Lightweight configuration for documentation or small projects.

**Features:**
- Only markdown and text files
- Very small file limit (1MB)
- No file stats or timestamps
- Minimal logging

**Best for:** Documentation-only repos, README generation, small utilities

### `large-codebase.json`
Aggressive filtering for large, multi-language codebases.

**Features:**
- Multiple programming languages
- Small file size limit (0.5MB)
- Limited depth traversal
- Verbose logging for debugging
- Extensive ignore patterns

**Best for:** Enterprise codebases, polyglot projects, large monorepos

### `godot-project.json`
Tailored for Godot game engine projects with GDScript and C# support.

**Features:**
- Includes `.gd`, `.cs`, `.tres`, `.tscn` files
- Ignores Godot-specific build artifacts (`.godot`, `.import`, etc.)
- 5MB file size limit for larger asset files
- Includes project configuration files

**Best for:** Godot 3.x/4.x game projects, indie game development

### `phoenix-example.json`
Comprehensive configuration for Elixir Phoenix web applications with frontend assets.

**Features:**
- Includes Elixir files (`.ex`, `.exs`, `.heex`, `.eex`)
- Supports JavaScript/TypeScript and CSS assets
- Ignores Phoenix build artifacts (`_build`, `deps`, asset compilation outputs)
- 3MB file size limit
- Includes config and documentation files

**Best for:** Phoenix web applications, full-stack Elixir projects, LiveView applications

### `tauri-svelte-project.json`
Optimized for Tauri desktop applications with Svelte frontend and Rust backend.

**Features:**
- Includes Rust files (`.rs`) and Cargo configuration (`.toml`)
- Supports Svelte (`.svelte`), TypeScript/JavaScript, and web assets
- Ignores Rust build artifacts (`target/`), Node.js dependencies, and Tauri-specific build outputs
- 5MB file size limit for larger desktop app files
- Excludes binary outputs and platform-specific build artifacts

**Best for:** Tauri desktop applications, cross-platform desktop apps, hybrid web-native applications

### `go-svelte-project.json`
Bare-minimum configuration for a Go backend server with a Svelte + TypeScript frontend (e.g. [commitrail](https://github.com/bdunks/commitrail)).

**Features:**
- Includes Go (`.go`, `go.mod`, `go.sum`), Svelte (`.svelte`), and TypeScript/JavaScript sources
- Includes web assets (`.css`, `.html`) plus `.json` and `.md`
- Ignores `node_modules`, `vendor`, compiled/embedded frontend output (`dist`, `build`), `bin`, `tmp`, and report artifacts
- Excludes all tests: `*_test.go`, `*.test.ts`, `*.spec.ts`, and any `test/` directory
- Uses **bare, slash-free patterns** (`*.go`, `bin`, …) rather than `**/`-prefixed ones. `PurePath.match()` is right-anchored, so a bare pattern matches at every depth *including the repo root*; a `**/`-prefixed pattern requires at least one parent directory and would silently miss root-level files like `spec.md` or `go.mod`
- 2MB file size limit
- No `context`/`request` prompt fields — add your own if using this for code review

**Best for:** Go web services with an embedded SPA frontend, full-stack Go + Svelte/TS projects

## Customization

Copy any example and modify for your needs:

```bash
# Copy and customize
cp config-examples/python-project.json .llm-context-config.json

# Edit the file
$EDITOR .llm-context-config.json
```

These files predate the built-in default excludes, so many of their
`exclude_patterns` entries (`node_modules`, `__pycache__`, `dist`, `_build`, …)
are now redundant but harmless. For detailed configuration options and priority
order, see the main [README.md](../README.md).