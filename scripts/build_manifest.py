"""Auto-discover root Python solutions and emit `web/manifest.json`."""

from __future__ import annotations

import argparse
import ast
import json
from pathlib import Path
from typing import Any


def discover_primary_function(source: str) -> tuple[str | None, str | None, str | None]:
    """Return `(func_name, first_arg_name, docstring)` for the first public top-level function."""
    tree = ast.parse(source)
    for node in tree.body:
        if isinstance(node, ast.FunctionDef) and not node.name.startswith("_"):
            first_arg = node.args.args[0].arg if node.args.args else None
            docstring = ast.get_docstring(node) or ast.get_docstring(tree)
            return node.name, first_arg, docstring
    return None, None, None


def _default_entry(py_path: Path, func_name: str, arg_name: str | None, docstring: str | None) -> dict[str, Any]:
    """Synthesize non-technical defaults for an uncataloged Python solution."""
    title = py_path.stem.replace("_", " ").strip().title()
    summary = docstring.strip().splitlines()[0] if docstring else f"Runs {title} on your input."
    arg_label = arg_name.replace("_", " ").strip().title() if arg_name else "Input text"
    return {
        "title": title,
        "summary": summary,
        "category": "Other Tools",
        "input": {
            "type": "string",
            "label": arg_label,
            "placeholder": "Enter input value",
            "max_length": 5000,
        },
        "output_format": {"kind": "text"},
        "examples": [],
    }


def _validate_entry(entry: dict[str, Any]) -> None:
    """Ensure manifest entry has a single-segment `.py` filename and valid function name."""
    filename = entry.get("file", "")
    func_name = entry.get("function", "")
    if (
        not isinstance(filename, str)
        or not filename.endswith(".py")
        or "/" in filename
        or "\\" in filename
        or Path(filename).name != filename
    ):
        raise ValueError(f"Invalid solution filename: {filename!r}")
    if not isinstance(func_name, str) or not func_name or not func_name.isidentifier():
        raise ValueError(f"Invalid function name for {filename!r}: {func_name!r}")


def build_manifest(repo_root: Path, catalog_path: Path) -> list[dict[str, Any]]:
    """Scan root `*.py` files and merge AST metadata with `catalog.json`."""
    catalog: dict[str, dict[str, Any]] = {}
    if catalog_path.is_file():
        loaded = json.loads(catalog_path.read_text(encoding="utf-8"))
        if isinstance(loaded, dict):
            catalog = loaded

    manifest: list[dict[str, Any]] = []
    for py_path in sorted(repo_root.glob("*.py")):
        if not py_path.is_file():
            continue
        source = py_path.read_text(encoding="utf-8")
        try:
            func_name, arg_name, docstring = discover_primary_function(source)
        except SyntaxError:
            continue

        if not func_name:
            continue

        defaults = _default_entry(py_path, func_name, arg_name, docstring)
        overrides = catalog.get(py_path.name, {})
        if not isinstance(overrides, dict):
            overrides = {}

        entry: dict[str, Any] = {
            "id": py_path.stem,
            "file": py_path.name,
            "function": overrides.get("function", func_name),
            "title": overrides.get("title", defaults["title"]),
            "summary": overrides.get("summary", defaults["summary"]),
            "category": overrides.get("category", defaults["category"]),
            "input": overrides.get("input", defaults["input"]),
            "output_format": overrides.get("output_format", defaults["output_format"]),
            "examples": overrides.get("examples", defaults["examples"]),
        }
        _validate_entry(entry)
        manifest.append(entry)

    return manifest


def write_manifest(repo_root: Path, catalog_path: Path, output_path: Path) -> list[dict[str, Any]]:
    """Build manifest and write formatted JSON to `output_path`."""
    manifest = build_manifest(repo_root, catalog_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(
        json.dumps(manifest, indent=2, sort_keys=True, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    return manifest


def main() -> None:
    default_root = Path(__file__).resolve().parent.parent
    parser = argparse.ArgumentParser(description="Build web/manifest.json from root Python solutions.")
    parser.add_argument("--root", type=Path, default=default_root, help="Repository root directory")
    parser.add_argument("--catalog", type=Path, default=None, help="Path to catalog.json")
    parser.add_argument("--output", type=Path, default=None, help="Output manifest.json path")
    args = parser.parse_args()

    repo_root = args.root.resolve()
    catalog_path = args.catalog.resolve() if args.catalog else repo_root / "web" / "catalog.json"
    output_path = args.output.resolve() if args.output else repo_root / "web" / "manifest.json"
    manifest = write_manifest(repo_root, catalog_path, output_path)
    print(f"Generated {output_path} with {len(manifest)} solution(s).")


if __name__ == "__main__":
    main()
