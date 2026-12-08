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

* Python 3.7+ installed on your system.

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

## 🧪 Testing

To test all solution files or extend test coverage, Python's built-in `unittest` module or `pytest` can be used.

---

## 📜 License

This project is open-source and available under the [MIT License](LICENSE).
