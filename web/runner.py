"""AST-safe loader, input validator, and runner for Coderbyte Python solutions."""

from __future__ import annotations

import ast
import json
import re
from typing import Any

_INT_PATTERN = re.compile(r"^-?\d+$")


def _contains_input_call(node: ast.AST) -> bool:
    """Return True if the AST subtree contains a call to `input(...)`."""
    for child in ast.walk(node):
        if (
            isinstance(child, ast.Call)
            and isinstance(child.func, ast.Name)
            and child.func.id == "input"
        ):
            return True
    return False


def _is_top_level_print(stmt: ast.stmt) -> bool:
    """Return True if statement is a bare top-level `print(...)` call."""
    return (
        isinstance(stmt, ast.Expr)
        and isinstance(stmt.value, ast.Call)
        and isinstance(stmt.value.func, ast.Name)
        and stmt.value.func.id == "print"
    )


def _is_main_guard(stmt: ast.stmt) -> bool:
    """Return True if statement is `if __name__ == '__main__':` (either order)."""
    if not isinstance(stmt, ast.If) or not isinstance(stmt.test, ast.Compare):
        return False
    test = stmt.test
    if len(test.ops) != 1 or not isinstance(test.ops[0], ast.Eq) or len(test.comparators) != 1:
        return False
    left, right = test.left, test.comparators[0]
    is_name_main_lr = (
        isinstance(left, ast.Name)
        and left.id == "__name__"
        and isinstance(right, ast.Constant)
        and right.value == "__main__"
    )
    is_name_main_rl = (
        isinstance(right, ast.Name)
        and right.id == "__name__"
        and isinstance(left, ast.Constant)
        and left.value == "__main__"
    )
    return is_name_main_lr or is_name_main_rl


def sanitize_source_ast(source: str) -> ast.Module:
    """Parse Python source and strip top-level CLI entrypoints (`input`, `print`, `__main__`)."""
    tree = ast.parse(source)
    filtered_body = [
        stmt
        for stmt in tree.body
        if not _contains_input_call(stmt)
        and not _is_top_level_print(stmt)
        and not _is_main_guard(stmt)
    ]
    sanitized = ast.Module(body=filtered_body, type_ignores=tree.type_ignores)
    return ast.fix_missing_locations(sanitized)


def validate_and_coerce_input(raw_input: Any, input_spec: dict[str, Any]) -> Any:
    """Strictly validate and coerce user input according to `input_spec`."""
    input_type = input_spec.get("type", "string")

    if input_type == "integer":
        if raw_input is None or isinstance(raw_input, (bool, float)):
            raise ValueError("Please enter a whole number.")
        if isinstance(raw_input, int):
            value = raw_input
        elif isinstance(raw_input, str):
            stripped = raw_input.strip()
            if not stripped or not _INT_PATTERN.fullmatch(stripped):
                raise ValueError("Please enter a valid whole number (digits only).")
            value = int(stripped)
        else:
            raise ValueError("Please enter a valid whole number.")

        min_val = input_spec.get("min", 0)
        max_val = input_spec.get("max", 200)
        if min_val is not None and value < min_val:
            raise ValueError(f"Please enter a whole number of at least {min_val}.")
        if max_val is not None and value > max_val:
            raise ValueError(f"Please enter a whole number of at most {max_val}.")
        return value

    if input_type == "string":
        if raw_input is None or not isinstance(raw_input, str):
            raise ValueError("Please enter valid text.")
        max_length = input_spec.get("max_length", 10000)
        if max_length is not None and len(raw_input) > max_length:
            raise ValueError(f"Input is too long (maximum {max_length} characters).")
        allow_empty = input_spec.get("allow_empty", True)
        if not allow_empty and raw_input == "":
            raise ValueError("Please enter some text before running.")
        return raw_input

    raise ValueError(f"Unsupported input type: {input_type}")


def _friendly_runtime_error(exc: Exception) -> str:
    """Map raw Python exceptions to clear, non-technical messages."""
    msg = str(exc)
    if isinstance(exc, ValueError):
        if "max()" in msg and "empty" in msg:
            return "Please enter at least one letter or number."
        return msg or "Invalid input value."
    if isinstance(exc, OverflowError):
        return "The number is too large to calculate."
    if isinstance(exc, RecursionError):
        return "The input caused too many nested steps to complete."
    if isinstance(exc, TypeError):
        return "The provided input type is not supported by this tool."
    return "Unable to process that input. Please check your value and try again."


def run_solution_source(
    source: str,
    func_name: str,
    raw_input: Any,
    input_spec: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Safely compile, load, and execute a solution function on validated input."""
    if not isinstance(source, str) or not source.strip():
        return {"ok": False, "error": "Solution source code is empty or invalid."}
    if not isinstance(func_name, str) or not func_name.isidentifier():
        return {"ok": False, "error": "Invalid solution function name."}

    spec = input_spec if isinstance(input_spec, dict) else {}

    try:
        coerced_input = validate_and_coerce_input(raw_input, spec)
    except ValueError as exc:
        return {"ok": False, "error": str(exc)}

    try:
        sanitized_ast = sanitize_source_ast(source)
        compiled = compile(sanitized_ast, filename="<solution>", mode="exec")
    except SyntaxError:
        return {"ok": False, "error": "The solution file contains invalid Python syntax."}

    namespace: dict[str, Any] = {"__name__": "__showcase__"}
    try:
        exec(compiled, namespace)
    except Exception as exc:
        return {"ok": False, "error": _friendly_runtime_error(exc)}

    target_fn = namespace.get(func_name)
    if not callable(target_fn):
        return {"ok": False, "error": f"Function '{func_name}' was not found in this solution."}

    try:
        result = target_fn(coerced_input)
    except Exception as exc:
        return {"ok": False, "error": _friendly_runtime_error(exc)}

    raw_value = str(result)
    if isinstance(result, int) and not isinstance(result, bool):
        formatted_value = f"{result:,}"
    else:
        formatted_value = raw_value

    return {
        "ok": True,
        "raw_value": raw_value,
        "formatted_value": formatted_value,
        "result_type": type(result).__name__,
    }


def run_solution_json(
    source: str,
    func_name: str,
    raw_input: Any,
    input_spec_json: str = "{}",
) -> str:
    """JSON-returning wrapper for Pyodide JS calls to avoid PyProxy memory leaks."""
    try:
        parsed_spec = json.loads(input_spec_json) if input_spec_json else {}
    except json.JSONDecodeError:
        return json.dumps({"ok": False, "error": "Invalid input specification metadata."})

    if not isinstance(parsed_spec, dict):
        parsed_spec = {}

    return json.dumps(run_solution_source(source, func_name, raw_input, parsed_spec))
