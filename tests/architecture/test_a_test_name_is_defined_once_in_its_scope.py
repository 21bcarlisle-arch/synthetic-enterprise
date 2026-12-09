"""A test name is defined once in its scope, or the first definition never runs.

Python keeps the last `def` of a name in a module or a class, and pytest collects what the
namespace holds. So when two tests in one file share a name, the first one is silently dropped.
Nothing warns: the count reads one fewer, and the test that went missing can never fail.

THE DEFECT, measured 2026-12-09 (docs/staging/done/SEAT_FINDING_TEST_AUDIT_20PCT_BATCH_B2_ALL_28_
MISSING_ASSERTIONS_REPAIRED_AND_TWELVE_TESTS_NEVER_RUN_2026-12-09.md). In the 20% mutation audit,
survivor 342 lived through a mutation that zeroed the very total it asserted. Its file defined
`test_total_clv_shown` twice. An AST census then found 12 more, in 10 files. Four of the shadowed
pairs were copies of each other, so the weaker copy was deleted. The other eight were different
tests and were renamed so both run.

THE SCOPE IS WHAT PYTHON SHADOWS: a module's top level, and each class body, separately. The
same name in two classes, or at module level and in a class, is two tests and is not flagged.

The synthetic legs never read this repository. The live leg reads `git ls-files tests` (archive/
is outside it and is not collected) and floors its population first: a scan that parsed nothing
would otherwise report a clean tree.
"""
from __future__ import annotations

import ast
import pathlib
import subprocess

PROJECT = pathlib.Path(__file__).resolve().parent.parent.parent

# The live tree held 2,112 tracked test modules on 2026-12-09. A floor far below that still
# catches a derivation that has collapsed to nothing, without pinning today's count.
_POPULATION_FLOOR = 1000


def repeated_test_names(source: str) -> list[tuple[str, str, int, int]]:
    """(scope, name, first line, shadowing line) for each test defined twice in one scope."""
    found: list[tuple[str, str, int, int]] = []

    def scan(body: list[ast.stmt], scope: str) -> None:
        seen: dict[str, int] = {}
        for node in body:
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                if node.name.startswith(("test", "Test")):
                    if node.name in seen:
                        found.append((scope, node.name, seen[node.name], node.lineno))
                    seen[node.name] = node.lineno
                if isinstance(node, ast.ClassDef):
                    scan(node.body, f"{scope}::{node.name}" if scope else node.name)

    scan(ast.parse(source).body, "")
    return found


def _is_test_module(path: str) -> bool:
    name = path.rsplit("/", 1)[-1]
    return name.endswith(".py") and (name.startswith("test_") or name.endswith("_test.py"))


def test_every_kind_of_case_is_present_before_any_verdict_is_read() -> None:
    """A detector that flags everything, or nothing, must fail somewhere below."""
    source = (
        "def test_a(): pass\n"
        "def test_a(): pass\n"  # shadowed at module level
        "class TestX:\n"
        "    def test_b(self): pass\n"
        "    def test_b(self): pass\n"  # shadowed in a class
        "    def test_a(self): pass\n"  # same name, different scope
        "class TestY:\n"
        "    def test_b(self): pass\n"  # same name, sibling class
        "def helper(): pass\n"
        "def helper(): pass\n"  # not a test: out of scope
    )
    found = repeated_test_names(source)
    assert ("", "test_a", 1, 2) in found
    assert ("TestX", "test_b", 4, 5) in found
    assert len(found) == 2, found


def test_a_repeated_class_is_flagged() -> None:
    found = repeated_test_names("class TestZ:\n    pass\nclass TestZ:\n    pass\n")
    assert found == [("", "TestZ", 1, 3)]


def test_the_live_tree_defines_each_test_name_once_in_its_scope() -> None:
    listed = subprocess.run(
        ["git", "ls-files", "tests"], cwd=PROJECT, capture_output=True, text=True, check=True
    ).stdout.split()
    modules = [p for p in listed if _is_test_module(p) and (PROJECT / p).is_file()]
    assert len(modules) >= _POPULATION_FLOOR, (
        f"only {len(modules)} tracked test modules found under tests/; the scan has lost its subject"
    )
    problems = []
    for rel in modules:
        source = (PROJECT / rel).read_text(encoding="utf-8")
        for scope, name, first, second in repeated_test_names(source):
            where = f"{rel}::{scope}" if scope else rel
            problems.append(f"{where}: {name} at line {first} is shadowed by line {second}")
    assert not problems, (
        "a test defined twice in one scope never runs its first definition; rename one or delete "
        "the weaker copy:\n" + "\n".join(problems)
    )
