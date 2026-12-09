# Coderbyte Python Solutions

A repository containing Python 3 solutions to various algorithms and coding challenges from [Coderbyte](https://coderbyte.com/).

## 📋 Overview

This repository includes clean, optimized Python solutions for foundational data structures, string manipulation, pattern matching, and combinatorics problems.

---

## 📁 Included Solutions

| File | Challenge Name | Description | Key Topics / Concepts |
| :--- | :--- | :--- | :--- |
| [`bracket_combination.py`](./bracket_combination.py) | **Bracket Combinations** | Calculates the number of valid parenthetical combinations for `N` pairs of parentheses (Catalan numbers). Includes unit tests using `unittest`. | Combinatorics, Catalan Number, Unit Testing (`unittest`) |
| [`bracket_matcher.py`](./bracket_matcher.py) | **Bracket Matcher** | Validates if parentheses within a given string are properly matched and nested. | Stack / Counter Logic, String Parsing |
| [`codeland_username_validation.py`](./codeland_username_validation.py) | **Codeland Username Validation** | Validates username syntax (length 4–25 characters, starts with a letter, ends without an underscore, only letters/numbers/underscores). | Regular Expressions (`re`) |
| [`first_factorial.py`](./first_factorial.py) | **First Factorial** | Calculates the factorial of a given integer using standard library utilities. | Mathematics, `math.factorial` |
| [`longest_word.py`](./longest_word.py) | **Longest Word** | Extracts and returns the longest word in a sentence, stripping out punctuation and symbols. | Regular Expressions (`re`), String Splitting |
| [`question_marks.py`](./question_marks.py) | **Questions Marks** | Determines if every pair of single-digit numbers summing to 10 has exactly 3 question marks `?` between them. | List Comprehension, Index Tracking, Regex/Counting |
| [`string_reverse.py`](./string_reverse.py) | **First Reverse** | Reverses a given string parameter. | String Slicing (`[::-1]`) |

---

## 🚀 Running the Solutions

### Prerequisites

* Python 3.8+ installed on your system (Python 3.10+ recommended).

### Executing a Solution

You can execute any script directly from the terminal. The scripts read input from standard input (`stdin`).

```bash
python bracket_matcher.py
```

**Example execution with inline input:**

```bash
echo "(hello (world))" | python bracket_matcher.py
# Output: 1
```

### Running Unit Tests

`bracket_combination.py` includes built-in unit tests. Run the script directly to execute the test suite:

```bash
python bracket_combination.py
```

---

## 🌐 Interactive Web Showcase (Netlify + Pyodide)

All root `.py` solutions can be run directly in a web browser by non-technical users without duplicating any solution code. The **Dark Telemetry** frontend ([`index.html`](./index.html), [`web/styles.css`](./web/styles.css), [`web/app.js`](./web/app.js)) loads Pyodide (WebAssembly Python) and executes the original root `.py` files via an AST-safe loader ([`web/runner.py`](./web/runner.py)) that strips top-level `input()`, `print()`, and `__main__` guards without modifying the source scripts.

- **Repository Intro Header**: Displays the solution summary, dynamic challenge count, runtime details, and license.
- **Interactive Runner**: Live search, category filter pills, clickable example presets, strict input validation, and formatted output banners.
- **Live Source Viewer**: Fetches and renders each original root `.py` file with syntax highlighting.

### Project Structure

```text
.
├── *.py                     # Original Coderbyte Python solutions (single source of truth)
├── index.html               # Dark Telemetry showcase entry point
├── netlify.toml             # Netlify build, headers, and 404 route rules
├── scripts/
│   └── build_manifest.py    # AST auto-discovery generator for web/manifest.json
├── tests/
│   └── test_showcase.py     # Unit & integration tests for runner and manifest builder
└── web/
    ├── app.js               # Pyodide runtime, UI state, validation, syntax highlighter
    ├── catalog.json         # Non-technical titles, summaries, bounds, and examples
    ├── manifest.json        # Generated manifest merged from root *.py + catalog.json
    ├── runner.py            # AST sanitizer and safe input/output runner
    └── styles.css           # Dark Telemetry theme styles
```

### Local Preview

```bash
python scripts/build_manifest.py
python -m http.server 8000
```

Then open `http://localhost:8000` in your browser.

### Adding a New Solution

1. Add your `.py` solution file to the repository root.
2. (Optional) Add non-technical labels and examples in [`web/catalog.json`](./web/catalog.json).
3. Regenerate the manifest: `python scripts/build_manifest.py`.

### Deploying to Netlify

[`netlify.toml`](./netlify.toml) is pre-configured to run `python3 scripts/build_manifest.py`, publish `.`, serve root `/*.py` files as `text/plain; charset=utf-8`, and block `/tests/*`, `/scripts/*`, and `/*.zip` with `404` redirects. Connect the repository in Netlify or drag-and-drop the folder to deploy.

---

## 🧪 Testing

To run the automated test suite for the showcase runner and manifest generator:

```bash
pytest -v
```

---

## 📜 License

This project is open-source and available under the [MIT License](LICENSE).
