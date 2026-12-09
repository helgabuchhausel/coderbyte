"""Unit and integration tests for the zero-duplication showcase runner and manifest builder."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "web"))
sys.path.insert(0, str(REPO_ROOT / "scripts"))

import build_manifest as bm  # noqa: E402
import runner  # noqa: E402


def _load_manifest() -> dict[str, dict]:
    manifest_path = REPO_ROOT / "web" / "manifest.json"
    entries = json.loads(manifest_path.read_text(encoding="utf-8"))
    return {entry["file"]: entry for entry in entries}


def _run_file(filename: str, raw_input: object) -> dict:
    entries = _load_manifest()
    entry = entries[filename]
    source = (REPO_ROOT / filename).read_text(encoding="utf-8")
    raw_json = runner.run_solution_json(
        source,
        entry["function"],
        raw_input,
        json.dumps(entry["input"]),
    )
    return json.loads(raw_json)


def test_bracket_combination_cases() -> None:
    assert _run_file("bracket_combination.py", 3)["raw_value"] == "5"
    assert _run_file("bracket_combination.py", "0")["raw_value"] == "1"
    assert _run_file("bracket_combination.py", -1)["ok"] is False
    assert _run_file("bracket_combination.py", "abc")["ok"] is False
    assert _run_file("bracket_combination.py", 201)["ok"] is False


def test_bracket_matcher_cases() -> None:
    assert _run_file("bracket_matcher.py", "(hello (world))")["raw_value"] == "1"
    assert _run_file("bracket_matcher.py", "(coder)(byte))")["raw_value"] == "0"
    assert _run_file("bracket_matcher.py", "")["raw_value"] == "1"


def test_codeland_username_validation_cases() -> None:
    assert _run_file("codeland_username_validation.py", "u__hello_world123")["raw_value"] == "true"
    assert _run_file("codeland_username_validation.py", "aa_")["raw_value"] == "false"
    assert _run_file("codeland_username_validation.py", "")["raw_value"] == "false"


def test_first_factorial_cases() -> None:
    res_4 = _run_file("first_factorial.py", "4")
    assert res_4["ok"] is True
    assert res_4["raw_value"] == "24"

    assert _run_file("first_factorial.py", 0)["raw_value"] == "1"

    res_170 = _run_file("first_factorial.py", 170)
    assert res_170["ok"] is True
    assert len(res_170["raw_value"]) > 300
    assert "," in res_170["formatted_value"]

    assert _run_file("first_factorial.py", 171)["ok"] is False
    assert _run_file("first_factorial.py", True)["ok"] is False
    assert _run_file("first_factorial.py", "3.5")["ok"] is False


def test_longest_word_cases() -> None:
    res = _run_file("longest_word.py", "fun&!! time")
    assert res["ok"] is True
    assert res["raw_value"] == "time"

    err_punct = _run_file("longest_word.py", "!!!")
    assert err_punct["ok"] is False
    assert "letter or number" in err_punct["error"]

    assert _run_file("longest_word.py", "")["ok"] is False


def test_question_marks_cases() -> None:
    assert _run_file("question_marks.py", "arrb6???4xxbl5???eee5")["raw_value"] == "true"
    assert _run_file("question_marks.py", "aa6?9")["raw_value"] == "false"


def test_string_reverse_cases() -> None:
    assert _run_file("string_reverse.py", "Hello")["raw_value"] == "olleH"
    assert _run_file("string_reverse.py", "")["raw_value"] == ""


def test_ast_sanitization_strips_cli_entrypoints_and_keeps_helpers() -> None:
    source = (
        "OFFSET = 2\n"
        "def _helper(n):\n"
        "    return n + OFFSET\n"
        "def Solve(val):\n"
        "    return _helper(int(val))\n"
        "x = input()\n"
        "print(Solve(input()))\n"
        "if __name__ == '__main__':\n"
        "    raise RuntimeError('should not run')\n"
        "if '__main__' == __name__:\n"
        "    raise RuntimeError('should not run either')\n"
    )
    res = runner.run_solution_source(source, "Solve", "5", {"type": "string"})
    assert res == {
        "ok": True,
        "raw_value": "7",
        "formatted_value": "7",
        "result_type": "int",
    }


def test_runner_error_conditions() -> None:
    bad_syntax = runner.run_solution_source("def broken(:", "broken", "a", {"type": "string"})
    assert bad_syntax["ok"] is False

    missing_fn = runner.run_solution_source("def other(x): return x", "Nope", "a", {"type": "string"})
    assert missing_fn["ok"] is False

    too_long = runner.run_solution_source(
        "def echo(x): return x",
        "echo",
        "a" * 11,
        {"type": "string", "max_length": 10},
    )
    assert too_long["ok"] is False


def test_manifest_covers_all_root_solutions_and_excludes_subdirs() -> None:
    entries = json.loads((REPO_ROOT / "web" / "manifest.json").read_text(encoding="utf-8"))
    files = [e["file"] for e in entries]
    expected = sorted(p.name for p in REPO_ROOT.glob("*.py"))
    assert files == expected
    assert len(files) == 7

    for entry in entries:
        assert "/" not in entry["file"]
        assert "\\" not in entry["file"]
        py_path = REPO_ROOT / entry["file"]
        assert py_path.is_file()
        assert f"def {entry['function']}" in py_path.read_text(encoding="utf-8")


def test_manifest_auto_discovers_uncataloged_solution(tmp_path: Path) -> None:
    (tmp_path / "sample_tool.py").write_text(
        'def SampleTool(text):\n'
        '    """Counts characters in text."""\n'
        '    return len(text)\n'
        'print(SampleTool(input()))\n',
        encoding="utf-8",
    )
    sub = tmp_path / "scripts"
    sub.mkdir()
    (sub / "ignored.py").write_text("def Ignored(x): return x\n", encoding="utf-8")

    manifest = bm.build_manifest(tmp_path, tmp_path / "missing_catalog.json")
    assert len(manifest) == 1
    item = manifest[0]
    assert item["file"] == "sample_tool.py"
    assert item["function"] == "SampleTool"
    assert item["title"] == "Sample Tool"
    assert item["summary"] == "Counts characters in text."
