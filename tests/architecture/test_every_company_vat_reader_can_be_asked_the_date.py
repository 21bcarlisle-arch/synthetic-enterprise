"""Every company reader of the VAT rate can be asked the date.

One legal rule, many implementations that drift apart: by 25 Oct the domestic-electricity zero rate
(2026-10-01..2027-06-30, commons `uk_vat_rates.json`) was honoured by one reader of
`vat_rate_for_segment` and missed by six
(SEAT_FINDING_SIX_VAT_READERS_STILL_ASK_NO_DATE_AND_THE_WORLDS_OWN_IS_UNDATED_2026-10-25). The
instances were fixed one at a time; this is the class.

The property: in `company/` and `saas/`, a call to `vat_rate_for_segment` without a non-None
`on=` is allowed only inside a function that ALSO reads a dated rate -- a call with `on=`, or the
day-apportioning `vat_rates_by_day`, which takes its start date as a required argument. That
admits an undated fallback for a caller that holds no date (a bill without its fuel), and refuses
a reader that can only ever return the undated band. A call at module level (a default argument)
has no function to be dated in, so it is always refused.

Mutation-proven below by reverting each dated reader to its undated form in memory.
"""
import ast
from pathlib import Path

from tools.python_code_text import code_text

ROOT = Path(__file__).resolve().parents[2]
SCOPES = ("company", "saas")
READER = "vat_rate_for_segment"
DAY_READER = "vat_rates_by_day"


def _name(call: ast.Call) -> str | None:
    f = call.func
    return f.id if isinstance(f, ast.Name) else f.attr if isinstance(f, ast.Attribute) else None


def _is_dated(call: ast.Call) -> bool:
    if _name(call) == DAY_READER:
        return True
    return _name(call) == READER and any(
        k.arg == "on" and not (isinstance(k.value, ast.Constant) and k.value.value is None)
        for k in call.keywords)


def undated_readers(source: str, label: str) -> list[str]:
    """Each undated call to the reader that no dated read in the same function rescues."""
    calls: list[tuple[ast.Call, ast.AST | None]] = []

    def visit(node, fn):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.Lambda)):
            # Defaults and decorators are evaluated in the enclosing scope; the body in its own.
            outer = node.args.defaults + [d for d in node.args.kw_defaults if d is not None]
            outer += getattr(node, "decorator_list", [])
            for child in outer:
                visit(child, fn)
            for child in (node.body if isinstance(node.body, list) else [node.body]):
                visit(child, node)
            return
        if isinstance(node, ast.Call) and _name(node) in (READER, DAY_READER):
            calls.append((node, fn))
        for child in ast.iter_child_nodes(node):
            visit(child, fn)

    visit(ast.parse(source), None)
    dated_fns = {id(fn) for c, fn in calls if fn is not None and _is_dated(c)}
    return [f"{label}:{c.lineno}" for c, fn in calls
            if _name(c) == READER and not _is_dated(c) and (fn is None or id(fn) not in dated_fns)]


def _sources():
    for scope in SCOPES:
        for p in sorted((ROOT / scope).rglob("*.py")):
            # Every file is parsed: the AST, not a substring prefilter, decides what is a call.
            yield p.relative_to(ROOT).as_posix(), p.read_text()


def test_the_scan_sees_the_readers_it_guards():
    # A scan that finds no callers passes vacuously; the readers fixed by name must be seen.
    seen = {label for label, text in _sources()
            if any(isinstance(n, ast.Call) and _name(n) in (READER, DAY_READER) for n in ast.walk(ast.parse(text)))}
    for path in ("company/billing/dd_review.py", "company/pricing/tariff_comparison.py",
                 "company/pricing/renewal_rate_chain.py", "company/interfaces/dd_review_outcome.py"):
        assert path in seen


def test_the_refusing_branch_can_be_taken():
    assert undated_readers("def f(s):\n    return vat_rate_for_segment(s)\n", "x") == ["x:2"]
    assert undated_readers("def f(s, r=vat_rate_for_segment('resi')):\n    return r\n", "x") == ["x:1"]
    assert undated_readers("def f(s):\n    return vat_rate_for_segment(s, fuel='gas', on=None)\n", "x") == ["x:2"]
    assert undated_readers(
        "def f(s, d):\n    if d:\n        return vat_rate_for_segment(s, fuel='gas', on=d)\n"
        "    return vat_rate_for_segment(s)\n", "x") == []


def test_every_company_vat_reader_can_be_asked_the_date():
    offenders = [o for label, text in _sources() for o in undated_readers(text, label)]
    assert offenders == [], f"VAT read with no date and no dated path beside it: {offenders}"


# Each revert is the reader's own pre-fix form; the scan must catch every one.
_REVERTS = [
    ("company/pricing/tariff_comparison.py",
     "rates = vat_rates_by_day(segment, fuel=\"electricity\", start=date.fromisoformat(as_of_date[:10]),\n"
     "                             days=365)\n    return sum(rates) / len(rates)",
     "return vat_rate_for_segment(segment)"),
    ("company/pricing/renewal_rate_chain.py", "vat_rate_for_segment(\"resi\", fuel=commodity, on=on_date)",
     "vat_rate_for_segment(\"resi\")"),
    ("company/interfaces/dd_review_outcome.py", "vat_rate_for_segment(\"resi\", fuel=commodity, on=as_of)",
     "vat_rate_for_segment(\"resi\")"),
    ("company/billing/dd_review.py",
     "(vat_rates_by_day(\"resi\", fuel=fuel, start=period_start, days=total_days)\n"
     "             if fuel is not None else [vat_rate_for_segment(\"resi\")])",
     "[vat_rate_for_segment(\"resi\")]"),
]


def test_reverting_any_dated_reader_is_caught():
    for path, dated, undated in _REVERTS:
        text = (ROOT / path).read_text()
        assert dated in code_text(text), f"{path}: the dated form this mutation reverts is gone -- update the revert"
        assert undated_readers(text.replace(dated, undated), path), f"{path}: revert not caught"
