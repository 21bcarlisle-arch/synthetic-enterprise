"""Every world draw the harness can re-draw is reached through its module attribute at every site.

DEFECT CLASS (the rankq -2.45 fault, s.12g): a floor or paired comparison re-draws a disturbance
by `setattr` on its module. A site that bound the function at import time (`from m import f` at
module scope, `f = m.f`, a default argument) keeps the ORIGINAL, so one branch of a pair answers on
the re-drawn die and the other on the old one. Totals stay plausible and the effect is ~12x wrong.
The instance test (`test_an_offer_is_answered_on_the_roll_the_floor_redrew`) covers one symbol in
one directory; this covers every key in `REDRAW_KEYS`, in `simulation/` and `tools/`, and every
import-time binding shape. Inventory and requirement:
`docs/staging/SEAT_RECORD_PAIRED_COMPARISON_SITES_AND_THE_SHARED_DISTURBANCE_REQUIREMENT_2026-11-30.md`.
"""
from __future__ import annotations

import ast
from pathlib import Path

from tools.run_value_cycle_ab import REDRAW_KEYS, resolve_redraw_target

REPO = Path(__file__).resolve().parents[2]
SCANNED = ("simulation", "tools")


def _import_time_nodes(body):
    """Statements executed at import: module and class bodies, not function bodies."""
    for node in body:
        yield node
        if isinstance(node, ast.ClassDef):
            yield from _import_time_nodes(node.body)
        elif isinstance(node, (ast.If, ast.Try, ast.With, ast.For, ast.While)):
            for field in ("body", "orelse", "finalbody"):
                yield from _import_time_nodes(getattr(node, field, []) or [])
            for h in getattr(node, "handlers", []):
                yield from _import_time_nodes(h.body)


def _reads(tree: ast.AST, symbol: str) -> bool:
    """The file names `symbol` in code: a name, an attribute or an import alias. Docstrings do not count."""
    return any((isinstance(n, ast.Name) and n.id == symbol)
               or (isinstance(n, ast.Attribute) and n.attr == symbol)
               or (isinstance(n, ast.alias) and n.name == symbol) for n in ast.walk(tree))


def _binds_at_import(tree: ast.AST, module: str, symbol: str) -> list[int]:
    """Lines where `symbol` from `module` is captured at import time and escapes a module setattr."""
    hits = []
    for node in _import_time_nodes(tree.body):
        if isinstance(node, ast.ImportFrom) and node.module == module and any(
                a.name == symbol for a in node.names):
            hits.append(node.lineno)
        elif isinstance(node, (ast.Assign, ast.AnnAssign)) and node.value is not None and any(
                isinstance(n, ast.Attribute) and n.attr == symbol for n in ast.walk(node.value)):
            hits.append(node.lineno)
    for fn in ast.walk(tree):
        if isinstance(fn, (ast.FunctionDef, ast.AsyncFunctionDef, ast.Lambda)):
            for d in fn.args.defaults + [d for d in fn.args.kw_defaults if d is not None]:
                if any(isinstance(n, ast.Attribute) and n.attr == symbol for n in ast.walk(d)) or (
                        isinstance(d, ast.Name) and d.id == symbol):
                    hits.append(d.lineno)
    return hits


def _targets():
    return [resolve_redraw_target(k)[:2] for k in REDRAW_KEYS]


def test_the_scanner_catches_every_mismatch_shape_and_passes_a_call_time_read():
    """The rare branch can be taken: each import-time shape is flagged, the safe shapes are not."""
    m, s = "simulation.customer_events", "churn_roll_for_renewal"
    mismatched = {
        "top": f"from {m} import {s}\n",
        "guarded": f"try:\n    from {m} import {s}\nexcept ImportError:\n    pass\n",
        "alias": f"import {m} as ce\nroll = ce.{s}\n",
        "class": f"import {m} as ce\nclass A:\n    r = ce.{s}\n",
        "default": f"import {m} as ce\ndef f(r=ce.{s}):\n    return r()\n",
    }
    for shape, src in mismatched.items():
        assert _binds_at_import(ast.parse(src), m, s), shape
    safe = (f"import {m} as ce\ndef f():\n    from {m} import {s}\n    return ce.{s}() + {s}()\n")
    assert _binds_at_import(ast.parse(safe), m, s) == []


def test_no_redraw_key_is_bound_at_import_anywhere_a_paired_branch_reads_it():
    targets = _targets()
    assert len(targets) == len(REDRAW_KEYS) >= 2, targets
    bad, reached = [], {s: 0 for _, s in targets}
    for top in SCANNED:
        for path in sorted((REPO / top).rglob("*.py")):
            tree = ast.parse(path.read_text())
            for module, symbol in targets:
                if not _reads(tree, symbol):
                    continue
                reached[symbol] += 1
                bad += [f"{path.relative_to(REPO)}:{n} binds {symbol}"
                        for n in _binds_at_import(tree, module, symbol)]
    # The scan reached real readers of every key (code, not prose), or "no binding found" measures
    # nothing.
    assert all(n >= 2 for n in reached.values()), reached
    assert bad == [], bad
