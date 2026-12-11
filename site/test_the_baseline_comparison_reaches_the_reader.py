"""The baseline comparison must reach the RENDERED page, not just the feed.

THE DEFECT IT SERVES. On 2026-08-28 a grep for `level_share_of_advantage`, `value_cycle_ab` and
`selection_gbp` across `site/`, `tools/generate_dashboard_data.py`, `saas/reporting/` and
`docs/reports/` returned one file -- `site/data/delivery.json` -- carrying a lane claim and not a
figure. The site published a profitable supplier at £153,245 net and said nothing about the
flat-rules run that matches it. The director's thesis contains the requirement in terms: *"there
has to be a BASELINE to beat -- the same book run by a supplier applying flat rules with no
per-customer view -- or 'it performed well' means nothing."*

WHICH PAGE, AND NOT ONLY WHAT IT SAYS (2026-09-10). Every control below asks whether the page
says the right thing, and until this date none of them could say WHICH page: the subject was
`SITE / "data" / "value_arms.json"` and `SITE / "capabilities" / "index.html"`, the files in
whatever tree the suite happened to run in. Both of the most serious defects found in this
comparison during the first ten days of September were REPAIRED IN THE WORKING TREE and stayed
invisible to every control over them, for exactly that reason: the control read the same file the
repair was sitting in and reported the repaired state as the published one. The subject is now the
INDEX copy, via `_published_blob`; `DOOR_REL` above it argues why the index and not `HEAD`, which
is a question about `tools/surgical_land.py`'s gate extract and not a matter of taste.

R15 -- the six mutations that bought it, each run and reverted, on 2026-09-10:
  * poison `site/data/value_arms.json` IN THE WORKING TREE ONLY (`available: false`) -> 137 passed.
    Poison unchanged, `git add`ed so the index carries it -> 60 failed, 67 errors. The pair is the
    control: the first leg alone is satisfied by a reader that reads nothing at all.
  * poison the door IN THE WORKING TREE ONLY (blank the `#arms-legs-first` render, rename its
    element) -> 137 passed. Staged -> 9 failed.
  * `_published_blob` returns `(base / rel).read_text()` ->
    `test_the_reader_returns_the_INDEX_copy_when_the_working_tree_disagrees` and the fail-closed
    rung both red.
  * `_published_blob` falls back to the working tree when git cannot answer -> the fail-closed
    rung reds (DID NOT RAISE). This is the fail-open that would restore the whole defect.
  * empty the AST guard's subject list -> its own non-vacuity leg reds, not its silence.
  * restore the deleted `DOOR = SITE / "capabilities" / "index.html"` -> the AST guard names the
    line. That is the relapse, and it is one ordinary-looking line long.

WHY THE SUBJECT IS THE RENDERED DOM AND NOT THE JSON. This project's own
`test_published_caveat_reaches_the_reader.py` records the class: for a day the corrected sentence
was in the code, in the tree, and NOT in what a browser put on screen, and nothing was red,
because every assertion took an in-process object as its subject. A feed carrying `selection_gbp`
proves nothing about whether a reader meets it. So this drives the REAL door through its own boot
path with `site/_live_harness.mjs` and asserts on what the page actually rendered.

R15 -- the mutations, each run and reverted:
  * delete the `#arms-split` render -> `test_the_selection_leg_reaches_the_reader_as_a_negative` reds.
  * delete the `#arms-errorbar` render -> `test_the_error_bar_reaches_the_reader_before_the_number`
    reds (this is the one that matters most: the point estimate is 25x smaller than its own spread,
    so publishing it bare would be the misleading version of an honest result).
  * render the level arm's missing realised net as £0 ->
    `test_a_figure_the_run_never_computed_renders_as_an_absence_not_a_zero` reds.
  * render `is_the_published_supplier.statement` only when `same_supplier` is true ->
    `test_a_divergent_published_run_renders_as_a_divergence` reds.
  * drop the `Provisional` pill -> `test_the_reading_is_labelled_provisional_where_a_reader_sees_it`
    reds.
The null rung is `test_an_unavailable_feed_renders_an_absence_and_never_a_zero`: it must stay green
through all five, because every one of them is about what a reader meets, not about the feed.

R15, the composition rungs added 2026-09-08 -- each run and reverted, and the second one SURVIVED
its first draft, which is why the judge below checks each branch for what it must SAY and not only
for what it must not:
  * delete the `#arms-composition` assignment      -> all three composition rungs red.
  * refuse on every branch (`else if (true)`)      -> `..._and_one_that_agrees_does_not` reds. The
    first draft passed this: the refusal's text comes from `why_not_readable`, a readable feed
    carries none, so a hard-wired refusal printed a bare heading and satisfied an absence check.
  * drop the census when nothing disagrees         -> the same rung reds ("we looked and nothing
    later disagrees" and "nobody looked" are the two states this block exists to separate).
  * collapse `readable === null` into the reading  -> the same rung reds on its third subject: a
    split whose readability was never TESTED would render as a stated composition.
  * stop naming the published run in the table     -> the same rung reds.

R15, the census's OWN attribution, added 2026-09-08 after the headline's -- because the same shape
was live one panel down and closing it in one place had not been the same as enumerating it. The
composition panel states a share of ONE quantity once per run, plus the superseded panel's share in
its closing prose, and every rung over it asked only whether a share was on the panel. The poison,
applied to the DOOR and reverted:
  * swap which run each share is attributed to -- feed says published 6.8% and later 93.9%, page
    prints published 93.9% and later 6.8% -> BEFORE: `_composition_defects` returned NOTHING and
    the file was green while a reader was told the published run found the opposite of what it
    found. AFTER: reds on three legs, each naming the run it could not attribute.
The rung that holds it is `test_MUTATION_a_census_that_swaps_two_runs_shares_is_caught_and_both_
orders_are_reachable`, and it poisons via two FEEDS rather than the door, because a test may not
edit production: each page must satisfy its own feed, and page B checked against feed A's claims
must not. Its two self-legs are the reachability half -- a helper that refused everything would
fail them, and "refuses correctly" is what a guard that refuses ALL of its partition also passes.

R15, the ATTRIBUTION rungs added 2026-09-08, and the poison round was run BEFORE them because
"survived" means two opposite things. The headline now carries TWO legs with TWO verdicts in one
sentence -- the advantage RESOLVES while the selection leg WITHHOLDS -- and every rung over it
asked only whether a phrase was on the page. Poisons applied to the published feed and reverted:
  * swap the two legs' whole verdict sentences    -> BEFORE: 89 passed, the file green while the
    page told a reader the opposite of the feed about both legs. AFTER: reds on the advantage's
    own band, missing from the advantage's own region.
  * add the refusal to the RESOLVED leg's sentence, changing nothing else -> BEFORE: green (every
    phrase the old rungs looked for was already present). AFTER: reds on attribution. This is the
    discriminating poison: it is invisible to any whole-page presence check.
  * render the boundary figure twice              -> reds, fail-closed and in those words, because
    a page that marks no boundary is one a READER cannot attribute either.
  * state a direction for the WITHHELD leg        -> reds on that leg's own region.
The reachability leg is `test_MUTATION_a_verdict_rendered_under_the_other_legs_lead_is_caught_and_
the_mirror_is_reachable`: it drives the MIRROR state -- advantage withheld, selection leg resolved
-- through the real door and asserts the same rungs PASS, so the attribution helper cannot pass by
refusing everything. Neutering that helper reds it (DID NOT RAISE), which is how it was proved.
"""
from __future__ import annotations

import copy
import decimal
import html as html_lib
import json
import math
import re
import subprocess
from pathlib import Path

import pytest
from test_the_published_bytes_reader import (
    published_blob,
    published_file,
    published_json,
    refuse_working_tree_reads,
)

SITE = Path(__file__).resolve().parent
PROJECT = SITE.parent
HARNESS = SITE / "_live_harness.mjs"

# ── the subjects, as PATHS IN GIT rather than files on disk ───────────────────────────────────
#
# THE DEFECT THIS ADDRESSES (2026-09-10, and it is the reason every constant below is a string
# and not a `Path`). Both of the most serious defects this stretch found in the published
# comparison were REPAIRED IN THE WORKING TREE and stayed invisible to every control over them,
# because each control read the same file the repair was sitting in and therefore reported the
# repaired state as the published one. A door test whose subject is `SITE / "data" / x.json`
# cannot tell "the reader can see this" from "someone in this tree has fixed it and not landed
# it", and those are the only two states it exists to separate.
#
# `site/test_the_published_bytes_reader.py` holds the reader and argues why the subject is the INDEX copy and
# not `HEAD` -- a question about `tools/surgical_land.py`'s gate extract and not a matter of
# taste. Read it there rather than a paraphrase here.
DOOR_REL = "site/capabilities/index.html"
FEED_REL = "site/data/value_arms.json"
GROWTH_REL = "site/data/book_growth.json"
CAPS_REL = "site/data/capabilities_door.json"
DD_ARMS_REL = "site/data/dd_opening_arms.json"


#: The published-bytes reader, under this file's long-standing private names. The mechanism moved
#: to `site/test_the_published_bytes_reader.py` on 2026-09-10 so the other eight door tests could take the same
#: subject; the aliases stay because ~140 call sites below read better with them.
_published_blob = published_blob
_published_json = published_json


def _published_door() -> Path:
    """The published door, on disk, because the render harness boots a FILE."""
    return published_file(DOOR_REL)


# ── the control over the READER, which is the thing every other control rests on ──────
#
# Everything below this file's first section asks "does the page say the right thing". None of
# them can tell WHICH page, and until 2026-09-10 the answer was "whichever one this tree happens
# to be holding". The reader that fixed that, and the scratch-repo proofs that it returns the
# INDEX copy and FAILS CLOSED rather than falling back to disk, live in `site/test_the_published_bytes_reader.py`
# and are proved in `site/test_the_published_bytes_reader.py` -- one copy, because this defect is
# now guarded in nine files and a control copied nine times is repaired in one and rots in eight.


def test_no_subject_of_this_file_is_read_from_the_working_tree():
    """THE RELAPSE GUARD, and it reads this file's own AST rather than my having been careful.

    The subjects come from the `*_REL` constants, so a sixth feed added to `_render` is covered
    the day it is added and not the day someone remembers this test exists.

    Fires on: restoring any of the five deleted `SITE / ...` constants. Proved by doing exactly
    that -- see the mutation log at the head of this file.
    """
    refuse_working_tree_reads(__file__, (DOOR_REL, FEED_REL, GROWTH_REL, CAPS_REL, DD_ARMS_REL))


def test_the_door_the_harness_boots_is_the_published_one():
    """The door reaches the harness as a materialised file, which is a second mechanism.

    Named as plumbing, because that is what it is: it says the bytes node boots are the bytes git
    returned, and nothing more. Fires on the scratch copy being truncated, re-encoded, or written
    from the wrong source.
    """
    assert _published_door().read_text(encoding="utf-8") == _published_blob(DOOR_REL)


#: The elements this section renders into. All of them, so a section that renders half of itself
#: is a red rather than a silently thinner page.
PANELS = ("arms-headline", "arms-published", "arms-realised", "arms-household", "arms-split",
          "arms-errorbar", "arms-decisions", "arms-method", "arms-inference", "arms-note",
          "arms-market", "arms-sample", "arms-departure", "arms-svt-belief",
          "arms-composition", "arms-redraw", "arms-legs-first", "arms-blind-envelope",
          # ADDED 2026-09-27 WITH THE CROSS-CODE BLOCK. A panel absent from this tuple is not
          # returned by the harness at all, so a control over it would read `""` and pass its own
          # absence check on a door that renders nothing -- which is the shape the whole file
          # exists to refuse.
          "arms-selection-across-code")


def _text(fragment: str) -> str:
    """What a READER sees: tags stripped and entities decoded.

    Asserting against raw innerHTML is how a correct page gets reported red -- the door escapes
    everything through its own `esc()` before assigning, so `&quot;` and `&mdash;` are in the
    string and never on the screen.
    """
    # A path or hash run sits one tap down in an evidence fold (steer of 26 Oct, 3(b)); its
    # label ("a commit") is dropped and the run itself kept as the sentence's text. Unwrap it
    # before stripping tags, or the tag boundary reads as a space before the comma.
    fragment = re.sub(r'<label class="ev"[^>]*><input[^>]*>(?:<span class="ev-k">[^<]*</span>)?<span class="ev-v">(.*?)</span></label>',
                      r"\1", fragment, flags=re.S)
    return re.sub(r"\s+", " ", html_lib.unescape(re.sub(r"<[^>]+>", " ", fragment))).strip()


def _render(feed: dict, growth: dict | None = None, raw: bool = False) -> dict:
    """Drive the real door with the given feed and return {id: rendered text a reader sees}.

    `growth` overrides the book-growth feed. It is a parameter rather than a constant because the
    sample bound below is authored by THAT producer and read by this page, so the only way to
    prove the page reads it -- rather than printing a number that happens to match -- is to drive
    the door with a different one.

    `raw` returns the innerHTML UNSTRIPPED, and it exists because `_text` is blind to a class of
    real defect. Every control here reads stripped text, so a mutation that changes only the
    MARKUP survives all of them -- and on this page markup carries meaning: amber qualifies the
    headline figure, muted footnotes it. One survived mutation (2026-09-08: the survivorship
    verdict styled amber unconditionally) is what bought this parameter. Use it only for a claim
    about the styling itself; a figure asserted against raw HTML reds on a correct page, which is
    what `_text` exists to prevent.
    """
    if not HARNESS.is_file():
        pytest.fail("site/_live_harness.mjs is missing -- the render check is UNAVAILABLE, and an "
                    "unavailable check is a FAILED check (R15)")
    payload = {
        "../data/value_arms.json": feed,
        # The door gained a FOURTH feed on 2026-09-03 (the opening direct-debit
        # comparison). Same reason as the line above: the harness rejects a url the
        # caller did not supply, so every feed the door fetches has to be supplied here
        # or this control reds on a page that is fine.
        "../data/dd_opening_arms.json": _published_json(DD_ARMS_REL),
        "../data/engagement_separation.json": _published_json("site/data/engagement_separation.json"),
        "../data/billing_accuracy.json": _published_json("site/data/billing_accuracy.json"),
        "../data/book_growth.json": (
            _published_json(GROWTH_REL) if growth is None else growth),
        "../data/capabilities_door.json": _published_json(CAPS_REL),
    }
    proc = subprocess.run(
        ["node", str(HARNESS), str(_published_door())],
        input=json.dumps(payload), capture_output=True, text=True, timeout=120,
    )
    assert proc.returncode == 0, "the render harness failed: {}".format(proc.stderr[-2000:])
    out = json.loads(proc.stdout)
    meta = out.get("_meta") or {}
    assert not meta.get("unresolved"), (
        "the door asked for a feed this test did not supply ({}), so whatever it rendered is not "
        "what a browser would".format(meta.get("unresolved")))
    assert not meta.get("scriptError"), "the door's own script threw: {}".format(
        meta.get("scriptError"))
    rendered = {}
    for panel in PANELS:
        element = out.get(panel) or {}
        # RAW MARKUP FOR THE ONE THING `_text` IS BLIND TO: styling. A block rendered amber says
        # "this bounds the figure above"; the same words in muted say "footnote". Stripped to text
        # the two are identical, so a mutation that ambers every branch survives every text
        # assertion in this file -- which is exactly how it was caught.
        if raw:
            rendered[panel] = element.get("innerHTML") or ""
            continue
        rendered[panel] = _text(element.get("innerHTML") or "") or _text(
            element.get("textContent") or "")
    return rendered


def _live_feed() -> dict:
    """The feed A READER GETS, which is the published one -- not the one in this tree.

    "Live" here means published. `_published_json` fails, with the path named, when there is no
    published copy at all: a `site/data/value_arms.json` that exists on disk and has never been
    committed is the defect, not the excuse.
    """
    return _published_json(FEED_REL)


@pytest.fixture(scope="module")
def live() -> dict:
    feed = _live_feed()
    if not feed.get("available"):
        pytest.fail("the published arm comparison is unavailable ({}), so the door renders no "
                    "comparison and this control cannot run".format(feed.get("reason")))
    return _render(feed)


def _gbp(value: float) -> str:
    """The page's own `gbp()`, mirrored -- including what it does to a NEGATIVE.

    THE DEFECT THIS CARRIED, found 2026-09-10 by the first published run whose selection leg came
    out below zero. This helper was `"£{:,}".format(round(value))`, which renders -333 as `£-333`.
    The door renders `−£333`: the sign goes in FRONT of the £, and it is U+2212 MINUS rather than
    an ASCII hyphen, both on purpose and both documented in the render's own comment ("£-175 reads
    as a typo where -£175 reads as a result").

    So every assertion of the form `_gbp(x) in rendered` was, for negative x, comparing a string
    the page cannot emit. It never fired because `selection_gbp` had been positive on every run
    that reached this page -- a control that agrees with its subject only on the half of the
    number line the data happened to occupy. The value flipping sign is not what broke it; it is
    what finally made it observable.
    """
    n = round(value)
    return ("−£" if n < 0 else "£") + "{:,}".format(abs(n))


# ── the three arms, and the money ────────────────────────────────────────────────────────────

def test_this_files_own_money_formatter_agrees_with_the_door_on_a_NEGATIVE():
    """THE HELPER, PINNED TO THE RULE RATHER THAN TO THE SIGN THE DATA HAPPENS TO HAVE.

    The fix above is only OBSERVABLE while a published run has a negative selection leg. The day
    one comes back positive, a relapse in `_gbp` stops reddening anything and waits for the next
    negative run to mislead somebody -- which is exactly how it survived until 2026-09-10 in the
    first place. So the rule is asserted directly, at a value this file chooses, and the control
    no longer depends on what the world produced this week.

    The three properties are the door's, from its own comment: sign BEFORE the £, U+2212 MINUS and
    not an ASCII hyphen, and thousands separated.
    """
    assert _gbp(-333) == "−£333"
    assert _gbp(-1234) == "−£1,234", "the negative branch lost its thousands separator"
    assert _gbp(1234) == "£1,234", "the positive branch moved when only the negative should have"
    assert "-" not in _gbp(-333), (
        "the helper emits an ASCII hyphen where the door emits U+2212, so a `_gbp(x) in rendered` "
        "assertion silently cannot match on any negative figure")


def test_the_baseline_and_the_arm_reach_the_rendered_page(live):
    feed = _live_feed()
    arms = {a["key"]: a for a in feed["realised"]["arms"]}
    rendered = live["arms-realised"]

    assert _gbp(arms["control"]["net_gbp"]) in rendered, (
        "the flat-rules baseline's net margin is not on the page a reader opens")
    assert _gbp(arms["value"]["net_gbp"]) in rendered, (
        "the per-customer arm's net margin is not on the page a reader opens")
    assert feed["realised"]["clock"] in rendered, "the table renders money without its clock (R14)"


def test_a_figure_the_run_never_computed_renders_as_an_absence_not_a_zero():
    """A net margin the run never computed must render as an absence. A £0 there would read as
    "this arm earned nothing", which is the opposite of "we could not put it on this clock".

    ITS SUBJECT IS A CONSTRUCTED FEED, NOT THE LIVE ONE (2026-08-28). This used to assert the
    absence against the live page, which was sound only while the level arm's realised net was
    genuinely unrecoverable. On 2026-08-28 the A/B tool was repaired to put all three arms on the
    realised clock, the figure arrived, and this control's own subject stopped existing -- the
    shape where a page consolidation deletes the only instance a control was watching and the
    control is quietly dropped with it. Re-aimed rather than deleted: it now drives the door with
    the level arm's figure REMOVED, so it tests the door's absence path directly and keeps
    testing it however the live run comes out. The live page's positive case is asserted in
    `test_every_arm_that_has_a_figure_renders_it`.
    """
    feed = copy.deepcopy(_live_feed())
    level = [a for a in feed["realised"]["arms"] if a["key"] == "level"][0]
    level["net_gbp"] = None
    level["advantage_gbp"] = None
    level["absent_reason"] = "the run never summed it"
    rendered = _render(feed)

    assert "not on this clock" in rendered["arms-realised"], (
        "a net margin the run never computed did not render as an absence")
    assert "£0" not in rendered["arms-realised"], (
        "a figure the run never computed rendered as zero pounds")


def test_every_arm_that_has_a_figure_renders_it(live):
    """The positive half: an arm the run DID score reaches the reader as its own number.

    Written when the level arm's realised net became recoverable (2026-08-28). Until then the
    page told a reader the baseline existed and beat us, and could not tell them by how much --
    the hole this whole comparison exists to fill, sitting in the middle of it.
    """
    feed = _live_feed()
    rendered = live["arms-realised"]
    scored = [a for a in feed["realised"]["arms"] if a["net_gbp"] is not None]
    assert scored, "no arm on the realised clock carries a figure at all"
    for arm in scored:
        assert _gbp(arm["net_gbp"]) in rendered, (
            "the {} arm has a realised net margin of {} in the feed and it is not on the page a "
            "reader opens".format(arm["key"], _gbp(arm["net_gbp"])))


def test_the_selection_leg_reaches_the_reader_as_a_SIZE_and_never_as_a_SIGN(live):
    """The superseded panel may publish the choosing's MAGNITUDE and may not publish a direction.

    WHAT THIS REPLACED, AND WHY IT IS A REVERSAL (2026-09-21). This rung was
    `..._with_its_own_sign`, and it ASSERTED the defect: it required `signed(selection_gbp)` --
    "−£1,904" -- to be on the page, and was satisfied by a trailing clause saying the words "not
    a direction" somewhere in the same panel. Both halves passed for weeks while the panel beside
    it, `#arms-legs-first`, refused the IDENTICAL quantity outright: nine seeds, a family
    straddling zero, no direction stated. One page, one quantity, two answers -- and the control
    over the weaker one was the thing holding it in place. A control pinned to today's rendering
    goes red when the page becomes more honest, which is exactly what this one did.

    THE PROPERTY IT IS KEYED TO NOW. The size reaches the reader; the signed rendering of that
    same size does not; and the refusal is the panel's own standing heading rather than a clause
    a reader may stop before. `selection_gbp` keeps its sign IN THE FEED and that is deliberate --
    the magnitude has to stay auditable against the run -- so what is checked is the RENDERING.

    THE SIGN CHECK IS TWO-SIDED ON PURPOSE. `+£1,904` is refused as well as `−£1,904`, so the day
    a run draws the other way this rung does not quietly go blind to half the number line -- the
    failure `_gbp`'s own docstring records against the helper it calls.
    """
    feed = _live_feed()
    provisioned = feed["provisioned"]
    selection = provisioned["selection_gbp"]
    magnitude = provisioned["selection_magnitude_gbp"]
    rendered = live["arms-split"]

    assert magnitude == abs(selection), (
        "the feed's published magnitude ({}) is not the size of its own signed figure ({}), so "
        "the page is rendering a number the run did not compute".format(magnitude, selection))
    assert _gbp(magnitude) in rendered, (
        "the size of the per-customer choosing ({}) does not reach the reader at all".format(
            _gbp(magnitude)))
    assert "the choosing is therefore worth" in rendered.lower()
    for direction in ("−£{:,}".format(abs(round(selection))),
                      "+£{:,}".format(abs(round(selection)))):
        assert direction not in rendered, (
            "the superseded panel states a DIRECTION for the choosing ({}) that no seed family "
            "on this clock has ever graded, one panel along from the leg that refuses the same "
            "quantity outright".format(direction))
    assert "no direction is stated for the choosing on this clock" in rendered.lower(), (
        "the panel prints the size without the page's standing refusal, so the magnitude reads "
        "as a finding about which way the choosing went")
    # The level arm is what makes the split readable at all: without its figure on the page the
    # size is an unexplained assertion.
    level = [a for a in feed["provisioned"]["arms"] if a["key"] == "level"][0]
    assert _gbp(level["net_gbp"]) in rendered, "the level arm's own net margin is not rendered"


def test_the_refusal_the_panel_carries_is_the_FEEDS_and_names_the_subtraction_round_it(live):
    """Both clauses reach the reader, and neither is prose this test file wrote.

    WHY THE SECOND CLAUSE EXISTS AT ALL. Removing the sign is not the whole repair: the two arm
    advantages in this panel keep theirs, and their difference IS the size, so the direction is
    one subtraction away from any reader who does it. A page that stripped the sign and said
    nothing about that arithmetic would be hiding the recovery rather than refusing the claim --
    the "reader does the addition" shape this site already records against the population-repair
    bias clause. So the panel names its own back door and disqualifies that too.

    THE BYTES ARE THE FEED'S. Asserting a phrase this file composes would pass on a page that
    authored its own reassurance, which is the failure the `#arms-composition` rungs above record.
    """
    provisioned = _live_feed()["provisioned"]
    rendered = live["arms-split"]
    for key in ("no_spread_on_this_clock", "and_subtracting_the_arms_does_not_restore_it"):
        clause = provisioned.get(key)
        assert clause, (
            "the published feed carries no `{}`, so whatever refusal is on that panel was "
            "authored by the page rather than measured".format(key))
        assert _door_prose(clause) in rendered, (
            "`{}` is in the feed and not on the page a reader opens: {}".format(
                key, _door_prose(clause)[:120]))


def test_MUTATION_a_panel_that_keeps_the_figure_and_drops_the_clause_is_caught(live):
    """The discriminating poison: the size stays, the refusal goes. Driven through the real door.

    WHY A FEED AND NOT THE DOOR. A test may not edit production. Both poisons below are FEEDS --
    a publish that carries the magnitude and no refusal, and a publish that carries the old signed
    rendering's input with the refusal intact -- and each is driven through the page's own
    JavaScript. What is asserted is what a READER meets.

    THE REACHABILITY HALF IS THE POINT. A guard that refused everything would satisfy the first
    two legs; the third drives the LIVE feed and asserts the same rungs PASS. That is the control
    over the control, and it is the shape `test_MUTATION_a_verdict_rendered_under_the_other_legs_
    lead_is_caught_and_the_mirror_is_reachable` established on this page.
    """
    live_feed = _live_feed()

    # [1] THE FIGURE WITHOUT EITHER CLAUSE. This is the state the panel was in before 2026-09-21
    # in everything but the sign: a size on the page with nothing saying it is not a direction.
    stripped = copy.deepcopy(live_feed)
    stripped["provisioned"]["no_spread_on_this_clock"] = None
    stripped["provisioned"]["and_subtracting_the_arms_does_not_restore_it"] = None
    panel = _render(stripped)["arms-split"]
    assert _gbp(live_feed["provisioned"]["selection_magnitude_gbp"]) in panel, (
        "the poison changed which FIGURE renders, so whatever the next assertion catches is not "
        "the dropped clause")
    assert "no direction is stated for the choosing on this clock" in panel.lower(), (
        "a publish carrying no reason renders the size with no refusal heading at all -- the "
        "fail-OPEN this block exists against")
    assert "unexplained rather than unremarkable" in panel.lower(), (
        "the page swallows a missing reason instead of naming the absence, so a reader cannot "
        "tell 'we withheld the direction and here is why' from 'nobody wrote a reason'")

    # [2] THE OLD RENDERING, RE-CREATED THROUGH THE FEED. A publish predating
    # `selection_magnitude_gbp` must render the absence, NEVER fall back to the signed figure.
    older = copy.deepcopy(live_feed)
    older["provisioned"].pop("selection_magnitude_gbp")
    panel = _render(older)["arms-split"]
    selection = live_feed["provisioned"]["selection_gbp"]
    assert "the size of the choosing is not on this publish" in panel.lower(), (
        "a feed without the magnitude renders neither the size nor a named absence")
    for direction in ("−£{:,}".format(abs(round(selection))),
                      "+£{:,}".format(abs(round(selection)))):
        assert direction not in panel, (
            "an older feed makes the page fall back to the signed figure ({}), which is the "
            "flattering fallback this repair removes".format(direction))

    # [3] REACHABILITY. The live feed must still satisfy everything the poisons broke.
    assert _gbp(live_feed["provisioned"]["selection_magnitude_gbp"]) in live["arms-split"]
    assert "unexplained rather than unremarkable" not in live["arms-split"].lower(), (
        "the live publish renders the missing-reason branch, so legs [1] and [2] above are "
        "satisfied by a page that always says that and prove nothing")


#: The three panels that render a figure this page calls "the choosing", and where each one's
#: POPULATION is read from in the feed. One quantity name, three populations: two different books
#: (214 priced renewals of 2,035 offered on the run of 2026-09-08; 104 of 2,824 on the run of
#: 2026-09-18) and, on the later book, two clocks. Keyed to the feed's own fields rather than to
#: today's figures, so this table does not have to be edited when a run lands.
def _population_specs(feed: dict) -> list[tuple]:
    cw = feed.get("current_world") or {}
    dec = feed.get("decisions") or {}
    run = feed.get("run_generated_at")
    commit = (feed.get("producing_commit") or {}).get("commit")
    split = ((feed.get("realised") or {}).get("split") or {})
    pop = (feed.get("provisioned") or {}).get("population") or {}
    assert pop.get("run_generated_at") == run and pop.get("producing_commit") == commit, (
        "the superseded panel's published population names a different run from the top-level "
        "stamp, so the two panels are not the same run read on two clocks and this table is "
        "comparing figures nothing says are comparable")
    return [
        ("arms-legs-first", _signed(cw.get("selection_gbp")),
         cw.get("generated_at"), cw.get("producing_commit"), cw.get("clock"),
         cw.get("priced_decisions"), cw.get("renewals_offered")),
        ("arms-headline", _gbp(split["selection_gbp"]) if split.get("selection_gbp") else None,
         run, commit, split.get("clock"),
         dec.get("value_arm_priced"), dec.get("renewals_the_world_offered")),
        # THE SUPERSEDED PANEL READS ITS OWN PUBLISHED POPULATION, not the top-level stamp: it is
        # the same run as the headline, and rendering the shared field twice would make this page
        # a second producer of the population and give `producing_commit.commit` two homes. The
        # equality of the two runs is asserted below rather than assumed here.
        ("arms-split", _gbp((feed.get("provisioned") or {}).get("selection_magnitude_gbp")),
         pop.get("run_generated_at"), pop.get("producing_commit"), pop.get("clock"),
         pop.get("priced_decisions"), pop.get("renewals_offered")),
    ]


def _signed(value) -> str | None:
    """The door's `signed()`: a leading + on a positive, and `_gbp`'s U+2212 on a negative."""
    if value is None:
        return None
    n = round(value)
    return ("−£" if n < 0 else "+£") + "{:,}".format(abs(n))


def test_every_rendering_of_a_selection_figure_names_the_population_it_is_over(live):
    """Three figures, one name, and until 2026-09-21 nothing on the page said they differ.

    THE DEFECT. `#arms-legs-first` renders +£270, `#arms-headline` renders £4,327 and
    `#arms-split` renders a £1,904 SIZE, and all three are called "the choosing" in bold. They
    are over TWO DIFFERENT BOOKS -- 214 priced renewals of 2,035 offered against 104 of 2,824 --
    read on two clocks. A reader met them one under another with nothing between them, and the
    only reading available to that reader is that one quantity moved. This is the shape CLAUDE.md
    names as this project's most expensive recurring one (a concept nobody defined, then
    differenced and published), sitting on the exact number that decides whether the advantage
    came from inference rather than from charging more.

    WHAT THIS ASSERTS IS THE FEED'S BYTES, NOT A PHRASE THIS FILE WROTE. Every part checked --
    the run's timestamp, its commit, the clock, the two counts -- is read out of the published
    feed here and must appear in the panel. A page that authored its own reassurance would pass a
    phrase check and fails this one.

    AND IT ASSERTS THE ORDER, because "before any of them is called the choosing" is the whole
    requirement: a population named UNDER the figure is met by a reader who has already formed
    the impression, which is the argument `#arms-legs-first`'s own lead makes about the sum.

    Fires on: deleting any of the three `whichPopulation(...)` calls; moving one below its
    figure; feeding one panel another panel's run or counts.
    """
    feed = _live_feed()
    for panel, figure, run, commit, clock, priced, offered in _population_specs(feed):
        rendered = live[panel]
        assert figure, "the published feed carries no selection figure for #{}".format(panel)
        assert figure in rendered, (
            "#{} does not render the selection figure {} this control is about".format(
                panel, figure))
        for part in (run, str(commit)[:9], clock,
                     "{:,} renewals it priced of the {:,}".format(priced, offered)):
            assert part and part in rendered, (
                "#{} states {} and never says which population it is over -- `{}` is in the "
                "feed and not on the page a reader opens".format(panel, figure, part))
        assert rendered.index(run) < rendered.index(figure), (
            "#{} names its population AFTER stating {}, so a reader meets the figure "
            "first".format(panel, figure))


def test_MUTATION_a_population_a_publish_cannot_fill_renders_a_NAMED_absence(live):
    """The fail-open this class dies of: a population line that quietly shortens.

    A helper that dropped the parts it could not fill would render three words and look complete,
    which is indistinguishable on the page from a population fully stated -- and that is worse
    than the defect it replaced, because it carries the authority of a label.

    WHY A FEED AND NOT THE DOOR, and why the third leg exists: same argument as
    `test_MUTATION_a_panel_that_keeps_the_figure_and_drops_the_clause_is_caught` above.
    """
    live_feed = _live_feed()

    # [1] THE FIGURE WITH NOTHING BEHIND IT. Every part of one panel's population removed at once.
    blinded = copy.deepcopy(live_feed)
    for key in ("generated_at", "producing_commit", "clock", "priced_decisions",
                "renewals_offered"):
        blinded["current_world"].pop(key, None)
    panel = _render(blinded)["arms-legs-first"]
    assert _signed(live_feed["current_world"]["selection_gbp"]) in panel, (
        "the poison changed which FIGURE renders, so whatever the next assertions catch is not "
        "the missing population")
    for absence in ("a run this publish cannot date",
                    "a commit this publish cannot name",
                    "a clock this publish cannot name",
                    "a priced book this publish cannot count"):
        assert absence in panel, (
            "a publish missing part of the population renders a SHORTER line rather than a named "
            "absence, so a reader cannot tell a stated population from a thin one: {}".format(
                absence))

    # [2] THE COUNTS ALONE. A half-filled population is the likelier publish and the likelier
    # place for the silent shortening, so it is driven separately rather than inferred from [1].
    half = copy.deepcopy(live_feed)
    half["provisioned"]["population"].pop("renewals_offered", None)
    panel = _render(half)["arms-split"]
    assert "a priced book this publish cannot count" in panel, (
        "one missing count drops the whole clause instead of naming what is missing")
    assert live_feed["provisioned"]["population"]["run_generated_at"] in panel, (
        "the parts that ARE available stopped rendering when one part went missing")

    # [3] REACHABILITY. None of those absences may be on the live page, or [1] and [2] are
    # satisfied by a helper that always says them.
    for panel_id in ("arms-legs-first", "arms-headline", "arms-split"):
        for absence in ("cannot date", "cannot name", "cannot count"):
            assert absence not in live[panel_id], (
                "#{} renders the absence branch on the LIVE feed, so the legs above prove "
                "nothing".format(panel_id))


def test_the_price_level_is_quoted_to_the_penny(live):
    """£44.50/MWh against £2.00/MWh is the whole finding. Rounded to '£45 against £2' the page
    would be restating a number the arm did not charge."""
    feed = _live_feed()
    assert "£{:.2f}/MWh".format(feed["provisioned"]["level_gbp_per_mwh"]) in live["arms-split"]
    assert "£{:.2f}/MWh".format(feed["provisioned"]["control_gbp_per_mwh"]) in live["arms-split"]


def test_the_superseded_clock_is_declared_where_the_split_is_read(live):
    assert "settled-provisioned" in live["arms-split"]
    assert "superseded" in live["arms-split"].lower(), (
        "the split renders on a clock the run superseded inside itself and does not say so")


# ── whether the advantage is the choosing or the price level, on the page ────────────────────
#
# THE DEFECT THESE SERVE (2026-09-08). `tools/generate_value_arms_data` scans `docs/observability/`
# for every A/B run over the SAME world as the one being published, composes the director's own
# refusal when a later one puts the advantage on the other side of which-leg-is-bigger, and until
# this control existed it assigned that refusal to nothing. The page published a 6.8% level share
# from 2026-09-03 -- the advantage is mostly the choosing, which is value MADE -- while three later
# runs over the same departure level sat unread at 49.3%, 49.3% and 93.9%, the last of them saying
# the advantage is mostly a price CHARGED. Every one of the producer's legs was green. A refusal
# nobody renders is a refusal that was not made.
#
# KEYED TO THE PROPERTY, NEVER TO TODAY'S 6.8% OR TO TODAY'S REFUSAL. `_composition_matches_verdict`
# below dispatches on the FEED's own `readable`, so re-running the arms until they agree turns the
# live rung from "the refusal renders" into "the reading renders" with nothing here to edit, and a
# newer disagreeing run tomorrow turns it back. What the rungs forbid is the page and the feed
# disagreeing in either direction.

def _composition_words() -> str:
    """The director's sentence, imported rather than retyped, so a paraphrase in the producer
    cannot pass here by matching a copy of itself kept in the test."""
    from tools.generate_value_arms_data import CANNOT_TELL_SELECTION_OR_LEVEL

    return CANNOT_TELL_SELECTION_OR_LEVEL.upper()


def _door_prose(s: str) -> str:
    """The door's own `prose()`, in Python, to the character.

    The page assigns every sentence it takes from the feed through
    `var prose = function (s) { return esc(s).replace(/ -- /g, " &mdash; "); };`, so a feed
    sentence containing ` -- ` reaches the reader with an EM DASH and a raw substring of the feed
    is not in the rendered text. Same class as `_door_gbp` below, and it bit for the same reason:
    a control that reds because it formats differently from its subject is a control nobody keeps.

    THIS WAS LATENT UNTIL THE SPLIT BECAME READABLE (2026-09-08). The readable branch below had
    never been visited by the live rung -- `readable` was False on every publish until the bound
    and the arms moved to the 09-08 run together -- and the mutation rungs that prove the branch
    reachable feed it text the test itself wrote, which has no ` -- ` in it. So the first feed the
    branch ever met in production was the first thing to disagree with it. A branch that exists to
    be taken rarely gets asserted for what it does long before anything proves what it MEETS.

    WHITESPACE COLLAPSED TOO, because `_text` above collapses it: a feed sentence that wraps
    across lines reaches the reader on one, and every caller here slices a PREFIX, so transform
    first and slice second -- slicing first can cut through the ` -- ` this exists to translate
    and put the raw form back into the comparison.
    """
    return re.sub(r"\s+", " ", s.replace(" -- ", " — "))


def _the_census_the_door_builds(comp: dict) -> list[dict]:
    """The run census in the door's own order, with the share the door gives each row.

    MIRRORING THE DOOR IS THE CLAIM, not duplication of it. The published run is a row of the
    same table as the runs it is being checked against, and the share the door puts in that row
    is `comp.level_share_of_advantage` -- the panel's headline number. Saying so here is what
    makes "the published figure is the one figure with no run against it" checkable: without it
    the published row's share has no stated owner, and any share anywhere on the panel satisfies
    it. The later runs carry their own.
    """
    published = comp.get("published_run") or {}
    census = []
    if published.get("artefact") or published.get("generated_at"):
        census.append({"artefact": published.get("artefact"),
                       "generated_at": published.get("generated_at"),
                       "level_share_of_advantage": comp.get("level_share_of_advantage"),
                       "published": True})
    census.extend(comp.get("later_runs_in_this_world") or [])
    return census


def _the_runs_own_regions(rendered: str, comp: dict) -> tuple[str, list, list[str]]:
    """Split the panel into (the lead's own region, [(run, that run's own row)], refusals).

    WHY A ROW AND NOT THE WHOLE PANEL (2026-09-08). This panel carries a share of the SAME
    quantity once per run, plus the superseded panel's share in the closing prose -- so it is a
    surface with several subjects, and a whole-panel presence check on it is this project's named
    fail-open the day a surface gains a second one. `_the_bands_own_rows` cuts the sibling table
    the same way and for the same reason.

    THE POISON THAT BOUGHT IT, run before this existed and reverted. Swapping IN THE DOOR which
    run each share is attributed to -- the feed saying published 6.8% and later 93.9%, the page
    printing published 93.9% and later 6.8% -- left `_composition_defects` returning NOTHING.
    Every figure was still on the panel; only what they were said ABOUT had reversed, and a
    reader was told the published run found the opposite of what it found.

    THE BOUNDARY IS THE DOOR'S OWN ARTEFACT NAME, taken from the same census the door builds its
    rows from, so a publish that gains or drops a run moves this with it rather than reddening
    on it. The rows are cut BELOW the header -- the lead sentence names no artefact, but binding
    the cut to the header is what keeps a future lead that quotes one out of the table.

    AND THE LAST ROW IS BOUNDED. Left running to the end of the panel it would swallow the
    closing `against_the_superseded_panel` prose, which states the superseded panel's share of
    this very quantity -- so the last row would be handed a second share to satisfy itself with,
    which is the fail-open this helper exists to close, reintroduced at the bottom of the table.

    REFUSALS RATHER THAN A FALLBACK. A census the page does not render, renders out of the feed's
    order, or renders an anchor of twice, leaves neither this rung nor a READER able to say which
    run a cell belongs to. It refuses in those words instead of falling back to the whole panel
    and quietly becoming the control it replaced.
    """
    census = _the_census_the_door_builds(comp)
    if not census:
        # No published run and no later ones: the door renders no table, so there is nothing to
        # attribute and the whole panel is the lead. Not a refusal -- an empty census is a state
        # the feed is allowed to be in.
        return rendered, [], []
    #: The last cell of the door's own header row. Everything above it is the lead and the column
    #: names, and no run's figures are in it.
    head = "Bigger leg"
    #: The door's own footer, rendered with the table and never without it. It is where the last
    #: row stops and the closing prose begins.
    foot = "Every run over the same world"
    if head not in rendered:
        return rendered, [], [
            "the run census rendered without its own column header, so there is no table here to "
            "attribute a row of and every share on the panel is loose: " + rendered[:300]]
    body = rendered.index(head) + len(head)
    tail = rendered.find(foot, body)
    if tail < 0:
        return rendered, [], [
            "the run census rendered without the footer that closes it, so the last row runs into "
            "the superseded panel's own share and could be satisfied by it"]
    anchors = [run.get("artefact") or "not matched to a file on disk" for run in census]
    marks = []
    for anchor in anchors:
        pos = rendered.find(anchor, body, tail)
        if pos < 0:
            return rendered[:body], [], [
                "a run over this same world is not in the census the page renders: {}".format(
                    anchor)]
        if rendered.find(anchor, pos + len(anchor), tail) >= 0:
            return rendered[:body], [], [
                "{} names two rows of the census, so a READER cannot attribute either of them a "
                "share and neither can this control".format(anchor)]
        marks.append(pos)
    if marks != sorted(marks):
        return rendered[:body], [], [
            "the census rows are not the runs the feed composes, in that order, so the slices "
            "below would attribute one run's share to another: feed {}, page {}".format(
                anchors, [a for _, a in sorted(zip(marks, anchors))])]
    rows = [(run, rendered[start:marks[i + 1] if i + 1 < len(marks) else tail])
            for i, (run, start) in enumerate(zip(census, marks))]
    return rendered[:body], rows, []


def _composition_defects(comp: dict, rendered: str) -> list[str]:
    """Every way the rendered composition can disagree with the feed that produced it.

    PURE, so the mutation rungs can exercise both branches with no live feed in the way -- the
    live one only ever visits whichever branch today's runs put it on, and the branch it does not
    visit is where a fail-open would live.
    """
    defects = []
    if not rendered.strip():
        return ["the door rendered NOTHING where the composition goes, so a reader meets the "
                "split panel below with no statement of whether that split can be read at all"]
    lead, rows, refusals = _the_runs_own_regions(rendered, comp)
    defects.extend(refusals)
    words = _composition_words()
    # EACH BRANCH IS CHECKED FOR WHAT IT MUST SAY, NEVER ONLY FOR WHAT IT MUST NOT. Written as
    # "the words are absent when nothing disagrees" this passed a door hard-wired to the refusal
    # branch: the refusal's text comes from `why_not_readable`, and a readable feed carries none,
    # so an unconditionally-refusing page printed a bare heading and satisfied the absence. What
    # separates the branches is which of the feed's OWN sentences reaches the reader.
    if comp.get("readable") is False:
        # TWO REFUSALS SHARE THIS BRANCH, AND ONLY ONE OF THEM IS THE DIRECTOR'S. The producer
        # refuses for two independent reasons -- a later run over this same world disagrees about
        # which leg is bigger, and the numerator has no SIGN across the floor's re-draws -- and it
        # is the first that his words were written for. Demanding them on every refusal made this
        # rung red on the day the page became correct: the remedy for the disagreement is to
        # publish the newest run, which empties the census, so the live refusal became the second
        # one, which has never claimed those words and should not. What the door owes on BOTH is
        # that the feed's own reason reaches the reader; the words are owed where the feed says a
        # later run disagrees, which is exactly where the director asked for them.
        said = comp.get("why_not_readable") or ""
        if not said:
            defects.append("the feed refuses to read the split and states no reason, so a reader "
                           "meets a bare refusal and cannot tell which of them it is")
        elif _door_prose(said)[:80] not in rendered:
            defects.append("the refusal's reason does not reach the reader")
        if comp.get("later_runs_disagree") and words not in rendered:
            defects.append("a later run over this same world disagrees about which leg is bigger "
                           "and the page does not carry the director's words: " + rendered[:400])
    elif comp.get("readable") is None:
        if not comp.get("why_not_readable"):
            defects.append("the feed neither read the split nor said why it could not")
        elif _door_prose(comp["why_not_readable"])[:80] not in rendered:
            defects.append("the split was never tested for readability and the page does not say "
                           "so, which reads exactly like a split that passed")
        if words in rendered:
            defects.append("'not asked' renders as a disagreement between runs")
    else:
        reading = comp.get("what_each_part_counts") or ""
        if not reading or _door_prose(reading)[:60] not in rendered:
            defects.append("the feed reads the split and the page does not state what the two "
                           "parts count, so the reading a reader meets is not the feed's: "
                           + rendered[:400])
        share = comp.get("level_share_of_advantage")
        # IN THE LEAD'S OWN REGION, not on the panel. The census below states this same share
        # against the published run, so a whole-panel check here is satisfied by the table even
        # on a page whose lead sentence states a different run's number -- and the lead sentence
        # is the one a reader takes as the answer.
        if share is not None and "{:.1f}%".format(share * 100) not in lead:
            defects.append("the readable share itself does not reach the reader where the page "
                           "states the composition: " + lead[-300:])
        if words in rendered:
            defects.append("the page refuses in the director's words on a feed that states no "
                           "disagreement, so the refusal is unconditional and says nothing")
    # ON EVERY BRANCH: no figure without the run and the date it was measured on, IN THAT RUN'S
    # OWN ROW. This is the director's condition, and asserting it over the whole panel met the
    # letter of it while leaving every figure attributable to any run -- see
    # `_the_runs_own_regions` for the poison that showed a fully reversed census passing.
    for run, row in rows:
        subject = run.get("artefact") or "the run with no artefact"
        if run.get("generated_at") and run["generated_at"] not in row:
            defects.append("{}'s row does not carry the date it was measured on, so a reader "
                           "cannot tell how current that figure is: {}".format(subject, row[:200]))
        share = run.get("level_share_of_advantage")
        if share is not None and "{:.1f}%".format(share * 100) not in row:
            defects.append(
                "{} renders no share of its own{}, so a reader cannot see what it {}: {}".format(
                    subject,
                    " -- and it is the PUBLISHED run, whose share is the number this page states"
                    if run.get("published") else "",
                    "found" if run.get("published") else "disagrees about",
                    row[:200]))
    return defects


def test_the_composition_the_page_states_is_the_one_the_feed_established(live):
    """The live rung. It follows the feed wherever today's runs put it and never asserts which."""
    comp = (_live_feed().get("current_world") or {}).get("composition") or {}
    assert comp.get("available"), (
        "the publish carries no composition of the advantage at all, so the mission's own "
        "question -- value made or value moved -- has no answer and no refusal on this page")
    defects = _composition_defects(comp, live["arms-composition"])
    assert not defects, "\n".join(defects)


def _feed_with_composition(**overrides) -> dict:
    """The live feed with its composition block replaced, driven through the real door."""
    feed = copy.deepcopy(_live_feed())
    feed["current_world"]["composition"] = {
        "available": True,
        "level_share_of_advantage": 0.068,
        "what_each_part_counts": "the numerator is the level leg and the denominator the whole",
        "published_run": {"artefact": "value_cycle_ab_published.json",
                          "generated_at": "2026-09-03T10:17:07Z"},
        "later_runs_in_this_world": [],
        "later_runs_disagree": None,
        "against_the_superseded_panel": "the two panels are not a revision",
        **overrides,
    }
    return feed


def test_MUTATION_a_later_run_that_disagrees_reaches_the_reader_and_one_that_agrees_does_not():
    """THE PARTITION IN ONE CONTROL, because the branch the live feed does not visit is where a
    fail-open lives. A page that refuses unconditionally passes every refusal leg ever written.

    Both subjects carry the SAME later run at the same date and share; the only thing that moves
    is whether the producer judged it a disagreement. Nothing else can explain a difference here.
    """
    later = {"artefact": "value_cycle_ab_later.json", "generated_at": "2026-09-07T03:24:30Z",
             "ran_in_world": "39a192ce04c1eda8", "level_share_of_advantage": 0.9393,
             "the_bigger_leg": "level"}
    refused = _feed_with_composition(
        readable=False,
        why_not_readable=_composition_words() + ". A later run over the same world says level.",
        later_runs_in_this_world=[later],
        later_runs_disagree={"available": True, "later_runs_that_disagree": [later]})
    allowed = _feed_with_composition(readable=True, later_runs_in_this_world=[later])
    # THE THIRD STATE, AND IT IS NOT A TIDINESS LEG. `readable` is None when no floor in this world
    # carried two re-draws of the level leg -- the question was never ASKED. Collapsed into the
    # reading branch it renders as a stated composition, which is the flattering answer arrived at
    # by not having tested anything, and the two absence rungs above both stay green through it.
    not_asked = _feed_with_composition(
        readable=None, why_not_readable="No floor measured in this world carries two or more "
                                        "re-draws of the level leg, so it was never tested.",
        later_runs_in_this_world=[later])

    refused_text = _render(refused)["arms-composition"]
    allowed_text = _render(allowed)["arms-composition"]
    not_asked_text = _render(not_asked)["arms-composition"]

    assert not _composition_defects(refused["current_world"]["composition"], refused_text), (
        "a later run disagreeing about which leg is bigger does not reach the reader")
    assert not _composition_defects(allowed["current_world"]["composition"], allowed_text), (
        "the page cannot state a composition even when nothing on disk contradicts it")
    assert not _composition_defects(not_asked["current_world"]["composition"], not_asked_text), (
        "a split whose readability was never tested does not say so where a reader sees it")
    # REACHABILITY OVER THE WHOLE PARTITION, in one assertion. Three distinct feed states must
    # produce three distinct pages, or one of the branches above is unreachable another way and
    # every leg in this file would still be green.
    assert len({refused_text, allowed_text, not_asked_text}) == 3, (
        "two of the three composition states render identically, so the page does not distinguish "
        "them and a reader cannot tell which one it is in")
    # AND THE CENSUS SURVIVES THE AGREEING BRANCH. "We looked and nothing later disagrees" and
    # "nobody looked" are the two states this whole block was built to separate, and they render
    # identically the moment the table is dropped when the refusal does not fire.
    assert later["artefact"] in allowed_text and later["generated_at"] in allowed_text, (
        "the census vanishes when nothing disagrees, so a reader cannot tell a checked page from "
        "an unchecked one")


def test_MUTATION_a_census_that_swaps_two_runs_shares_is_caught_and_both_orders_are_reachable():
    """The panel states one share per run, so PRESENCE of a share is not ATTRIBUTION of it.

    THE DEFECT (2026-09-08, measured before this rung existed and reverted). Swapping in the DOOR
    which run each share belongs to -- the feed saying the published run found 6.8% and a later
    run 93.9%, the page printing the published run at 93.9% and the later one at 6.8% -- left
    `_composition_defects` returning NOTHING and this whole file green. Every figure was still on
    the panel. Only what they were said ABOUT had reversed, and the reversal is the finding: a
    reader was told the published run found the opposite of what it found, on the one panel whose
    subject is the mission's own question, value MADE or value MOVED.

    WHY IT IS TESTED AS A CROSS AND NOT AS A DOOR PATCH. The door is production and a test may not
    edit it, so the poison here is two FEEDS that differ in nothing but which run holds which
    share. Each page must satisfy its OWN feed; page B checked against feed A's claims must not.
    A whole-panel check passes the cross -- both figures are on both pages -- so this assertion is
    the one that cannot be satisfied without regions.

    THE SELF-CHECKS ARE THE REACHABILITY LEG, and they are why this cannot pass by refusing
    everything: a helper that returned a defect for every input would fail the two legs above the
    cross. A guard that refuses ALL of its partition passes every leg written as "does it refuse".
    """
    swapped = {"artefact": "value_cycle_ab_later.json", "generated_at": "2026-09-07T03:24:30Z",
               "ran_in_world": "39a192ce04c1eda8", "the_bigger_leg": "level"}
    # The two feeds are the SAME two shares over the SAME two runs, exchanged. Nothing else moves,
    # so nothing else can explain a difference in what the page says.
    one = _feed_with_composition(
        readable=True, level_share_of_advantage=0.068,
        later_runs_in_this_world=[{**swapped, "level_share_of_advantage": 0.9393}])
    other = _feed_with_composition(
        readable=True, level_share_of_advantage=0.9393,
        later_runs_in_this_world=[{**swapped, "level_share_of_advantage": 0.068}])
    one_comp, other_comp = (f["current_world"]["composition"] for f in (one, other))
    one_text, other_text = (_render(f)["arms-composition"] for f in (one, other))

    assert not _composition_defects(one_comp, one_text), (
        "the page cannot state a census that agrees with its own feed")
    assert not _composition_defects(other_comp, other_text), (
        "the page cannot state the same census with the two runs' shares exchanged")
    # BOTH ORDERS RENDER DIFFERENTLY, or the door does not carry the attribution at all and the
    # cross below would be unfalsifiable rather than passing.
    assert one_text != other_text, (
        "exchanging which run holds which share renders the identical page, so the panel does not "
        "attribute its shares to runs and no control over it could")
    # THE CROSS. Feed ONE's claims against the page the OTHER feed produced: every share and date
    # is present, and every one of them belongs to the wrong run.
    assert _composition_defects(one_comp, other_text), (
        "the two runs' shares were exchanged on the page and the control saw nothing, so it "
        "checks that the figures are SOMEWHERE and not that they are attributed: " + other_text[:400])


def test_MUTATION_a_composition_the_run_never_produced_renders_as_an_absence():
    """An unavailable split must say so. Rendering nothing there leaves the reader meeting the
    superseded panel's 78.7% below with no statement that the current world has no answer."""
    feed = copy.deepcopy(_live_feed())
    feed["current_world"]["composition"] = {
        "available": False, "reason": "the run withheld its own level share"}
    rendered = _render(feed)["arms-composition"]
    assert "the run withheld its own level share" in rendered, (
        "an unavailable composition renders empty, which reads exactly like a composition that "
        "needed no statement: " + rendered[:300])
    assert _composition_words() not in rendered, (
        "a run that produced no split at all is reported as a disagreement between runs")


# ── the error bar, which is the reason the number cannot be quoted bare ──────────────────────

def test_the_error_bar_reaches_the_reader_before_the_number(live):
    feed = _live_feed()
    eb = feed["error_bar"]
    rendered = live["arms-errorbar"]

    assert rendered.strip(), (
        "the door rendered NOTHING where the error bar goes. The estimate's own bound is {:.1f}x "
        "the estimate, so publishing it bare is the misleading version of an honest "
        "result".format(eb["selection_leg"]["bound_to_estimate_ratio"]))
    assert "−£{:,}".format(abs(round(eb["min_gbp"]))) in rendered
    assert _gbp(eb["max_gbp"]) in rendered
    assert _gbp(eb["stdev_gbp"]) in rendered, "the spread is described without its width"


def test_the_draws_the_family_is_entitled_to_reach_the_reader_beside_the_seeds_it_ran(live):
    """The seed count is effort; the draw count is evidence; the page printed only the first.

    THE DEFECT THIS CLOSES, and it is the half of the 09-24 BLOCKING finding that reaches a reader
    who is not holding the JSON. `run_value_cycle_ab` has stamped `priced_decision_fingerprint` on
    every seed row since `526aa4f70` and `fold_noise_floor_family` has counted distinct ones since
    `6f040e8d2` -- and neither reached this page, so the strongest claim it makes about the
    choosing rendered n seeds as n draws beside a standard error taken over n. `selection_gbp` is
    `value_arm_net - level_arm_net`: the control arm cancels algebraically, so a re-draw landing
    outside the renewals the value arm priced moves both nets identically and moves the residual
    not at all. Seeds that met one priced-decision set are ONE draw however many times they ran.

    KEYED TO THE PROPERTY AND NOT TO 15-18. What is asserted is that whatever count the feed
    establishes reaches the rendered panel, and that the panel does not call the seed count a draw
    count. The day a family lands that records its rosters this goes green on an EXACT number with
    nobody editing a sentence; the day the page drops the block it reds.
    """
    feed = _live_feed()
    pdd = feed["error_bar"]["priced_decision_draws"]
    rendered = live["arms-errorbar"]

    assert pdd["available"] is True, (
        "the feed carries no draw count at all, so the page cannot state one -- the field is "
        "recorded and unread, which is the defect this control exists against: {}".format(
            pdd.get("why_not")))
    assert str(pdd["seeds_the_family_ran"]) in rendered, (
        "the panel does not state how many times the instrument was RUN, so a reader cannot pair "
        "the draw count against it")
    exact = pdd["draws_the_spread_is_entitled_to"]
    if exact is not None:
        assert "{} distinct draws".format(exact) in rendered, (
            "the feed knows this family met exactly {} decision sets and the reader is not told "
            "it".format(exact))
    else:
        assert "between {} and {} distinct draws".format(
            pdd["at_least"], pdd["at_most"]) in rendered, (
            "the feed bounds this family at {}-{} distinct draws and the page states neither end. "
            "A bound nobody reads is not a bound".format(pdd["at_least"], pdd["at_most"]))
        assert pdd["unavailable_because"][:40] in rendered, (
            "the page states a RANGE without the reason it is a range, so a reader meets a "
            "hedge with no way to tell what would settle it")

    # THE WORD THE PAGE USED TO GET WRONG, asserted where it was wrong. `estimate_seeds` is the
    # seed count; the bar sentence called it a draw count until 2026-09-24.
    seeds = feed["error_bar"]["selection_leg"]["estimate_seeds"]
    assert "{} draws set".format(seeds) not in rendered, (
        "the panel still calls this family's {} SEEDS a draw count in the sentence stating the "
        "bar, which is the exact conflation the block above exists to correct".format(seeds))


def test_MUTATION_the_three_readings_of_the_draw_count_are_DISTINCT_and_all_reachable():
    """One control over the whole partition, because each branch alone is passed by a broken page.

    THE SHAPE THIS AVOIDS. `the_published_n_overstates_the_draws` is three-valued -- KNOWN to
    overstate, KNOWN clean, and cannot-tell -- and a renderer that collapsed any two of them would
    satisfy a per-branch assertion while telling a reader that a family which cannot answer the
    question has answered it. So the three are driven through the real door and asserted PAIRWISE
    DISTINCT, and each is asserted reachable rather than merely correct.

    AND THE AMBER IS PART OF THE CLAIM. A cannot-tell that renders muted reads as reassurance; the
    markup is read raw for that reason, which is the lesson this file's `raw` parameter bought.
    """
    live_feed = _live_feed()
    base = live_feed["error_bar"]["priced_decision_draws"]
    assert base["available"] is True, "the live feed cannot drive any branch of this partition"

    panels, raws = {}, {}
    for label, overstates, at_least, exact in (
            ("overstates", True, 3, 3),
            ("clean", False, base["seeds_the_family_ran"], base["seeds_the_family_ran"]),
            ("cannot_tell", None, base["at_least"], None)):
        poisoned = copy.deepcopy(live_feed)
        block = poisoned["error_bar"]["priced_decision_draws"]
        block["the_published_n_overstates_the_draws"] = overstates
        block["at_least"], block["at_most"] = at_least, exact if exact is not None else base["at_most"]
        block["draws_the_spread_is_entitled_to"] = exact
        panels[label] = _render(poisoned)["arms-errorbar"]
        raws[label] = _render(poisoned, raw=True)["arms-errorbar"]

    for one, other in (("overstates", "clean"), ("overstates", "cannot_tell"),
                       ("clean", "cannot_tell")):
        assert panels[one] != panels[other], (
            "the `{}` and `{}` readings of the draw count render the SAME text, so two states of "
            "this partition have collapsed into one and a reader cannot tell them apart".format(
                one, other))

    assert "overstates what this family can tell you" in panels["overstates"], (
        "a family KNOWN to have met fewer decision sets than it ran seeds does not tell the "
        "reader its standard error is flattered -- the fail-open this block exists against")
    assert "3 distinct draws" in panels["overstates"], (
        "an EXACT draw count renders as something other than the number, so the branch that "
        "needs no hedge is never reachable")
    assert "taken over the count it is entitled to" in panels["clean"], (
        "a family whose every seed met a fresh decision set is not credited with it, so the "
        "`False` branch is unreachable and the two asserts above prove nothing")
    assert "cannot be settled from what its rows record" in panels["cannot_tell"], (
        "a family that cannot answer the question renders as one that has")

    # SCOPED TO THIS BLOCK'S OWN SPAN, and the first draft was not. `arms-errorbar` opens with an
    # unconditional amber "Read the error bar before the number", so `"var(--amber)" in raw` is
    # true of every branch and the colour leg graded the panel's heading instead of the sentence
    # under test -- a control that cannot fail, caught by running it.
    def _colour_of_the_draw_sentence(raw: str) -> str:
        head = raw.rindex("<span", 0, raw.index("The seed count is effort"))
        return raw[head:raw.index(">", head)]

    assert "var(--muted)" in _colour_of_the_draw_sentence(raws["clean"]), (
        "the KNOWN-clean reading is rendered amber, so the colour carries no information")
    for label in ("overstates", "cannot_tell"):
        assert "var(--amber)" in _colour_of_the_draw_sentence(raws[label]), (
            "the `{}` reading is rendered muted, and a qualification a reader's eye skips is a "
            "qualification that did not reach them".format(label))


def test_what_the_draw_count_is_WORTH_reaches_the_reader_beside_the_count_itself(live):
    """A count without its consequence asks the reader to finish the arithmetic.

    THE DEFECT THIS CLOSES, and it is the other half of the 09-24 BLOCKING finding. The page has
    stated "those 18 seeds are between 15 and 18 distinct draws" since `2ed53bcaf` and then printed
    a confidence taken over 18, with nothing anywhere saying what 15 would have earned. A reader
    holding a count and no regrade cannot tell whether the published sign survives the correction,
    which is the only thing the count bears on.

    AND THE REGRADE IS NOT `sems_to_state_a_sign(draws)`. Substituting the draw count into the bar
    moves one of the three terms a repeated draw touches -- it also deflates the dispersion and
    inflates the sem's denominator -- so the whole leg is recomputed through the same estimator.
    That is `fold_noise_floor_family.regrade_over_distinct_draws`, read here and not restated.

    KEYED TO THE PROPERTY. What is asserted is that whichever of the three states the feed is in
    reaches the panel, never that today's family is in any particular one. Every floor on disk
    lands on `available: False` because none records its rosters, and the day one does this goes
    green on a stated margin with nobody editing a sentence.
    """
    feed = _live_feed()
    pdd = feed["error_bar"]["priced_decision_draws"]
    rendered = live["arms-errorbar"]
    regrade = pdd["the_leg_regraded_over_those_draws"]

    assert regrade is not None, (
        "the feed carries a draw count with no regrade block beside it at all, so the count is "
        "published and its consequence is not -- the reader's half of the 09-24 finding")
    assert regrade["regrade_provenance"], (
        "the regrade does not say whether it was READ from the artefact or DERIVED here, and a "
        "deduction presented as a record is not the same evidence")

    if regrade["available"] is True:
        assert _gbp(regrade["margin_required_over_draws_gbp"]) in rendered, (
            "the feed knows this family needs {} to state a side over its {} draws and the page "
            "states no such figure".format(
                _gbp(regrade["margin_required_over_draws_gbp"]), regrade["draws"]))
        assert _gbp(regrade["margin_required_over_seeds_gbp"]) in rendered, (
            "the corrected margin is published with nothing to compare it against, so a reader "
            "cannot tell a correction from a re-run")
    else:
        assert regrade["unavailable_because"][:40] in rendered, (
            "this family CANNOT be regraded over its draw count and the page does not say so. "
            "`We cannot tell` is a result and belongs in the sentence, not in a footnote: {}".format(
                regrade["unavailable_because"]))
        assert "upper bound" in rendered, (
            "the page withholds the regrade without telling the reader which DIRECTION the "
            "published standard error errs in, and the sem is rewarded by the pinning -- so an "
            "unqualified absence reads as an absence of doubt")


def test_MUTATION_the_three_readings_of_the_regrade_are_DISTINCT_and_all_reachable():
    """One control over the whole partition, because each branch alone is passed by a broken page.

    A renderer that collapsed `the_verdict_changed` True into False would tell a reader that a
    published sign survives a correction that in fact destroys it -- and a per-branch assertion
    would not notice, because the sentence it looks for is still there. So the three states are
    driven through the real door and asserted PAIRWISE DISTINCT, and each is asserted REACHABLE
    rather than merely correct: the live family sits on the unavailable branch, so the two
    available branches are unreachable in production today and a control that only ever drove the
    live feed would prove nothing about them.

    THE COLOUR IS PART OF THE CLAIM, AND IT IS THE INVERSE OF THE COUNT'S. A large correction that
    leaves the sign standing is a REASSURING reading and renders muted; colouring it amber would
    teach the reader to discount the colour on the one branch that matters. Amber is reserved for
    the sign that does not survive, and for the family that cannot be graded at all. The colour is
    read from this sentence's OWN span -- `arms-errorbar` opens with an unconditional amber
    heading, so a raw substring scan over the whole panel grades the heading and cannot fail.
    """
    live_feed = _live_feed()
    base = live_feed["error_bar"]["priced_decision_draws"]
    assert base["available"] is True, "the live feed cannot drive any branch of this partition"

    def _drive(changed, available=True):
        poisoned = copy.deepcopy(live_feed)
        block = poisoned["error_bar"]["priced_decision_draws"]["the_leg_regraded_over_those_draws"]
        block["available"] = available
        if available:
            block.update({
                "draws": 3, "seeds_in_family": 5, "the_verdict_changed": changed,
                "margin_required_over_draws_gbp": 384.05,
                "margin_required_over_seeds_gbp": 140.34,
            })
        return (_render(poisoned)["arms-errorbar"],
                _render(poisoned, raw=True)["arms-errorbar"])

    panels, raws = {}, {}
    for label, changed, available in (("flips", True, True), ("holds", False, True),
                                      ("cannot_grade", None, False)):
        panels[label], raws[label] = _drive(changed, available)

    for one, other in (("flips", "holds"), ("flips", "cannot_grade"), ("holds", "cannot_grade")):
        assert panels[one] != panels[other], (
            "the `{}` and `{}` readings of the regrade render the SAME text, so two states of "
            "this partition have collapsed and a reader cannot tell them apart".format(one, other))

    assert "does not survive the correction" in panels["flips"], (
        "a published sign that the draw-count correction DESTROYS is not reported as destroyed -- "
        "the fail-open this block exists against, on the strongest claim the page makes")
    assert "never rested on the difference" in panels["holds"], (
        "a correction that leaves the sign standing is not credited with it, so the reassuring "
        "branch is unreachable and the assertion above proves nothing")
    assert "cannot be turned into a corrected confidence" in panels["cannot_grade"], (
        "a family that cannot be regraded renders as one that has been")
    for label in ("flips", "holds"):
        assert "384" in panels[label] and "140" in panels[label], (
            "the `{}` reading states no margins, so the two the reader is asked to compare are "
            "not both on the page".format(label))

    def _colour_of_the_regrade(raw: str) -> str:
        head = raw.index('<span id="arms-regrade"')
        return raw[head:raw.index(">", head)]

    assert "var(--muted)" in _colour_of_the_regrade(raws["holds"]), (
        "a correction that changes no verdict is rendered amber, so the colour carries no "
        "information on the one branch where it has to")
    for label in ("flips", "cannot_grade"):
        assert "var(--amber)" in _colour_of_the_regrade(raws[label]), (
            "the `{}` reading is rendered muted, and a qualification a reader's eye skips is a "
            "qualification that did not reach them".format(label))


def test_the_error_bar_says_the_instrument_cannot_resolve_it(live):
    """The PROPERTY, not the sentence: whichever case the reading is in, the page must tell the
    reader that nothing here resolves the selection effect.

    This control used to pin the literal string "cannot yet resolve", which was the wording of
    ONE of the two cases. On 2026-08-28 the point estimate moved outside the band its spread was
    measured over, the generator's reading correctly changed to say so, and this test reddened on
    a page that had become MORE honest, not less. A control keyed to a sentence goes red when the
    sentence improves and stays green when the claim rots -- exactly backwards.

    AND THE LINE BELOW THAT DOCSTRING WAS THE SAME DEFECT, ONE QUANTITY ALONG (2026-09-09). It
    read `assert eb["distinguishable_from_zero"] is False` -- an unconditional pin to today's
    answer, sitting directly under the paragraph that names pinning today's answer as the thing
    this control stopped doing. Two things were wrong with it and only the second is about seeds:

      * IT IS NOT THIS PAGE'S GATE. `distinguishable_from_zero` is the FLOOR's own key, `|mean of
        the seed family| > 2 * SEM`. Nothing rendered depends on it -- a grep of `site/` finds it
        in this assertion and in the feed, and on no page. The sentence the two branches below
        assert is due whenever `generate_value_arms_data._resolvable` withholds the direction, and
        that gate is `|point estimate| > stdev` over `realised.split.selection_gbp`. The two use
        different quantities of OPPOSITE SIGN on the live feed: the point estimate is +GBP 319.10
        and the seed family's mean is -GBP 426.96. A control graded on a quantity that does not
        gate its subject is this repository's named shape, and the pre-registration filed for the
        nine-seed run repeated it the same morning (P6, threshold GBP 640 against the page's real
        GBP 319) -- see
        docs/staging/records/SEAT_FINDING_THE_ERROR_BAR_CONTROL_AND_ITS_OWN_PREREGISTRATION_WERE_BOTH_GRADED_ON_A_QUANTITY_THE_PAGE_DOES_NOT_GATE_ON_2026-09-09.md.
      * IT WOULD HAVE WEDGED THE TREE ON THE RESULT IT WAS WAITING FOR. `2 * SEM` shrinks as
        1/sqrt(n) while the gate below does not move at all, so the nine-seed floor in flight when
        this was written can flip `distinguishable_from_zero` to True -- it needs only
        |mean| > 0.667 * sd at n=9 -- with the page's own refusal, and every sentence this test
        checks, completely unchanged. A site red wedges every lane, so the delivery item's own
        deliverable would have been the thing that stopped it landing.

    AND THE GATE ITSELF MOVED ON 2026-09-10, so the precondition moved with it. It used to be
    `spread_to_point_estimate_ratio >= 1` -- a nine-seed standard deviation over a ONE-RUN figure,
    which is the population mix the page was repaired to stop making. The page's gate is now
    `selection_leg.sign_is_stateable`: the seed family's own mean against the seed family's own
    standard error, as many of them as that family's SIZE earns. That bar was the constant
    `SIGN_NEEDS_SEMS_FROM_ZERO = 1.96` until 2026-09-11 and is now `sems_to_state_a_sign(n)` --
    t(n-1), so 2.306 at the nine seeds in hand. Nothing in this test names either number: it reads
    `sems_needed_to_state_a_sign` off the payload, which is the only spelling that stays true when
    the bar moves with the seed count. So this reads the gate rather than
    re-deriving a proxy for it, and BOTH of its answers are checked -- a control that only knows
    what the withheld case must say goes green the day the page starts stating a sign wrongly.
    `distinguishable_from_zero` is still checked as the PROPERTY that the producer declares it at
    all, never as the answer it declares.
    """
    feed = _live_feed()
    eb = feed["error_bar"]
    assert isinstance(eb["distinguishable_from_zero"], bool), (
        "the floor's own verdict key is missing or unparsed, so the artefact behind this band is "
        "a stub rather than a completed run")
    leg = eb["selection_leg"]
    assert leg["available"], (
        "the error bar publishes no selection-leg estimate at all, so the page has a band and "
        "nothing it is a band on: " + str(leg.get("reason")))
    rendered = live["arms-errorbar"]
    if leg["sign_is_stateable"] is True:
        assert leg["sign"] in rendered, (
            "the family now pins its mean {:.2f} standard errors from zero, past the {} the page "
            "requires, and the page does not tell the reader which side it came out on".format(
                leg["sems_from_zero"], leg["sems_needed_to_state_a_sign"]))
        assert "cannot yet resolve a selection effect" not in rendered, (
            "the page states a side AND says it cannot resolve one, in the same paragraph")
    elif leg["sems_from_zero"] is None:
        assert "states no side" in rendered, (
            "the seed family pins its mean with no measurable error, so its distance from zero "
            "cannot be stated in units of its own precision -- and the page does not say so")
    elif leg.get("sign_withheld_because"):
        # THE SECOND REASON A SIDE IS WITHHELD, AND THE PRODUCER GREW IT WITHOUT THIS CONTROL
        # FOLLOWING (2026-09-18). `_error_bar` splits the refusal two ways -- too few errors from
        # zero, and a family measured over a DIFFERENT BOOK from the figure it bounds -- and says
        # so in its own comment: "every assertion in the suite was about the verdict, and the
        # verdict was right". This branch was that suite. It had one `else` for both reasons and
        # demanded the precision sentence, so on a stale family it asserted a sentence the
        # producer no longer writes -- and printed "short of the 2.11" over a figure sitting 2.50
        # errors from zero, which is the tell: a message whose own numbers refute it.
        #
        # PINNED TO THE PAYLOAD, NOT TO A SENTENCE TYPED HERE, and lower-cased at the seam exactly
        # as `_reading` embeds it, so a reason the producer states and the door drops is caught
        # rather than a reason this file happens to know the words of today.
        reason = leg["sign_withheld_because"]
        assert isinstance(reason, str) and reason.strip(), (
            "the sign is withheld for a reason the producer recorded as empty, so a reader meets "
            "a band with no side and no account of why -- 'we cannot tell' belongs on the page")
        # AND THROUGH THE DOOR'S TYPOGRAPHY, for the reason recorded on `_door_prose`: the reason
        # is embedded by `_reading` and reaches the page with its ` -- ` translated, so a raw
        # comparison holds only while no producer writes one. `_staleness_caveat` began writing
        # one on 2026-09-22 and cut this match at the first separator.
        assert _door_prose(reason[0].lower() + reason[1:]) in rendered, (
            "the producer withheld the side for a reason it published, and that reason reaches no "
            "reader: {!r}".format(reason[:160]))
        assert "cannot yet resolve a selection effect" not in rendered, (
            "the side was withheld because this family bounds a different book, and the page tells "
            "the reader it was withheld for want of PRECISION -- which is a different finding with "
            "a different remedy, and the numbers beside it say the precision was sufficient "
            "({:.2f} errors against a bar of {})".format(
                leg["sems_from_zero"], leg["sems_needed_to_state_a_sign"]))
        assert leg["sign"] is None, (
            "the feed withheld the sign and then published one anyway")
    else:
        assert "cannot yet resolve a selection effect" in rendered, (
            "the estimate sits {:.2f} standard errors from zero, short of the {} this page "
            "requires, and the page does not tell the reader that nothing here resolves the "
            "selection effect".format(leg["sems_from_zero"],
                                      leg["sems_needed_to_state_a_sign"]))
        assert leg["sign"] is None, (
            "the feed withheld the sign and then published one anyway")


def test_the_sign_BAR_the_page_holds_the_leg_to_is_the_one_its_own_SIZE_earns(live):
    """The bar is a FUNCTION OF THE FAMILY, and this grades it as one rather than as a number.

    THE DEFECT (2026-09-11, Lane 0). The bar lived in the producer as the constant
    `SIGN_NEEDS_SEMS_FROM_ZERO = 1.96`, and three other spellings of the same quantity were live
    in this tree at once -- `2 * sem` in the floor producer, `_DISTINGUISHABLE_SEMS = 2` in
    `fold_noise_floor_family`, and a fourth, 2.0, on origin. Every one of them is an
    INFINITE-SAMPLE number applied to a family of nine draws, and the standard error they grade is
    estimated from the same nine draws as the mean, so the normal quantile understates the tail by
    about a fifth of a standard error -- which is precisely the width a marginal family lands in.
    The producer now derives it (`sems_to_state_a_sign(n)`, the two-sided t point on `n - 1`
    degrees of freedom), and for a day the PUBLISHED feed still carried 1.96: the code half was
    done, the rendered value had not moved, and nothing was red.

    WHY THE CONTROL DIRECTLY ABOVE COULD NOT CATCH THAT. It reads
    `sems_needed_to_state_a_sign` off the payload and quotes it in its own failure messages. That
    is right for the question it asks -- does the page's refusal match the page's own gate -- and
    is exactly what makes it blind here: it agrees with the feed at 1.96, at 2.0 and at 2.306
    alike. A quantity read off the artefact you are grading cannot tell you the quantity is right.

    KEYED TO THE PROPERTY, AND THE PROPERTY IS THE DERIVATION. This asserts the published bar IS
    `sems_to_state_a_sign` at the seed count the page publishes the estimate over. So it goes RED
    the day anyone writes a constant back in -- 1.96, 2.0, or today's 2.306 frozen -- and stays
    GREEN when the family grows and the honest bar tightens with it. Not one of those numbers is
    named below, which is the difference between this and the literal it replaces.

    THE SECOND LEG IS THE NON-VACUITY ONE. An equality against a function is only a control if the
    function MOVES; if `sems_to_state_a_sign` were ever flattened to return a constant, the
    equality above would pass against that constant and this file would report a derived bar that
    was not derived. So the bar at this family's size is asserted to differ from the bar at a
    larger one, which is the property that makes the first leg able to fail at all.

    R15 -- the five mutations that bought it, each staged into the index (which is this file's
    subject, so a working-tree poison proves nothing) and reverted, on 2026-09-11:
      * stage the PREVIOUS published feed, bar 1.96 at nine seeds -> the derivation leg reds. This
        is the live defect, and it is the state the tree was in when this was written.
      * stage a feed whose numeric bar is 2.306 and whose PROSE still says 1.96 -> the render leg
        reds naming `arms-errorbar`. The feed being right is not the page being right.
      * stage a DOOR that prints `"1.96"` in place of `sems_needed_to_state_a_sign.toFixed(2)`,
        against a correct feed -> the same leg reds. These two together are why that leg collects
        every stated bar rather than asking whether the right one appears: each poison leaves the
        OTHER home on the panel spelling 2.31, and the first draft passed both.
      * flatten `sems_to_state_a_sign` to `return 1.96` against the correct feed -> the derivation
        leg reds from the other side.
      * flatten it AND stage the feed that agrees with it -> the derivation leg passes, and the
        non-vacuity leg reds. Without that leg this control would have reported a derived bar on a
        page whose bar was a constant, which is the whole defect wearing the fix's clothes.

    Fires on: freezing the bar to any literal; publishing a bar taken at a different `n` than the
    estimate it grades; the page printing a bar that is not the one the feed gates on.
    """
    # The bar's SINGLE HOME, shared with the run producer -- imported rather than re-derived,
    # because a door test that recomputes a t quantile is a second implementation of the thing it
    # is checking and would agree with a wrong producer only by accident.
    from tools.run_value_cycle_ab import sems_to_state_a_sign

    leg = _live_feed()["error_bar"]["selection_leg"]
    assert leg["available"], (
        "the error bar publishes no selection-leg estimate, so there is no bar to grade: "
        + str(leg.get("reason")))
    n = leg["estimate_seeds"]
    assert isinstance(n, int) and n >= 2, (
        "the published leg states no seed count of two or more, so the bar beside it cannot have "
        "been derived from the family it grades -- it names {!r}".format(n))
    earned = sems_to_state_a_sign(n)
    assert leg["sems_needed_to_state_a_sign"] == pytest.approx(earned), (
        "the page holds this leg to {} standard errors while the {}-draw family it grades earns "
        "{:.6f}. A bar that does not come from the sample is a written-down constant wearing a "
        "derivation's clothes, and the direction of the error is not neutral: a bar below the "
        "earned one states signs the evidence does not carry.".format(
            leg["sems_needed_to_state_a_sign"], n, earned))

    assert sems_to_state_a_sign(n) != pytest.approx(sems_to_state_a_sign(n + 5)), (
        "the bar does not move with the family size, so the assertion above is satisfied by any "
        "constant and this control cannot fail")

    if leg["sems_from_zero"] is None:
        pytest.skip("this family pins its mean with no measurable error, so no sentence on the "
                    "page quotes a bar -- `..._says_the_instrument_cannot_resolve_it` owns that "
                    "branch")
    # THE RENDER LEG, AND IT IS "EVERY BAR ON THE PAGE" RATHER THAN "A BAR ON THE PAGE". The feed
    # carrying the derived value is not the deliverable; the reader meeting it is. Two mechanisms
    # put this bar on screen -- the producer's prose and the door's own `toFixed(2)` -- and both
    # land in `arms-errorbar`, so `spelled in rendered` is an OR across them: poison either and
    # the other still satisfies it. That was this control's first draft and it survived exactly
    # that mutation. Every stated bar is collected instead, and all of them must be the earned
    # one, so a single stale home reds on its own.
    spelled = "{:.2f}".format(earned)
    # A PANEL THAT STATES NO BAR MUST BE STATING A WITHHOLDING INSTEAD (2026-09-18, Lane 0). This
    # required a bar on BOTH panels unconditionally, which is a control keyed to today's answer:
    # when the level arm gained the churn-support frontier (`b329e702b`) the published floor became
    # older than the figure it bounds, `_seed_spreads` correctly refused the pairing, and
    # `arms-headline` correctly stopped quoting a bar it no longer grades a direction from -- so
    # this reddened on a page that had become MORE honest. Requiring a bar behind a refusal the
    # page is not making from that family is requiring a number with nothing to be a number about.
    #
    # NEITHER LEG IS WEAKENED AND NOTHING IS SKIPPED. Every bar the page DOES state must still be
    # the earned one, collected across both panels exactly as before -- so a single stale home
    # still reds, which is the mutation that bought this control. What changes is that a panel
    # stating none must carry the withholding reason, so silence is refused in the other
    # direction too; and at least one panel must still state the bar, which is what stops the
    # whole render leg going vacuous the day both panels fall quiet.
    everywhere = []
    for panel in ("arms-errorbar", "arms-headline"):
        stated = re.findall(r"the (\d+(?:\.\d+)?) this page requires", live[panel])
        if not stated:
            assert "DIRECTION is not stated here" in live[panel], (
                "the page's {} states neither the bar this leg is held to nor any reason for "
                "withholding a direction, so the reader meets silence where one or the other "
                "belongs".format(panel))
            continue
        everywhere.extend(stated)
        assert set(stated) == {spelled}, (
            "the page's {} states the sign bar as {} where this family's {} draws earn {}, so the "
            "reader is told how much evidence was required and it is the wrong amount".format(
                panel, " and ".join(sorted(set(stated))), n, spelled))
    assert everywhere, (
        "neither panel states the bar this leg is held to, so the assertion above is satisfied by "
        "an empty page and this render leg cannot fail")


def test_the_page_says_WHICH_FIGURE_the_error_bar_is_a_bar_on(live):
    """A band and a headline figure on one page, and nothing saying they are the same quantity.

    THE DEFECT, at the door. The generator bounded the SUPERSEDED clock's selection leg while the
    headline three paragraphs up stated the REALISED one -- £453 against £1,816, £1,362 apart --
    and the page rendered "about 6× the estimate itself" over a band a reader could only assume
    belonged to the number they had just read. Fixed in the generator; this is the leg that keeps
    the fix visible to the person the page is for, because a correct feed rendered without its
    subject is the same page to them.

    KEYED TO THE PROPERTY. It reconciles what the page says the bar bounds against the estimate
    the headline states, at whatever values the run produces. Fires on: dropping the
    `bounds_figure_clock` render, or the two drifting back onto different clocks.

    WHAT IT RECONCILES AGAINST CHANGED ON 2026-09-10, and the old subject is now the wrong one.
    This asserted `bounds_figure_gbp == realised.split.selection_gbp` -- the bar bounding the ONE
    published run. That equality was the defect once the bound became a nine-seed width: it
    required the page to pair a one-run figure with a nine-seed bar, which is exactly what the
    feed was repaired to stop doing. The subject is now the seed family's own mean, and the
    single run is reconciled separately, as one member of that family.
    """
    feed = _live_feed()
    eb, split = feed["error_bar"], feed["realised"]["split"]
    if not eb.get("bounds_figure_clock"):
        pytest.skip("this run's split is not on the spread's clock -- the bar bounds nothing, and "
                    "`test_a_split_on_another_clock_leaves_the_bar_with_NOTHING_TO_PLACE` owns it")
    rendered = live["arms-errorbar"]

    assert eb["bounds_figure_gbp"] == eb["selection_leg"]["estimate_gbp"], (
        "the feed's error bar bounds £{!r} and the estimate the page states is £{!r}".format(
            eb["bounds_figure_gbp"], eb["selection_leg"]["estimate_gbp"]))
    assert eb["single_run_gbp"] == split["selection_gbp"], (
        "the run the page labels as one member of the seed family is £{!r}, and the split every "
        "other figure on the page comes from is £{!r} -- so the labelled member is not the "
        "published run".format(eb["single_run_gbp"], split["selection_gbp"]))
    assert _door_gbp(eb["bounds_figure_gbp"]) in rendered, (
        "the page publishes a band without the figure it is a band ON, so a reader cannot tell "
        "which of the two selection legs on this page it belongs to")
    assert eb["bounds_figure_clock"] in rendered, (
        "the bounded figure is rendered without its clock, on a page that carries two")


def test_the_rendered_selection_ESTIMATE_and_its_BOUND_are_over_the_SAME_seed_count(live):
    """The thesis leg, and the one defect on this page that a correct-looking number hides.

    THE DEFECT IT SERVES, live until 2026-09-10 and found by the delivery seat. The page told a
    reader the per-customer choosing was worth **+£319.10** -- the value arm's net minus the level
    arm's net, out of the ONE published run -- and printed **±£1,810.50** beside it, which is the
    standard deviation of that identical contrast across NINE seed re-draws. The nine-seed
    family's own mean is **-£1,078.17**. So the estimate and the bound were two correct figures
    over two different populations, their ratio was not a quantity, and the sign a reader took
    away was the opposite of the one the evidence supports. The independent ranking cut already
    read `worse_than_chance` at p=0.0045 and agreed in sign; the page was the last place still
    showing a positive.

    KEYED TO THE PROPERTY, NOT TO TODAY'S NUMBERS. It asserts nothing about -£1,078, about nine,
    or about which side of zero anything is on. It asserts that the seed count behind the figure
    a reader MEETS equals the seed count behind the bound printed beside it, and that both counts
    are stated at all. Re-run the floor at 40 seeds and this stays green; publish a one-run figure
    under a forty-seed band and it reds.

    BOTH ENDS OF THE POINTER (R15). The feed carrying matching counts proves nothing about what a
    browser put on screen -- this project has spent a day in exactly that state before. So the
    counts are checked in the feed AND the estimate and its bound are both required in the
    rendered DOM, with the single run distinguishable from the estimate.

    R15 -- the mutations, each generated from the real producer, STAGED (this file reads the index
    copy, so a working-tree poison proves nothing here) and reverted, on 2026-09-10. The clean
    tree is 137 passed, 1 skipped:
      * `_error_bar` publishes `bounds_figure_gbp: point_estimate` -- the one run -- again,
        leaving every other key alone -> 3 failed. This rung reds on "the counts agree about two
        different numbers". It is the relapse, and it is one word long.
      * `_error_bar` publishes `bounds_figure_seeds: 1` while the figure stays the mean ->
        2 failed, this rung on the seed-count leg itself. A feed that mislabels the count must
        not pass, or the count is decoration.
      * the DOOR drops the whole `eb.selection_leg` block -> 3 failed, this rung on the rendered
        estimate. A correct feed rendered without its subject is the same page to a reader.
      * the DOOR renders `single_run_gbp` where the estimate goes -> 3 failed, because the
        rendered estimate is RECONCILED against `bounds_figure_gbp` rather than merely present.
    `test_the_page_says_WHICH_FIGURE_the_error_bar_is_a_bar_on` reds beside this rung on three of
    the four, which is the pair working and not a duplicate: it owns the clock and the member,
    this owns the population.

    The reachability leg is `test_MUTATION_an_estimate_and_a_bound_over_DIFFERENT_seed_counts_is_
    caught`: it drives a feed whose counts differ through the real door and requires this control
    to FAIL, so it cannot pass by refusing everything or by reading nothing.
    """
    feed = _live_feed()
    eb = feed["error_bar"]
    _assert_estimate_and_bound_share_a_population(eb, live["arms-errorbar"])


def _assert_estimate_and_bound_share_a_population(eb: dict, rendered: str) -> None:
    """The leg itself, factored out so the reachability mutation below can drive the SAME code.

    A helper, not a copy: a mutation rung that re-implements what it is proving reachable proves
    the copy reachable. This is the one function both the live rung and the poisoned rung call.
    """
    leg = eb["selection_leg"]
    assert leg["available"], (
        "the page publishes a bound with no estimate for it to bound: " + str(leg.get("reason")))

    estimate_seeds, bound_seeds = eb["bounds_figure_seeds"], eb["bound_seeds"]
    assert isinstance(estimate_seeds, int) and isinstance(bound_seeds, int), (
        "the estimate and its bound are published without saying how many seeds each is over "
        "({!r} and {!r}), so nothing -- reader or control -- can tell whether they are one "
        "population".format(estimate_seeds, bound_seeds))
    assert estimate_seeds == bound_seeds, (
        "the selection figure a reader meets is drawn over {} seed(s) and the bound printed "
        "beside it over {}. Two correct figures whose ratio is not a quantity, on the one "
        "contrast this page exists to settle -- this is the +£319-under-±£1,810 defect "
        "returning".format(estimate_seeds, bound_seeds))
    assert leg["estimate_seeds"] == estimate_seeds and leg["bound_seeds"] == bound_seeds, (
        "the error bar's own seed counts and the selection leg's disagree, so the page carries "
        "the same claim in two homes and a reader gets whichever one renders")
    # AND THE FIGURE THE COUNT IS ABOUT. Matching counts over two different FIGURES is the same
    # defect wearing a label: `bounds_figure_seeds` could read 9 beside a one-run
    # `bounds_figure_gbp` and every count above would agree. The count and the figure have to be
    # the same object or neither is evidence about the other.
    assert eb["bounds_figure_gbp"] == leg["estimate_gbp"], (
        "the figure the bar says it bounds (£{!r}) is not the estimate the seed count above "
        "belongs to (£{!r}), so the counts agree about two different numbers".format(
            eb["bounds_figure_gbp"], leg["estimate_gbp"]))

    assert _door_gbp(leg["estimate_gbp"]) in rendered, (
        "the estimate over {} seeds does not reach the rendered page at all, so the correction "
        "lives in the feed and the reader still meets whatever else is on screen".format(
            estimate_seeds))
    assert _door_gbp(leg["bound_gbp"]) in rendered, (
        "the bound the estimate is qualified by does not reach the rendered page, so a reader "
        "meets a number over {} seeds with nothing saying how well those {} pin it".format(
            estimate_seeds, estimate_seeds))
    if eb.get("single_run_gbp") is not None:
        assert eb["single_run_seeds"] == 1, (
            "the single published run is labelled as being over {!r} seeds".format(
                eb["single_run_seeds"]))
        assert _door_gbp(eb["single_run_gbp"]) in rendered, (
            "the one run every other figure on this page is drawn from was dropped from the "
            "page, so a reader cannot reconcile the estimate above with the nets in the table "
            "below")


def test_MUTATION_an_estimate_and_a_bound_over_DIFFERENT_seed_counts_is_caught():
    """The reachability half. A guard that refuses everything passes every "does it refuse"
    check, so this drives the defect through the real door and requires the leg above to FAIL.

    THE POISON IS THE HISTORICAL DEFECT ITSELF, not an invented one: the feed republishes the
    single run as the figure the bar bounds, exactly as it did until 2026-09-10, and nothing else
    moves. That is the shape one careless edit restores.
    """
    feed = copy.deepcopy(_live_feed())
    eb = feed["error_bar"]
    if eb["single_run_gbp"] is None:
        pytest.skip("this run publishes no single-run member to poison with")
    eb["bounds_figure_gbp"] = eb["single_run_gbp"]
    eb["bounds_figure_seeds"] = 1
    eb["selection_leg"]["estimate_gbp"] = eb["single_run_gbp"]
    eb["selection_leg"]["estimate_seeds"] = 1
    rendered = _render(feed)["arms-errorbar"]

    with pytest.raises(AssertionError, match="ratio is not a quantity"):
        _assert_estimate_and_bound_share_a_population(eb, rendered)

    # AND THE UNPOISONED FEED THROUGH THE SAME DOOR MUST PASS. Without this the rung above is
    # satisfied by a helper that raises on everything, which is the trap this file records
    # entering three times in one afternoon.
    clean = _live_feed()
    _assert_estimate_and_bound_share_a_population(
        clean["error_bar"], _render(clean)["arms-errorbar"])


def _sterling(value: float) -> str:
    """The page's own convention: the sign OUTSIDE the symbol, `-£335` and never `£-335`.

    `_gbp` above predates the selection leg reaching the headline and puts the minus inside, which
    is not a string this page ever renders. A control that asserted it would red on a correct page
    for the shape of a hyphen.
    """
    return "{}£{:,}".format("-" if value < 0 else "", abs(round(value)))


def test_the_second_draw_of_the_choosing_leg_reaches_the_reader_BESIDE_its_bar(live):
    """The re-run that took the choosing leg through zero must be met with the bar, not after it.

    THE DEFECT THIS EXISTS FOR. On 2026-09-09 the renewal objective was given a price for the
    departures it causes and the arms were re-run on the same book, the same world and the same
    seed. The choosing leg -- the only figure on this page that could be value CREATED rather than
    MOVED -- went from +£319 to -£335. A reader who meets that on its own has been told the arm's
    choosing turned worthless. The same figure re-drawn across nine seeds runs -£3,036..+£1,261,
    so the move is a third of one standard deviation and settles nothing.

    WHAT IS ASSERTED IS PLACEMENT, not wording. Both draws and the bar must render in the SAME
    element, because "in a footnote" and "beside the figure" are the same feed and different
    pages. Keyed to the feed's own figures, so it holds at whatever the next re-run reads.
    """
    feed = _live_feed()
    block = feed.get("departure_term_rerun") or {}
    if not block.get("available"):
        pytest.fail("the feed carries no second draw of the choosing leg ({}), so this page "
                    "publishes one draw of the quantity the thesis turns on and the reader "
                    "cannot tell that it has been drawn again".format(block.get("reason")))
    if not block.get("comparable"):
        pytest.skip("the two runs are not established to be comparable -- "
                    "`test_a_rerun_from_ANOTHER_WORLD_states_no_move_at_all` owns that branch")
    rendered = live["arms-errorbar"]

    assert _sterling(block["selection_gbp_after"]) in rendered, (
        "the re-run's own choosing leg does not reach the reader at all")
    assert _sterling(block["selection_gbp_before"]) in rendered, (
        "the page states the moved figure without the one it moved FROM")
    assert _sterling(block["spread"]["stdev_gbp"]) in rendered, (
        "the move renders without the spread it is smaller than, in the one element that "
        "carries both -- which is the footnote the feed exists to prevent")
    assert "ONE DRAW" in rendered, (
        "the reader is not told this is one draw of the same quantity")
    assert _door_prose(block["bound_attribution"]["reading"]) in rendered, (
        "the reason the changed objective could not reach two thirds of the book renders "
        "nowhere, so the move reads as the whole story")


def test_MUTATION_a_page_with_no_second_draw_SAYS_SO_rather_than_going_quiet():
    """An absent block must render as an absence. Silence and agreement look identical.

    R15: this is the fail-silent leg. Dropping `departure_term_rerun` from the feed leaves every
    other assertion on this page green, and the panel simply says less -- which reads to a
    reader exactly like a figure nobody has drawn twice.
    """
    feed = _live_feed()
    feed.pop("departure_term_rerun", None)
    rendered = _render(feed)["arms-errorbar"]
    assert "SAYS NOTHING ABOUT A SECOND DRAW" in rendered, (
        "a feed carrying no re-run block rendered silently: {}".format(rendered[-400:]))
    raw = _render(feed, raw=True)["arms-errorbar"]
    assert "var(--amber)" in raw.split("SAYS NOTHING")[0][-200:], (
        "the stated absence renders in the same colour as the page's ordinary prose, so a "
        "reader skims past the one sentence that says this figure is unread")


def test_MUTATION_the_door_renders_the_FEEDS_reading_and_not_a_sentence_of_its_own():
    """The reading is authored by the producer. A door with its own copy would keep publishing
    the old one after the generator corrected it -- the shape that put a superseded clock's
    figure under a realised heading on this same page."""
    feed = _live_feed()
    feed["departure_term_rerun"] = dict(
        feed["departure_term_rerun"],
        sentence="A SECOND DRAW OF SOMETHING ELSE ENTIRELY, and it moved £999,999.")
    rendered = _render(feed)["arms-errorbar"]
    assert "£999,999" in rendered, (
        "the door ignored the feed's own sentence, so what a reader meets is written in the "
        "page and cannot be corrected by the producer")
    assert "ONE DRAW" not in rendered.split("A SECOND DRAW OF SOMETHING ELSE")[-1], (
        "the door printed its own one-draw claim beside a feed that never made it")


def _graded_legs_or_the_refusal_reached_the_reader(live, panel: str = "arms-errorbar"):
    """The graded legs block, or `None` after asserting the reader met the refusal instead.

    WHY THIS EXISTS, AND IT IS NOT A CONVENIENCE (2026-09-18, Lane 0). The three controls below
    opened with a bare `assert block["available"] is True`, whose message called itself a
    precondition -- "the feed grades no leg at all, so this page cannot be asked about them". That
    is a control keyed to TODAY'S ANSWER, and this file's own CLAUDE.md names the failure it
    produces: it goes RED when the code becomes MORE honest and stays GREEN when the claim rots.
    It did exactly that. Giving the level arm the churn-support frontier (`b329e702b`) made the
    published floor older than the figure it bounds, `_seed_spreads` correctly refused the pairing,
    and FOUR controls in this file went red on a page that had become strictly more truthful --
    while none of them could have noticed the far worse state where a pre-fix seed family silently
    bounds a post-fix point estimate.

    AND IT IS NOT A SKIP, WHICH IS THE WHOLE POINT. `pytest.skip` on the unavailable branch is this
    project's most expensive recurring shape: one shared availability guard silences every leg at
    once and a skip renders the same colour as a pass, so a page that had gone quiet about its own
    legs would report green. The refusal is a RESULT and the reader has to meet it, so the
    unavailable branch ASSERTS -- the feed's own reason, on the panel, materially rendered.

    So each caller asserts something real on both sides of the partition, and the day the floor is
    re-run on the figure's tree they all go back to grading legs with nobody editing a string.
    """
    block = (_live_feed().get("error_bar") or {}).get("legs_on_one_bar") or {}
    if block.get("available") is True:
        return block
    reason = block.get("reason")
    assert reason, (
        "the feed grades no leg and gives no reason either, so a reader cannot tell a refused "
        "pairing from a page that never had legs: {!r}".format(block))
    rendered = live[panel]
    # THROUGH THE DOOR'S OWN TYPOGRAPHY, because the reader meets the transformed text and this
    # control is about what the reader meets. The raw comparison was green only while no producer
    # had ever put a ` -- ` in this reason: the day `_staleness_caveat` began PRICING the owed
    # re-run instead of merely naming it, the em-dash substitution cut the match at the first
    # separator and three controls went red on a page carrying the refusal in full. That is the
    # failure this file's own `_door_prose` was written for, one panel over.
    assert _door_prose(reason) in rendered, (
        "the feed refuses to grade any leg and the page does not carry that refusal, so the "
        "reader meets silence where a result belongs. Reason withheld: {!r}".format(reason))
    return None


def test_every_leg_of_the_advantage_reaches_the_reader_with_its_own_verdict(live):
    """The page summarised ONE leg of a three-leg advantage, and it was the quiet one.

    `level_advantage_gbp` was in every seed row of every floor ever written and reached no
    sentence anywhere on this site. The leg that DID render was the one that could not state a
    side, while the level leg -- 49 standard errors from zero, unanimous across its family --
    published nothing. A leg nobody renders reads to a reader exactly like a leg with nothing in
    it, and the half this page was silent about is the half that reads against the company.

    KEYED TO THE PARTITION, NOT TO TODAY'S VERDICTS. Every leg the feed grades has to arrive with
    its subject and a verdict word; nothing here asserts which verdict.
    """
    block = _graded_legs_or_the_refusal_reached_the_reader(live)
    if block is None:
        return
    rendered = live["arms-errorbar"]
    for key, leg in block["legs"].items():
        assert leg["subject"] in rendered, (
            "{} is graded in the feed and named nowhere on the page".format(key))
        word = "CANNOT BE CALLED" if leg["sign_is_stateable"] is not True else leg["sign"].upper()
        assert word in rendered, (
            "{} carries the verdict {!r} in the feed and the page does not say it".format(
                key, word))


def test_the_price_LEVEL_legs_stated_sign_reaches_the_reader(live):
    """The one leg this book can call, and it is the unflattering one.

    A flat margin at the same price level, with NO per-customer inference in it anywhere, is what
    the level leg measures -- and it is value MOVED, not made. Its sign being stateable while the
    choosing's is the whole of what this page has to say about the mission's own question, so it
    renders as a word and not as a number a reader has to grade for themselves.
    """
    block = _graded_legs_or_the_refusal_reached_the_reader(live)
    if block is None:
        return
    leg = (block.get("legs") or {}).get("level_advantage_gbp") or {}
    rendered = live["arms-errorbar"]
    # THE SUBJECT AND WHAT THE LEG *IS* ARE OWED ON BOTH BRANCHES, and only the verdict word
    # differs. A reader who meets an undetermined level leg still has to be told that a level
    # advantage is value MOVED rather than made -- otherwise the one sentence on this page that
    # speaks to the mission's own question disappears exactly when the sign does.
    assert "the price-LEVEL leg" in rendered, rendered[-600:]
    assert "value MOVED" in rendered, (
        "the page renders the level leg and not what a level advantage IS, so a reader meets it "
        "with nothing saying it is transfer rather than creation")
    if leg.get("sign_is_stateable") is True:
        assert leg["sign"].upper() in rendered, rendered[-600:]
    else:
        # NOT A SKIP -- see `_graded_legs_or_the_refusal_reached_the_reader`. A leg this book
        # cannot call must say so in words, which is the branch
        # `test_MUTATION_a_leg_that_CANNOT_be_called_still_renders_a_row` owns at the renderer.
        assert "CANNOT BE CALLED" in rendered, (
            "this floor does not determine the level leg's sign and the page neither states one "
            "nor says it cannot: {}".format(rendered[-600:]))


def test_MUTATION_a_leg_that_CANNOT_be_called_still_renders_a_row(live):
    """R15 fail-silent: a leg rendering only when it resolves makes refusal and silence identical.

    The cheap version of this block renders the legs that earned a sign and drops the rest. What
    a reader then meets is a page where every leg that appears is decided -- and the leg the
    mission actually turns on is the one that vanished.

    THE SUBJECT IS THE RENDERER, SO IT NO LONGER BORROWS THE LIVE FEED'S LEGS (2026-09-18, Lane 0).
    This read `feed["error_bar"]["legs_on_one_bar"]["legs"]` and mutated one of them, which made a
    control about the DOOR depend on today's floor admitting today's figure: when `_seed_spreads`
    correctly refused that pairing the block lost its `legs` key and this raised `KeyError` -- a
    renderer control failing because of a producer refusal it has nothing to do with. The leg is
    constructed here instead, from the two fields the door switches on, and the control that grades
    the LIVE legs against the page is
    `test_every_leg_of_the_advantage_reaches_the_reader_with_its_own_verdict`. The pair covers both
    questions and neither now stands on the other's precondition.
    """
    feed = _live_feed()
    uncallable = {
        "available": True, "subject": "the selection leg",
        "what_this_leg_is": "what the per-customer CHOOSING was worth.",
        "sign_is_stateable": False, "sign": None,
        "estimate_gbp": -959.78, "estimate_seeds": 18, "bound_gbp": 384.62,
        "bound_statistic": "sem_gbp", "sems_from_zero": 2.4954,
        "sems_needed_to_state_a_sign": 2.1098,
        "reading": "This leg cannot be called on this family.",
    }
    feed["error_bar"] = dict(
        feed["error_bar"],
        legs_on_one_bar={"available": True, "seeds": 18,
                         "legs": {"selection_gbp": uncallable}})
    rendered = _render(feed)["arms-errorbar"]
    assert "the selection leg &mdash; CANNOT BE CALLED" in rendered.replace("—", "&mdash;") or (
        "CANNOT BE CALLED" in rendered), (
        "a leg with no stateable sign rendered no row: {}".format(rendered[-500:]))
    raw = _render(feed, raw=True)["arms-errorbar"]
    assert "var(--amber)" in raw.split("CANNOT BE CALLED")[0][-300:], (
        "a leg this book cannot call renders in the same colour as one it can, so the reader "
        "skims past the refusal")


def test_MUTATION_a_feed_that_grades_no_leg_says_so_rather_than_going_quiet():
    """R15 fail-silent again, one level up: the whole block absent must be visible.

    A floor that names no world bounds nothing, and the refusal is a result. A page that simply
    stopped printing the legs would look to a reader like a page that had never had them.
    """
    feed = _live_feed()
    feed["error_bar"] = dict(
        feed["error_bar"],
        legs_on_one_bar={"available": False, "reason": "NO FLOOR ADMITTED THIS FIGURE.",
                         "why_no_leg_is_graded": "Every leg is graded off the same seed rows."})
    rendered = _render(feed)["arms-errorbar"]
    assert "NO FLOOR ADMITTED THIS FIGURE." in rendered, rendered[-400:]
    assert "Every leg is graded off the same seed rows." in rendered, rendered[-400:]


def test_whether_each_legs_sign_survives_a_change_of_floor_reaches_the_reader(live):
    """The page answered "we cannot tell" out of ONE refused pair while holding four graded ones.

    `legs_on_one_bar` is refused on today's publish, correctly -- the floor is older than the
    figure and priced a different book -- so everything the control above asserts lands on the
    refusing branch and the reader meets one amber sentence. Meanwhile four same-world families in
    this repository grade the same three contrasts: they AGREE on the value and level legs and
    DISAGREE on the choosing, which is the leg the mission turns on. None of that reached a reader.

    KEYED TO THE PARTITION, NEVER TO TODAY'S FOUR NUMBERS. Every leg the census grades must arrive
    with its subject and a verdict a reader can act on; nothing here asserts WHICH verdict. The day
    a re-run makes the families agree, the page says `SAME SIGN ON EVERY FLOOR` and this control
    keeps its meaning with nobody editing a string.
    """
    census = (_live_feed().get("error_bar") or {}).get("does_the_sign_replicate") or {}
    assert census, (
        "the published feed grades no replication census at all, so the page cannot tell a reader "
        "whether any leg's sign survives a change of floor")
    rendered = live["arms-errorbar"]
    assert _door_prose(census["the_reading"]) in rendered, (
        "the census reaches a reading the page does not carry: {!r}".format(census["the_reading"]))
    words = {"replicates": "SAME SIGN ON EVERY FLOOR",
             "contested": "THE FLOORS DISAGREE ON THE SIGN",
             "not_settled": "THE SIGN DEPENDS ON WHICH FLOOR WAS DRAWN",
             "no_family_grades_it": "NO FLOOR GRADES IT"}
    for key, leg in census["per_leg"].items():
        assert leg["subject"] in rendered, (
            "{} reaches a replication verdict in the feed and is named nowhere on the page".format(
                key))
        assert words[leg["verdict"]] in rendered, (
            "{} carries the verdict {!r} in the feed and the page does not say it".format(
                key, leg["verdict"]))
    # AND THE PAIRING ITSELF, because a floor bounds the run it was MEASURED ON and this page has
    # already paid once for pairing a floor with whatever run happened to be live. A census that
    # named four floors without saying which run each graded would invite the same defect back.
    for family in census["families"]:
        assert _door_prose(family["family"]) in rendered, (
            "the census grades {!r} and the page does not name it".format(family["family"]))


def test_MUTATION_a_contested_sign_renders_amber_and_a_replicating_one_does_not():
    """R15 fail-silent on the STYLING: a census amber on every branch says nothing by saying it always.

    Stripped to text, "this sign survives a change of floor" and "this sign is a property of the
    draw" are two rows that look alike to a skimming reader. The colour is what qualifies the
    strongest claim this page makes about the choosing, so the two branches are driven separately
    and the markup is asserted -- which `_text` is blind to by construction.

    THE SUBJECT IS THE RENDERER, so the feed is built here rather than borrowed from the live one.
    Borrowing would make this control silently un-runnable the day the live census happens to
    replicate on every leg, which is the state this is written to keep legible.
    """
    def _census(verdict):
        return {
            "the_reading": "A sentence about whether the signs survive a change of floor.",
            "families": [{"family": "the 9-seed floor of 2026-09-10 23:03", "available": True,
                          "seeds": 9,
                          "legs": {"selection_gbp": {"sems_from_zero": 2.85,
                                                     "what_this_family_states": "negative"}}}],
            "per_leg": {"selection_gbp": {
                "subject": "the selection leg", "verdict": verdict,
                "families_that_state_a_sign": 1, "families_that_could_grade_it": 1,
                "signs_stated": ["negative"]}},
        }

    def _rendered(verdict, raw=False):
        feed = _live_feed()
        feed["error_bar"] = dict(feed["error_bar"], does_the_sign_replicate=_census(verdict))
        return _render(feed, raw=raw)["arms-errorbar"]

    contested = _rendered("not_settled")
    assert "THE SIGN DEPENDS ON WHICH FLOOR WAS DRAWN" in contested, contested[-500:]
    settled = _rendered("replicates")
    assert "SAME SIGN ON EVERY FLOOR" in settled, settled[-500:]
    assert "THE SIGN DEPENDS ON WHICH FLOOR WAS DRAWN" not in settled, (
        "a leg whose sign replicates on every floor still renders the contested verdict")
    raw_contested = _rendered("not_settled", raw=True)
    assert "var(--amber)" in raw_contested.split(
        "THE SIGN DEPENDS ON WHICH FLOOR WAS DRAWN")[0][-300:], (
        "a sign that is a property of which floor was drawn renders in the same colour as one "
        "that survives every floor, so the reader skims past the qualification")
    raw_settled = _rendered("replicates", raw=True)
    assert "var(--amber)" not in raw_settled.split("SAME SIGN ON EVERY FLOOR")[0][-300:], (
        "a leg whose sign replicates is ambered anyway, so the amber qualifies nothing")


def test_MUTATION_the_census_renders_even_when_the_published_pair_was_refused():
    """The defect in one line: the block that matters most rendered only where it was not needed.

    A census nested inside the `legs_on_one_bar.available` branch would appear exactly when the
    page already had legs to show, and vanish on the branch where the page is silent -- which is
    the branch four graded families exist to speak to. This drives the door with a REFUSED
    `legs_on_one_bar` and a present census and asserts the reader still meets it.
    """
    feed = _live_feed()
    feed["error_bar"] = dict(
        feed["error_bar"],
        legs_on_one_bar={"available": False, "reason": "NO FLOOR ADMITTED THIS FIGURE.",
                         "why_no_leg_is_graded": "Every leg is graded off the same seed rows."},
        does_the_sign_replicate={
            "the_reading": "Four families grade this and they do not agree about the choosing.",
            "families": [{"family": "the 12-seed floor of 2026-09-18 11:07", "available": False,
                          "reason": "THIS PAIR WAS NOT GRADED."}],
            "per_leg": {"selection_gbp": {
                "subject": "the selection leg", "verdict": "contested",
                "families_that_state_a_sign": 2, "families_that_could_grade_it": 4,
                "signs_stated": ["negative", "positive"]}}})
    rendered = _render(feed)["arms-errorbar"]
    assert "NO FLOOR ADMITTED THIS FIGURE." in rendered, rendered[-400:]
    assert "Four families grade this and they do not agree about the choosing." in rendered, (
        "the published pair was refused and the replication census did not render, so the page is "
        "silent on every leg while four same-world families sit on this disk: {}".format(
            rendered[-500:]))
    assert "THE FLOORS DISAGREE ON THE SIGN" in rendered, rendered[-500:]
    # A FAMILY THAT COULD NOT BE GRADED IS SHOWN AS SUCH, never dropped: a census that renders
    # only what it could grade shows a smaller disagreement than it found.
    assert "THIS PAIR WAS NOT GRADED." in rendered, rendered[-500:]


def test_an_error_bar_older_than_its_figure_says_so_on_the_page(live):
    """R11 on a caveat rather than a number, and the caveat is DERIVED.

    The noise floor was measured on 2026-08-27; the point estimate was re-taken on 2026-08-28
    after `simulation/competitor_reference.py` gave the market the ability to DEFEND. A spread
    measured where nothing could react is not a confidence interval on a figure measured where
    it can, and a reader shown the two side by side without that sentence is being told the
    number is bounded when it is not.

    The feed derives the caveat by comparing the two artefacts' own `generated_at` stamps, so
    this control keeps working for the NEXT world change rather than pinning this one.

    MUTATION: drop the `staleness_caveat` render from `site/capabilities/index.html` and this
    reds; make the two artefacts contemporaneous and the caveat correctly disappears, which is
    why the assertion is conditional on the feed rather than unconditional on the page.

    THE SKIP IS ON THE VALUE AND THE ASSERT IS ON THE KEY, and until 2026-09-03 it was one
    `.get()` doing both. `_staleness_caveat`'s caller emits `staleness_caveat` UNCONDITIONALLY,
    `None` when the two runs are contemporaneous -- so the producer already distinguishes "there
    is nothing to say" from "nobody asked". `.get()` collapsed them, and a producer that stopped
    emitting the key at all would have skipped this control silently and forever, which is the
    exact fail-open shape this suite exists to refuse. Skipping on a VALUE the producer
    guarantees is legitimate; skipping on a KEY's absence is a control that cannot fail.

    THE SECOND LEG WAS PINNED TO THE 2026-08-28 ANSWER AND IS NOW ON THE PROPERTY (2026-09-09).
    It asserted `"DEFEND" in rendered` -- the word from the one incident this guard was built
    for -- under a message saying the page must "name what changed between the two runs". Those
    are not the same claim, and the gap between them is the whole defect: a page that named a
    DIFFERENT change, correctly, would have gone red, and a page that named that change when it
    had not happened stayed green. Which is what it did. The producer's clause asserted the
    2026-08-28 market change on every firing regardless of the interval, so this leg was pinning
    the page to a sentence that goes false the first time the guard fires on any other pair.

    What the page owes a reader is the two RUNS the ordering is about and what is known about
    whether they describe one world -- so that is what is asserted, off the feed's own digests.
    Fires on: dropping either stamp from the rendered sentence, or dropping the world clause,
    whichever branch the two artefacts put it on.
    """
    error_bar = _live_feed()["error_bar"]
    assert "staleness_caveat" in error_bar, (
        "the feed's error_bar carries no `staleness_caveat` key at all. The producer emits it "
        "unconditionally (None when there is nothing to say), so its ABSENCE means the producer "
        "changed -- and this control must red for that, never skip past it")
    caveat = error_bar["staleness_caveat"]
    if not caveat:
        pytest.skip("the error bar and the point estimate come from the same run -- nothing to say")
    rendered = live["arms-errorbar"]
    assert "OLDER THAN THE FIGURE IT BOUNDS" in rendered, (
        "the published error bar predates the figure it bounds and the page does not say so")
    # THE TWO RUNS THE ORDERING IS ABOUT. A reader told a bound is stale and not told which two
    # runs that is between cannot judge how stale it is. Read off the caveat itself rather than
    # hardcoded, so this holds for whatever pair is promoted next.
    stamps = re.findall(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z", caveat)
    assert len(stamps) == 2, (
        "the feed's staleness caveat names {} run stamps, not the two the ordering is between: "
        "{}".format(len(stamps), caveat[:300]))
    for stamp in stamps:
        assert stamp in rendered, (
            "the page says the bound is older without naming the run of {} that it is older "
            "between".format(stamp))
    # WHAT IS KNOWN ABOUT THE WORLD BETWEEN THEM, on whichever branch the artefacts earn. Never
    # the name of one historical change: the clause is composed from the digests, so a pair
    # sharing a world says what is still unestablished and a pair that does not names both.
    assert ("same world digest" in rendered) or ("DIFFERENT WORLDS" in rendered), (
        "the page says the error bar is old without saying what is known about whether the two "
        "runs describe the same world -- which is the part a reader acts on: " + rendered[:400])


def _feed_admitted_by(**admission) -> dict:
    """The live feed with one thing moved: which rule let its floor bound the headline."""
    feed = copy.deepcopy(_live_feed())
    feed["error_bar"]["floor_admission"] = admission
    return feed


def test_the_page_says_WHICH_RULE_admitted_the_floor_it_is_standing_on(live):
    """THE PAIRING ITSELF, on the page, and until 2026-09-09 it was never stated anywhere.

    Three caveats already rendered here -- clock, staleness, world -- and every one of them
    qualifies a pairing it takes for granted. The pairing rule was a comparison of two
    `generated_at` stamps standing in for *was this spread drawn over the book this figure is made
    of*, and the producer's answer to the real question (`run_value_cycle_ab.floor_book_identity`)
    had no reader at all. A reader met a bounded headline with nothing saying what admitted the
    bound, so a date read as a population.

    KEYED TO THE PROPERTY. It asserts the page NAMES its rule, at whichever rule the feed is on,
    so it survives the day a floor carrying a book identity is promoted -- and reds if the page
    goes back to saying nothing. The three-way render partition is
    `test_MUTATION_every_admission_rule_renders_as_a_different_page`.
    """
    error_bar = _live_feed()["error_bar"]
    assert "floor_admission" in error_bar, (
        "the feed's error_bar carries no `floor_admission` key at all. The producer emits it "
        "unconditionally on the available branch, so its ABSENCE means the producer changed and "
        "this control must red for that rather than skip past it")
    admission = error_bar["floor_admission"]
    rendered = live["arms-errorbar"]

    assert admission["rule"] in ("declared_book", "stamp_proxy"), admission["rule"]
    assert _door_prose(admission["why_this_rule"]) in rendered, (
        "the page publishes a bound without saying on what authority it bounds this figure, so a "
        "reader takes a pairing by DATE for a pairing by POPULATION -- which is the reading the "
        "stamp proxy was measured wrong in both directions about")
    if admission["rule"] == "stamp_proxy":
        assert "ADMITTED BY ITS DATE" in rendered and "wrong in BOTH directions" in rendered, (
            "the page's bound was let through by a stamp and the page does not say the stamp is "
            "standing in for a question it cannot answer")
    if admission["refusal"]:
        assert _door_prose(admission["refusal"]) in rendered, (
            "the producer refused this floor and the reader is not told")


def test_MUTATION_every_admission_rule_renders_as_a_different_page():
    """THE PARTITION IN ONE CONTROL. The live feed can only ever visit ONE of these three states --
    no floor on disk carries a book identity yet -- so every branch the page has for the other two
    is unreachable from the live leg above, and an unreachable render branch is where a fail-open
    lives. A page that prints the same sentence whatever admitted the floor passes the leg above.

    The refusal branch is the one that costs a reader most: a spread drawn over another population
    is not a confidence interval on this figure at any width, and it arrives on a page whose
    headline is otherwise unchanged.
    """
    on_the_book = _feed_admitted_by(
        rule="declared_book", admitted=True, refusal=None,
        floor_declared_book={"served_segments": ["resi", "SME"]},
        figure_declared_book={"served_segments": ["resi", "SME"]},
        why_this_rule="The bound on this figure was admitted on the BOOK it was drawn over "
                      "rather than on its date.")
    on_a_proxy = _feed_admitted_by(
        rule="stamp_proxy", admitted=True, refusal=None,
        floor_declared_book=None, figure_declared_book=None,
        why_this_rule="THE BOUND ON THIS FIGURE WAS ADMITTED BY ITS DATE, NOT BY THE BOOK IT WAS "
                      "DRAWN OVER, and a date is wrong in BOTH directions.")
    refused = _feed_admitted_by(
        rule="declared_book", admitted=False,
        refusal="THE ERROR BAR WAS DRAWN OVER A DIFFERENT BOOK FROM THE FIGURE IT WOULD BOUND.",
        floor_declared_book={"served_segments": ["resi"]},
        figure_declared_book={"served_segments": ["resi", "SME"]},
        why_this_rule="The floor's seeds and this run's arms do NOT both declare ['resi'].")

    book_text = _render(on_the_book)["arms-errorbar"]
    proxy_text = _render(on_a_proxy)["arms-errorbar"]
    refused_text = _render(refused)["arms-errorbar"]

    assert "admitted on the BOOK it was drawn over" in book_text
    assert "ADMITTED BY ITS DATE" in proxy_text
    assert "DRAWN OVER A DIFFERENT BOOK" in refused_text, (
        "a spread measured over another population bounds the headline and the page says nothing")
    assert len({book_text, proxy_text, refused_text}) == 3, (
        "two of the three admission rules render identically, so a reader cannot tell which one "
        "the bound in front of them was let through by")
    # AND THE STYLING, which `_text` is blind to and which carries the meaning here: a bound
    # admitted on the book is a footnote, a bound admitted by a date is a qualification of the
    # figure above it. One survived mutation on this page (2026-09-08) was exactly this shape.
    assert "var(--amber)" in _render(on_a_proxy, raw=True)["arms-errorbar"].split(
        "ADMITTED BY ITS DATE")[0].rsplit("<span", 1)[-1], (
        "the proxy admission renders as a muted footnote, which reads as the page having checked")


def _feed_paired_across(where: str, **pairing) -> dict:
    """The live feed with one thing moved: which trees drew the two sides of a bound."""
    feed = copy.deepcopy(_live_feed())
    if where == "error_bar":
        feed["error_bar"]["floor_tree_pairing"] = pairing
    else:
        feed["current_world"]["bound_tree_pairing"] = pairing
    return feed


def test_the_page_says_WHICH_TREES_drew_the_two_sides_of_its_bound(live):
    """A FIFTH PAIRING QUESTION, and the only one two artefacts cannot be diffed into.

    THE DEFECT (2026-09-09). `CURRENT_WORLD_NOISE_FLOOR_PATH` was moved alone onto the nine-seed
    floor -- the right repair for a worse defect, two selection spreads at two sample sizes on one
    page -- and it left the floor at `c066c114b` bounding arms at `04361d6c7`. The constant's own
    comment measures what that costs: the SAME seed in the SAME world returns a `selection_gbp`
    +38.96..+61.38 apart under the two trees. That measurement lived in a source comment, three
    inches of source from a band table whose lead says "same book, same code, same world" -- true
    of the family's rows among themselves, and not of the published draw sitting beside them.

    Clock, world, staleness and book all qualify or establish this pairing and all four are
    questions two artefacts answer. This one is about the CODE, and both sides of an
    artefact-to-artefact diff are outputs.

    KEYED TO THE PROPERTY. It asserts the page NAMES its trees, at whichever verdict the feed is
    on -- so it goes on holding the day the arms are re-run under the floor's tree, which is the
    day the page gets more honest and a control pinned to `same_tree is False` would red. The
    three-way render partition is `test_MUTATION_every_tree_pairing_renders_as_a_different_page`.
    """
    feed = _live_feed()
    for where, key, element in (("error_bar", "floor_tree_pairing", "arms-errorbar"),
                                ("current_world", "bound_tree_pairing", "arms-redraw")):
        block = feed.get(where) or {}
        assert key in block, (
            "the feed's {} carries no `{}` key at all. The producer emits it unconditionally on "
            "the branch that publishes a bound, so its ABSENCE means the producer changed and "
            "this control must red for that rather than skip past it".format(where, key))
        pairing = block[key]
        rendered = live[element]
        assert pairing["rule"] in ("producing_commit", "unstamped",
                                   "declared_unavailable"), pairing["rule"]
        assert _door_prose(pairing["why_this_rule"]) in rendered, (
            "the page publishes a bound and does not say which code drew each side of it, so a "
            "reader takes a width and a figure from two trees for two readings of one")
        if pairing["same_tree"] is False:
            # THE COMMITS THEMSELVES, read off the feed rather than hardcoded, so this holds for
            # whichever pair is promoted next. A reader told the trees differ and not told which
            # two cannot check the claim against the repository.
            #
            # A POOLED FLOOR NAMES SEVERAL AND THE SINGULAR FIELD IS None (2026-09-17). Both
            # states answer `same_tree is False` and the trees to name are in a DIFFERENT field,
            # so reading only the singular one would have raised `None[:9]` -- a control dying of
            # a TypeError rather than refusing, which grades nothing. Each side contributes the
            # names it has, and every name it has must be on the page.
            floor_side = ([pairing["floor_producing_commit"]]
                          if pairing.get("floor_producing_commit")
                          else list(pairing.get("floor_producing_commits") or []))
            assert floor_side, (
                "the page says the bound and the figure came from different trees and the feed "
                "names no floor tree at all, in either the singular or the pooled field -- so "
                "the claim cannot be checked against the repository: {!r}".format(pairing))
            for commit in floor_side + [pairing["figure_producing_commit"]]:
                assert commit[:9] in rendered, (
                    "the page says the bound and the figure came from different trees without "
                    "naming {}".format(commit[:9]))
        if pairing["caveat"]:
            assert _door_prose(pairing["caveat"]) in rendered, (
                "the producer says the split has a cost and the reader is not told what it is")


def test_MUTATION_every_tree_pairing_renders_as_a_different_page():
    """THE PARTITION IN ONE CONTROL. The live feed visits ONE of these three states per publish,
    so the page's branches for the other two are unreachable from the live leg above -- and an
    unreachable render branch is where a fail-open lives. A page printing the same sentence
    whatever drew its two sides passes the leg above on every one of them.

    THE MATCHED BRANCH IS THE ONE THAT MAKES THE OTHERS LEGIBLE, and it is the reason this render
    is unconditional: a reader told nothing when the trees agree cannot tell that silence from a
    page that never asked, so "no sentence here" and "we checked and they match" would be one
    state on the surface.
    """
    split = dict(rule="producing_commit", same_tree=False,
                 floor_producing_commit="c" * 40, figure_producing_commit="0" * 40,
                 why_this_rule="THIS SPREAD AND THE FIGURE IT BOUNDS WERE DRAWN BY DIFFERENT "
                               "CODE: the floor at ccccccccc, the run it bounds at 000000000.",
                 caveat="HOW LARGE THAT CODE DIFFERENCE IS IS NOT STATED HERE.")
    matched = dict(rule="producing_commit", same_tree=True,
                   floor_producing_commit="c" * 40, figure_producing_commit="c" * 40,
                   why_this_rule="This spread and the figure it bounds were drawn by the SAME "
                                 "code, at ccccccccc.",
                   caveat=None)
    unstamped = dict(rule="unstamped", same_tree=None,
                     floor_producing_commit=None, figure_producing_commit="0" * 40,
                     why_this_rule="WHETHER THIS SPREAD AND THE FIGURE IT BOUNDS WERE DRAWN BY "
                                   "THE SAME CODE CANNOT BE TOLD FROM THIS PAGE.",
                     caveat="THE BOUND BELOW AND THE FIGURE IT BOUNDS CANNOT BE SHOWN TO SHARE A "
                            "CODE TREE.")
    # THE FOURTH STATE (2026-09-17), which arrives the moment a POOLED floor bounds the page. It
    # is not `unstamped`: that one is one tree nobody recorded, this one is several trees the
    # artefact DOES record, which is a known negative rather than an unknown. They rendered
    # identically until this leg existed, and the sentence they shared was the milder one.
    pooled = dict(rule="declared_unavailable", same_tree=False,
                  floor_producing_commit=None,
                  floor_producing_commits=["a" * 9, "b" * 9],
                  figure_producing_commit="0" * 40,
                  figure_tree_is_one_of_the_floors=False,
                  floor_says_why="FOLDED from 2 runs drawn by 2 distinct code tree(s).",
                  why_this_rule="THIS SPREAD WAS NOT DRAWN BY ONE CODE TREE, AND ITS OWN "
                                "ARTEFACT SAYS SO rather than leaving the stamp blank.",
                  caveat="THE WIDTH BELOW IS POOLED ACROSS 2 CODE TREES (aaaaaaaaa, bbbbbbbbb) "
                         "and the figure it bounds is a single tree's.")

    for where, element in (("error_bar", "arms-errorbar"), ("current_world", "arms-redraw")):
        texts = [_render(_feed_paired_across(where, **p))[element]
                 for p in (split, matched, unstamped, pooled)]
        assert "DRAWN BY DIFFERENT" in texts[0], (
            "a bound drawn by another tree than the figure it bounds reaches {} silently".format(
                element))
        assert "drawn by the SAME" in texts[1]
        assert "CANNOT BE TOLD" in texts[2], (
            "an unknowable pairing renders as a match, which is absence wearing the flattering "
            "answer")
        assert "NOT DRAWN BY ONE CODE TREE" in texts[3] and "aaaaaaaaa" in texts[3], (
            "a bound POOLED across trees reaches {} without saying so, or without naming the "
            "trees it pooled -- which renders it as the milder 'nobody recorded it'".format(
                element))
        assert "CANNOT BE TOLD" not in texts[3], (
            "a pooled bound renders as an UNKNOWN pairing. The page can tell, and the answer is "
            "no: collapsing the two puts the flattering sentence on the adverse state")
        assert len(set(texts)) == 4, (
            "two of the four tree pairings render identically in {}, so a reader cannot tell "
            "which one the bound in front of them was published under".format(element))
        # AND THE STYLING, which the text extraction is blind to and which carries the meaning: a
        # matched pairing is a footnote, a split one is a qualification of the figure beside it.
        # The admission line one block down survived exactly this mutation on 2026-09-08.
        raw_split = _render(_feed_paired_across(where, **split), raw=True)[element]
        assert "var(--amber)" in raw_split.split("DRAWN BY DIFFERENT")[0].rsplit("<", 1)[-1] or (
            "var(--amber)" in raw_split.split("DRAWN BY DIFFERENT")[0][-260:]), (
            "a bound drawn by a different tree from its figure renders as a muted footnote in "
            "{}, which reads as the page having checked and found nothing".format(element))


def test_the_coverage_denominator_is_renewals_and_not_accounts(live):
    """THE DENOMINATOR IS THE CLAIM. Until 2026-08-28 this panel read "25 renewals ... out of a
    book of 210 settled accounts" -- a renewal numerator over an account denominator. It reads as
    roughly a tenth of the book; the arm in fact priced 2.07% of the renewals the world offered.
    The artefact had carried `renewal_funnel.value_arm.renewals_the_world_offered` all along and
    nothing read it.

    Fires on: publishing the account count as the coverage denominator again, or dropping the
    renewal count and the percentage from the rendered sentence.
    """
    dec = _live_feed()["decisions"]
    offered = dec.get("renewals_the_world_offered")
    assert isinstance(offered, int) and offered > dec["value_arm_priced"], (
        "the feed carries no renewals-offered denominator, so the coverage claim cannot be made "
        "honestly: {!r}".format(offered))
    rendered = live["arms-decisions"]
    assert str(offered) in rendered, (
        "the page does not say how many renewals the world offered, so a reader cannot see what "
        "share of them the arm priced")
    share = dec["priced_share_of_renewals_offered"]
    assert "{:.2f}%".format(share * 100) in rendered, (
        "the coverage percentage does not reach the reader")
    # Teeth: the account count is still published (concentration is a real and separate fact),
    # but it must not be the thing the priced count is divided by.
    assert dec["book_accounts_settled"] != offered


def test_the_reader_meets_the_population_at_which_a_decision_EXISTED(live):
    """THE DENOMINATOR IS THE CLAIM, ONE LEVEL UP FROM THE CONTROL ABOVE (2026-09-07).

    That one settled "renewals, not accounts" and left a ratio that is still not a quantity:
    `priced / renewals_the_world_offered` divides renewals by TERM BOUNDARIES, and two thirds of
    this book's boundaries are Ofgem cap revisions on a default tariff at which no rate is struck
    for the household and no offer is made. So the published percentage was mostly a measure of
    GB's product mix. `docs/staging/SEAT_DECISION_AN_SVT_HOUSEHOLD_IS_NOT_A_DECISION_THIS_ARM
    _DECLINES_2026-09-07.md`.

    Fires on: the decision population reaching the feed and stopping there, which is the failure
    this panel has now shipped twice; and on the page publishing only the flattering denominator.
    """
    dp = _live_feed()["decisions"].get("decisions_that_existed") or {}
    assert dp.get("available"), (
        "the live feed carries no decision population, so the page's reach claim has no honest "
        "denominator to render: {!r}".format(dp.get("reason")))
    rendered = live["arms-decisions"]

    assert "{:,}".format(dp["decisions_that_existed"]) in rendered, (
        "the population at which a decision existed never reaches the reader, so the only "
        "denominator on the page is the term-boundary count")
    assert "{:.2f}%".format(dp["priced_share_of_the_decisions_that_existed"] * 100) in rendered, (
        "the arm's reach over the decisions there were to make does not reach the reader")
    # BOTH, AND NEITHER ALONE. The term-boundary count stays -- a reader who met only the smaller
    # denominator would think the arm sees most of the book -- so what the page owes is the
    # sentence saying what each one counts.
    offered = dp["renewals_the_world_offered"]
    assert (str(offered) in rendered or "{:,}".format(offered) in rendered), (
        "the term-boundary count has been dropped from the page, leaving a reader thinking the "
        "arm sees most of the book")
    assert "term boundar" in rendered.lower(), (
        "the page prints two denominators and never says that the larger one counts term "
        "boundaries rather than decisions")
    assert "decision" in rendered.lower()


def test_a_population_that_cannot_be_derived_says_so_where_a_reader_sees_it():
    """FAIL CLOSED, ON THE SURFACE. MUTATION: drop the paragraph when the block is unavailable.

    A missing denominator reads exactly like a denominator nobody needed, and the page would go
    on showing the term-boundary percentage as though it were the reach. "We cannot tell" is a
    result and it belongs on the page.
    """
    feed = copy.deepcopy(_live_feed())
    feed["decisions"]["decisions_that_existed"] = {
        "available": False,
        "reason": "this run's funnel carries no per-stage counts, so the population cannot be "
                  "derived and is NOT reconstructed from the totals.",
    }
    rendered = _render(feed)["arms-decisions"]
    assert "cannot tell" in rendered.lower(), (
        "a run whose decision population could not be derived rendered no refusal at all")
    assert "not reconstructed from the totals" in rendered.lower(), (
        "the page refuses without naming the reason, so a reader cannot tell whether the "
        "refusal itself is wrong")


def test_refusals_of_unknown_membership_reach_the_reader_as_unknown():
    """MUTATION: publish the population and swallow the bucket whose membership is not settled.

    The unlabelled refusals are a record defect, so those households may well have presented a
    decision. Counting them out silently would publish a reach that is too high for a reason no
    reader could see. The alternative population is a PREDICTION filed before the fidelity
    determination that settles it, so it has to be visible to be worth anything.

    ITS SUBJECT IS A CONSTRUCTED FEED because the live run's refusals are all explained, and the
    live leg above proves the lift. Driving the door with a bucket the live feed lacks is the
    only way to reach this branch at all.
    """
    feed = copy.deepcopy(_live_feed())
    feed["decisions"]["decisions_that_existed"] = dict(
        feed["decisions"]["decisions_that_existed"],
        unresolved={
            "renewals": 158,
            "what_they_are": "refusals whose record carries no decided product at all.",
            "if_the_owed_determination_admits_them": {
                "decisions_that_existed": 437,
                "priced_share_of_the_decisions_that_existed": 0.4943,
            },
            "this_is_a_prediction_not_a_result": "filed before the determination is made.",
        })
    rendered = _render(feed)["arms-decisions"]
    assert "158" in rendered, "the renewals of unknown membership never reach the reader"
    assert "437" in rendered and "49.43%" in rendered, (
        "the page excludes 158 renewals and never says what including them would do, so the "
        "prediction cannot be held against the determination when it lands")


def test_the_page_never_attributes_the_small_surface_to_one_cause(live):
    """The note used to attribute the whole small surface to ONE eligibility guard.

    RE-KEYED 2026-09-04, and the re-keying is the finding. This asserted the literal sentence
    "small by design AND by plumbing" -- a two-bucket attribution over a three-class subject. On
    the run it was green against, the "plumbing" bucket was 1,223 SVT households and 12 arm
    declines: not one line of plumbing. The control was pinned to an ANSWER, so it stayed green
    while the answer went false, and it would have gone RED the day the page started telling the
    truth. That is the exact backwards shape CLAUDE.md names.

    Keyed now to the property: every non-empty exclusion class the feed reports must reach the
    reader with its own count, and the page must never state one cause for the whole remainder.

    Fires on: collapsing the classes back to a single attribution, and on a class reaching the
    feed but not the rendered page.
    """
    dec = _live_feed()["decisions"]
    exclusions = dec.get("why_the_rest_were_not_priced") or []
    assert len(exclusions) >= 3, (
        "fewer than three exclusion stages reached the feed, so the attribution below is being "
        "made on a population that has emptied: {}".format(exclusions))
    classes = {e["exclusion_class"] for e in exclusions}
    assert len(classes) >= 2, (
        "every exclusion is in one class -- the split this note exists to state has collapsed: "
        "{}".format(sorted(classes)))
    rendered = live["arms-decisions"]
    # EVERY CLASS, WITH ITS COUNT, IN FRONT OF THE READER. A class that reaches the feed and stops
    # at the JSON is the failure this page has shipped twice.
    by_class = {}
    for e in exclusions:
        by_class[e["exclusion_class"]] = by_class.get(e["exclusion_class"], 0) + e["count"]
    for name, count in by_class.items():
        assert "{:,}".format(count) in rendered, (
            "the {} class holds {:,} renewals and that count never reaches the rendered page"
            .format(name, count))
    # AND THE EVIDENCE UNDER THE LARGEST DROP. The product gate's cause was wrong for five days
    # and nothing on the page let a reader check it, because the per-product counts stopped at
    # the feed. They must be rendered.
    gate = [e for e in exclusions if e["stage"] == "product_not_upliftable"]
    if gate and gate[0].get("by_tariff_type"):
        for product in gate[0]["by_tariff_type"]:
            assert product["tariff_type"] in rendered, (
                "the product gate refused {:,} renewals on `{}` and the page names the cause "
                "without ever naming the product".format(
                    product["count"], product["tariff_type"]))


# ── the bound: what the world could do about either arm ──────────────────────────────────────

def test_the_comparison_never_reaches_the_reader_unbounded(live):
    """THE PROPERTY: whatever the world can do, a reader meets it, and meets it as a bound.

    Deliberately NOT keyed to today's sentence. The director's C2 correction reads "a market that
    could not react to either" and was HALF FALSE within half an hour of being written, when the
    competitor's defence leg landed. A control pinned to that wording would now be defending a
    stale claim; a control pinned to "the comparison carries the bound the world's own probe
    reports" survives the ceiling leg landing too.

    Fires on: deleting the `#arms-market` render, or letting it fall through to empty when the
    feed carries no `market_reaction` block.
    """
    rendered = live["arms-market"]
    assert rendered.strip(), (
        "the comparison rendered with no statement of what the world could do about either arm -- "
        "an unbounded internal comparison is the reading this block exists to prevent")
    assert "internal" in rendered.lower(), (
        "the rendered bound never tells the reader the comparison is an internal one between two "
        "of our own policies: {}".format(rendered))


def test_the_rendered_bound_matches_the_world_the_probe_actually_found(live):
    """The bound must agree with the probe, leg by leg, on the surface a reader receives.

    This is what stops the sentence drifting off the world in EITHER direction: apologising for a
    world that has stopped needing it, or claiming a competitive pressure that does not exist.

    Fires on: hard-coding either clause on the page, or the feed and the page disagreeing.
    """
    reaction = _live_feed().get("market_reaction") or {}
    if not reaction.get("available"):
        pytest.fail("the world's competitive reference could not be probed for this publish ({}) "
                    "-- reported as a failure, never skipped, because an unavailable probe is an "
                    "unavailable control (R15)".format(reaction.get("reason")))
    rendered = live["arms-market"].lower()

    if reaction["defends"]:
        assert "does defend" in rendered, (
            "the probe found a market that defends and the page does not say so -- the bound is "
            "now overstating the gap: {}".format(rendered))
    else:
        assert "nothing" in rendered and "defend" in rendered, (
            "the probe found nothing defending and the page does not say so: {}".format(rendered))

    if reaction["contests_the_ceiling"]:
        assert "ceiling is contested" in rendered, (
            "the probe found a contested ceiling and the page still says over-pricing is free")
    else:
        assert "no competitive consequence" in rendered, (
            "the probe found nothing contesting the ceiling, so the page must say over-pricing "
            "carries no competitive consequence: {}".format(rendered))


def test_MUTATION_a_world_that_cannot_react_renders_the_directors_own_bound():
    """The killer mutation, and it is the world's own no-op point.

    `competitor_reference` documents CHASE=0 as the setting that reproduces the world exactly as it
    stood before the module -- so a feed built from a market that cannot react must render C2's
    sentence, not today's half-of-one. If this renders the same text as the live feed, the page is
    printing a constant and the control above is a tautology (R15's PASS-branch shape).
    """
    from tools.generate_value_arms_data import _reaction_sentence

    dead = _reaction_sentence(defends=False, contests=False, decay=None)
    feed = copy.deepcopy(_live_feed())
    feed["market_reaction"] = {"available": True, "defends": False,
                               "contests_the_ceiling": False, "statement": dead}
    rendered = _render(feed)["arms-market"]

    assert "could not move" in rendered, (
        "a world that cannot react rendered something else entirely: {}".format(rendered))
    assert "does defend" not in rendered, (
        "the page rendered the defence clause for a world with no defence in it -- the sentence "
        "is not coming from the feed")
    assert rendered != _render(_live_feed())["arms-market"], (
        "the page renders the SAME bound for a reacting and a non-reacting world, so it is "
        "printing a constant and reads nothing from the probe")


def test_MUTATION_a_missing_reaction_block_still_bounds_the_comparison():
    """FAIL-OPEN, the shape R15 names first. A feed with no `market_reaction` at all must still
    leave the reader told the comparison is internal -- silence there reads exactly like a
    comparison that never needed a bound."""
    feed = copy.deepcopy(_live_feed())
    feed.pop("market_reaction", None)
    rendered = _render(feed)["arms-market"]

    assert rendered.strip(), "a feed with no reaction block rendered nothing at all"
    assert "internal" in rendered.lower(), (
        "a missing bound fell through to a comparison with no qualification on it: {}".format(
            rendered))


# ── the account count above is a sample size, not the business ───────────────────────────────
#
# THE DEFECT THESE SERVE. `#arms-decisions` renders "the book is N settled accounts" and every
# per-account figure on this page is computed over that N. N is not the business: the settlement
# engine takes a uniform sample of what the campaign won -- 90 of 505 on the 2026-08-29 record, a
# rate of 0.1789 -- so a reader dividing by it has divided by a sample. The growth curve higher up
# the same page already says so about ITSELF; nothing said it about the arms.


def _growth_feed() -> dict:
    """The PUBLISHED growth feed, for the same reason `_live_feed` reads the published arms.

    A sample bound repaired in this tree and not landed bounds nothing a reader sees.
    """
    return _published_json(GROWTH_REL)


def test_the_book_on_this_page_is_named_as_a_sample_of_the_business(live):
    """THE PROPERTY: a reader who meets the account count also meets what it is a count OF.

    Fires on: deleting the `#arms-sample` render, or letting it fall through to empty.
    """
    growth = _growth_feed()
    rate = growth.get("settlement_sample_rate")
    if rate is None:
        pytest.fail("the campaign record carries no settlement_sample_rate, so this control's "
                    "subject is UNAVAILABLE and that is a failure, not a skip (R15)")
    rendered = live["arms-sample"]

    assert rendered.strip(), (
        "the page publishes a settled-account count and says nothing about what fraction of the "
        "business it is -- silence there reads as 'this book is the supplier'")
    if rate < 1:
        assert "sample" in rendered.lower(), (
            "the book is {:.1%} of what the company won and the page does not use the word: "
            "{}".format(rate, rendered))


def test_the_sample_bound_carries_the_producers_own_numbers_and_not_its_own(live):
    """The page must RENDER the campaign's rate, never author one beside it.

    Two producers for one number is how `book_growth.json` and this section would start
    disagreeing about the same field while both looked right. So the assertion is on the
    published values, to one decimal on the percentage and to the whole count.

    Fires on: hard-coding the percentage, or reading a different field for the win count.
    """
    growth = _growth_feed()
    rate, won = growth.get("settlement_sample_rate"), growth.get("settlement_funnel_wins")
    if rate is None or won is None or not 0 < rate < 1:
        pytest.fail("the campaign record cannot express a sample below 1 (rate={}, won={}), so "
                    "this control cannot run and reports that as a failure".format(rate, won))
    rendered = live["arms-sample"]

    assert "{:.1f}%".format(rate * 100) in rendered, (
        "the rendered share is not the producer's {:.1f}%: {}".format(rate * 100, rendered))
    assert "{:,}".format(int(won)).replace(",", "") in rendered.replace(",", ""), (
        "the rendered win count is not the producer's {}: {}".format(won, rendered))
    assert "{:.3f}".format(rate) in rendered, (
        "the page tells a reader the count is a sample without giving them the divisor that "
        "turns it back into the supplier: {}".format(rendered))


def test_MUTATION_a_book_that_is_the_whole_business_says_so_instead():
    """The killer mutation, at the point where the defect disappears rather than at a wrong value.

    If the settlement engine could settle every win, this sentence must change, not merely
    re-state a smaller percentage. A page that renders the same words for a 17.9% sample and a
    100% book is printing a constant, and the two controls above are tautologies (R15's
    unreachable-PASS-branch shape).
    """
    growth = copy.deepcopy(_growth_feed())
    growth["settlement_sample_rate"] = 1.0
    growth["settlement_funnel_wins"] = growth.get("settlement_funnel_wins") or 505
    whole = _render(_live_feed(), growth=growth)["arms-sample"]
    live_text = _render(_live_feed())["arms-sample"]

    assert "not a sample" in whole.lower(), (
        "a book that IS the business rendered something else: {}".format(whole))
    assert whole != live_text, (
        "the page renders the SAME sample bound for a 17.9% book and a complete one, so it is "
        "printing a constant and reads nothing from the campaign record")
    assert "17.9%" not in whole, (
        "the complete-book branch still carries today's sample percentage, so the figure is "
        "authored on the page rather than read from the feed")


def test_MUTATION_an_unreadable_campaign_record_still_bounds_the_account_count():
    """FAIL-OPEN, the shape R15 names first. A growth feed with no rate in it must leave the
    reader told the count is an unknown fraction of the business -- never silent, which reads
    exactly like a book that needed no qualification."""
    growth = copy.deepcopy(_growth_feed())
    growth.pop("settlement_sample_rate", None)
    rendered = _render(_live_feed(), growth=growth)["arms-sample"]

    assert rendered.strip(), "a record with no sample rate rendered nothing at all"
    assert "could not be read" in rendered, (
        "an unreadable sample rate fell through to a count with no qualification on it: "
        "{}".format(rendered))
    assert "unknown fraction" in rendered, (
        "the absence branch does not tell the reader what it costs them: {}".format(rendered))


def test_the_method_number_never_appears_without_its_interval(live):
    """A48 ON THE PAGE, FAIL-CLOSED. The director's mission says the enterprise value is the
    METHOD; the figures above it are the evidence. But the first live reading was 0.6136 on twelve
    decisions, a value a random signal reaches about one run in six, and this surface had already
    carried three other pairs of correct numbers whose relationship was not a quantity.

    So the rule is: no interval, no number. Whichever branch the feed is in, the page must never
    show the concordance without the range a random signal produces.

    Fires on: rendering the point estimate in the withheld branch, or dropping the interval from
    the available one.
    """
    msk = _live_feed().get("method_skill") or {}
    rendered = live["arms-method"]
    assert rendered.strip(), "the method block rendered nothing at all"

    if msk.get("available"):
        assert "{:.3f}".format(msk["concordance"]) in rendered
        assert "{:.3f}".format(msk["null_95_low"]) in rendered, (
            "the method number is on the page without the range a random signal produces")
        assert "{:.3f}".format(msk["null_95_high"]) in rendered
        assert str(msk["decisions_scored"]) in rendered, (
            "the figure is published without saying how few decisions it rests on")
    else:
        assert "withheld" in rendered.lower(), (
            "the method figure is unavailable and the page does not say so")
        # THE TEETH. The withheld branch knows the number and must not print it.
        withheld = msk.get("concordance_withheld")
        if withheld is not None:
            assert "{:.3f}".format(withheld) not in rendered, (
                "the withheld branch printed the very number it exists to withhold")
            assert "{:.4f}".format(withheld) not in rendered


def test_the_available_branch_renders_the_number_WITH_its_interval():
    """The other half of the fail-closed rule, and it cannot wait for a run to exercise it.

    No artefact carries `method_skill.null_spread` yet, so the live feed is in the WITHHELD branch
    and the AVAILABLE branch would ship untested — a render nobody has seen, waiting for the first
    run that carries the field. Driven here against a synthetic feed with the real 2026-08-28
    values, through the door's own JavaScript.

    Fires on: rendering the concordance without the interval, or without how few decisions it
    rests on.
    """
    feed = dict(_live_feed())
    feed["method_skill"] = {
        "available": True, "concordance": 0.6136363636, "null_point": 0.5,
        "null_95_low": 0.2835, "null_95_high": 0.7165, "p_two_sided": 0.3037,
        "inside_the_null": True, "decisions_scored": 12, "accounts": 5,
        "churn_auc_for_contrast": 0.4652777,
        "what_it_is": "Does the arm's own per-customer price rank the value JOINTLY created?",
        "reading": "The observed value sits INSIDE the interval a random signal produces.",
    }
    rendered = _render(feed)["arms-method"]
    assert "0.614" in rendered, "the method number does not reach the reader"
    assert "0.283" in rendered and "0.717" in rendered, (
        "the number is on the page without the range a random signal produces")
    assert "12 decisions on 5 accounts" in rendered, (
        "the figure is published without saying how few decisions it rests on")
    assert "INSIDE the interval" in rendered, (
        "the page shows the number and the interval without telling the reader what their "
        "relationship means")
    # The contrast that makes the pair a reading rather than two figures.
    assert "0.465" in rendered


# ── the funnel between the two decision counts this page shows ───────────────────────────────
#
# THE DEFECT (2026-08-30). The page rendered "20 decisions priced" in the decisions block and a
# concordance "on 6 decisions" in the method block, with nothing between them. A reader taking
# the interval as earned on the twenty would be reading the page exactly as written.


def _skill_feed(drop_out):
    """The live feed with a known-good method block and a drop-out under test."""
    feed = dict(_live_feed())
    feed["method_skill"] = {
        "available": True, "concordance": 0.3333, "null_point": 0.5,
        "null_95_low": 0.1333, "null_95_high": 0.8667, "p_two_sided": 0.47,
        "inside_the_null": True, "decisions_scored": 6, "accounts": 5,
        "what_it_is": "Does the arm's own per-customer price rank the value JOINTLY created?",
        "reading": "The observed value sits INSIDE the interval a random signal produces.",
        "drop_out": drop_out,
    }
    return feed


_ELIGIBILITY_ONLY = {
    "available": True, "priced_decisions": 20, "decisions_scored": 6, "declined": 0,
    "by_reason": [
        {"reason": "the_priced_term_carried_no_settled_row", "count": 14,
         "class": "eligibility",
         "means": "the account DOES settle, but this priced term has no settled record inside "
                  "its own 365 days."},
    ],
    "by_class": {"join": 0, "coverage": 0, "eligibility": 14},
    "the_sample_can_be_widened_from_this_book": False,
    "reading": "20 priced decisions, 6 scored. THE SAMPLE CANNOT BE WIDENED FROM THIS BOOK.",
}


def test_the_page_says_how_many_of_the_priced_decisions_the_figure_actually_rests_on():
    """Both counts, and the drop between them, in the block that carries the interval.

    Fires on: the funnel being dropped from the render, or the page showing the scored count
    without the priced one it has to be read against.
    """
    rendered = _render(_skill_feed(_ELIGIBILITY_ONLY))["arms-method"]
    assert "priced 20 decisions" in rendered, (
        "the method block does not say how many decisions the arm priced: {}".format(rendered))
    assert "rests on 6" in rendered, "the block does not say what the figure rests on"
    # THE ROW ITSELF, as a reader sees it: the count against the reason, not a total. The
    # harness returns rendered TEXT, so this is the string on the page and not the markup
    # behind it — a checker reading the markup would pass on a table nobody can see.
    assert re.search(r"14\s+the account DOES settle", rendered), (
        "the 14 dropped decisions are not broken out against a reason: {}".format(rendered))
    assert "Ours to widen?" in rendered, (
        "the funnel is a table of counts with no answer to the reader's question")


def test_a_drop_the_world_caused_and_a_drop_we_caused_do_not_read_the_same(dummy=None):
    """THE WHOLE POINT OF THE BLOCK, and the reading that can fail.

    MUTATION: reclassify the same fourteen decisions from `eligibility` to `join`. The page must
    change its answer to the reader's actual question — can this sample be widened? A render
    that shows the counts but says the same thing either way is a table, not a finding.
    """
    eligibility = _render(_skill_feed(_ELIGIBILITY_ONLY))["arms-method"]
    joined = copy.deepcopy(_ELIGIBILITY_ONLY)
    joined["by_reason"][0]["class"] = "join"
    joined["by_class"] = {"join": 14, "coverage": 0, "eligibility": 0}
    joined["the_sample_can_be_widened_from_this_book"] = True
    widenable = _render(_skill_feed(joined))["arms-method"]

    assert "no &mdash; no outcome exists" in eligibility or "no — no outcome exists" in eligibility
    assert "failed join" in widenable, (
        "a decision we failed to join does not read as ours on the page")
    assert "failed join" not in eligibility, (
        "an eligibility rule the concordance needs reads as a defect of ours")


def test_a_run_predating_the_funnel_says_so_rather_than_showing_nothing():
    """FAIL-CLOSED, and visibly. The published artefact predates this block, so the absence
    branch is the one a reader sees first — and a silent absence beside two counts that do not
    match is the defect this whole section exists to close.

    Fires on: rendering an empty string when the feed carries no funnel.
    """
    rendered = _render(_skill_feed({
        "available": False,
        "reason": "the run that produced this artefact predates the drop-out funnel.",
    }))["arms-method"]
    assert "Not shown" in rendered, (
        "a feed with no funnel rendered no statement that it has none: {}".format(rendered))
    assert "predates the drop-out funnel" in rendered


# ── and whether "too few decisions" is the reason ─────────────────────────────────────────────
#
# THE DEFECT (2026-09-09, Lane 0). The muted line under the headline is the producer's own
# sentence and it ended "that is a statement about how few decisions there are, not about the
# method". A reader took away "we just need a bigger book". The same page, further down, carries a
# cut that distinguishes itself from chance on FEWER decisions and a WIDER interval — so a bigger
# book is exactly what this book's evidence does not support. The feed decides the verdict from
# the two intervals; these control what a reader actually meets.


def _skill_feed_with_sample_size(block):
    """The live feed with the sample-size-explanation block under test."""
    feed = copy.deepcopy(_live_feed())
    feed["method_skill"]["the_sample_size_explanation"] = block
    return feed


_SAMPLE_SIZE_REFUTED = {
    "available": True, "verdict": "refuted_by_this_run",
    "too_few_decisions_survives_as_the_explanation": False,
    "headline_decisions": 168, "unconditioned_decisions": 161,
    "sentence": "AND TOO FEW DECISIONS IS NOT WHY. The cut below that scores every priced "
                "decision distinguishes itself from chance on 161 decisions against this "
                "figure's 168, against an interval that is WIDER.",
}


def test_the_refutation_of_the_bigger_book_reading_reaches_the_reader(live):
    """THE LIFT, on the published feed and not on a fixture built to succeed.

    Fires on: the block being dropped from the render, or the feed publishing the verdict where
    no page element reads it — which is the state this page was in until 2026-09-09, with the
    muted "how few decisions there are" sentence the only reading a reader took away.
    """
    block = _live_feed()["method_skill"].get("the_sample_size_explanation")
    assert block, "the published feed carries no sample-size-explanation block at all"
    rendered = live["arms-method"]
    if block.get("available"):
        assert _door_prose(block["sentence"])[:60] in _door_prose(rendered), (
            "the feed's verdict on the bigger-book reading reaches no reader: {}".format(
                rendered))
        # ...AND THE TWO COUNTS THAT ARE THE EVIDENCE FOR IT, not the verdict alone.
        assert str(block["unconditioned_decisions"]) in rendered
        assert str(block["headline_decisions"]) in rendered
    else:
        assert _door_prose(block["reason"])[:60] in _door_prose(rendered), (
            "the feed could not check the bigger-book reading and the page renders nothing, "
            "which reads as 'it is fine': {}".format(rendered))


def test_MUTATION_a_run_where_the_bigger_book_reading_survives_reads_differently():
    """REACHABILITY FIRST, then the shape. A block that printed the same words on every verdict
    would pass a test written against today's answer, and today's answer is the refutation.

    MUTATION: the same page, on a run where neither cut clears its null — the honest verdict is
    that too few decisions remains a live explanation. The render must say the opposite thing.
    """
    still_live = {
        "available": True, "verdict": "still_live",
        "too_few_decisions_survives_as_the_explanation": True,
        "headline_decisions": 168, "unconditioned_decisions": 161,
        "sentence": "Neither this figure nor the cut below distinguishes itself from chance on "
                    "this run, so too few decisions remains a live explanation for both.",
    }
    refuted_text = _render(_skill_feed_with_sample_size(_SAMPLE_SIZE_REFUTED))["arms-method"]
    live_text = _render(_skill_feed_with_sample_size(still_live))["arms-method"]

    assert refuted_text != live_text, (
        "a run that refutes the bigger-book reading and one that does not render identically")
    assert "TOO FEW DECISIONS IS NOT WHY" in _door_prose(refuted_text)
    assert "remains a live explanation" in _door_prose(live_text)
    assert "TOO FEW DECISIONS IS NOT WHY" not in _door_prose(live_text), (
        "a run where the explanation survives still tells the reader it is refuted")


def test_MUTATION_a_run_that_could_not_check_it_says_so_rather_than_nothing():
    """FAIL-CLOSED, and visibly. A run predating the unconditioned cut cannot check the sentence
    above it, and an empty render there reads as "the sentence is fine" — the one reading an
    absence cannot support.

    Fires on: rendering an empty string when the feed reports the check as unavailable.
    """
    unchecked = {
        "available": False,
        "reason": "the headline says 'we cannot tell' and this run carries no permuted interval "
                  "on the cut that scores every priced decision, so whether too few decisions is "
                  "the reason CANNOT BE CHECKED from this run.",
    }
    rendered = _door_prose(_render(_skill_feed_with_sample_size(unchecked))["arms-method"])
    assert "Whether too few decisions is the reason" in rendered, (
        "an unchecked sample-size claim renders as nothing at all: {}".format(rendered))
    assert "CANNOT BE CHECKED from this run" in rendered
    assert "TOO FEW DECISIONS IS NOT WHY" not in rendered, (
        "a run that could not make the comparison tells the reader it made it")


# ── how few decisions it rests on ────────────────────────────────────────────────────────────

def test_the_decision_count_and_its_concentration_reach_the_reader(live):
    feed = _live_feed()
    dec = feed["decisions"]
    rendered = live["arms-decisions"]

    assert str(dec["value_arm_priced"]) in rendered
    assert str(dec["level_arm_priced"]) in rendered
    for account in dec["accounts_named_in_the_decision_sample"]:
        assert account in rendered, (
            "account {} is among the scored decisions and is not named on the page -- a "
            "per-customer result that hides how few customers it covers".format(account))


# ── the claim that could rot ─────────────────────────────────────────────────────────────────

def test_the_published_supplier_claim_reaches_the_reader(live):
    """WHATEVER the check concluded, the reader is told — and told the matching thing.

    THIS USED TO PIN `same_supplier is True` and call any other state "a real finding, not a test
    to relax". That was right about the divergence case and wrong as a control: on 2026-08-28 the
    check gained a third state — WITHHELD, for when the run artefact it reads is not the figure
    the site publishes — and this test reddened on a feed that had become more honest, not less.
    A control keyed to one of three answers cannot tell an improvement from a regression.

    What must hold is that the sentence the check produced is the sentence the reader meets.
    """
    feed = _live_feed()
    pub = feed["realised"]["is_the_published_supplier"]
    rendered = live["arms-published"]
    assert pub["statement"].strip(), "the check produced no sentence at all"
    # The door's `prose()` turns `--` into an em dash on the way to the screen, so the comparison
    # is on the normalised text. Matching raw would fail on a page that renders correctly.
    def _dashes(s):
        return s.replace("--", "\u2014").replace(" \u2014 ", " \u2014 ")
    assert _dashes(pub["statement"]) in _dashes(rendered), (
        "the sentence that connects this comparison to the figures the rest of the site "
        "publishes never reaches the page")
    if pub["same_supplier"] is not True:
        assert "IS the baseline" not in rendered, (
            "the page still tells the reader the published supplier IS the baseline arm while "
            "the check says otherwise")


def test_a_divergent_published_run_renders_as_a_divergence():
    """THE LOAD-BEARING NULL. The day the site publishes a different run, the reader must meet the
    divergence -- not a page that quietly stops mentioning the relationship, and not one that goes
    on asserting an identity that has lapsed."""
    feed = copy.deepcopy(_live_feed())
    control = [a for a in feed["realised"]["arms"] if a["key"] == "control"][0]["net_gbp"]
    pub = feed["realised"]["is_the_published_supplier"]
    pub.update({
        "same_supplier": False,
        "published_run_net_gbp": control + 40_000.0,
        "gap_gbp": 40_000.0,
        "statement": ("The published run's net margin (£{:,.2f}) is NOT the baseline arm's "
                      "(£{:,.2f}) -- they differ by £40,000.00.".format(
                          control + 40_000.0, control)),
    })
    rendered = _render(feed)

    assert "is NOT the baseline arm's" in rendered["arms-published"]
    assert "40,000.00" in rendered["arms-published"], (
        "the divergence rendered without its size")
    assert "IS the baseline" not in rendered["arms-published"]


# ── the null rung, and the label ─────────────────────────────────────────────────────────────

def test_an_unavailable_feed_renders_an_absence_and_never_a_zero():
    """"The selection leg is worth nothing" and "we could not read the file" are the two readings
    this whole surface exists to keep apart. A zero renders them identically."""
    rendered = _render({"available": False,
                        "reason": "The three-arm A/B artefact could not be read."})

    note = rendered["arms-note"]
    assert "could not be read" in note, "an unavailable comparison rendered no reason"
    for panel in ("arms-realised", "arms-household", "arms-split", "arms-decisions",
                  "arms-headline"):
        assert not rendered[panel].strip(), (
            "{} rendered content from a feed that carries no comparison".format(panel))
        assert "£0" not in rendered[panel]


def test_the_reading_is_labelled_provisional_where_a_reader_sees_it(live):
    """PROVISIONAL is what keeps this figure retractable, and therefore what puts publishing it
    inside this seat's own authority rather than among the four reserved classes."""
    feed = _live_feed()
    assert feed["provisional"] is True
    assert "Provisional" in live["arms-headline"], (
        "the reading is labelled provisional in the feed and not on the page")
    assert "PROVISIONAL" in live["arms-note"]
    assert "not a cue to tune" in live["arms-note"], (
        "the page publishes a losing arm without the R12 sentence that says losing is a "
        "permitted answer")


# ── both sides of one comparison, on one row ─────────────────────────────────────────────────
#
# THE DEFECT THESE SERVE. Until 2026-08-28 every figure on this surface was OURS. The mission's
# own sentence -- "value is created and THEN shared, so every decision has two sides" -- is a
# claim the page could not support in either direction, because a reader met only what the
# company earned. Charging a household the cap looks like a win in a single column and reads as
# an obvious transfer the moment the second one is beside it. The subject here is the RENDERED
# DOM for the same reason the rest of this file's is: a household figure sitting in the feed and
# not on the page proves nothing about what a reader meets.


def _feed_with_household(saving=(1000.0, 500.0, 250.0)) -> dict:
    """The live feed with a household side that scored all three arms."""
    feed = copy.deepcopy(_live_feed())
    feed["household"] = {
        "available": True,
        "clock": "settled-realised",
        "basis": "settled clock; counterfactual = the published default tariff",
        "what_it_is": "What the households on each arm's book kept.",
        "what_this_is_not": "This is not value CREATED.",
        "not_a_target": "A diagnostic, not a target.",
        "excludes": [
            {"currency": "money", "state": "measured", "what": "What each household paid us."},
            {"currency": "carbon", "state": "emissions measured, saving not",
             "what": "No tonne saved is counted."},
            {"currency": "time", "state": "absent",
             "what": "No measure of a household's time exists anywhere in this project."},
        ],
        "arms": [
            {"key": key, "name": name, "role": "r", "household_saving_gbp": value,
             "household_saving_pct_of_counterfactual": 3.5, "coverage_pct": 88.0,
             "absent_reason": None}
            for key, name, value in zip(("control", "value", "level"),
                                        ("Flat rules", "Per-customer", "Flat at the same level"),
                                        saving)
        ],
    }
    return feed


def test_the_household_side_reaches_the_reader_in_the_same_table_as_the_company_side():
    """ONE ROW, not one page each. Two sides on two surfaces is not the claim being made: a
    reader who meets our net margin here and a household saving elsewhere cannot tell whether an
    arm earned more by CREATING more or by keeping more of the same surplus.

    Fires on: dropping the column, or rendering the household figure into its own section.
    """
    feed = _feed_with_household()
    rendered = _render(feed)
    table = rendered["arms-realised"]

    assert "What households kept" in table, (
        "the realised table renders no household column, so the page still has one side")
    for arm, household in zip(feed["realised"]["arms"], feed["household"]["arms"]):
        assert _gbp(household["household_saving_gbp"]) in table, (
            "the {} arm's household figure is not in the table a reader reads".format(arm["key"]))
        if arm["net_gbp"] is not None:
            assert _gbp(arm["net_gbp"]) in table, (
                "the {} arm's own net margin left the table when the household column "
                "arrived".format(arm["key"]))


def test_an_unscored_household_side_renders_its_reason_and_never_a_zero():
    """£0 saved is EXACTLY what "we charged them the default tariff and shared nothing" produces
    -- the worst answer this figure can return. Rendering an unmeasured side as zero would
    publish that answer as though it had been measured."""
    feed = copy.deepcopy(_live_feed())
    feed["household"] = {
        "available": False,
        "reason": "the run that produced this artefact predates the household side",
        "excludes": _feed_with_household()["household"]["excludes"],
        "what_this_is_not": "This is not value CREATED.",
        "not_a_target": "A diagnostic, not a target.",
    }
    rendered = _render(feed)

    assert "not shown" in rendered["arms-household"], (
        "an unmeasured household side rendered no statement that it is unmeasured")
    assert "predates the household side" in rendered["arms-household"], (
        "the absence reached the reader without its reason")
    assert "What households kept" not in rendered["arms-realised"], (
        "an empty household column was rendered, which reads as a measured blank")
    assert "£0" not in rendered["arms-household"]


def test_the_two_currencies_this_figure_does_not_reach_are_on_the_page():
    """The mission promises money, TIME and CARBON. This figure reaches one of the three, and a
    number published without that is a number a reader takes for the whole of "value shared"."""
    rendered = _render(_feed_with_household())["arms-household"]
    assert "carbon" in rendered and "emissions measured, saving not" in rendered
    assert "time" in rendered and "absent" in rendered
    assert "not value CREATED" in rendered, (
        "the page publishes a share of a surplus as though it were value created")
    assert "not a target" in rendered.lower(), (
        "the household figure reaches the reader with no R12 statement beside it")


def test_an_arm_with_no_household_figure_renders_an_absence_beside_its_own_net_margin():
    """A per-arm absence must not become a blank cell that reads as zero, and must not borrow
    another arm's figure."""
    feed = _feed_with_household()
    feed["household"]["arms"][2] = {
        "key": "level", "name": "Flat at the same level", "role": "r",
        "household_saving_gbp": None, "absent_reason": "this arm did not run",
    }
    rendered = _render(feed)["arms-realised"]
    assert "not measured" in rendered, (
        "an arm the run never scored rendered as a blank rather than as an absence")
    assert rendered.count(_gbp(1000.0)) == 1, (
        "an arm with no household figure was filled from another arm's")


# ── the page may name a winner only where the contrast cleared its own floor ─────────────────
#
# THE DEFECT, AT THE DOM. Until 2026-08-29 the headline named a winner on every run, while the
# error bar three paragraphs below it said the same figure moves further than that across three
# re-runs that changed nothing but a dice roll. A reader met the winner first. Both blocks were
# true; the page was not.
#
# KEYED TO THE PROPERTY. This does not pin "we cannot tell" -- it recomputes, from the feed's own
# published bounds, which case the run is in, and requires the RENDERED sentence to match. The day
# the book is big enough for a contrast to clear its spread, the direction comes back and this
# stays green; a page that goes on refusing, or goes back to asserting, reds either way.

#: Every rendered sentence on this surface that names a winner, KEYED TO THE CONTRAST IT NAMES.
#
# THE SCOPE DEFECT THIS SPLIT REPAIRS (2026-08-31). These four phrases used to be one flat tuple
# checked against the SELECTION leg's spread alone -- but the first two are the arm-vs-control
# contrast (`value_advantage_gbp`) and only the last two are the selection contrast. The composer
# has always gated each against its own spread (`_BOUNDED_CONTRASTS` names all three separately;
# `_arm_vs_control_clause` takes `advantage_spread`), so the control's scope was wider than its
# claim: it read one contrast's bound and vetoed another contrast's sentence.
#
# It could not fire until today. While `contrast_bounds.available` was false the `stdev is None`
# branch suppressed both groups together, and on the 2026-08-29 run both contrasts happened to be
# unresolvable at once (£607 against ±£990, £1,816 against ±£2,578), so the OR never diverged from
# the AND. The 2026-08-31 floor is the first run where they disagree -- £12,071 clears its ±£2,291
# while £2,574 sits inside its ±£3,776 -- and the flat tuple made the page's correct refusal on the
# selection leg veto its earned direction on the headline leg.
_DIRECTIONAL_CLAIMS_BY_CONTRAST = {
    "value_advantage_gbp": ("MORE than flat rules", "LESS than flat rules"),
    # THE NEGATIVE SIDE HAS TWO ENTRIES AND ONE OF THEM IS RETIRED (2026-09-15). The first is the
    # sentence this page WITHDREW on 2026-08-29; the producer's withdrawal register now refuses to
    # compose it, so it can no longer reach a reader. It is kept here anyway, because this list's
    # job is to recognise a direction being NAMED, and the day something puts those words back on
    # the page is the day this control most needs to see them.
    #
    # THE SECOND IS WHAT THE PAGE SAYS INSTEAD. The gate first opened on the negative side at the
    # 2026-09-11 fork close, which is when the composer tried to re-publish the withdrawn words
    # and this list stopped recognising the sentence that replaced them -- the page named a winner
    # and the door read a refusal. A word-keyed list has exactly that failure mode, and it fired.
    "selection_gbp": ("the per-customer choosing is worth less than nothing",
                      "the per-customer choosing is measured below it",
                      "the choosing itself carried part of it"),
}


def _selection_sign_is_stated(feed: dict) -> bool:
    """Does the PAGE'S OWN GATE let the selection leg carry a direction on this run?

    READ, NEVER RECOMPUTED. `error_bar.selection_leg.sign_is_stateable` is the flag the composer
    branches its own sentence on; a control that re-derived the same arithmetic here would be a
    second gate, and the day the two disagree it reds on a correct page or greens on a wrong one.
    That is not hypothetical on this file -- it is what happened when the gate moved from
    `|one run| > stdev` to `|family mean| > 1.96 * sem` on 2026-09-10.

    ABSENT READS AS "NO DIRECTION", never as a free one: a feed that publishes no verdict has not
    earned a sign, which is the fail-closed direction for every gate on this page.
    """
    leg = ((feed.get("error_bar") or {}).get("selection_leg") or {})
    return leg.get("sign_is_stateable") is True


def test_the_page_names_a_winner_only_where_the_contrast_cleared_its_floor(live):
    feed = _live_feed()
    split = (feed.get("realised") or {}).get("split") or {}
    bounds = (feed.get("contrast_bounds") or {})
    headline = live["arms-headline"]

    selection = split.get("selection_gbp")
    if selection is None:
        pytest.fail("the live feed carries no selection leg, so this control's subject is absent")

    # EACH CONTRAST AGAINST ITS OWN FLOOR, never one against another's. A contrast the feed does
    # not report is not evidence its sign is safe to state, so it takes the no-spread branch.
    for contrast, claims in _DIRECTIONAL_CLAIMS_BY_CONTRAST.items():
        spread = ((bounds.get("contrasts") or {}).get(contrast) or {}) \
            if bounds.get("available") else {}
        value, stdev = split.get(contrast), spread.get("stdev_gbp")
        said = [c for c in claims if c in headline]

        if stdev is None or value is None:
            assert not said, (
                "the page named a winner on `{}` with no measured spread behind it: {}".format(
                    contrast, headline))
            continue
        # THE SELECTION LEG'S GATE MOVED ON 2026-09-10 AND THIS FOLLOWED IT. That leg's estimate
        # is now the seed family's MEAN and its gate is that mean's distance from zero in its own
        # standard errors -- so `abs(one run) > stdev` is no longer the condition under which the
        # page names a winner there. Read off the feed's own verdict rather than re-derived here:
        # a control that recomputes a gate the producer owns is two gates, and the day they
        # diverge this reds on a correct page or greens on a wrong one.
        cleared = (_selection_sign_is_stated(feed) if contrast == "selection_gbp"
                   else abs(value) > stdev)
        if cleared:
            assert said, (
                "`{}` cleared its own seed spread and the page still refused to say which way it "
                "went -- a refusal that cannot be withdrawn is not a reading: {}".format(
                    contrast, headline))
            assert _gbp(stdev).lstrip("-") in headline or "clearing the" in headline, (
                "a direction was published without the spread it beat")
        else:
            assert not said, (
                "the page named a winner on `{}`, a contrast INSIDE its own error bar: {}".format(
                    contrast, headline))

    selection_spread = ((bounds.get("contrasts") or {}).get("selection_gbp") or {}) \
        if bounds.get("available") else {}
    stdev = selection_spread.get("stdev_gbp")
    if stdev is not None and not _selection_sign_is_stated(feed):
        assert "CANNOT RESOLVE" in headline, headline
        # THE REMEDY MUST REACH THE READER, AND IT MUST BE THE MEASURED ONE. This pinned the words
        # "larger SETTLED BOOK" until 2026-08-29 -- a control keyed to today's answer, which would
        # have gone red the moment the page stopped asserting an unmeasured remedy and stayed green
        # while the claim rotted. What the page owes a reader is the remedy its own
        # `floor_decomposition` supports, so that is what is checked, branch by branch.
        decomposition = feed.get("floor_decomposition") or {}
        if not decomposition.get("available"):
            expected = "has not been established"
        # A DECOMPOSITION MEASURED ON ANOTHER BOOK IS NOT A WEAKER REMEDY, IT IS A REMEDY FOR A
        # DIFFERENT QUESTION (2026-08-31). The composer refuses before reading a figure out of it
        # (`_what_would_resolve_it`), and this rung was missing here -- so on the first run where
        # the two books diverged (20 of 1,369 measured, 120 of 1,953 published) this ladder
        # demanded the page quote a remedy denominated in a priced count it no longer has. Read
        # off the feed's published verdict, never recomputed here, so the two cannot drift.
        elif decomposition.get("measured_on_this_page_s_book") is False:
            expected = "has not been established"
            assert "FROM A DIFFERENT BOOK" in headline, (
                "the page dropped the remedy but not the reason, so a reader cannot tell a "
                "refusal from an omission: {}".format(headline))
        elif not decomposition.get("share_is_decisive"):
            expected = "too close to the"
        elif decomposition.get("larger_settled_book_would_resolve_it"):
            expected = "larger SETTLED BOOK"
        else:
            expected = "cannot be resolved at any book"
        assert expected in headline, (
            "the page's remedy does not match the split it published: `floor_decomposition` says "
            "{!r} and the headline does not carry it: {}".format(expected, headline))
        # IMPORTED, NOT RETYPED, and that is the whole repair here (2026-09-10). This pinned the
        # literal words "More seeds would not resolve it" -- which had been TRUE of a page whose
        # gate compared one run against a standard deviation, and became FALSE the moment the
        # selection leg's estimate became the seed family's mean: a mean's standard error falls
        # as 1/sqrt(seeds), so seeds are exactly what buys that direction. The producer's sentence
        # was corrected and this control reddened on a page that had become MORE honest, which is
        # the shape this file's own docstrings name three times over. Reading the constant means
        # the control asks whether the arithmetic half of the remedy REACHES THE READER, which is
        # the property, and cannot be broken again by rewording it.
        from tools.generate_value_arms_data import MORE_SEEDS_WOULD_NOT
        assert MORE_SEEDS_WOULD_NOT.split(":")[0] in headline, (
            "the page dropped the half of the remedy that is arithmetic and always true")


def test_the_withdrawn_sentence_reaches_the_reader_beside_the_one_that_replaced_it(live):
    """A correction a reader cannot see is one they cannot check. This page's whole claim on
    anyone's trust is that it publishes the unflattering direction -- worth nothing if it can also
    un-publish one silently."""
    feed = _live_feed()
    withdrawn = feed.get("withdrawn_claim") or {}
    assert withdrawn.get("note"), "the feed carries no withdrawal for the page to render"

    note = live["arms-note"]
    assert "WITHDRAWN" in note, (
        "the withdrawal is in the feed and not on the page: {}".format(note))
    assert "worth less than nothing" in note, (
        "the page announces a withdrawal without the words it withdrew, so a reader cannot tell "
        "what stopped being claimed")
    assert "withdrawn, not reversed" in note, (
        "the page lets a reader take the withdrawal for the opposite claim")


# ── whose customers the method has priced ─────────────────────────────────────────────────────
#
# THE DEFECT (2026-08-30). `#arms-decisions` said how MANY decisions the reading rests on and
# named the accounts, and never said the thing a reader needs: that every one of them is an
# account the company was FOUNDED with, and that not one of the 158 it won or drew has ever had
# a renewal reach the arm. The mission's claim is that the value comes from inference over the
# customers the method FINDS, so "the method has never priced a customer the company won" is a
# fact about the enterprise value claim and belongs on the surface, not in an observability file.

def test_the_verdict_on_whose_customers_the_arm_reached_reaches_the_reader(live):
    """Fires on: dropping the paragraph from the door, or from the feed that fills it.

    KEYED TO THE VERDICT THE FEED STATES, NOT TO ONE OF THEM (2026-08-31). This test used to
    assert the STRUCTURAL verdict -- "the method has NEVER priced a customer the company won",
    with its "GATE, not a book size" clause -- through the live page. That was true of every run
    up to 2026-08-30 and it stopped being true the moment the standard-variable product shipped:
    the 2026-08-31 run priced 58 accounts the company found rather than started with, and this
    control went red for the single reason that the thing it described had been fixed. A control
    that reds when the world improves is keyed to today's answer, so it now checks that WHICHEVER
    verdict the feed states is the one the reader gets, and the branch the live run is not in is
    driven from a constructed feed below.
    """
    who = (_live_feed()["decisions"] or {}).get("who_the_method_has_priced") or {}
    assert who.get("available") is True, (
        "the live feed carries no verdict on whose customers the arm reached, so the paragraph "
        "below cannot be rendered: {}".format(who))
    # The door runs every string through `prose()`, which turns ` -- ` into an em dash before the
    # reader sees it. Comparing the raw feed string against the rendered one without undoing that
    # is how a correct page gets reported red.
    rendered = _text(live["arms-decisions"]).replace(" — ", " -- ")
    assert who["sentence"] in rendered, "the verdict reached the feed and not the reader"
    # The clause that only the STRUCTURAL verdict earns, asserted in both directions so neither
    # branch can be rendered as the other.
    if who["verdict"] == "structural":
        assert "GATE, not a book size" in rendered
    else:
        assert "GATE, not a book size" not in rendered, (
            "a run that HAS priced a won account was rendered with the structural gate clause, "
            "which tells the reader no book size would ever reach one: {}".format(rendered))


def test_MUTATION_a_run_that_priced_no_won_account_renders_the_other_verdict(live):
    """NULL RUNG on the RENDERED string, not just on the feed. A door that prints one sentence
    whatever the feed says is a constant wearing a measurement's clothes -- and this panel is the
    one whose whole purpose is to be able to return the unflattering answer.

    THE BRANCH DRIVEN HERE IS THE ONE THE LIVE RUN IS NOT IN, and which that is flipped on
    2026-08-31. Until then the live page was structural and this rung constructed `reached`; the
    standard-variable product made `reached` the live state, so this now constructs the structural
    verdict. Both branches stay reachable either way, which is the property.
    """
    feed = copy.deepcopy(_live_feed())
    who = feed["decisions"]["who_the_method_has_priced"]
    who["verdict"] = "structural"
    who["won_or_drawn_accounts_priced"] = 0
    who["sentence"] = ("The method has NEVER PRICED A CUSTOMER THE COMPANY WON. Every account it "
                       "priced was in the opening roster, and the reason is the product GATE, not "
                       "a book size: there is no book size at which the first one is priced.")
    rendered = _text(_render(feed)["arms-decisions"])
    assert "GATE, not a book size" in rendered
    assert "NEVER PRICED A CUSTOMER THE COMPANY WON" in rendered


def test_MUTATION_a_feed_with_no_verdict_renders_no_claim_about_it():
    """FAIL-CLOSED. An artefact that cannot say whose customers the arm reached must leave the
    reader with nothing there rather than the last run's sentence or a guessed one.
    """
    feed = copy.deepcopy(_live_feed())
    feed["decisions"]["who_the_method_has_priced"] = {"available": False, "reason": "no funnel"}
    rendered = _text(_render(feed)["arms-decisions"])
    assert "GATE, not a book size" not in rendered
    assert "never priced a customer" not in rendered.lower()
    # The panel still renders its other content, so this is an absence and not a blank page.
    assert "renewals" in rendered


def test_the_gate_claim_carries_the_strength_of_its_own_premise(live):
    """Fires on: dropping `premise_basis` from the door, or from the feed that fills it.

    "There is no book size at which the first one is priced" asks for a curriculum change. Whether
    its premise was MEASURED on the run's own roster or argued from the code path is the reader's
    to weigh -- and today's artefact predates the measurement, so the page must say so rather
    than let the strongest wording ride on the weakest evidence.
    """
    who = (_live_feed()["decisions"] or {}).get("who_the_method_has_priced") or {}
    assert who.get("premise_basis"), (
        "the live feed states the gate claim with no basis beside it: {}".format(who))
    rendered = _text(live["arms-decisions"]).replace(" — ", " -- ")
    assert who["premise_basis"] in rendered, "the basis reached the feed and not the reader"


def test_MUTATION_a_page_whose_feed_states_no_basis_prints_no_basis_clause():
    """FAIL-CLOSED. A door that prints "Basis:" whatever the feed says would attach the last
    run's strength to this run's claim -- and this panel's whole purpose is to be readable about
    how much it knows."""
    feed = copy.deepcopy(_live_feed())
    feed["decisions"]["who_the_method_has_priced"].pop("premise_basis", None)
    rendered = _text(_render(feed)["arms-decisions"])
    assert "Basis:" not in rendered
    # The verdict itself still renders, so this is an absence and not a blanked panel. Keyed to
    # whatever verdict the feed states -- see the rename above for why naming one went stale.
    assert feed["decisions"]["who_the_method_has_priced"]["sentence"] in rendered.replace(
        " — ", " -- ")


# ── the belief AUC, and the interval it went out without ─────────────────────────────────────
#
# THE DEFECT THESE SERVE. For four days `#arms-decisions` rendered "The company's own belief about
# who will leave scored 0.130 on the usual rank measure" followed by a CONSTANT sentence reading
# any value below 0.50 as worse than a coin flip. Three things were wrong on the screen, not in
# the feed: no interval (a random signal scores 0.24 to 0.76 on ten departures, so the same page
# had called 0.4653 — two-sided p 0.80 — the same finding); the wrong subject (`believed_p_retain`
# is the retention the arm expected AT THE PRICE IT CHOSE, not a forecast of who would leave); and
# a corroboration claim between two results that share a cause.

def test_the_belief_figure_never_reaches_the_reader_without_its_interval(live):
    """FAIL-CLOSED ON THE BOUND. An AUC on ten departures with no null beside it is the figure
    this whole repair is about; if the number renders and the interval does not, the page is back
    where it started.

    Fires on: dropping `auc_reading` from the render, or composing a reading that omits the null.
    """
    feed = _live_feed()
    auc = feed["decisions"].get("discrimination_auc")
    if auc is None:
        pytest.skip("this run published no belief AUC")
    rendered = live["arms-decisions"]
    assert "{:.3f}".format(auc) in rendered, "the belief figure does not reach the reader"
    bound = feed["decisions"]["auc_attribution"]["null_bound"]
    assert bound["available"], "the live feed carries no null for the figure it publishes"
    for edge in ("null_95_low", "null_95_high"):
        assert "{:.2f}".format(bound[edge]) in rendered, (
            "the belief figure is on the page without the range a signal carrying no information "
            "reaches on {} departures".format(bound["left"]))
    assert "{} departures".format(bound["left"]) in rendered, (
        "the page states a rank statistic without the sample it is computed over")


def test_the_page_says_WHAT_THE_BELIEF_IS_A_BELIEF_ABOUT(live):
    """The subject, corrected on the screen and not only in the feed.

    Fires on: restoring "the company's own belief about who will leave" — which is a different and
    much larger claim, and is contradicted by the same company's estimate scoring 0.534 over 708
    renewals on 2026-08-30.
    """
    rendered = live["arms-decisions"]
    assert "survive the price it chose" in rendered
    assert "own belief about who will leave" not in rendered


def test_the_reader_is_told_the_arm_produced_the_departures_it_is_graded_on(live):
    """THE FINDING, on the page. Five of the ten accounts the arm priced left under the value arm
    and did not leave under the control, so half the positive class is the arm's own doing.

    Fires on: publishing the AUC with its interval and without its endogeneity — which would be an
    honest-looking number answering a question nobody asked.
    """
    rendered = live["arms-decisions"]
    caused = _live_feed()["decisions"]["auc_attribution"][
        "priced_accounts_the_arm_itself_drove_out"]
    assert caused, "the live feed names no account the arm drove out -- nothing to render"
    assert "did NOT leave under the control" in rendered
    for account in caused:
        assert account in rendered, "{} is missing from the rendered cause".format(account)


def test_a_figure_INSIDE_its_null_renders_as_UNRESOLVED_on_the_page():
    """THE PASS BRANCH, driven through the door because the live run is in the other one.

    A page that can only ever print "backwards" is a constant verdict wearing a gate's clothes.
    This drives the door with the 2026-08-27 run's own figure — 0.4653 on 16 retained and 9
    departed, two-sided p 0.80 — which the superseded reading called worse than a coin flip.

    Fires on: re-pinning the rendered reading to `auc < 0.5`.
    """
    feed = copy.deepcopy(_live_feed())
    dec = feed["decisions"]
    dec["discrimination_auc"] = 0.4652777777777778
    dec["auc_attribution"]["null_bound"].update(
        {"available": True, "retained": 16, "left": 9, "null_95_low": 0.264,
         "null_95_high": 0.736, "p_two_sided": 0.80283, "inside_the_null": True})
    dec["auc_reading"] = (
        "Measured on 9 departures and 16 retentions. A signal carrying no information at all "
        "scores between 0.26 and 0.74 on a population this size. The observed value is INSIDE "
        "that interval, so this run does not distinguish the belief from a coin flip in either "
        "direction.")
    rendered = _render(feed)["arms-decisions"]
    assert "0.465" in rendered
    assert "INSIDE that interval" in rendered
    assert "worse than a coin flip" not in rendered


def test_the_reader_is_told_WHICH_departures_or_why_they_are_not_named(live):
    """A rank statistic on ten departures that does not say which ten is a number nobody can
    check. The live run's artefact predates the field that carries them, so the page must print
    the ABSENCE -- not a blank, and not ten of them out of twenty.

    Fires on: rendering nothing when `the_departures.available` is false.
    """
    rendered = live["arms-decisions"]
    departures = _live_feed()["decisions"]["auc_attribution"]["the_departures"]
    if departures["available"]:
        assert "{} departures it is computed over".format(departures["count"]) in rendered
        for row in departures["departures"]:
            assert row["account"] in rendered
    else:
        assert "Which departures: not listed" in rendered
        assert "ships with the next A/B run" in rendered


def test_the_departures_reach_the_reader_by_name_once_a_run_carries_them():
    """THE PASS BRANCH, through the door's own JavaScript. The absent branch is what the live feed
    exercises, so without this the render that finally names them would ship unseen."""
    feed = copy.deepcopy(_live_feed())
    feed["decisions"]["auc_attribution"]["the_departures"] = {
        "available": True, "count": 2, "agrees_with_auc_population": True,
        "departures": [
            {"account": "C6", "term_start": "2017-04-01", "believed_p_retain": 0.62,
             "chosen_margin_gbp_per_mwh": 60.0},
            {"account": "C9", "term_start": "2019-07-01", "believed_p_retain": 0.95,
             "chosen_margin_gbp_per_mwh": 60.0},
        ]}
    rendered = _render(feed)["arms-decisions"]
    assert "2 departures it is computed over" in rendered
    assert "C6 (2017-04-01)" in rendered and "C9 (2019-07-01)" in rendered
    assert "not listed" not in rendered


def _feed_whose_current_world_block_speaks() -> dict:
    """A feed the producer composes a current-world CLAUSE for, built from real runs on disk.

    ITS SUBJECT IS A CONSTRUCTED FEED, NOT THE LIVE ONE (2026-09-09), and for the reason this
    file already records one directory down: a control whose subject is a state the live publish
    happens to be in stops existing the day the publish moves, and gets quietly dropped with it.
    `_current_world_clause` composes nothing at all unless the current-world block is the LATER of
    the two runs the page carries. On 2026-09-09 the 2026-09-08 21:01Z re-take was promoted onto
    the canonical name `THREE_ARM_PATH` reads -- later than the 00:19Z run on
    `CURRENT_WORLD_THREE_ARM_PATH` -- so the live feed's clause is empty by design and the two
    mutation rungs below had no sentence to mutate.

    THE PAIRING IS NAMED HERE AND THE PROSE IS STILL THE PRODUCER'S. The runs are read off disk
    and handed to the real `build`, so every sentence these rungs mutate is composed by the
    module under test and never authored in this file -- the distinction "a mutation-proven branch
    that never met the producer's real prose" was written for. What this helper fixes is only
    WHICH two runs are paired, so that the ordering the clause needs is a property of the fixture
    rather than of today's publish.

    THE LIVE FEED'S OWN STATE IS STILL CONTROLLED, in
    `test_the_figure_from_the_world_that_is_live_reaches_the_reader_and_never_as_resolved`, which
    asserts all three of its states -- unavailable, available-and-later, available-and-not-later --
    against the rendered page. This helper is for the render, that rung is for the lift.
    """
    from tools import generate_value_arms_data as gvad

    # THE 2026-08-31 RUN, PINNED BY ITS DATED NAME because what is wanted from it is its STAMP: it
    # predates every live-world re-take, which is the only property that makes the current-world
    # block the later of the two. Naming `gvad.THREE_ARM_PATH` would be naming whichever run was
    # last PROMOTED onto the canonical file, and that is exactly the thing this helper must not
    # depend on -- on 2026-09-09 that path holds the 21:01Z re-take and would invert the fixture.
    earlier = SITE.parent / "docs" / "observability" / "value_cycle_ab_s1_three_arm_20260831.json"
    if not earlier.is_file():
        pytest.fail("{} is missing -- this fixture's subject is UNAVAILABLE, and an unavailable "
                    "check is a FAILED check (R15)".format(earlier))
    # BY KEYWORD, and that is this landing's repair rather than tidying. These were six POSITIONAL
    # arguments, the third of which was the run artefact `build` stopped reading when the
    # published-supplier check moved onto `dashboard.json`. Removing that parameter shifted every
    # argument after it one place left: the current-world run arrived as the current-world FLOOR
    # and the block reported "no re-run of the arms in the current world was readable" -- so the
    # fixture below failed with a message about the committed runs no longer pairing, which is a
    # sentence about the artefacts and was a sentence about the call. Keywords make the next
    # signature move a TypeError naming the parameter instead.
    # THE CURRENT-WORLD PAIR IS PINNED BY ITS DATED NAMES TOO (2026-10-03), for the reason
    # `earlier` is. The mirror rung needs the two legs to carry DIFFERENT verdicts, or trading them
    # is a no-op and its poison round cannot fire. On the 20261002c pair both legs clear their bar,
    # so reading `CURRENT_WORLD_*_PATH` made the rung's subject today's publish. The 1002b pair is
    # the one where the advantage resolves and the selection leg withholds.
    obs = SITE.parent / "docs" / "observability"
    current_path = obs / "value_cycle_ab_s1_three_arm_20261002b.json"
    current_floor_path = obs / "value_cycle_ab_s1_noise_floor_20261002b.json"
    for pinned in (current_path, current_floor_path):
        if not pinned.is_file():
            pytest.fail("{} is missing -- this fixture's subject is UNAVAILABLE, and an "
                        "unavailable check is a FAILED check (R15)".format(pinned))
    # STAMPED ONTO THE LIVE WORLD (2026-10-04), the way `_feed_whose_selection_leg_has_no_sign`
    # is: the QEP refit moved the world to `cdba75ebb9197b33`, whose pair publishes no bound at all,
    # so it has no resolved leg to trade. The world is incidental to the mirror; the verdicts are not.
    from simulation.departure_level_anchor import world_level_identity
    live_world = {"digest": world_level_identity()["digest"], "unavailable_because": None}
    current = dict(json.loads(current_path.read_text(encoding="utf-8")), world_identity=live_world)
    # PUBLISHED FROM THE RUN'S OWN COMMIT, so the code check admits it. Whether HEAD's code still
    # matches the run is a fact about today's tree, controlled in tests/tools; these rungs need a
    # spoken clause whatever HEAD is.
    feed = gvad.build(
        json.loads(earlier.read_text(encoding="utf-8")),
        json.loads(gvad.NOISE_FLOOR_PATH.read_text(encoding="utf-8")),
        current_three_arm=current,
        current_floor=dict(json.loads(current_floor_path.read_text(encoding="utf-8")),
                           world_identity=live_world),
        publishing_head=(current.get("producing_commit") or {}).get("commit"))
    cw = feed.get("current_world") or {}
    if (not cw.get("available") or cw.get("is_the_later_run") is False
            or cw.get("is_heads_code") is False):
        pytest.fail(
            "the committed runs no longer pair into a spoken current-world block ({}), so the "
            "rungs below would pass by having nothing to mutate".format(
                cw.get("why_not") or cw.get("why_the_headline_omits_it")))
    return feed


_SIGNLESS_FEED: dict = {}


def _feed_whose_selection_leg_has_no_sign() -> dict:
    """A feed whose current-world selection leg's re-draws straddle zero, built by the real `build`.

    WHY NOT THE LIVE FEED (2026-10-01). The PB4 refit moved the live world to `cf823b185f8ca51c`,
    where all three selection re-draws are negative, so the published leg states a sign and the
    no-sign branch -- `no_sign`, `what_would_settle_the_sign` -- has no subject there. The pair the
    page read until then (the 09-08 run and the 09-09b floor) straddles zero; both are stamped onto
    the live world so the world guard is not what the rungs meet.
    """
    if _SIGNLESS_FEED:
        return copy.deepcopy(_SIGNLESS_FEED)
    from simulation.departure_level_anchor import world_level_identity
    from tools import generate_value_arms_data as gvad

    live = world_level_identity()["digest"]
    obs = SITE.parent / "docs" / "observability"

    def _stamped(name: str) -> dict:
        path = obs / name
        if not path.is_file():
            pytest.fail("{} is missing -- this fixture's subject is UNAVAILABLE (R15)".format(path))
        out = json.loads(path.read_text(encoding="utf-8"))
        out["world_identity"] = {"digest": live, "unavailable_because": None}
        return out

    feed = gvad.build(
        json.loads(gvad.THREE_ARM_PATH.read_text(encoding="utf-8")),
        json.loads(gvad.NOISE_FLOOR_PATH.read_text(encoding="utf-8")),
        current_three_arm=_stamped("value_cycle_ab_s1_three_arm_20260908.json"),
        current_floor=_stamped("value_cycle_ab_s1_noise_floor_20260909b.json"))
    leg = (feed.get("current_world") or {}).get("selection_leg") or {}
    if (leg.get("verdict_stability") or {}).get("sign_determined") is not False:
        pytest.fail("the pinned pair's selection leg no longer straddles zero, so every rung on "
                    "this fixture has no subject")
    _SIGNLESS_FEED.update(feed)
    return copy.deepcopy(feed)


def _row(bucket: dict) -> str:
    """One believed-retention band as a reader reads across it, in `_text`'s collapsed form.

    ROUNDED THE DOOR'S WAY AND NOT PYTHON'S (2026-09-09). The door renders these with
    `Math.round`, which is half-UP; Python's `round` is half-to-EVEN. No band had ever landed on a
    half until the 09-08b run put 0.625 in the first one, and then this helper expected "62%" of a
    page rendering "63%" -- a red that named the table as missing when the table was there and
    correct. Every cell a rung predicts for a door has to be rounded the way the door rounds it.
    """
    def half_up(rate):
        return int(decimal.Decimal(rate * 100).quantize(
            decimal.Decimal("1"), rounding=decimal.ROUND_HALF_UP))

    return "{:.1f}–{:.1f} {} {}% {}%".format(
        bucket["believed_from"], bucket["believed_to"], bucket["n"],
        half_up(bucket["realised_retention_rate"]),
        half_up(bucket["realised_retention_rate_under_a_flipped_label"]))


def test_the_reversal_reaches_the_reader_as_a_TABLE_and_not_an_adjective(live):
    """The page calls this belief BACKWARDS. Until 2026-08-30 the reader's only evidence for that
    was the scalar it describes, because the departures cannot be named on this run's artefact.
    The believed-versus-realised bands were in the artefact all along.

    Fires on: rendering the reading without the bucket rows, or rendering rows without their
    realised rates.
    """
    table = _live_feed()["decisions"]["auc_attribution"]["by_believed_bucket"]
    if not table["available"]:
        assert "What the reversal looks like: not shown" in _text(live["arms-decisions"])
        return
    rendered = _text(live["arms-decisions"])
    assert "What the reversal looks like." in rendered
    for bucket in table["buckets"]:
        # THE WHOLE ROW, not its cells. Two of these bands realise 0% and two flip to 100%, so a
        # per-cell substring assertion passes on "0%" the moment "100%" is anywhere on the page --
        # it would go green against a table with every row in the wrong place.
        assert _row(bucket) in rendered, (
            "the band {:.1f}-{:.1f} is not rendered as a row a reader can read across".format(
                bucket["believed_from"], bucket["believed_to"]))


def test_the_flipped_column_is_on_the_page_beside_the_real_one(live):
    """WITHOUT IT THIS TABLE ARGUES FOR THE SIGN ERROR THE PARAGRAPH BELOW REFUTES.

    Flipped, these bands read monotone the right way and look better than any belief on this page.
    A reader shown only the real column has been handed the case FOR an inverted label, three
    inches above the paragraph that refutes it.

    Fires on: rendering the table without the flipped rates, or without saying which leg settles
    the sign.
    """
    table = _live_feed()["decisions"]["auc_attribution"]["by_believed_bucket"]
    if not table["available"]:
        pytest.skip("this run publishes no bucket table")
    rendered = _text(live["arms-decisions"])
    assert "If the labels were flipped" in rendered
    for bucket in table["buckets"]:
        assert _row(bucket) in rendered, (
            "a band is on the page without the flipped rate beside it")
    assert "settled on the LEVEL beside it and not here" in rendered


def test_a_withheld_bucket_table_prints_its_absence_rather_than_nothing():
    """THE OTHER BRANCH, THROUGH THE DOOR'S OWN JAVASCRIPT. The live feed publishes the table, so
    the refusal path -- a run whose bands do not reconcile with the rank statistic's population --
    would otherwise ship unrendered and unseen.

    Fires on: rendering "" when `available` is false.
    """
    feed = copy.deepcopy(_live_feed())
    feed["decisions"]["auc_attribution"]["by_believed_bucket"] = {
        "available": False,
        "reason": "the buckets count 14 decisions and the rank statistic's population counts 20."}
    rendered = _text(_render(feed)["arms-decisions"])
    assert "What the reversal looks like: not shown" in rendered
    assert "the buckets count 14 decisions" in rendered


def test_the_reader_is_told_the_backwards_figure_is_not_a_sign_error(live):
    """THE FIRST THING A COMPETENT READER SUSPECTS, answered where they meet the figure.

    The page tells a reader this belief ranked customers BACKWARDS. An estimator strongly wrong in
    a consistent direction is the classic signature of a comparison taken against the wrong side
    of the outcome label, and until 2026-08-30 the page gave a reader no way at all to tell the
    finding apart from a bug in our own code -- the answer existed, in the feed, and stopped at
    the JSON.

    Fires on: rendering the AUC and its reading without the attribution paragraphs.
    """
    rendered = live["arms-decisions"]
    check = _live_feed()["decisions"]["auc_attribution"]["polarity_check"]
    if not check["available"]:
        pytest.skip("this run's history carries no believed/realised pair to check")
    assert "Is it a sign error?" in _text(rendered)
    assert ("No." if check["refuted"] else "NOT ESTABLISHED.") in _text(rendered)
    assert "invariant under the flip" in _text(rendered), (
        "the caveat that the subject run cannot vote on its own polarity is not on the page")


def test_an_unrefuted_polarity_branch_never_renders_as_settled():
    """THE OTHER BRANCH, THROUGH THE DOOR'S OWN JAVASCRIPT. `refuted: False` is the verdict this
    page would need to print if a future run's history stopped closing the branch, and the live
    feed will never exercise it. A page that says "No." whatever the field holds is decorating.

    Fires on: hard-coding the "No." answer instead of composing it from `refuted`.
    """
    feed = copy.deepcopy(_live_feed())
    check = feed["decisions"]["auc_attribution"]["polarity_check"]
    check["refuted"] = False
    check["reason"] = "2 of 4 runs that can discriminate sit CLOSER to the flipped label."
    rendered = _text(_render(feed)["arms-decisions"])
    assert "NOT ESTABLISHED." in rendered
    assert "sit CLOSER to the flipped label" in rendered


def test_the_oracle_ceiling_reaches_the_reader_as_a_number_not_a_verdict(live):
    """"The population is not unrankable" is an assertion; 0.762 against a 0.5 null is evidence.
    The branch-closing FIGURE must be on the page, not just the conclusion it licenses.

    Fires on: rendering the "this book ranks" sentence without the ceiling it rests on.
    """
    rendered = _text(live["arms-decisions"])
    grade = _live_feed()["decisions"]["auc_attribution"]["independent_grade"]
    assert "Is the population simply unrankable?" in rendered
    assert "{:.3f}".format(grade["oracle_ceiling_auc"]) in rendered, (
        "the oracle ceiling that closes the instrument-defect branch is not on the page")
    assert str(grade["renewals"]) in rendered


# ── which of the two concordances a reader meets first ────────────────────────────────────────
#
# THE DEFECT (2026-09-23, Lane 0). This block led with `method_skill.concordance` — 0.482 on 54
# decisions — under the caption "Does the method work?", while the survivorship split further down
# the same block established that every decision that figure could NOT score is a renewal the world
# recorded as a departure and that not one scored decision is. So the number a reader met first
# answers "given the household stayed, did the price rank the joint value?" against a caption
# asking the unconditional question, and the split's own text says a larger book does not fix it.
# The estimand that DOES answer the caption was in the payload one key away, scored on 85
# decisions, and reads BELOW chance. Publishing the flattering cut as the headline is this
# project's named recurring failure: one concept, two populations, the split chosen before the
# definition.
#
# DRIVEN THROUGH THE REAL PRODUCER, never through a dict this file wrote. `_skill_reading_order`
# composes the rows and their sentences; a synthetic order authored here would prove the door can
# render a list and would say nothing about what the page publishes. Same discipline as
# `_consequence_feed` below.


def _reading_order_feed():
    """The live feed with its reading order composed by the REAL producer, from its own blocks.

    The PUBLISHED feed predates the ordering, so the live rung exercises the door's fallback and
    the ordered branch would ship unseen — a render nobody has looked at, waiting for the first
    regeneration. This closes that gap the only honest way: the producer builds the order from the
    published block's own survivorship split and estimand, and the door renders what it built.
    """
    from tools import generate_value_arms_data as gvad

    feed = copy.deepcopy(_live_feed())
    msk = feed["method_skill"]
    msk["reading_order"] = gvad._skill_reading_order(
        msk, msk.get("survivorship"), msk.get("fixed_horizon"))
    return feed, msk["reading_order"]


def test_the_reader_meets_the_UNCONDITIONED_cut_before_the_survivor_cut():
    """THE ORDERING, IN THE RENDERED DOM, and keyed to the conditioning rather than to a key name.

    Fires on: the page choosing its own paragraph order again; the survivor cut being restored to
    the head of the list; either figure losing the population it is scored over.
    """
    feed, order = _reading_order_feed()
    if not order.get("available") or len(order.get("readings") or []) < 2:
        pytest.fail("the producer composed no ordering from the published block ({}), so this "
                    "control is measuring an absence".format(order.get("reason")))
    lead, second = order["readings"][0], order["readings"][1]
    assert lead["conditioned_on_survival"] is False, (
        "the producer leads with a survivor-conditioned reading, which is the defect itself")

    rendered = _text(_render(feed)["arms-method"])
    first_at = rendered.find("{:.3f}".format(lead["concordance"]))
    second_at = rendered.find("{:.3f}".format(second["concordance"]))
    assert first_at >= 0 and second_at >= 0, (
        "one of the two concordances does not reach the reader at all")
    assert first_at < second_at, (
        "the survivor-conditioned figure reaches the reader before the unconditioned estimand")

    # AND EACH NAMES ITS OWN POPULATION WHERE A READER SEES IT, which is the half that makes the
    # ordering readable: two numbers in order, over populations a reader cannot name, is the same
    # defect rearranged.
    assert _door_prose(lead["sentence"])[:120] in rendered
    assert _door_prose(second["sentence"])[:120] in rendered
    assert "conditional on survival" in rendered, (
        "the survivor cut reaches the reader without the conditioning its own split records")
    assert _door_prose(order["not_combined"])[:80] in rendered, (
        "the page publishes two populations and says nothing about differencing them")


def test_the_estimands_verdict_reaches_the_reader_once_and_not_twice():
    """ONE SENTENCE, ONE HOME. Fires on the bridge printing a verdict the lead already carried.

    `readingOrder` renders the estimand's "we cannot tell" beside its own figure, so
    `fixedHorizonBlock` must stop rendering it — the same duplication being repaired in this
    producer's `headline` in the same change, arriving through the other door. The page gates on
    the FEED's flag, so the day the lead stops carrying the sentence the bridge renders it again
    with nobody editing the page.
    """
    feed, order = _reading_order_feed()
    verdict = ((feed["method_skill"].get("fixed_horizon") or {})
               .get("reading_of_the_estimand") or {}).get("sentence")
    if not verdict or not order["readings"][0].get("verdict_key"):
        pytest.skip("the estimand clears its null on this run, so there is no verdict to double")

    rendered = _text(_render(feed)["arms-method"])
    needle = _door_prose(verdict)[:90]
    assert rendered.count(needle) == 1, (
        "the estimand's verdict reaches the reader {} times in one block".format(
            rendered.count(needle)))

    # THE TEETH: the bridge must still print it when the lead does NOT. A page that simply dropped
    # the sentence would pass the count above and publish a figure with no verdict at all.
    feed["method_skill"]["reading_order"]["the_estimand_verdict_is_in_the_lead"] = False
    feed["method_skill"]["reading_order"]["readings"][0]["verdict_key"] = None
    assert needle in _text(_render(feed)["arms-method"]), (
        "with the lead carrying no verdict the bridge does not print one either, so the estimand "
        "reaches the reader unqualified")


def test_a_feed_with_no_reading_order_still_renders_its_figure_with_its_interval():
    """THE FALLBACK, WHICH IS NOT DECORATION. Fires on the ordered branch taking the block over.

    Feeds generated before the ordering existed carry one concordance and no list. A page that
    rendered nothing for them would drop the method figure entirely on every published copy until
    the next regeneration, which is a blank where a bound number belongs.
    """
    feed = copy.deepcopy(_live_feed())
    feed["method_skill"].pop("reading_order", None)
    rendered = _text(_render(feed)["arms-method"])
    msk = feed["method_skill"]
    assert "{:.3f}".format(msk["concordance"]) in rendered
    assert "{:.3f}".format(msk["null_95_low"]) in rendered, (
        "the fallback renders the figure without the range a random signal produces")
    assert "{} decisions on {} accounts".format(
        msk["decisions_scored"], msk["accounts"]) in rendered


# ── the 20 → 6 funnel, and the code that drew the book it was measured on ─────────────────────


def test_the_drop_out_funnel_reaches_the_reader_broken_out_by_class(live):
    """The answer this page computed for two stretches and never published.

    A reader met "20 decisions priced" and a concordance interval scored on 6 a few hundred
    pixels apart, with nothing between them. The gap is the whole question of whether the sample
    can be widened, and the classes are the answer: a join failure is ours to fix, a coverage gap
    is data we owe, an eligibility drop is not available at any book size.

    Fires on: rendering the totals without the class split, which is the reading that makes the
    14 look like plumbing.
    """
    rendered = _text(live["arms-method"])
    drop = _live_feed()["method_skill"]["drop_out"]
    assert drop["available"] is True, (
        "the live feed withholds the funnel, so this control is measuring an absence -- fix the "
        "promoted artefact, not this test")
    assert "The arm priced {} decisions and this figure rests on {}".format(
        drop["priced_decisions"], drop["decisions_scored"]) in rendered
    for row in drop["by_reason"]:
        assert str(row["count"]) in rendered
    assert "no — no outcome exists" in rendered
    assert "yes — an input we owe" in rendered


def test_the_reader_is_told_the_sample_cannot_be_widened_by_our_own_code(live):
    """THE CONSEQUENCE, which is the durable half of the whole block.

    The classification does not depend on the population, so it survives the provenance problem
    that withholds the counts. What it says is that the concordance interval three lines above is
    not a number that gets better by trying harder here -- and a reader who takes it for one has
    read the page backwards.

    Fires on: publishing the funnel without its consequence.
    """
    rendered = _text(live["arms-method"])
    assert "cannot be widened by fixing our own code" in rendered
    assert "ZERO are a join we failed to make" in rendered


def _consequence_feed(by_class, survivorship):
    """A feed whose amber consequence line was composed by the REAL producer, end to end.

    The sentence is never written here. `generate_value_arms_data._widening_consequence` is what
    the feed carries, so driving the door through it is the only version of this control that can
    tell "the page reads the producer" from "the page prints a string a test handed it".
    """
    from tools.generate_value_arms_data import _widening_consequence

    feed = copy.deepcopy(_live_feed())
    drop = feed["method_skill"]["drop_out"]
    drop["by_class"] = dict(by_class)
    drop["consequence"] = _widening_consequence(by_class, survivorship)
    return _text(_render(feed)["arms-method"])


_ALL_ELIGIBILITY_CLASSES = {"join": 0, "coverage": 4, "eligibility": 10}


def test_the_page_stops_telling_the_reader_a_bigger_book_moves_the_interval(live):
    """THE DEFECT (2026-09-08, Lane 0), on the surface a reader meets it on.

    In amber, directly above the concordance interval, this page closed with "The interval above
    is what this book can earn, and only a larger settled book moves it." The class counts do not
    establish that and never did — measured, the eligibility class IS the churn class, so a
    bigger book adds decisions and drops the same share of them. A reader who took the amber line
    at its word would go and buy book depth to fix a selection in the estimand.

    Fires on: restoring the promise; on a remedy composed from the class counts alone.
    """
    rendered = _consequence_feed(_ALL_ELIGIBILITY_CLASSES, None)
    assert "only a larger settled book moves it" not in rendered, (
        "the page is back to promising a bigger book fixes an interval nothing measured")
    assert "NOT ESTABLISHED by this run" in rendered
    # The measured half must still reach the reader, or the fix threw away a real finding.
    assert "cannot be widened by fixing our own code" in rendered


def test_the_amber_line_says_a_bigger_book_does_NOT_help_when_the_split_measured_it(live):
    """THE OTHER SIDE, driven — so the refusal above is a reading and not a constant.

    The day a run carries the survivorship split, this line must stop saying "not established"
    and state the measured answer. Both states are driven here because whichever one the
    published feed is in, the other is unreachable locally, and a page that rendered one
    sentence for both could not tell a reader which of them anyone can act on.
    """
    conditioned = {"available": True, "decisions_dropped_for_no_settled_row": 40,
                   "of_those_not_attributable_to_a_departure": 0,
                   "the_concordance_is_conditioned_on_survival": True}
    rendered = _consequence_feed(_ALL_ELIGIBILITY_CLASSES, conditioned)
    assert "does NOT move it" in rendered
    assert "40 of those are renewals the world recorded as departures" in rendered
    assert "NOT ESTABLISHED" not in rendered
    # ...and the two states are DIFFERENT sentences, not one wording covering both.
    assert rendered != _consequence_feed(_ALL_ELIGIBILITY_CLASSES, None)


def test_MUTATION_a_run_with_a_join_failure_is_told_the_gap_is_OURS(live):
    """NULL RUNG. The sentence above must be a reading of the classes, not a constant.

    A join failure is a DEFECT and it is ours to fix here with no world change. A page that says
    "cannot be widened by fixing our own code" over a non-zero join count would be telling the
    reader to stop looking at the one class they should act on.

    Fires on: hard-coding either sentence; on a consequence composed from the total rather than
    from the class split.
    """
    # THE PRODUCER'S OWN COMPOSER, not a hand-written sentence. A fixture that typed the join
    # wording would prove only that the door renders a string it was handed.
    from tools.generate_value_arms_data import _widening_consequence

    feed = copy.deepcopy(_live_feed())
    drop = feed["method_skill"]["drop_out"]
    drop["by_class"] = {"join": 3, "coverage": 4, "eligibility": 10}
    drop["consequence"] = _widening_consequence(drop["by_class"])
    rendered = _text(_render(feed)["arms-method"])
    assert "3 are a join we failed to make" in rendered
    assert "cannot be widened by fixing our own code" not in rendered, (
        "a run WITH a join failure was told its sample cannot be widened -- the page is printing "
        "a constant, not the classes")


# ── WHO the funnel dropped, not only how many ────────────────────────────────────────────────
#
# THE DEFECT (2026-09-08, Lane 0). The funnel above published "only a larger settled book moves
# it" over a class that IS the churn class: every decision it drops for want of a settled row is
# a renewal where the household left. So the concordance three lines up answers "GIVEN the
# household stayed, did the price rank the joint value?" and a larger book drops the same share.
# `run_value_cycle_ab._survivorship` measured it and `_skill_survivorship` carried it to the
# feed; until this block landed, nothing under site/ read either, so the reader-facing half of
# that finding did not exist.


def _survivorship_feed(dropped_rows, scored_rows, churned):
    """A live feed whose survivorship block was composed by BOTH producers, end to end.

    Neither the counts nor the verdict are written here. `run_value_cycle_ab._survivorship` is
    what a run writes into its artefact and `generate_value_arms_data._skill_survivorship` is what
    the feed carries, so driving the door through both is the only version of this control that
    can tell "the page reads the run" from "the page prints a string a test handed it".
    """
    from tools.generate_value_arms_data import _skill_survivorship
    from tools.run_value_cycle_ab import _survivorship

    produced = _survivorship(dropped_rows, scored_rows, churned)
    feed = copy.deepcopy(_live_feed())
    feed["method_skill"]["survivorship"] = _skill_survivorship({"survivorship": produced})
    return produced, feed


#: One dropped decision per reason, so the reason filter inside `_survivorship` is REACHABLE. A
#: fixture holding only the `no_settled_row` drop makes `[row for row in dropped if reason == ...]`
#: an identity, and a mutation deleting the filter survives against it -- which is exactly what
#: happened on this block's first mutation battery.
_DROPPED = [
    {"reason": "the_priced_term_carried_no_settled_row", "account": "A1",
     "term_start": "2023-01-01"},
    {"reason": "the_priced_term_carried_no_settled_row", "account": "A2",
     "term_start": "2023-02-01"},
    {"reason": "no_published_counterfactual_rate_for_the_term", "account": "A3",
     "term_start": "2023-03-01"},
]
_SCORED = [{"account": "A4", "term_start": "2023-04-01"},
           {"account": "A5", "term_start": "2023-05-01"}]
#: Both `no_settled_row` accounts left; neither scored account did. The survivor-conditioned world.
_CHURNED_CONDITIONED = {("A1", "2023-01-01"), ("A2", "2023-02-01")}


def test_the_survivorship_split_CAN_reach_the_reader_at_all():
    """REACHABILITY FIRST, before anything asserts what the block says.

    The live feed is in the WITHHELD branch -- no run on disk carries the split -- so every
    control below it would pass against a door that rendered the refusal unconditionally and had
    no available branch at all. This drives the branch that will exist the day a run carries the
    measurement, and it is the one that must not be assumed.

    Fires on: a door that renders only the refusal; on a block wired into `msk.drop_out` rather
    than `msk.survivorship`, which would render nothing here.
    """
    produced, feed = _survivorship_feed(_DROPPED, _SCORED, _CHURNED_CONDITIONED)
    assert produced["available"] is True, "the fixture never reached the available branch"
    rendered = _text(_render(feed)["arms-method"])

    assert "Are those the decisions where the household left?" in rendered
    # Every count, including the one that would refute the verdict beside it.
    assert "2 dropped for want of a settled row" in rendered
    assert "2 of those, renewals the world recorded as a departure" in rendered
    assert "0 of those, NOT attributable to a departure" in rendered
    assert "0 SCORED decisions the world recorded as a departure" in rendered
    # And the reading, which is the half a reader carries away.
    assert "GIVEN the household stayed" in rendered
    assert "A LARGER BOOK DOES NOT FIX THIS" in rendered


def test_the_live_page_says_it_CANNOT_TELL_whether_the_figure_conditions_on_survival(live):
    """The branch the published feed is actually in, and it must be on the surface.

    "Not measured" is a result here and it is not the same claim as "it does not condition on
    survival". Every run on disk predates the split, so the feed withholds it -- and a page that
    withheld the ABSENCE too would leave the concordance reading as the unconditional question it
    is not.

    THE WORDS ARE NOT "WE CANNOT TELL", and that is load-bearing rather than a style choice.
    `test_a_reading_that_CLEARS_its_null_does_not_say_it` reserves that phrase for the verdict
    about the concordance and its null; this block's first draft borrowed it and turned that
    control red, correctly. Two unknowns sharing one sentence is exactly the failure the phrase's
    own control exists to prevent.

    Fires on: rendering the refusal into a footnote, or not at all; on inferring a split from an
    artefact that never measured one.
    """
    survivorship = (_live_feed()["method_skill"] or {}).get("survivorship")
    rendered = _text(live["arms-method"])

    # THE QUESTION IS ON THE PAGE IN ALL THREE STATES. Everything below only decides which
    # ANSWER is owed; a page that dropped the question when it had no answer would leave the
    # concordance above reading as the unconditional one.
    assert "Are those the decisions where the household left?" in rendered

    if survivorship and survivorship.get("available"):
        # THE BRANCH FLIPS THE DAY A RUN CARRIES THE SPLIT, and this control must not go red for
        # the reason it was built to want. Same subject, the other side of the partition.
        assert str(survivorship["decisions_dropped_for_no_settled_row"]) in rendered
        return

    assert "Not measured by this run" in rendered
    if survivorship:
        # The producer's withheld branch: the RUN predates the split, and that is not ours.
        assert "predates the survivorship split" in rendered
        return
    # NO KEY AT ALL -- the state the published feed is in, and the state that refused this
    # commit. `_skill_survivorship` did not exist when `value_arms.json` was last generated, so
    # `sv` is undefined in the door. A refusal reading "Not measured by this run." with nothing
    # after it is what this leg exists to prevent, and it is the branch a working tree holding a
    # REGENERATED feed cannot reach -- which is why the gate found it and no local run did.
    assert "own feed was generated before the survivorship split existed" in rendered
    assert "That one is OURS" in rendered, (
        "the absence a regenerated feed would fix is not named as ours to fix")
    # NO PAGE-WIDE ASSERTION THAT "we cannot tell" IS ABSENT, and the first draft of this control
    # had one. It is wrong: the live page says exactly that about the concordance and its null,
    # correctly. Scoping it to this block would only re-guard what the control named above
    # already catches -- which it demonstrably does, having gone red on the borrowed phrase.


def test_MUTATION_the_verdict_is_read_off_the_counts_across_the_WHOLE_partition():
    """One control over every side of the split, because a per-side leg cannot see a constant.

    `_survivorship_reading` has four outcomes and three of them contradict the finding this block
    publishes. A door printing the survivor-conditioned paragraph as text would pass any test
    written against today's answer, so the discriminator is that the four renders DIFFER and each
    carries its own consequence:

      * conditioned      -- the drops are all departures and no scored decision is
      * refuted          -- a SCORED decision is a departure, so the reading changes shape
      * residue          -- a drop is not attributable to a departure, which IS re-cuttable
      * nothing dropped  -- no drop for want of a settled row, so no conditioning to report

    Fires on: hard-coding the paragraph; on styling the verdict amber from the block's presence
    rather than from the run's own flag (the leg at the end -- and that mutation SURVIVED the
    stripped-text assertions, which is why `_render(raw=True)` exists).
    """
    def render(dropped, scored, churned):
        produced, feed = _survivorship_feed(dropped, scored, churned)
        return produced, _text(_render(feed)["arms-method"])

    conditioned, conditioned_text = render(_DROPPED, _SCORED, _CHURNED_CONDITIONED)
    # A scored decision the world recorded as a departure -- the refuting count.
    refuted, refuted_text = render(
        _DROPPED, _SCORED, _CHURNED_CONDITIONED | {("A4", "2023-04-01")})
    # A drop no departure explains -- the residue worth re-cutting the boundary for.
    residue, residue_text = render(_DROPPED, _SCORED, {("A1", "2023-01-01")})
    # And the rare side: nothing dropped for want of a settled row at all.
    empty, empty_text = render(_DROPPED[2:], _SCORED, _CHURNED_CONDITIONED)

    # THE PARTITION IS REACHED. A guard that refused every input would satisfy each leg below.
    assert conditioned["the_concordance_is_conditioned_on_survival"] is True
    assert refuted["the_concordance_is_conditioned_on_survival"] is False
    assert residue["the_concordance_is_conditioned_on_survival"] is False
    assert empty["decisions_dropped_for_no_settled_row"] == 0

    assert len({conditioned_text, refuted_text, residue_text, empty_text}) == 4, (
        "two sides of the split render the same words, so the page is printing a constant rather "
        "than reading the counts")
    assert "A LARGER BOOK DOES NOT FIX THIS" in conditioned_text
    for text in (refuted_text, residue_text, empty_text):
        assert "A LARGER BOOK DOES NOT FIX THIS" not in text, (
            "a run that does NOT condition on survival was told a larger book cannot help it")
    assert "refutes the survivorship reading" in refuted_text
    assert "worth re-cutting for" in residue_text
    assert "not conditioned on survival in this run" in empty_text

    # AND THE STYLING, which `_text` above is blind to. Amber says "this bounds the figure four
    # lines up"; muted says "footnote". A block styled amber on every input tells the reader every
    # run is survivor-conditioned, and this leg is here because that mutation SURVIVED the four
    # assertions above it.
    def verdict_style(dropped, scored, churned, phrase):
        _, feed = _survivorship_feed(dropped, scored, churned)
        raw = _render(feed, raw=True)["arms-method"]
        paragraphs = [chunk for chunk in raw.split("<p ") if phrase in chunk]
        assert len(paragraphs) == 1, (
            "the verdict paragraph carrying {!r} could not be isolated in the rendered "
            "markup".format(phrase))
        return paragraphs[0].split(">", 1)[0]

    assert "--amber" in verdict_style(
        _DROPPED, _SCORED, _CHURNED_CONDITIONED, "A LARGER BOOK DOES NOT FIX THIS"), (
        "the survivor-conditioned verdict is footnoted in muted, where it bounds the concordance")

    # THE TWO ABSENCES, DRIVEN RATHER THAN OBSERVED, and they are different states.
    #
    # A run predating the split is not ours to fix; a FEED predating the producer is. Both are
    # driven here because whichever one the published feed is in, the other is unreachable
    # locally -- and the second cost this work a refused commit: every local run held a
    # regenerated feed carrying the key, so only the gate's clean tree ever saw `sv` undefined.
    # A run that took the split but had no event log to join -- the producer's own refusal, with
    # its own `why_not`. Composed by both producers, like every fixture above.
    _, withheld = _survivorship_feed(_DROPPED, _SCORED, None)
    withheld_text = _text(_render(withheld)["arms-method"])
    assert "Not measured by this run" in withheld_text
    assert "predates the survivorship split" in withheld_text
    assert "no departure could be joined to a dropped decision" in withheld_text, (
        "the run's own reason for having no split did not reach the reader")

    no_key = copy.deepcopy(_live_feed())
    no_key["method_skill"].pop("survivorship", None)
    no_key_text = _text(_render(no_key)["arms-method"])
    assert "Are those the decisions where the household left?" in no_key_text, (
        "a feed predating the producer drops the question instead of leaving it open")
    assert "own feed was generated before the survivorship split existed" in no_key_text
    assert "That one is OURS" in no_key_text
    assert withheld_text != no_key_text, (
        "a run that predates the split and a FEED that predates the producer render the same "
        "words, so the page cannot tell the reader which absence is ours to fix")
    for dropped, scored, churned, phrase in (
            (_DROPPED, _SCORED, _CHURNED_CONDITIONED | {("A4", "2023-04-01")},
             "refutes the survivorship reading"),
            (_DROPPED, _SCORED, {("A1", "2023-01-01")}, "worth re-cutting for"),
            (_DROPPED[2:], _SCORED, _CHURNED_CONDITIONED,
             "not conditioned on survival in this run")):
        assert "--amber" not in verdict_style(dropped, scored, churned, phrase), (
            "a run that does NOT condition on survival is styled as though it does, so the "
            "page's amber comes from the block being present rather than from the run's flag")


def _book_counts(feed):
    """The settled-book counts, from whichever branch the live feed is currently in.

    THE LIVE BRANCH FLIPPED ON 2026-08-31. Until then every run predated the producing-commit
    stamp, so `book.available` was False and the counts sat in `unlabelled_counts` -- and three
    controls below popped that key off the live feed to build their fixtures. The 2026-08-31 run
    carries the stamp, so the key is gone and they raised `KeyError` for the single reason that
    the provenance gap they were written about had been closed. The counts are the same numbers
    in both branches; only their address moves.
    """
    book = feed["book"]
    return dict(book.get("unlabelled_counts") or
                {k: v for k, v in book.items()
                 if k not in ("available", "produced_by", "why_the_counts_are_withheld",
                              "unlabelled_counts")})


def _feed_with_an_unlabelled_book(feed):
    """The feed as it looks for a run whose draw code cannot be named -- the REFUSAL branch.

    Constructed rather than read, because the live run can name its code. A control for the
    withheld branch that can only be driven by a live artefact in that branch stops being a
    control the day the artefact improves, which is what happened here.
    """
    counts = _book_counts(feed)
    provenance = {"stated": False, "commit": None, "short": None,
                  "reason": "this artefact predates the producing-commit stamp.",
                  "counts_are_labelled_by_the_code_that_made_them": False}
    feed["book"] = {"available": False, "produced_by": provenance,
                    "why_the_counts_are_withheld": (
                        "These counts describe a population, and this run cannot name the code "
                        "that drew it. " + provenance["reason"]
                        + " A count published without the tree that made it reads as a fact "
                          "about the supplier when it may be a fact about code that has since "
                          "been replaced."),
                    "unlabelled_counts": counts}
    feed["producing_commit"] = provenance
    # THE SECOND ROUTE THE COUNT REACHES THE PAGE BY. `_decisions` withholds it on the same
    # provenance gate, and a fixture that strips only `book` leaves the decisions panel still
    # printing "The book is 164 settled accounts" -- which is the very sentence this branch
    # exists to suppress, arriving by the other door.
    feed["decisions"] = dict(feed.get("decisions") or {}, book_accounts_settled=None)
    return feed


def test_a_run_that_cannot_name_the_code_that_drew_its_book_shows_no_book_count(live):
    """The counts go on the page labelled by the code that made them, or they do not go on it.

    "167 settled billing accounts" reads to every reader as a fact about this supplier. On the
    run promoted 2026-08-30 it is a fact about a population the tree no longer draws, and the
    artefact cannot say otherwise because it predates the producing-commit stamp.

    Fires on: rendering the count from either of its two feed routes when the feed withholds it;
    on printing "null settled accounts", which is the shape a naive withdrawal leaves behind.
    """
    feed = _feed_with_an_unlabelled_book(copy.deepcopy(_live_feed()))
    assert feed["book"]["available"] is False
    count = str(feed["book"]["unlabelled_counts"]["billing_accounts_settled_in_window"])
    rendered = _render(feed)
    note = _text(rendered["arms-note"])
    assert "settled-book counts are withheld" in note
    assert "predates the producing-commit stamp" in note
    assert count + " settled billing accounts" not in note
    decisions = _text(rendered["arms-decisions"])
    assert "null settled accounts" not in decisions
    assert "undefined settled accounts" not in decisions
    assert count + " settled accounts" not in decisions


def test_a_run_that_CAN_name_its_code_puts_the_count_back_with_the_commit(live):
    """THE PASS BRANCH -- the one that stops this being a page that only ever refuses.

    R15: a control whose pass branch is unreachable reports a constant. Keyed to the property, so
    the first stamped run promoted here restores the count with nobody editing a string.

    Fires on: hard-coding the withheld wording; on restoring the count without its label, which
    is the state the page was in when both provenance traps went unnoticed.
    """
    feed = copy.deepcopy(_live_feed())
    counts = _book_counts(feed)
    feed["book"] = dict(counts, available=True, produced_by={
        "stated": True, "commit": "a" * 40, "short": "a" * 9,
        "publishing_tree_commit": "a" * 40,
        "produced_by_the_tree_it_publishes_from": True,
        "counts_are_labelled_by_the_code_that_made_them": True,
        "reading": "Produced and published by the same tree (aaaaaaaaa)."})
    feed["producing_commit"] = feed["book"]["produced_by"]
    feed["decisions"]["book_accounts_settled"] = counts["billing_accounts_settled_in_window"]
    rendered = _render(feed)
    note = _text(rendered["arms-note"])
    assert "{} settled billing accounts".format(
        counts["billing_accounts_settled_in_window"]) in note
    assert "the same code this page runs (aaaaaaaaa)" in note
    assert "withheld" not in note
    assert "{} settled accounts".format(
        counts["billing_accounts_settled_in_window"]) in _text(rendered["arms-decisions"])


# ── the world every figure on this page was measured in ──────────────────────────────────────
#
# THE DEFECT THESE SERVE (2026-08-30). This page publishes an advantage over a baseline, and the
# rest of the site publishes the churn, retention and lifetime figures that come out of the same
# world. The single quantity that decides what any of them is worth is how readily a customer
# leaves in that world -- and the repository has been able to print that comparison, against the
# published GB switching record, since `tools/measure_departure_level.py` landed. No reader could
# see it. On the day it was drawn the world sat 3.15x below the record; by the time this shipped
# the level anchor had landed and every comparable year was inside the band. That is exactly why
# what goes on the page is the PROPERTY -- the world's level, the published band, and whether the
# one is inside the other -- and not a caveat about the miss, which would already be a stale
# apology somebody had to remember to delete.
#
# R15 -- the mutations, each run and each firing exactly the assertion named:
#   * delete the `#arms-departure` render -> all four checks below red.
#   * drop the published-band column from the row -> the band assertion reds and only that one.
#   * drop the world's own level column -> the level assertion reds and only that one.
#   * render a constant instead of `dl.statement` -> the verdict assertion reds.
# Run against a COPY of the door driven through the same harness, not by editing the shared tree:
# another lane's publish suite was mid-flight, and mutating a door it reads manufactures a red in
# somebody else's hook chain.


def _band(year: dict) -> str:
    """The published band as a reader reads it, with the en dash the door renders."""
    return "{:.1f}–{:.1f}%".format(year["band_lo_pct"], year["band_hi_pct"])


def test_the_worlds_departure_level_and_the_published_band_both_reach_the_reader(live):
    """BOTH FIGURES, YEAR BY YEAR, and the verdict between them.

    Fires on: dropping the `#arms-departure` render; dropping either column from the table;
    rendering the sentence without the years it was read from.
    """
    dl = _live_feed().get("departure_level") or {}
    assert dl.get("available") is True, (
        "the live feed carries no measured departure level ({}), so the page cannot state the "
        "world its figures were measured in -- fix the producer, not this test".format(
            dl.get("reason")))
    rendered = live["arms-departure"]
    assert rendered.strip(), (
        "the page renders an advantage over a baseline and says nothing about how readily a "
        "customer leaves the world it was measured in")
    assert dl["statement"].replace(" -- ", " — ") in rendered, (
        "the verdict reached the feed and not the reader")
    for year in dl["years"]:
        assert "{:.2f}%".format(year["world_pct"]) in rendered, (
            "{}'s realised departure level is not on the page a reader opens".format(
                year["year"]))
        assert _band(year) in rendered, (
            "{}'s published band is not on the page, so the level beside it is a number with "
            "nothing to be judged against".format(year["year"]))
        assert ("inside" if year["inside_band"] else "OUTSIDE") in rendered


def test_the_level_on_the_page_is_the_one_the_measuring_tool_REPORTS(live):
    """TWO PRODUCERS FOR ONE NUMBER is how the page and the tool would start disagreeing about the
    same quantity while both looked right. So the rendered figures are reconciled against a live
    call to the module that owns the denominators, not against the feed that rendered them.

    THE SUBJECT MOVED ON 2026-09-16 AND THAT IS THE REPAIR, not drift in this control. It read
    `world_realised_rate_pct` — a mean over renewal DECISIONS — because that is what the page
    published, and it was green throughout the week the page judged that column against a band
    stated over every account and told a reader to discount every money figure by the resulting
    1.63x. A control cannot see a caller choosing the wrong one of two correct functions; only the
    seat can. So the headline is now reconciled against `world_book_rate_pct`, the column whose
    denominator is the band's, and the renewal reading is held by the leg below it.

    Fires on: the feed drifting off the tool; a page that authors its own level; the headline
    silently going back to the shoppers' column.
    """
    from tools.measure_departure_level import (
        COMPARISON_YEARS,
        inside_band,
        published_bands,
        world_book_rate_pct,
    )

    book, refusal = world_book_rate_pct()
    assert refusal is None, (
        "the live capture bears no whole-book reading ({}) -- the page must then say it cannot "
        "tell, and this control has no subject".format(refusal))
    world = {y: v for y, v in book.items() if y in COMPARISON_YEARS}
    assert world, "the captured run carries no comparable departure years"
    bands = published_bands()
    rendered = live["arms-departure"]
    for year, level in sorted(world.items()):
        lo, hi = bands[year]
        assert "{:.2f}%".format(round(level, 2)) in rendered, (
            "the tool measures {} at {:.2f}% and the page does not carry it".format(year, level))
        assert "{:.1f}–{:.1f}%".format(lo, hi) in rendered
        assert ("inside" if inside_band(level, lo, hi) else "OUTSIDE") in rendered


def test_the_shoppers_column_reaches_the_reader_AND_carries_no_verdict(live):
    """THE SECOND QUANTITY, AND THE ABSENCE THAT IS ITS WHOLE CONTENT.

    The renewal-decision reading is a real quantity about a real population — how readily a
    household that reached a fixed-term end leaves — and for a company whose thesis is finding
    movable customers it may be the more interesting one. So it stays on the page. What it must
    NOT carry is a verdict: every published GB switching rate this project has found, the commons'
    bands and DESNZ QEP 2.7.1 alike, is stated over ALL domestic electricity accounts, and nothing
    published states one over the households who shop. Judging this column against a whole-account
    band is exactly the defect of 2026-09-09, and re-rendering it with a band would reinstate it
    one table lower down the same page.

    Fires on: dropping the shoppers' column; dropping the reason it carries no comparator;
    rendering a band, an in/out verdict or a ratio for it in the feed.
    """
    from tools.measure_departure_level import world_realised_rate_pct

    dl = _live_feed().get("departure_level") or {}
    ren = dl.get("renewal_decisions") or {}
    assert ren.get("available") is True, (
        "the page dropped the renewal-decision reading entirely ({}) -- the repair was to label "
        "it, not to delete it".format(ren.get("reason")))
    rendered = live["arms-departure"]
    tool = world_realised_rate_pct()
    assert tool, "the captured run carries no renewal-decision years"
    for year, level in sorted(tool.items()):
        assert "{:.2f}%".format(round(level, 2)) in rendered, (
            "the tool measures {} at {:.2f}% over renewal decisions and the page does not carry "
            "it".format(year, level))
    assert ren["no_published_comparator"].replace(" -- ", " — ") in rendered, (
        "the reason this column carries no verdict reached the feed and not the reader, so a "
        "reader meets a second percentage with nothing saying why it is not judged")
    for row in ren["years"]:
        forbidden = {"band_lo_pct", "band_hi_pct", "inside_band", "share_of_the_band", "ratio"}
        assert not forbidden & set(row), (
            "{} carries {} -- a verdict over a population no published rate covers".format(
                row["year"], sorted(forbidden & set(row))))
    assert "against_the_publisher" not in ren, (
        "the shoppers' column was compared to DESNZ QEP 2.7.1, whose denominator is every "
        "domestic electricity account -- the same incomparability under a different record")


def test_the_reader_is_told_the_band_its_OWN_PUBLISHER_refutes(live):
    """A REFUTED STANDARD, RENDERED AS THE STANDARD, is a wrong number a reader cannot detect.

    The commons has declared its own switching bands outside DESNZ QEP 2.7.1 in 8 of 10 years since
    2026-09-07 (`values_refuted_by_the_publisher`, two BLOCKING findings). Re-siting `rates` is a
    world re-capture and is deferred — but for two days every consumer went on reading the refuted
    side, and this page told a reader "the record says 13.5–14.0%" for a year whose publisher says
    18.20%. The deferral of the repair must not also buy silence about the defect.

    KEYED TO THE ARTEFACT'S DECLARATION, NOT TO TODAY'S ANSWER. When the re-capture lands the block
    goes, `publisher_comparison` returns unavailable, and this test asserts the caveat is GONE. It
    cannot rot into a stale apology, which is the failure `_departure_statement` was written against
    one level up.

    Fires on: dropping the `bounding_statement` render; dropping the per-year publisher table;
    a producer that stops reading the refutation while the commons still declares one.

    R15 -- the mutations, run 2026-09-09 against a COPY of the door driven through this file's own
    harness (never the shared tree's, for the reason the block above this one gives):
      * drop the `bounding_statement` render -> this test reds on "reached the feed and not the
        reader", and only this one.
      * drop `dlPubRows` from the render -> this test reds on 2017's publisher figure.
      * render the publisher table with no publisher reading behind it -> the null rung below
        reds, and only it.
      * hard-code the caveat (BOTH its guard and its text) -> the null rung below reds.
    ONE MUTATION DID NOT FIRE AND IT IS AN EQUIVALENCE, established rather than assumed: replacing
    the guard `dl.bounding_statement ?` with `true ?` while leaving `prose(dl.bounding_statement)`
    in place renders an EMPTY `<p>` when the statement is empty. No reader sees a difference and
    `_text` correctly reports none. The defect that mutation gestures at -- a caveat rendered
    whatever the commons says -- needs the text hard-coded too, and that one fires.
    """
    from tools.measure_departure_level import band_is_refuted

    dl = _live_feed().get("departure_level") or {}
    rendered = live["arms-departure"]
    if not band_is_refuted():
        assert not dl.get("bounding_statement"), (
            "the commons no longer declares its bands refuted and the page still carries the "
            "caveat -- a stale apology nobody remembered to delete")
        return
    pub = dl.get("against_the_publisher") or {}
    assert pub.get("available") is True, (
        "the commons declares its own bands refuted and the producer published no reading "
        "against the publisher, so the page's verdict rests on a standard its publisher denies")
    assert dl["bounding_statement"].replace(" -- ", " — ") in rendered, (
        "the refutation reached the feed and not the reader")
    for year in pub["years"]:
        assert "{:.2f}%".format(year["published_rate_pct"]) in rendered, (
            "{}'s publisher figure is not on the page, so a reader cannot see which years the "
            "ratio turns on".format(year["year"]))
    assert "{:.2f}x".format(pub["ratio_of_means"]) in rendered, (
        "the corrected ratio is not on the page a reader opens")


def test_MUTATION_a_page_carrying_ONLY_the_refuted_band_is_a_different_page():
    """THE NULL RUNG for the control above, and it is the state this page was in until today.

    A feed whose commons declares no refutation must render WITHOUT the caveat, and the two pages
    must differ. Without this, the assertions above pass on a page that hard-codes the sentence —
    R15's unreachable-branch shape, entered here through the flattering door: a caveat that renders
    unconditionally reads exactly like a caveat that was measured.

    Fires on: rendering `bounding_statement` from a constant; rendering the publisher table when
    the feed carries no publisher reading.
    """
    feed = copy.deepcopy(_live_feed())
    dl = feed["departure_level"]
    if not (dl.get("against_the_publisher") or {}).get("available"):
        pytest.skip("the live commons declares no refutation, so there is no branch to poison")
    unrefuted = copy.deepcopy(feed)
    unrefuted["departure_level"]["against_the_publisher"] = {
        "available": False,
        "reason": "the commons declares no refutation, so the band above IS the publisher",
    }
    unrefuted["departure_level"]["bounding_statement"] = ""
    rendered = _render(unrefuted)["arms-departure"]

    assert rendered.strip(), "a feed with no refutation rendered nothing at all"
    assert "REFUTED BY ITS OWN PUBLISHER" not in rendered, (
        "the page accuses the commons of a refutation it does not declare, so the caveat is a "
        "constant and not a reading")
    assert "DESNZ 2.7.1 says" not in rendered, (
        "the publisher column renders with no publisher reading behind it")
    assert rendered != _render(_live_feed())["arms-departure"], (
        "the page renders identically with and without the refutation, so it is printing a "
        "constant and reads nothing from the commons")


def test_MUTATION_a_world_OUTSIDE_the_published_band_says_so_and_says_which_way():
    """THE NULL RUNG, and it is the state the world was in when this was written.

    A page that renders the same paragraph for a world inside the record's band and one running at
    a third of it is printing a constant, and the two controls above are tautologies (R15's
    unreachable-branch shape). The mutated feed is the PRE-ANCHOR world -- 4.93% against a 15.50%
    midpoint -- and the sentence is composed by the PRODUCER's own function, so this proves the
    door renders a reading and not a string this test handed it.

    Fires on: hard-coding either branch on the page; dropping the direction, which is the half a
    reader needs to know which way to discount everything below it.
    """
    from tools.generate_value_arms_data import _departure_statement

    feed = copy.deepcopy(_live_feed())
    dl = feed["departure_level"]
    for year in dl["years"]:
        year["world_pct"] = 4.93
        year["inside_band"] = False
    dl["all_inside_the_band"] = False
    dl["years_inside_the_band"] = 0
    dl["world_mean_pct"] = 4.93
    dl["statement"] = _departure_statement(4.93, 15.50, 0, len(dl["years"]), None)
    rendered = _render(feed)["arms-departure"]

    assert "OUTSIDE" in rendered, (
        "every year of this world sits outside the published band and the page does not say so")
    assert "reads HIGH" in rendered, (
        "the page states the size of the miss without its direction, so a reader cannot tell "
        "which way to discount the figures below: {}".format(rendered))
    assert "4.93%" in rendered
    assert rendered != _render(_live_feed())["arms-departure"], (
        "the page renders the SAME statement for a world inside the record's band and one at a "
        "third of it, so it is printing a constant and reads nothing from the measurement")


def test_MUTATION_a_level_that_could_not_be_MEASURED_still_bounds_the_page():
    """FAIL-OPEN, the shape R15 names first. A publish that cannot measure the world's departure
    level must leave a reader told the figures are unbounded on that dimension. Silence there
    reads exactly like a page whose figures needed no such qualification -- which is the state
    this page was in for its whole life before today.

    Fires on: rendering nothing when the block says `available: false`.
    """
    from tools.generate_value_arms_data import _DEPARTURE_UNAVAILABLE

    feed = copy.deepcopy(_live_feed())
    feed["departure_level"] = {
        "available": False,
        "reason": "the captured run could not be read",
        "statement": _DEPARTURE_UNAVAILABLE,
    }
    rendered = _render(feed)["arms-departure"]

    assert rendered.strip(), "a feed that could not measure the world rendered nothing at all"
    assert "COULD NOT BE ESTABLISHED" in rendered
    assert "unbounded" in rendered, (
        "the absence reached the reader without what it costs them: {}".format(rendered))
    assert "inside" not in rendered.lower(), (
        "an unmeasured world still rendered a verdict about the band")


def test_MUTATION_a_feed_with_NO_departure_block_at_all_still_bounds_the_page():
    """The other route into the same absence, and the one a stale producer takes. A feed written
    before this block existed carries no key at all, and the door must not fall through to silence
    on it."""
    feed = copy.deepcopy(_live_feed())
    feed.pop("departure_level", None)
    rendered = _render(feed)["arms-departure"]

    assert rendered.strip(), "a feed with no departure block rendered nothing at all"
    assert "COULD NOT BE ESTABLISHED" in rendered
    assert "unbounded" in rendered


def test_a_count_drawn_by_code_the_page_no_longer_runs_names_BOTH_trees(live):
    """THE MIDDLE STATE, and the normal one for any run longer than the landing cadence.

    An attributable count stays on the page. What changes is that the page names the tree that
    drew it AND the tree publishing it, instead of letting a reader assume they are the same.

    Fires on: collapsing this into either neighbour -- withholding an attributable count, or
    rendering a stale run as current.
    """
    feed = copy.deepcopy(_live_feed())
    counts = _book_counts(feed)
    feed["book"] = dict(counts, available=True, produced_by={
        "stated": True, "commit": "b" * 40, "short": "b" * 9,
        "publishing_tree_commit": "c" * 40,
        "produced_by_the_tree_it_publishes_from": False,
        "counts_are_labelled_by_the_code_that_made_them": True,
        "reading": "Produced at bbbbbbbbb and published from ccccccccc."})
    feed["producing_commit"] = feed["book"]["produced_by"]
    note = _text(_render(feed)["arms-note"])
    assert "{} settled billing accounts".format(
        counts["billing_accounts_settled_in_window"]) in note
    assert "code this page no longer runs" in note
    assert "bbbbbbbbb" in note and "ccccccccc" in note


# ── the standing rule: independence is not inference ─────────────────────────────────────────
#
# Director, 2026-08-30: "the belief-versus-truth gap may be published as a measurement, never as
# evidence of skill, and the two must not appear in one sentence without the null interval beside
# them. If the concordance sits inside its null, the page says WE CANNOT TELL, in those words."
#
# The interval half was already enforced above. These two are the words half, and they are a PAIR:
# one asserts the phrase appears when the reading is inside its null, the other that it disappears
# when the reading clears it. Either alone is satisfiable by a constant.


def test_a_reading_INSIDE_its_null_says_WE_CANNOT_TELL_where_a_reader_sees_it(live):
    """The phrase the director specified, in the rendered DOM, not in the feed.

    The page already printed the interval and the artefact's own reading -- "does not distinguish
    the method from chance in either direction" -- which is the same fact in language a reader
    carries away as a near-miss. A softer synonym is the defect: it moves the reader while every
    flag beside it says the figure is unusable.

    Fires on: dropping the `cannot_tell` render, or softening the phrase in
    `tools/inference_claim.CANNOT_TELL`.
    """
    msk = _live_feed().get("method_skill") or {}
    if not msk.get("cannot_tell"):
        pytest.skip("the live concordance clears its null; the other half of this pair covers it")

    rendered = live["arms-method"]
    assert "we cannot tell" in rendered.lower(), (
        "the concordance sits inside the interval a random signal produces and the page does not "
        "say we cannot tell, in those words")
    # And the numbers are in the same breath as the phrase, never the phrase alone.
    assert "{:.3f}".format(msk["concordance"]) in rendered
    assert "{:.3f}".format(msk["null_95_low"]) in rendered


def test_the_page_says_what_the_concordance_COULD_have_detected_beside_what_it_did(live):
    """THE OTHER HALF OF "WE CANNOT TELL", and without it the phrase is unreadable.

    An instrument with no power to return anything but "we cannot tell" produces exactly the same
    page as a method with no skill. The reader cannot separate them, and this surface published
    "0.517 sits inside 0.429-0.572" for four days with nothing anywhere saying that 0.572 was the
    SMALLEST value the run could ever have called. That is the Spearman defect -- a null result
    from an instrument that had no power -- arriving at the flagship figure.

    THE NUMBERS ARE ASSERTED AGAINST THE FEED'S OWN BLOCK, not against literals: a fixture copy
    of 0.072 here would be a second source for the figure and would go green while the page rotted.

    Fires on: dropping the render, or rendering the block's sentence for an unavailable block.
    """
    msk = _live_feed().get("method_skill") or {}
    if not msk.get("available"):
        pytest.skip("the live feed carries no method-skill reading to qualify")
    block = msk.get("what_it_could_have_detected") or {}
    assert block.get("available") is True, (
        "the feed publishes a null concordance and cannot say what it could have detected: "
        + str(block.get("reason")))

    rendered = live["arms-method"]
    assert "smallest departure" in rendered, (
        "the page states the reading sits inside its null and never states what departure the "
        "run could have called, so a flat method and an unresolvable one read identically")
    assert "{:.3f}".format(block["detectable_excess"]) in rendered
    # The book side of it: the floor is priced against a book this world can actually supply, and
    # the verdict -- either way -- is on the surface rather than in the artefact.
    book = block["the_book_this_would_need"]
    attainable = book["the_observed_effect_is_attainable"]
    if attainable is False:
        assert "No attainable book" in rendered, (
            "the arithmetic says no book this world can supply reads an effect this size and the "
            "page does not say so in those words")
    else:
        # THE REFUSAL IS A RESULT AND IT HAS TO REACH THE READER (2026-09-10). There is no `True`
        # branch here any more -- `_attainability` cannot return one, because the only bound this
        # page has on the book is an UPPER one and an upper bound refuses or is silent. What used
        # to be the affirmative branch is now this, and it is the branch the LIVE feed takes, so
        # a silent `else` would leave the page's actual state ungraded. The reason travels with
        # the refusal: "we cannot tell" with no cause is what a reader cannot act on.
        assert attainable is None, (
            "the attainability verdict is affirmative, and no arithmetic on this page can support "
            "that: the settled-book ceiling is an upper bound, so a requirement fitting under it "
            "is not a requirement the world can meet")
        why = book["why_no_attainability_verdict"]
        assert why, "the page declines a verdict without naming what stopped it"
        # SCOPED TO THE SURVIVOR CUT'S OWN REGION, on the same partition and for the same reason
        # as `test_the_detectability_block_going_unavailable_says_so_rather_than_going_quiet`
        # below -- and here it is load-bearing rather than cautious. The estimand's cut renders
        # the IDENTICAL refusal about a different population, so a whole-panel check passes with
        # this cut's copy deleted. Measured: blanking only this block leaves every assertion below
        # green against the panel, and red against the region.
        below = "And the same question over every decision the arm priced?"
        region = rendered.split(below)[0]
        assert "cannot say" in region, (
            "the page prices a book the instrument would need and says nothing about whether this "
            "world can supply it, so the reader is left to assume it can")
        # A distinctive clause of the reason itself, so a generic refusal cannot pass for this one.
        assert why.rstrip(". ")[-40:] in region, (
            "the page refuses without the cause the arithmetic gave it: " + why)


def test_the_page_says_whether_that_floor_is_reachable_on_the_book_that_actually_ran(live):
    """NOT YET, OR NOT EVER HERE -- and until 2026-09-16 the page could not tell them apart.

    The test above gets the floor onto the page: the smallest departure this run could have
    called. What it cannot get there is whether that floor is REACHABLE, because the only bound it
    prices against is the settled book's ACCOUNT ceiling, which refuses without a declared window
    and so read "this page cannot say" on every row for six days. A reader met "we cannot tell"
    about the concordance and nothing at all about whether the telling was NOT YET or NOT EVER
    HERE -- which are opposite instructions: improve the arm on this book, or widen the book.

    The answer was inside the artefact the whole time. The run's own drop-out funnel reconciles
    170 scored + 110 dropped against 280 logged and classes every one of the 110, which is a bound
    in DECISIONS -- the population the requirement is stated in -- needing no window and no
    account bridge.

    SCOPED TO THE SURVIVOR CUT'S REGION for the same reason as the pair above, and DERIVED FROM
    THE FEED'S OWN NUMBERS rather than from literals: a fixture copy of 176 here would be a second
    source for a published figure and would stay green while the page rotted.

    Fires on: dropping the render, rendering a verdict the arithmetic does not support, or
    shipping the sentence for a block whose ceiling could not be read.
    """
    msk = _live_feed().get("method_skill") or {}
    if not msk.get("available"):
        pytest.skip("the live feed carries no method-skill reading to qualify")
    block = msk.get("what_it_could_have_detected") or {}
    book = block.get("this_books_decisions") or {}
    assert book, "the feed prices a floor and never asks whether this book reaches it"

    below = "And the same question over every decision the arm priced?"
    region = live["arms-method"].split(below)[0]
    if not book.get("available"):
        # FAIL-CLOSED ON THE SURFACE. An unreadable ceiling is a result and the reader meets it.
        assert "cannot say" in region, book.get("reason")
        return
    # THE TWO BOUNDS, IN THE PAGE'S OWN WORDS, built from the feed's counts. This clause belongs
    # to no other sentence on the panel, so its presence cannot be satisfied by a neighbour.
    assert "at most {c:,} of its {e:,} decisions were ever scorable".format(
        c=book["scorable_ceiling"], e=book["decisions_that_existed"]) in region, (
        "the page prices a floor in decisions and never says how many decisions this book could "
        "ever have supplied")
    # ...AND THE VERDICT, DERIVED. Each branch is asserted against the arithmetic that produced
    # it, so prose claiming the book is the bound cannot survive a verdict saying it is not.
    reachable = book["the_observed_effect_is_reachable_on_this_book"]
    if reachable is False:
        assert "NOT RESOLVABLE ON THIS BOOK" in region, (
            "the arithmetic says the departure this run read is beyond anything this book could "
            "have scored, and the page does not say so")
        assert "WIDER BOOK" in region, "the page refuses without naming the only lever left"
    elif reachable is True:
        assert "ATTAINED" in region and "NOT RESOLVABLE" not in region
    else:
        assert "cannot tell" in region, (
            "the requirement sits between what was scored and what was scorable and the page "
            "states neither the doubt nor its cause")


def test_the_detectability_block_going_unavailable_says_so_rather_than_going_quiet():
    """FAIL-CLOSED, ON THE SURFACE. A missing bound is a result and it belongs on the page.

    The dangerous branch is not "the block is wrong" -- it is the block silently vanishing, which
    returns the page to exactly the state this pair was built to end: a null result with no power
    reading beside it, and nothing telling the reader anything is absent.

    Fires on: rendering the qualifier only when available and emitting nothing otherwise.

    SCOPED TO THE SURVIVOR CUT'S OWN REGION (2026-09-09). The withheld-sentence leg used to read
    the WHOLE panel, and it went red the first time a run carried an interval on the estimand
    below -- because THAT cut's detectability block renders the same phrase about a different
    population. A whole-page presence check has no way to tell "the block this test blanked came
    back" from "a second subject appeared", and the second is what happened. The blanked block is
    the survivor cut's, so the region is everything above the estimand's own heading.
    """
    feed = copy.deepcopy(_live_feed())
    msk = feed.get("method_skill") or {}
    if not msk.get("available"):
        pytest.skip("the live feed carries no method-skill reading to drive")
    msk["what_it_could_have_detected"] = {
        "available": False, "reason": "this run carries no permuted interval and no sample size"}

    rendered = _render(feed)["arms-method"]
    #: The estimand's block opens with this heading, so what precedes it is the survivor cut's.
    below = "And the same question over every decision the arm priced?"
    survivor_region = rendered.split(below)[0]
    #: THE SPLIT HAS TO BE LOAD-BEARING, or the scoping is furniture that happens to pass. When
    #: the estimand below carries an interval, its own detectability sentence IS on the page --
    #: so the phrase is present in the panel and absent from this region, and only the partition
    #: can tell those apart. When it is withheld there is no second subject and no split to make.
    if below in rendered:
        assert "smallest departure" in rendered, (
            "the estimand's block is on the page and rendered no detectability sentence, so the "
            "region assertion below would pass for the wrong reason")

    assert "could have detected" in survivor_region, (
        "the power reading is absent and the page says nothing about its absence")
    assert "no permuted interval" in survivor_region
    assert "smallest departure" not in survivor_region, (
        "the unavailable branch rendered the sentence it exists to withhold")


def test_a_reading_that_CLEARS_its_null_does_not_say_it():
    """THE OTHER HALF OF THE NULL. A caveat that renders unconditionally is a constant, and a
    constant caveat teaches a reader to skip the one that matters.

    Driven through the door with a concordance well outside its own interval, because the live
    run is in the other branch and a test that can only see one branch is a test of today's run.

    AND `inside_the_null` IS LEFT STALE AT TRUE ON PURPOSE. The sentence is computed by
    `tools/inference_claim.cannot_tell_sentence` from the three numbers; the flag beside it is one
    more thing that can rot, and a page that re-derives the verdict from the flag would print the
    caveat over a reading that clears its own null. Setting the two to disagree is the only way to
    tell which one the page is actually reading.

    Fires on: rendering `cannot_tell` from `msk.inside_the_null` rather than from the computed
    sentence. Rendering it UNCONDITIONALLY does NOT fire and that is an equivalence, not a gap:
    `prose(null)` is the empty string, so an always-true branch emits an empty paragraph and no
    phrase. Established rather than assumed.

    KEYED TO THE SUBJECT, NOT TO A REGION (2026-09-23), and the region is what had to go. This
    leg was scoped on 2026-09-18 by splitting the panel at the estimand's own heading and reading
    only what came above it -- "the absence being asserted is the SURVIVOR cut's, so the region is
    everything above the estimand's own heading". That sentence was a claim about PARAGRAPH ORDER,
    and `_skill_reading_order` landed the same week and made the order the FEED's: the estimand
    now leads, so its reading and its "we cannot tell" render ABOVE that heading and inside what
    this called the survivor region. The control went red naming the renderer, and the renderer
    was not the defect -- the page had become more honest and the partition was stale, which is
    the second time this same leg has been caught keyed to today's layout.

    A REGION CANNOT NAME A POPULATION; A SUBJECT CAN. "We cannot tell" is one phrase over two
    cuts, and `cannot_tell_sentence` composes it WITH its subject -- "GIVEN the household stayed"
    for this one. So the absence asserted is the live run's own survivor sentence, verbatim, and
    a third cut taking a place in the reading order cannot make this leg red for being third.

    DRIVEN THROUGH `_skill_reading_order`, because the survivor figure no longer has a second home
    for a test to poke. The page renders the row's composed sentence, so setting `msk.concordance`
    alone drives nothing and the old precondition -- "the driven reading did not reach the page at
    all" -- was true of a correct page. The producer recomposes the row over the driven numbers,
    which makes this control one over the producer and the page together rather than over a field
    the page stopped reading.

    AND `inside_the_null` IS STILL LEFT STALE AT TRUE, for the reason above: `verdict_key` is set
    from the composed sentence and not from the flag, and the two disagreeing is what tells them
    apart.
    """
    from tools.generate_value_arms_data import _skill_reading_order

    feed = copy.deepcopy(_live_feed())
    msk = feed.get("method_skill") or {}
    if not msk.get("available"):
        pytest.skip("the live feed carries no method-skill reading to drive")
    #: THE SENTENCE THIS RUN ACTUALLY PRINTS for the survivor cut, captured before it is driven
    #: away. Asserting a phrase this file typed would test the phrase; asserting the live one
    #: tests that the page stopped saying the thing it was saying.
    said_when_it_could_not_tell = msk.get("cannot_tell")
    if not said_when_it_could_not_tell:
        pytest.skip("this run's survivor cut already clears its own null, so there is no sentence "
                    "for the driven reading to drive away")
    msk.update({"concordance": 0.94, "null_95_low": 0.133, "null_95_high": 0.867,
                "inside_the_null": True, "cannot_tell": None})
    msk["reading_order"] = _skill_reading_order(msk, msk.get("survivorship"),
                                                msk.get("fixed_horizon"))

    rendered = _render(feed)["arms-method"]

    assert "0.940" in rendered, "the driven reading did not reach the page at all"
    assert said_when_it_could_not_tell not in rendered, (
        "the page says we cannot tell about a reading that clears its own null, which makes the "
        "phrase a constant rather than a verdict")
    #: THE ABSENCE HAS TO BE THIS CUT'S AND NOT A BLANKED PANEL, and only the other side of the
    #: partition can tell those apart. The estimand is a DIFFERENT population that on this run
    #: does sit inside its own null, so its refusal is owed and must still be on the page -- a
    #: control asserting "we cannot tell" is absent everywhere would go green on a door that
    #: rendered nothing at all, and would go red the day the estimand honestly cannot tell.
    estimand_verdict = ((msk.get("fixed_horizon") or {}).get("reading_of_the_estimand")
                        or {}).get("sentence")
    if estimand_verdict and "we cannot tell" in estimand_verdict.lower():
        assert estimand_verdict in rendered, (
            "the survivor cut's refusal went away and so did the estimand's, so what this leg "
            "measured is a panel that stopped rendering rather than a verdict that cleared")


# ── the OTHER leg: independence, and whether it reaches anyone ────────────────────────────────
#
# The pair above enforces leg TWO of the standing rule -- "can the method's ranking be told from
# chance". On 2026-08-31 a reader-side check found that leg ONE reached no published surface at
# all: `tools/couple_value_based_pricing` composed the whole verdict -- `sides_are_independent`,
# `the_method_clears_its_null`, `publishable_as_evidence_of_skill` and the sentence derived from
# them -- into `docs/observability/value_based_pricing_arms.json`, and nothing under `site/` reads
# that file. Worse, the committed copy of it predated `tools/inference_claim` and carried no
# verdict at all. So the page could say "we cannot tell whether the method works" while saying
# nothing about whether the two sides were even arrived at independently, which is the leg the
# director's own instance-of-the-rule was written about.
#
# These three are the reader-side control that this cannot silently recur.


def test_the_INDEPENDENCE_verdict_reaches_the_reader_and_not_only_the_skill_leg(live):
    """The composed verdict, in the rendered DOM of the published door.

    A guard that fails closed into an observability file nobody reads has not failed closed on the
    surface, which is what CLAUDE.md's rule asks for: "'we cannot tell' is a result, it belongs on
    the page, not in a footnote."

    Fires on: dropping the `inference_claim` render from `site/capabilities/index.html`, or
    dropping the block from `tools/generate_value_arms_data.build`.
    """
    claim = _live_feed().get("inference_claim") or {}
    assert claim.get("sentence"), (
        "the published feed carries no `inference_claim.sentence`, so the standing rule's verdict "
        "reaches no reader -- which is the exact defect this control exists for")

    rendered = live["arms-inference"]
    # Compared CLAUSE BY CLAUSE rather than whole-string: the door's `prose()` turns " -- " into
    # an em dash before assigning, so a whole-sentence `in` test reports a correct page red. The
    # clauses are split on the same separator the door rewrites, so every one of them is checked.
    for clause in (c.strip() for c in claim["sentence"].split(" -- ")):
        assert _text(clause) in rendered, (
            "the standing rule's verdict is in the feed and not on the page: {!r} is missing"
            .format(clause[:80]))


def test_the_page_prints_the_verdict_it_is_GIVEN_and_never_one_it_composes(live):
    """THE BRANCH. Driven with the OPPOSITE verdict, because the live run is in one branch and a
    control that can only see one branch is a control over today's answer.

    `tools/inference_claim._sentence` derives the prose from the flags so the two cannot disagree;
    the risk this catches is the page re-deriving prose of its own from `sides_are_independent`,
    which would give one claim two authors and let the page assert what the flag beside it denies.
    So the flags are left at the LIVE values and only the sentence is swapped: a page composing
    its own text would print the live branch and fail.

    Fires on: rendering a hand-written sentence chosen from `ic.sides_are_independent` rather than
    rendering `ic.sentence`.
    """
    feed = copy.deepcopy(_live_feed())
    claim = feed.get("inference_claim") or {}
    if not claim.get("sentence"):
        pytest.fail("the live feed carries no verdict to drive")
    claim["sentence"] = ("The two sides descend from one source, so the gap is two fits of one "
                         "series and we cannot tell whether the company inferred anything.")

    rendered = _render(feed)["arms-inference"]

    assert "descend from one source" in rendered, (
        "the driven verdict did not reach the page, so the page is printing prose of its own")
    assert "removes the objection that we were measuring our own reflection" not in rendered, (
        "the page printed the live branch's wording over a driven verdict that says the opposite")


def test_the_counts_a_reader_SEES_have_a_machine_readable_companion_beside_them():
    """THE PROSE FIGURE AND ITS STRUCTURED FORM, on the same published surface.

    Until 2026-08-31 `tools/generate_value_arms_data._inference_claim` published only the CLAUSE
    off the front of the distance reading, so `inference_claim.accuracy` read `null` in the feed
    while the sentence a reader gets carried live counts ("4 of 6 years, by up to 16.5pp"). A
    figure a reader can see and nothing downstream can check is the shape this project keeps
    paying for: no door, no drift check and no consumer could establish that the sentence's
    numbers were the guard's numbers, so the sentence was the only source for its own figures.

    THE KEY IS ASSERTED PRESENT EVEN WHEN NULL, and that is the fail-closed half. An unreachable
    guard publishes `record_distance: None` with the reason in `why`; a publisher that dropped the
    block publishes nothing. Those are different facts and only one is a defect, so a missing key
    is the failure and a null value on an unavailable claim is not.

    Fires on: reverting the publisher to `...get("clause")`, or renaming the key without moving
    the reader-facing counts with it.
    `docs/design/THE_ACTED_BELIEF_IS_A_BOOK_QUANTITY_2026-08-31.md`.
    """
    claim = _live_feed().get("inference_claim") or {}
    assert "record_distance" in claim, (
        "the published feed carries no `inference_claim.record_distance`, so the counts in the "
        "rendered sentence have no machine-readable companion and nothing can check them")
    if not claim.get("available"):
        assert claim["record_distance"] is None
        return
    distance = claim["record_distance"]
    assert isinstance(distance, dict), (
        "`record_distance` published as {!r} on an AVAILABLE claim -- an available guard that "
        "cannot say how far the belief sits from the record is not available".format(distance))
    # THE REFUSAL TRAVELS WITH THE NUMBERS. A consumer that reads `years_outside` and
    # `max_distance_pp` without `accuracy_reading_available` beside them would reconstruct exactly
    # the reading the 2026-08-31 determination withdrew.
    assert distance["accuracy_reading_available"] is False
    assert distance.get("why_no_accuracy_reading")
    if distance.get("applies"):
        # And the structured counts ARE the counts in the prose, not a second source for them.
        assert "{} of {}".format(distance["years_outside"], distance["years_checked"]) in \
            claim["sentence"], (
            "the sentence's counts and the structured companion disagree, which is the two-source "
            "defect the companion was published to close")


def test_the_verdict_SURVIVES_a_run_that_carries_no_method_skill_reading():
    """THE FAIL-OPEN THE OBVIOUS PLACEMENT WOULD HAVE CREATED.

    Both `method_skill` branches in the door assign `arms-method.innerHTML`, and a run whose
    artefact carries neither assigns nothing at all. Rendering the verdict into that same element
    would delete it exactly when the page has least to stand on -- an artefact-less run is when
    "we cannot tell whether this is evidence of anything" matters most, and it is also when it
    would have vanished. The verdict does not depend on that artefact and must not share its
    lifetime, which is why it has an element of its own.

    Fires on: moving the `inference_claim` render into `arms-method`, or inside the
    `if (msk.available)` branch.
    """
    feed = copy.deepcopy(_live_feed())
    claim = feed.get("inference_claim") or {}
    if not claim.get("sentence"):
        pytest.fail("the live feed carries no verdict to drive")
    feed["method_skill"] = {"available": False, "withheld": False}

    rendered = _render(feed)["arms-inference"]

    for clause in (c.strip() for c in claim["sentence"].split(" -- ")):
        assert _text(clause) in rendered, (
            "a run with no method-skill artefact loses the standing rule's verdict as well, so "
            "the page falls silent about what it may claim precisely when it can claim least")


def test_the_world_these_figures_were_measured_in_reaches_the_reader_before_the_number(live):
    """The world caveat must reach the RENDERED page, ahead of the advantage it qualifies.

    THE DEFECT (2026-09-03). The published beat -- the per-customer arm earning £12,071 more than
    flat rules -- was measured 2026-08-31. `simulation/departure_level_anchor.py` has been
    re-fitted twice since, and on the arms' own capture population that swap moves whole-book
    expected departure +19.06pp summed across 2017-2024 against published bands 0.5-3.6pp wide.
    Departure rate is how much book there is to win or lose, so it is the surface the whole
    comparison sits on. Every control on the feed passed; none could express "the world this was
    measured in is not the world".

    THE SUBJECT IS THE DOM AND POSITION IS PART OF THE CLAIM. A reader who meets £12,071 and
    learns three paragraphs later that it describes a superseded world has already taken the
    figure as current -- so this asserts the caveat renders BEFORE the advantage, not merely
    that it renders. Same shape, and same reason, as the error-bar rung above.

    KEYED TO THE PROPERTY, NOT TO TODAY'S ANSWER. It reads the feed's own verdict and asserts
    whichever case that verdict is in, so the day the arms are re-run in the live world this goes
    green on the ABSENCE of the caveat rather than reddening on a page that became more honest --
    the failure `test_the_error_bar_says_the_instrument_cannot_resolve_it` above records.

    Fires on: dropping the clause from the headline; appending it after the advantage instead of
    before it; or rendering the feed's `world_provenance` refusal as silence.
    """
    feed = _live_feed()
    wp = feed.get("world_provenance") or {}
    rendered = live["arms-headline"]
    assert rendered.strip(), "the door rendered nothing where the headline goes"

    current = wp.get("available") is True and wp.get("superseded") is False
    if current:
        assert "READ THIS AS HISTORY" not in rendered, (
            "the page told a reader to read a CURRENT run as history -- the caveat is a constant, "
            "not a reading of the run's own world stamp")
        return

    # KEYED TO THE PROPERTY, NOT TO THE SENTENCE. There are two ways not to be current and they
    # get different words: every leg stale in ONE world is history, whereas a live figure bounded
    # by a spread from another world is `c30b98048` and must NOT be called history. Pinning this
    # rung to the history wording alone would go red on the day the page became more precise --
    # exactly backwards, and the failure this file already records one rung above.
    lead = ("THE FIGURE BELOW AND THE BOUND ON IT WERE MEASURED IN DIFFERENT WORLDS"
            if wp.get("one_world_across_every_figure") is False else "READ THIS AS HISTORY")
    assert lead in rendered, (
        "the feed says these figures were not measured in the live world ({}), and a reader met "
        "no such statement".format(str(wp.get("reason", ""))[:160]))
    # POSITION IS THE CLAIM. The caveat must precede the money, or it is a footnote.
    caveat_at = rendered.index(lead)
    money = re.search(r"£[\d,]{4,}", rendered)
    assert money is not None, "the headline states no figure at all -- the deletion branch"
    assert caveat_at < money.start(), (
        "the world caveat rendered AFTER the figure it qualifies, so a reader meets the number "
        "first: " + rendered[:200])
    # SUPERSEDED-WITH-PROVENANCE, NOT DELETION. The honestly-measured figures stay on the page.
    # RE-KEYED 2026-09-04, to the FIGURE and not to the direction. This asserted "MORE than flat
    # rules" -- a DIRECTIONAL claim, present only while an unstamped bound was licensing one. The
    # property is that the superseded comparison is dated rather than deleted, and the figure is
    # what carries it; the direction is a separate claim the page may withdraw for good reason,
    # and on 2026-09-04 it did, because that bound's floor names no world. A control pinned to
    # the direction goes red for the page becoming MORE honest, which is exactly backwards.
    assert _superseded_advantage_rendered(rendered), (
        "the superseded comparison was removed rather than dated -- deletion is not the "
        "correction, and a reader can no longer size what the world change cost")


def _superseded_advantage_rendered(rendered: str) -> str:
    """The superseded run's own advantage figure as the page renders it, or `""` if it is gone.

    READ FROM THE FEED, NEVER TYPED, and read as a NUMBER rather than as the sentence around it.
    Two rungs here asserted "MORE than flat rules" to mean "the 2026-08-31 comparison is still on
    the page". That string is a DIRECTION, and the page states a direction only while a bound has
    earned one -- so on 2026-09-04, when the bound behind it turned out to come from a floor that
    names no world and the direction was properly withdrawn, both rungs went red for the page
    becoming more honest. Deletion and withdrawal-of-a-direction are different acts and only the
    first is the defect these rungs exist for.

    FAIL-CLOSED. A feed with no superseded split returns `""`, and every caller treats that as the
    figure being absent -- an unreadable feed must not read as a page that kept its figures.
    """
    figure = ((_live_feed().get("realised") or {}).get("split") or {}).get("value_advantage_gbp")
    if not isinstance(figure, (int, float)):
        return ""
    money = "£{:,.0f}".format(abs(figure))
    return money if money in rendered else ""


def _the_legs_own_regions(rendered: str, cw: dict) -> tuple:
    """Split the current-world headline where the SELECTION leg's sentence begins.

    WHY A REGION AND NOT THE WHOLE PAGE (2026-09-08, measured). The current-world clause carries
    TWO legs with TWO verdicts in one sentence: the advantage (`£17,739`) which resolves, and the
    selection leg (`£270`) which withholds. Every rung over it asked only whether a phrase was
    present SOMEWHERE. That was the same question as attribution for exactly as long as both legs
    said the same thing, and it stopped being on the day the floor was re-pointed.

    THE MEASUREMENT THAT PUT THIS HERE, and it was pre-registered before it was run (see
    `docs/staging/SEAT_PREREG_THE_TWO_LEG_HEADLINE_IS_ASSERTED_WHOLE_PAGE_2026-09-08.md`):
    swapping the two legs' verdict sentences in the published feed -- so the page tells a reader
    the £17,739 advantage HAS NO VERDICT and the £270 selection leg CLEARS, the opposite of the
    feed on both legs -- left this whole file green, 89 passed. Every figure, every phrase and
    every band edge was still on the page; only what they were said ABOUT had been reversed.

    THE BOUNDARY COMES FROM THE FEED, NEVER FROM THE PAGE'S PROSE. It is the selection leg's own
    point figure through the PRODUCER's formatter, which is what opens that leg's lead. A control
    that split on the literal words `OF THAT,` would be a second copy of the headline, red on the
    day someone rewrote a sentence without changing what it claims.

    AND THE REFUSAL IS THE POINT, not an edge case. If that figure renders zero times or more than
    once, this rung cannot tell where one leg's statement ends and the other's begins -- and
    NEITHER CAN A READER. So it fails closed, in those words, rather than falling back to the
    whole page and quietly becoming the control it replaced.

    Returns `(advantage_region, selection_region)`. The selection region is `""` when the feed
    carries no selection figure, which is the state in which the producer renders one leg only.
    """
    from tools.generate_value_arms_data import _gbp as _signed_sterling

    advantage = _signed_sterling(cw.get("value_advantage_gbp"))
    assert advantage in rendered, (
        "the advantage figure {} is not on the page, so this rung has no region to attribute a "
        "verdict to".format(advantage))
    start = rendered.index(advantage)
    point = (cw.get("selection_leg") or {}).get("figure_gbp")
    if not isinstance(point, (int, float)):
        # ONE LEG ONLY. `_current_world_clause` returns the whole-advantage sentence alone when
        # the feed carries no selection figure, so the whole clause IS the advantage's region.
        return rendered[start:], ""
    marker = _signed_sterling(point)
    seen = rendered.count(marker)
    assert seen == 1, (
        "the selection leg's own figure {} renders {} times in this headline, so neither this "
        "rung nor a reader can tell where the advantage's statement ends and the leg's begins -- "
        "and the two carry different verdicts".format(marker, seen))
    split = rendered.index(marker)
    assert start < split, (
        "the selection leg's figure {} renders BEFORE the advantage's {}, so the leads are not in "
        "the order the producer composes them and the regions below would be swapped".format(
            marker, advantage))
    return rendered[start:split], rendered[split:]


def _assert_the_verdict_belongs_to_the_leg_that_earned_it(
        leg: dict, region: str, subject: str) -> None:
    """A leg's verdict must render in THAT leg's own region, and never in the other leg's.

    KEYED TO THE PROPERTY. Both directions are asserted from the feed's own flags, so this rung
    follows the page on the day the selection leg resolves and the advantage withholds -- the
    mirror of today -- rather than reddening on a page that became more honest. That is the
    reversal the sibling rung above was repaired for on 2026-09-03 and again on 2026-09-08, and
    it is why this is stated as an equality against the feed and not as a presence check.

    `CLEARS` IS THE UPPERCASE VERDICT AND NOTHING ELSE. `DOES NOT CLEAR` does not contain it, and
    the withheld branch's own `1 of the 3 re-draws clears that spread` is lowercase; the producer
    reserves the capital for the sentence that states a direction.
    """
    withheld = leg.get("verdict_withheld_because")
    assert ("STATES NO VERDICT" in region) is bool(withheld), (
        "{}: the feed {} a verdict for this leg and the page's own sentence about it {}, so a "
        "reader attributes the refusal to the wrong figure".format(
            subject,
            "withheld" if withheld else "states",
            "carries no refusal" if withheld else "refuses"))
    states_a_direction = bool(
        leg.get("bound_available") and not withheld and leg.get("resolved"))
    assert ("CLEARS" in region) is states_a_direction, (
        "{}: the feed {} a direction for this leg and the page's own sentence about it {}".format(
            subject,
            "states" if states_a_direction else "states no",
            "states none" if states_a_direction else "states one"))


def _assert_a_leg_with_no_sign_says_so_in_its_own_region(
        leg: dict, region: str, subject: str) -> None:
    """A leg whose own re-draws straddle zero must say so where the reader meets the figure.

    THE DEFECT (2026-09-09, Lane 0). The selection leg -- the one figure on this page that could be
    value CREATED rather than moved -- rendered as `+£270` under a refusal whose every word was
    about stability: a single draw, which draw was made. The reader was never told the quantity has
    no sign at all, nor that the centre of its own family sits on the other side of zero from the
    figure they had just read. The band table does carry Lowest and Highest, and a reader who
    compares two cells four hundred words apart can derive it; the page's own rule is that "we
    cannot tell" belongs on the surface and not in a footnote.

    BOTH DIRECTIONS, FROM THE FEED'S OWN FLAG. `sign_determined` is the subject, so this follows
    the page on the day a re-run gives the selection leg a sign -- the clause must then be ABSENT,
    and a control that only checked for presence would stay green on a producer that had started
    printing it unconditionally. That is the asymmetry this file has been repaired for twice.

    THE FEED'S OWN BYTES, NOT PROSE THIS FILE WROTE. The subject is `leg["no_sign"]`, composed by
    `_no_sign_clause` and rendered verbatim, so a reworded clause stays green and a clause dropped
    from a branch -- or rendered under the OTHER leg's lead -- reds. Translated through the door's
    `prose()` first, for the reason `_door_prose` records.
    """
    stability = (leg or {}).get("verdict_stability") or {}
    determined = stability.get("sign_determined")
    clause = (leg or {}).get("no_sign") or ""
    if determined is False:
        assert clause, (
            "{}: the feed says this leg's own re-draws fall on both sides of zero and composed no "
            "sentence saying so, so the reader meets a signed figure drawn from a family that has "
            "no sign".format(subject))
        assert _door_prose(clause) in region, (
            "{}: the page renders this leg's figure without the clause saying the quantity has no "
            "sign ({!r}), so a reader takes a direction from evidence that cannot carry "
            "one".format(subject, _door_prose(clause)))
        return
    # NOT-ASKABLE IS NOT "HAS A SIGN". `None` means fewer than two re-draws were read, and a page
    # that printed the clause there would be claiming a measurement nobody made -- so the clause
    # must be absent on BOTH of the other two states, and for different reasons.
    assert not clause, (
        "{}: the page tells the reader this leg has no sign while the feed says its re-draws {}, "
        "so the refusal is unconditional and its presence above carries no information".format(
            subject, "all fall on one side of zero" if determined else "were never asked"))


def _assert_the_headline_places_the_draw_in_its_family(
        leg: dict, region: str, subject: str) -> None:
    """A leg's headline sentence must place its draw in its family and send the reader to it.

    THE DEFECT (2026-09-08, the director's own reading of `site/data/value_arms.json`): the feed
    publishes £2,335.87 while carrying redraw_min £450.99, redraw_mean £1,450.64 and redraw_max
    £2,433.70 in the same object, and the reader was shown the WINNER of the re-draw and not the
    re-draw. The min and max did reach the page -- but only through the withheld verdict's own
    prose, and so only on the branch that withholds.

    AND THE FIX WENT ONE STEP FURTHER THE SAME DAY, which is why this helper no longer asserts a
    single figure. `#arms-redraw` renders the family as structured cells, per contrast, per
    number; the headline's recital of the same three numbers was a SECOND home for one fact, and
    the prose home is the one that cannot be partially failed -- the mean was deletable from it
    with all 84 rungs of this file green, measured before it was fixed. So the numbers are
    asserted once, in `test_the_published_advantage_renders_beside_its_own_redraw_band`, against
    the band table's own row for each contrast. What the headline still owes the reader is the
    READING that no cell carries -- where in its family this draw fell -- and a route to the rest.

    KEYED TO THE FEED'S OWN SENTENCE, NEVER TO PROSE THIS FILE WROTE. The subject is
    `leg["redraw_band"]`, composed by `_redraw_band_clause` and rendered verbatim inside the
    headline, so a producer that rewords the pointer stays green and a producer that drops it from
    a branch, or renders it under the OTHER leg's lead, reds. That is the same discipline
    `_the_legs_own_regions` is written to: a control that hard-codes the words is a second copy of
    the page.

    STILL KEYED TO `checked`, NOT TO THE VERDICT. The pointer must render wherever the stability
    rung RAN, so a new verdict branch that sends the reader nowhere reds here rather than
    shipping. That is the placement this was moved out of the `if withheld` block for.

    FAIL-CLOSED ON A CHECKED FAMILY WITH NO SENTENCE. A stability block that says `checked` while
    the feed composed no band clause is a measured family the page never points at, so it reds
    rather than passing over.
    """
    stability = (leg or {}).get("verdict_stability") or {}
    if not stability.get("checked"):
        # NOT RUN IS A STATE, and it has its own reason. Nothing to render, nothing to assert --
        # the fail-closed leg is that the feed must SAY why, which it does through `why_not`.
        assert stability.get("why_not") or not stability, (
            "{} carries a stability block that neither checked nor said why not, so 'the "
            "re-draws agree' and 'nobody re-drew' render as the same silence".format(subject))
        return
    band = (leg or {}).get("redraw_band")
    assert isinstance(band, str) and band.strip(), (
        "{} claims its verdict was re-drawn and the feed composed no sentence placing the "
        "published draw in that family, so the headline states a figure whose family the reader "
        "is never told exists".format(subject))
    # THROUGH THE DOOR'S OWN `prose()`. A raw feed substring containing ` -- ` is not in the
    # rendered text -- see `_door_prose` for the day that bit, and for why the translation is
    # applied here rather than assumed away.
    assert _door_prose(band) in region, (
        "{} rendered without the sentence placing it in its own re-draw family ({!r}) -- the "
        "reader met one draw of a family the feed measured, with no reading of where in that "
        "family it fell and no route to the rest of it".format(subject, _door_prose(band)))


def test_the_figure_from_the_world_that_is_live_reaches_the_reader_and_never_as_resolved(live):
    """The current-world contrast must render, and it must render UNBOUNDED and say so.

    THE DEFECT (2026-09-03). The arms were re-run over the departure level this world runs at
    today (`value_cycle_ab_s1_three_arm_20260903.json`, world `39a192ce04c1eda8`), and the page
    published only the 2026-08-31 figures under a "read this as history" headline. So the page
    held the one figure that WAS current and told the reader nothing about it -- withholding is
    not the correction, dating is.

    AND THE OPPOSITE FAILURE IS WORSE. The floor legs for this world are still running, so the
    only noise floor on disk was measured in the superseded world. Publishing the new contrast
    with the old bound -- or with any verdict derived from it -- is `c30b98048` exactly: "the
    bound that decided 'cannot resolve' was measured in another world". £2,335.87 over the old
    ±£2,291.07 is 1.02x, and that ratio is not a quantity, because the two numbers count
    departures at two different rates. **A page that printed it would look more rigorous and be
    less true**, which is why the refusal is asserted here and not left to review.

    KEYED TO THE PROPERTY, NOT TO TODAY'S ANSWER. The figure is read from the feed, never typed,
    so this rung does not go red when the arms are re-run again. `bound_available` drives which
    branch is asserted, so the day the floor legs land in this world and the page states a real
    verdict, this rung follows the feed rather than reddening on a page that became MORE
    resolved. And when no current-world run exists at all, it asserts the page makes no claim
    about now -- the fail-closed leg, which is the state the page was in before this landed.

    Fires on: dropping `_current_world_clause` from the headline; publishing the current figure
    without its refusal; deriving a "clears / does not clear" verdict for it from the superseded
    floor; or deleting the superseded figures instead of dating them.
    """
    feed = _live_feed()
    cw = feed.get("current_world") or {}
    rendered = live["arms-headline"]
    assert rendered.strip(), "the door rendered nothing where the headline goes"

    if not cw.get("available"):
        # FAIL CLOSED. No run in the live world means the page may not speak about now at all.
        assert "IN THE WORLD AS IT IS NOW" not in rendered, (
            "the page made a statement about the world as it is now while the feed says no run "
            "in that world was readable ({})".format(cw.get("why_not")))
        return

    # THE THIRD STATE, AND IT IS NEITHER OF THE OTHER TWO (2026-09-09). A block can be available,
    # in this world, fully bounded -- and still not be the LATER of the two runs the page carries,
    # which is what happened when the 21:01Z re-take was promoted onto `THREE_ARM_PATH`'s
    # canonical name and left the current-world constant on the 00:19Z run. Its figures are
    # honestly measured and stay on the page; what it may not do is call itself now. Asserted
    # rather than skipped, because "the page says nothing about now" is exactly the reassuring
    # silence this rung exists to refuse.
    if cw.get("is_the_later_run") is False:
        assert "IN THE WORLD AS IT IS NOW" not in rendered, (
            "the headline claims currency for a run taken at {} while the panel below it was "
            "taken LATER, at {} -- so a reader is told the newer figure is the history".format(
                cw.get("generated_at"), cw.get("superseded_generated_at")
                or "a later stamp the feed does not carry"))
        assert cw.get("why_the_headline_omits_it"), (
            "the headline is silent about the current-world block and the feed states no reason "
            "for it, which is silence a reader cannot tell from having nothing to say")
        return

    # THE FOURTH STATE (2026-10-02): the later run, in this world, but not HEAD's code. The
    # generator's `_current_world_clause` goes silent on `is_heads_code is False`, and this rung
    # had no branch for it until the arms moved onto a run that is the later one AND older code.
    if cw.get("is_heads_code") is False:
        assert "IN THE WORLD AS IT IS NOW" not in rendered, (
            "the headline claims currency for a run whose code is not HEAD's: {}".format(
                (cw.get("code_since_the_run") or {}).get("why")))
        assert "is not a statement about the world as it is now" in (
            cw.get("why_the_headline_omits_it") or ""), (
            "the headline is silent about a run withdrawn for its code and the feed does not say so")
        return

    advantage = cw.get("value_advantage_gbp")
    assert isinstance(advantage, (int, float)), (
        "the current-world block is available and carries no advantage figure, so the page has "
        "nothing to state and the availability flag is fail-open")
    # READ FROM THE FEED, NEVER TYPED. A hardcoded "£2,336" is true when written and cannot
    # notice the next re-run -- the shape this whole claim exists to remove.
    money = "£{:,.0f}".format(advantage)
    assert money in rendered, (
        "the feed carries a contrast measured in the LIVE world ({} at {}) and a reader met no "
        "such figure; the page published only the superseded run".format(
            money, cw.get("generated_at")))

    # THE DATE IS ON THE SURFACE, because "the world as it is now" is not something a reader can
    # place and "measured 2026-09-03" is. This is the direction's own done-condition.
    when = cw.get("generated_at")
    assert when and when in rendered, (
        "the current-world figure rendered without the date it was measured on, so a reader "
        "cannot tell how current 'current' is")

    if cw.get("bound_available"):
        # A BOUND BUYS A VERDICT *OR* A NAMED REASON THERE IS NONE -- never silence, and never a
        # bare verdict. This rung asserted `resolved is not None` outright until 2026-09-03, which
        # was keyed to TODAY'S ANSWER ("a bound implies a verdict") rather than to the property.
        # It went red the day the page became MORE honest -- withholding a verdict its own floor's
        # re-draws reverse -- which is this project's own named backwards-control shape. The
        # property is that the reader is never left to infer the verdict's absence.
        withheld = cw.get("verdict_withheld_because")
        assert cw.get("resolved") is not None or withheld, (
            "the feed claims a bound for the current world, states no verdict from it, and gives "
            "no reason -- 'no bound', 'did not clear' and 'the verdict is one draw's' are three "
            "different states and a reader meets them as one")
        # EACH LEG IS JUDGED IN ITS OWN REGION OF THE SENTENCE, and this replaced the whole-page
        # presence checks on 2026-09-08 after a pre-registered measurement showed the file stayed
        # green with the two legs' verdicts SWAPPED -- see `_the_legs_own_regions`. Presence and
        # attribution were one question only while both legs said the same thing.
        leg = cw.get("selection_leg") or {}
        advantage_region, selection_region = _the_legs_own_regions(rendered, cw)
        # THE FAMILY IS PLACED FOR THE READER ON WHICHEVER BRANCH THE VERDICT TAKES. Asserted
        # HERE, above the branch, and not inside `if withheld` where it lived until 2026-09-08 --
        # see `_assert_the_headline_places_the_draw_in_its_family` for why that placement made it
        # a control keyed to today's answer. Both legs, because the selection leg is the one whose
        # family has a NEGATIVE centre under a positive published draw -- and each against its OWN
        # region, because the two families straddle zero in opposite directions and a placement
        # shown under the wrong leg is a reader told the advantage may be worth nothing.
        _assert_the_headline_places_the_draw_in_its_family(cw, advantage_region, "the advantage")
        _assert_the_headline_places_the_draw_in_its_family(
            leg, selection_region, "the selection leg")
        _assert_the_verdict_belongs_to_the_leg_that_earned_it(
            cw, advantage_region, "the advantage")
        # AND WHETHER THE QUANTITY HAS A SIGN AT ALL, per leg and in each leg's own region. The
        # two families straddle zero in opposite ways -- today the advantage holds a sign and the
        # choosing does not -- so a clause shown under the wrong lead tells a reader the opposite
        # of the finding with every word still on the page.
        _assert_a_leg_with_no_sign_says_so_in_its_own_region(
            cw, advantage_region, "the advantage")
        if selection_region:
            _assert_the_verdict_belongs_to_the_leg_that_earned_it(
                leg, selection_region, "the selection leg")
            _assert_a_leg_with_no_sign_says_so_in_its_own_region(
                leg, selection_region, "the selection leg")
        # THE WITHHELD LEG'S REVERSING RANGE, whichever leg withholds -- CARRIED, and shown to the
        # reader somewhere else. Not "the creation leg" as this block read until 2026-09-08: it
        # hard-named one leg while asserting on the whole page, so on the mirror state -- advantage
        # withheld, selection leg resolved -- it would have demanded the resolved leg's edges and
        # refused the honest page.
        #
        # AND THE EDGES ARE NO LONGER ASSERTED AGAINST THIS HEADLINE AT ALL, later the same day.
        # They were rendered twice -- as a recital in the leg's own sentence and as cells in
        # `#arms-redraw` -- and one fact with two homes is edited on two days for two reasons.
        # The recital was retired, so the presence of each edge is asserted once, per contrast,
        # against that contrast's own ROW of the band table, in
        # `test_the_published_advantage_renders_beside_its_own_redraw_band`. What stays here is
        # the fail-closed half that has nothing to do with where it renders: a verdict withheld
        # FOR a range the feed does not carry is a refusal whose reason cannot be checked, and
        # that is unfalsifiable wherever the page chooses to print it.
        for judged, region, name in ((cw, advantage_region, "the advantage"),
                                     (leg, selection_region, "the selection leg")):
            if not region or not judged.get("verdict_withheld_because"):
                continue
            stability = judged.get("verdict_stability") or {}
            for edge in ("redraw_min_gbp", "redraw_max_gbp"):
                assert isinstance(stability.get(edge), (int, float)), (
                    "{}'s verdict was withheld for a range the feed does not carry, so the "
                    "reason is unfalsifiable".format(name))
        if withheld:
            return
        stdev = (cw.get("bound") or {}).get("stdev_gbp")
        assert isinstance(stdev, (int, float)), (
            "the feed claims a bound and carries no spread to show, so the verdict is unfalsifiable")
        # IN THE ADVANTAGE'S OWN SENTENCE. The two legs are bounded by two different spreads
        # (£1,522 and £2,279); a whole-page check passes while the advantage's verdict is stated
        # against the selection leg's spread, which is the same wrong-leg reading one number along.
        assert "£{:,.0f}".format(stdev) in advantage_region, (
            "the verdict rendered without the spread it was decided against, so a reader must "
            "take the gate on trust rather than check it")
        # THE DIRECTION AGAINST THE SUPERSEDED FIGURE IS SAID OUT LOUD, WHICHEVER WAY IT WENT. This
        # figure can clear its floor while being a fraction of the superseded one, because the floor
        # can fall further than the advantage did; a bare "clears" then lets a reader take a
        # collapse for a win, which is the direction's own warning about a result that moves the
        # flattering way.
        #
        # KEYED TO THE ARITHMETIC, NOT TO "SMALLER" (2026-09-08). This asserted the literal
        # "SMALLER advantage", which made it a control pinned to today's answer -- and to an answer
        # that had already expired. When `CURRENT_WORLD_THREE_ARM_PATH` moved to the 2026-09-08 run
        # in `8e90037a5` the current-world advantage became £17,739 against the panel's £12,071, so
        # this rung went on DEMANDING that the page call a larger figure smaller, and the producer
        # obliged it from a literal. A control that reds when the page starts telling the truth is
        # backwards. What must hold is that the direction is stated and that it MATCHES the two
        # figures the feed carries.
        old = cw.get("superseded_value_advantage_gbp")
        now = cw.get("value_advantage_gbp")
        assert isinstance(old, (int, float)) and isinstance(now, (int, float)), (
            "the feed states a current-world verdict without carrying both figures the direction "
            "is read from, so whether the page said SMALLER or LARGER cannot be checked at all")
        expected = ("SAME advantage" if now == old
                    else "SMALLER advantage" if now < old else "LARGER advantage")
        assert expected in advantage_region, (
            "the current-world verdict rendered without saying which way the advantage moved "
            "against the superseded figure (£{:,.0f} now against £{:,.0f} then, so the page owes "
            "'{}'), so a reader takes a move for a win".format(now, old, expected))
        return

    # NO BOUND MEANS NO VERDICT, AND THE PAGE MUST SAY SO BESIDE THE FIGURE -- not below it, and
    # not only in the feed. An unbounded figure published bare reads as resolved.
    assert "STATES NO VERDICT" in rendered, (
        "the current-world figure rendered with no bound and no statement that it has none, so "
        "a reader meets it as though it were resolved")
    assert cw.get("resolved") is None, (
        "the feed states a verdict on a figure it holds no same-world bound for; `resolved` must "
        "be None -- 'not measured' and 'measured and did not clear' are different states")
    # THE RATIO THAT MUST NEVER BE FORMED. Both numbers are correct and their ratio is not a
    # quantity. Asserted on the rendered text because that is where it would do the damage.
    head, _, tail = rendered.partition(money)
    del head
    stated = tail[:400]
    assert not re.search(r"\d+(\.\d+)?\s*(x|×)\b", stated), (
        "the page priced the current-world figure as a multiple of a bound -- the only bound it "
        "holds was measured in the superseded world, which is the c30b98048 defect: " + stated[:180])

    # SUPERSEDED-WITH-PROVENANCE, NOT DELETION, and the current figure comes FIRST. The older run
    # stays on the page with its date; a reader who meets it first has taken it as the answer.
    # Keyed to the FIGURE and not to a direction -- see the sibling rung above for why.
    superseded = _superseded_advantage_rendered(rendered)
    assert superseded, (
        "the superseded comparison was deleted rather than kept beside the current one")
    assert rendered.index(money) < rendered.index(superseded), (
        "the superseded figure rendered ahead of the one measured in the live world")


def test_MUTATION_a_verdict_rendered_under_the_other_legs_lead_is_caught_and_the_mirror_is_reachable():
    """Attribution, over the WHOLE partition of two legs and two verdicts, in one control.

    THE DEFECT, MEASURED AND PRE-REGISTERED (2026-09-08). Swapping the two legs' verdict
    sentences in the published feed -- the page telling a reader the £17,739 advantage has NO
    VERDICT and the £270 selection leg CLEARS, the opposite of the feed on both -- left this file
    green, 89 passed. Every rung asked whether a phrase was on the page and none asked which
    figure it was said about, because while both legs withheld those were the same question.

    AND THE HALF THAT MATTERS MORE IS THE SECOND SUBJECT. A control that catches the swap by
    hard-wiring "the advantage resolves, the leg withholds" is keyed to today's answer and reds on
    the day the floor tightens and the legs trade places. So the MIRROR is asserted to PASS: the
    same rungs, over a feed whose advantage withholds and whose selection leg resolves, driven
    through the real door. Without this leg the attribution rungs could refuse the mirror
    unconditionally and every other rung in this file would still be green.

    THE SENTENCES COME FROM THE PRODUCER, never from this test. A mirrored page hand-written here
    would prove the assertions match prose this file authored -- the shape recorded in the memory
    of `a mutation-proven branch that never met the producer's real prose`. `_current_world_clause`
    composes both subjects from the mirrored feed, and the result is spliced into the real headline
    and rendered by the real door.
    """
    from tools import generate_value_arms_data as gvad

    # THE PAIRING THAT MAKES THE CLAUSE EXIST, not the live feed (2026-09-09). The clause is
    # composed only when the current-world block is the LATER of the two runs on the page, and
    # promoting the 21:01Z re-take onto the canonical name made it the older one -- so the live
    # feed's clause went empty by design and this rung had no sentence to splice a mirror into.
    # `_feed_whose_current_world_block_speaks` names the pairing once, for both rungs.
    feed = copy.deepcopy(_feed_whose_current_world_block_speaks())
    cw = feed["current_world"]
    original = gvad._current_world_clause(cw)
    assert original and original in feed["headline"], (
        "the headline does not contain the clause its own producer composes from the same feed, "
        "so this rung cannot splice a mirror into it")

    mirrored_world = copy.deepcopy(cw)
    leg = mirrored_world["selection_leg"]
    # THE TRADE IS OF EVERY FIELD THE VERDICT IS COMPOSED FROM, not of the flags alone. A mirror
    # that swapped `resolved` and left the stability block behind would render a leg withholding
    # for the other leg's range, which is a third state and not the mirror.
    # `no_sign` JOINED THE TRADE ON 2026-09-09. It is composed from `verdict_stability` and
    # rendered inside the withheld sentence, so a mirror that moved the stability block and left
    # this behind would render one leg's family under the other leg's sign clause -- the exact
    # third state this list exists to prevent, and the one the new rung is about.
    swap = ("resolved", "verdict_withheld_because", "verdict_stability", "redraw_band", "no_sign")
    for field in swap:
        mirrored_world[field], leg[field] = leg.get(field), mirrored_world.get(field)
    mirrored = gvad._current_world_clause(mirrored_world)
    assert mirrored != original, (
        "trading the two legs' verdicts changed nothing the producer renders, so the page does "
        "not distinguish which leg a verdict belongs to and neither could any rung over it")
    feed["headline"] = feed["headline"].replace(original, mirrored, 1)
    feed["current_world"] = mirrored_world
    rendered = _render(feed)["arms-headline"]

    # THE MIRROR PASSES. Both legs, both directions, through the same helpers the live rung uses.
    advantage_region, selection_region = _the_legs_own_regions(rendered, mirrored_world)
    _assert_the_verdict_belongs_to_the_leg_that_earned_it(
        mirrored_world, advantage_region, "the advantage")
    _assert_the_verdict_belongs_to_the_leg_that_earned_it(
        leg, selection_region, "the selection leg")
    _assert_the_headline_places_the_draw_in_its_family(
        mirrored_world, advantage_region, "the advantage")
    _assert_the_headline_places_the_draw_in_its_family(leg, selection_region, "the selection leg")
    # THE SIGN CLAUSE FOLLOWS THE LEG IT WAS MEASURED FOR. On the mirror the leg with no sign is
    # the ADVANTAGE's region, which is the state the live page has never been in -- so this is the
    # only subject on which the clause's attribution is tested in the direction it will one day
    # take.
    _assert_a_leg_with_no_sign_says_so_in_its_own_region(
        mirrored_world, advantage_region, "the advantage")
    _assert_a_leg_with_no_sign_says_so_in_its_own_region(
        leg, selection_region, "the selection leg")

    # AND THE SWAP IS CAUGHT. The same rendered page, judged against the feed it is NOT -- which
    # is the live feed, unmirrored. This is the poison round: it must fail, and it must fail for
    # attribution rather than for a missing figure, because every figure is still on the page.
    with pytest.raises(AssertionError, match="wrong figure"):
        _assert_the_verdict_belongs_to_the_leg_that_earned_it(
            cw, advantage_region, "the advantage")


def _feed_driven_to_the_ordering(state: str) -> tuple[dict, dict]:
    """The spoken feed re-stamped so the REAL producer computes `state`, with its clause recomposed.

    THE STAMPS ARE MOVED AND EVERY SENTENCE IS STILL THE PRODUCER'S. `_how_the_two_runs_order` and
    `_current_world_clause` are both called on the module under test, so what these rungs assert
    reaches a reader is prose this file never authored -- the distinction the sibling mutation rungs
    record as "a mutation-proven branch that never met the producer's real prose". What this helper
    fixes is only the two STAMPS, which is the input the four states are a function of.
    """
    from tools import generate_value_arms_data as gvad

    feed = copy.deepcopy(_feed_whose_current_world_block_speaks())
    cw = feed["current_world"]
    mine = cw.get("generated_at")
    assert mine, "the spoken block carries no stamp of its own, so no ordering can be driven from it"
    # THE CLAUSE THE HEADLINE ALREADY CARRIES, taken BEFORE the stamps move, because the spliced
    # headline is what the door renders. A helper that recomposed the clause and left the headline
    # alone would drive the producer correctly and assert against the page it did not change --
    # which is exactly the fail-open this rung's first run walked into.
    was = gvad._current_world_clause(cw)
    assert was and was in feed["headline"], (
        "the headline does not contain the clause its own producer composes from the same feed, so "
        "no ordering can be spliced into it")
    #: The other run's stamp that PUTS the pair in `state`, read against this block's own.
    theirs = {"later": "2016-01-01T00:00:00Z", "earlier": "2099-01-01T00:00:00Z",
              "same_stamp": mine, "unstated": None}[state]
    ordering = gvad._how_the_two_runs_order(mine, theirs)
    assert ordering["ordering"] == state, (
        "driving the pair with stamps {!r}/{!r} produced {!r} and not the {!r} this rung is "
        "about".format(mine, theirs, ordering["ordering"], state))
    cw.update({"run_ordering": ordering["ordering"],
               "is_the_later_run": ordering["is_the_later_run"],
               "how_the_two_runs_order": ordering["how_the_two_runs_order"],
               "superseded_generated_at": theirs})
    now = gvad._current_world_clause(cw)
    feed["headline"] = feed["headline"].replace(was, now, 1) if now else (
        feed["headline"].replace(was, "", 1))
    return feed, {"clause": now, "was": was, "ordering": ordering, "cw": cw}


def test_the_sentence_saying_WHICH_unorderable_state_the_page_is_in_reaches_the_reader():
    """`how_the_two_runs_order` must render on both states where the stamps do not order.

    THE DEFECT (2026-09-23, Lane 0). `_how_the_two_runs_order` split the ordering into four states
    and composed a sentence per state, and only `run_ordering` ever reached a reader -- through
    `_against_the_panels_figure`, and only on the branch where the two advantages are ARITHMETICALLY
    EQUAL. On every other branch the page printed one figure as a SMALLER or LARGER advantage than
    the other while its own payload said the two runs could not be ordered at all. Both halves were
    honest; the missing half is the one that says a DIRECTION is all the stamps license. The field
    was payload-only for the whole of its existence, and a payload field with no render site is a
    measurement the reader never receives.

    KEYED TO THE PARTITION AND NOT TO TODAY'S PAIR. The live publish is `earlier` today, so this
    asserts nothing about the live feed's own words -- it drives all four states through the real
    producer and the real door. The day `CURRENT_WORLD_THREE_ARM_PATH` moves onto a run that ties,
    this rung already covers the state the page enters, rather than being the edit that publish owes.

    EXACTLY ONE OF THE TWO REASONS, and this is the leg that is NOT a presence check in disguise.
    `same_stamp` and `unstated` are different reasons a reader cannot order two runs -- two files at
    one instant, and a stamp that could not be read -- with different remedies. Asserting merely
    that the two sentences DIFFER was the first draft of this leg and it was mutation-proved
    UNREACHABLE: the presence leg above already pins each state's page to that state's OWN producer
    sentence, so two distinct sentences rendered per state follows from it, and a render site
    collapsed to one sentence is caught by presence rather than here -- the flattering reading. That
    distinctness is a property of `_how_the_two_runs_order` and is controlled where it can fail, in
    `test_the_two_runs_ordering_has_a_state_for_every_shape_two_stamps_can_take`. What CANNOT be
    caught above is a render site that prints BOTH reasons on every unorderable state: presence
    passes on each, and the reader is handed two contradictory explanations of the same pair. So the
    assertion is that the other state's sentence is ABSENT.

    Fires on: dropping the render site; rendering it on the ordered states too (so the reader cannot
    tell a caveat from a recital); rendering both reasons at once; composing the clause without the
    sentence while keeping the figure.
    """
    seen = {}
    for state in ("same_stamp", "unstated"):
        feed, built = _feed_driven_to_the_ordering(state)
        clause = built["clause"]
        assert clause, (
            "the producer composed no current-world clause at all on {!r}, so the figure and its "
            "ordering both left the page".format(state))
        rendered = _render(feed)["arms-headline"]
        assert rendered.strip(), "the door rendered nothing where the headline goes"
        # THE PRODUCER'S OWN SENTENCE, ON THE PAGE, through the real door. Read from the payload and
        # never typed here, so this cannot pass against prose this file wrote.
        sentence = _door_prose(built["ordering"]["how_the_two_runs_order"])
        assert sentence in _door_prose(rendered), (
            "the feed states {!r} -- so the two runs on this page cannot be ordered -- and a reader "
            "met no sentence saying so; the page compared the two figures with nothing telling them "
            "the comparison is not a revision".format(state))
        seen[state] = (sentence, _door_prose(rendered))
    # ONE REASON PER PAGE. The sentence for the state the page is NOT in must be absent from it.
    for state, other in (("same_stamp", "unstated"), ("unstated", "same_stamp")):
        assert seen[other][0] not in seen[state][1], (
            "the page is in the {!r} state and also carries the sentence for {!r}, so a reader is "
            "given two different reasons the same pair cannot be ordered and no way to tell which "
            "one is true of the runs in front of them".format(state, other))
    # AND IT IS A CAVEAT RATHER THAN A RECITAL. On the two states the stamps DO order, the sentence
    # must be absent: `later` is already what "IN THE WORLD AS IT IS NOW" says, and `earlier`
    # withdraws the clause entirely. Without this leg the rung above passes on a producer that
    # prints the sentence unconditionally, which is a page that cries wolf on every render.
    for state in ("later", "earlier"):
        feed, built = _feed_driven_to_the_ordering(state)
        sentence = _door_prose(built["ordering"]["how_the_two_runs_order"])
        assert sentence not in _door_prose(built["clause"] or ""), (
            "the ordering sentence rendered on {!r}, where the two runs ARE ordered, so the page "
            "carries the caveat on every state and a reader cannot tell which ones it is about"
            .format(state))


def test_MUTATION_an_unbounded_current_figure_is_never_rendered_bare():
    """The rung above must red when the refusal is stripped from the clause but the figure stays.

    This is the mutation that matters, because it is the shape a well-meaning edit produces: the
    figure is the news, the caveat is long, and a page that keeps one and drops the other looks
    tidier and is the fail-open. Run against the builder rather than the door so it needs no
    browser, and asserted on the composed headline, which is what the door renders.
    """
    # THE PAIRING THAT MAKES THE CLAUSE EXIST, not `THREE_ARM_PATH` and its neighbour (2026-09-09).
    # This built its subject from the module's own primary path on the reasoning that a path
    # written down twice goes stale in one place. True, and it missed a second dependency: the
    # clause is composed only when the current-world block is the LATER of the two runs, and the
    # 21:01Z re-take was promoted onto that path. So the subject went silent and this rung red on
    # a page that had become MORE honest -- a control keyed to today's pairing rather than to the
    # property. `_feed_whose_current_world_block_speaks` names the pairing once, for both rungs.
    built = _feed_whose_current_world_block_speaks()
    headline = built["headline"]
    cw = built["current_world"]
    assert cw["available"], "the committed current-world artefact no longer names the live world"
    money = "£{:,.0f}".format(cw["value_advantage_gbp"])
    assert money in headline and "STATES NO VERDICT" in headline, (
        "the live builder does not put the current figure and its refusal in the headline "
        "together, so the rung above cannot be failed by separating them")

    # THE MUTATION: keep the figure, drop the refusal. The rung above must not survive it.
    #
    # EVERY OCCURRENCE, AND THE PUNCTUATION IS NOT PART OF THE SUBJECT (2026-09-04). This stripped
    # the phrase with a trailing colon and exactly once. Both facts were properties of the one
    # sentence the headline held when it was written: the clause now ends in a full stop, and the
    # headline carries TWO refusals, because the selection leg -- the only leg that could be value
    # created rather than moved -- gained its own bound and its own withheld verdict. A single
    # keyed replacement removed neither, and this rung's own last assertion is what caught it.
    mutated = headline.replace("THIS PAGE STATES NO VERDICT ON THAT FIGURE", "")
    assert money in mutated, "the mutation removed the figure too, so it tests nothing"
    assert "STATES NO VERDICT" not in mutated, (
        "the refusal survived its own removal -- the assertion in the rung above is satisfied by "
        "some other sentence, which makes it an equivalence rather than a control")


def _door_gbp(value) -> str:
    """The door's own `gbp()`, in Python, to the character.

    The page rounds with `Math.round` and formats with `toLocaleString("en-GB")`, and prints a
    real MINUS SIGN outside the £ for a negative leg. `round()` here would be banker's rounding
    and would disagree with the page on a half; `-£8,634` would disagree on the choosing leg,
    whose whole finding is that its re-draw family straddles zero. A control that reds because
    it formats differently from its subject is a control nobody keeps.
    """
    if value is None or not isinstance(value, (int, float)):
        return ""
    whole = math.floor(float(value) + 0.5)
    return ("−£" if whole < 0 else "£") + "{:,}".format(abs(whole))


def _current_world_contrasts(feed: dict) -> list:
    """(label, published draw, its re-draw family, the feed's own withheld reason) per contrast.

    Read from the FEED and in the same order the door builds them, so this control follows a
    publish that drops or adds a leg instead of reddening on it.
    """
    cw = feed.get("current_world") or {}
    out = [("The whole advantage", cw.get("value_advantage_gbp"),
            cw.get("verdict_stability") or {}, cw.get("verdict_withheld_because"))]
    for key, label in (("selection_leg", "… of which, the choosing"),
                       ("level_leg", "… of which, the price level")):
        leg = cw.get(key)
        if not leg:
            continue
        out.append((label, leg.get("figure_gbp"), leg.get("verdict_stability") or {},
                    leg.get("verdict_withheld_because")))
    return out


def _the_bands_own_rows(rendered: str, feed: dict) -> dict:
    """Split the band table into {label: that contrast's own row}, cut at the labels themselves.

    WHY A ROW AND NOT THE WHOLE TABLE (2026-09-08). This block became the band's ONE home the day
    the headline's prose recital of the same three numbers was retired, and the assertions that
    moved here came off PER-LEG REGIONS of that headline -- see
    `_assert_the_headline_places_the_draw_in_its_family`. A whole-table presence check would have
    been a strict weakening dressed as a move: three contrasts, nine edges, all asserted to be
    SOMEWHERE. That is this project's named fail-open the day a surface gains a second subject,
    and this table has three of them. The choosing leg's family centres BELOW zero while the whole
    advantage's centres above it, so a mean rendered under the wrong row tells a reader the
    opposite of the finding while every number is still on the page.

    THE BOUNDARY IS THE DOOR'S OWN ROW LABEL, taken from the same list the door builds its rows
    from, so a publish that drops or adds a leg moves this with it rather than reddening on it.

    CUT BELOW THE HEADER, AND THE LABELS RENDER MORE THAN ONCE. The block ends in a glossary that
    repeats every label with what that contrast means, so a naive first-index split would put the
    whole table in one row. The rows are the FIRST run of label occurrences after the header, in
    the feed's own order; the glossary is whatever comes after them, and it is where the last row
    is cut. Derived rather than assumed, so removing the glossary changes nothing here.

    AND THE REFUSAL IS THE POINT. A label the table does not render, or renders out of the feed's
    order, leaves neither this rung nor a READER able to say which contrast a cell belongs to, so
    it fails closed in those words rather than falling back to the whole table and quietly
    becoming the control it replaced.
    """
    labels = [label for label, *_ in _current_world_contrasts(feed)]
    #: The last cell of the door's own header row. Everything above it is the lede and the column
    #: names, and no contrast's figures are in it.
    head = "This draw sat"
    assert head in rendered, (
        "the band table rendered without its own column header, so there is no table here to "
        "attribute a row of")
    body = rendered.index(head) + len(head)
    marks = sorted((pos, label) for label in labels
                   for pos in (rendered.find(label, body),) if pos >= 0)
    assert [label for _, label in marks[:len(labels)]] == labels, (
        "the band table's first rows are not the contrasts the feed composes, in that order, so "
        "the slices below would attribute one contrast's family to another: feed {}, table "
        "{}".format(labels, [label for _, label in marks[:len(labels)]]))
    # WHERE THE LAST ROW STOPS. The next occurrence of any label after the final row is the
    # glossary repeating them, so the rows end there; with no glossary, they end at the text.
    after = [rendered.find(label, marks[-1][0] + len(marks[-1][1])) for label in labels]
    tail = min([pos for pos in after if pos >= 0] or [len(rendered)])
    rows = {}
    for i, (start, label) in enumerate(marks):
        rows[label] = rendered[start:marks[i + 1][0] if i + 1 < len(marks) else tail]
    return rows


def test_the_published_advantage_renders_beside_its_own_redraw_band(live):
    """Every contrast's re-draw family -- LOWEST, MEAN and HIGHEST -- reaches the reader.

    THE DEFECT (2026-09-08, measured before it was fixed). The band did reach the page: the
    generator composes `redraw_min_gbp`, `redraw_max_gbp` and `redraw_mean_gbp` into `headline`
    and the door renders that string. But it reached it as ONE OPAQUE SENTENCE, and only two of
    those five numbers had a control -- the sibling rung above asserts min and max and nothing
    asserted the mean. So the pre-registered prediction was: strip `Those re-draws average GBP X`
    from the live feed's headline, re-render the real door, and the whole of this file stays
    green. It did: 84 passed, 1 skipped. The LEVEL leg's centre (GBP 3,312) reached no reader at
    all, because its clause is composed by `_composition_in_this_world`, which prints that leg's
    range and its sign change and not its middle.

    WHY THE MEAN IS THE NUMBER THAT MATTERS. The range on its own is the flattering reading. A
    reader told the advantage spans GBP 451 to GBP 2,434 still takes the published GBP 2,336 as
    the answer; told the same family averages GBP 1,451, they can see the run drew near the top.
    On the choosing leg -- the only leg on this page that could be value CREATED rather than
    moved -- the family's centre is NEGATIVE (-GBP 1,861) while the published draw is +GBP 2,177.
    That is the whole finding, and it is invisible from min and max alone.

    AND THIS IS NOW THE BAND'S ONLY HOME, so this rung is the whole of its control. Later the
    same day the headline's recital was retired: it stated the same three numbers as one string
    that could not be partially failed, edited on different days from the cells beside it, which
    is the VAT shape CLAUDE.md names by its cost. What the headline kept is the PLACEMENT -- a
    reading of the family, not a member of it -- and the two statements of that one word are
    asserted to agree at the foot of this rung.

    SO THE ASSERTIONS ARE PER ROW, not per table. They arrived here off per-LEG regions of the
    headline; moving nine edges across three contrasts onto a whole-table presence check would
    have been a weakening dressed as a move, and this page has three subjects whose families sit
    on opposite sides of zero. See `_the_bands_own_rows`.

    KEYED TO THE PROPERTY, NOT TO TODAY'S ANSWER. Every figure is read from the feed. A re-run
    that moves all of them leaves this green; a publish that drops a leg drops its row here too;
    a contrast with no re-draw family must say NOT RE-DRAWN, WITH THE FEED'S OWN REASON, rather
    than render a blank beside a bare figure, because an empty band column reads as a band of zero
    and an amber word with no cause behind it makes "nobody re-drew" and "the re-draws agree" one
    state.

    Fires on: deleting the `#arms-redraw` render; dropping the mean column; rendering the band
    for the whole advantage only; formatting a negative leg so its own family's sign is lost;
    rendering one contrast's family in another contrast's row.
    """
    feed = _live_feed()
    rendered = live["arms-redraw"]
    assert rendered.strip(), "the door rendered nothing where the re-draw band goes"

    cw = feed.get("current_world") or {}
    if not cw.get("available"):
        # FAIL CLOSED. No current-world figure means no band to show, and the page says that
        # rather than rendering an empty table a reader would read as "no spread".
        assert "No re-draw band is shown" in rendered, (
            "the feed states no current-world contrast and the band block said nothing about "
            "why it is empty")
        return

    rows = _the_bands_own_rows(rendered, feed)
    for label, figure, stability, withheld in _current_world_contrasts(feed):
        # EACH CONTRAST JUDGED IN ITS OWN ROW, never on the whole table -- see
        # `_the_bands_own_rows`. This is where the per-leg attribution the headline used to carry
        # now lives, because this is where the numbers now live.
        row = rows[label]
        money = _door_gbp(figure)
        assert money and money in row, (
            "{!r} rendered in the band table without its own published draw ({}), so the band "
            "bounds nothing a reader can see".format(label, money))
        if not stability.get("checked"):
            assert "NOT RE-DRAWN" in row, (
                "{!r} carries no re-draw family and the page did not say so; a figure beside an "
                "empty band reads as a figure whose band is zero".format(label))
            # AND THE REASON, IN THAT ROW. "Nobody re-drew this" and "the re-draws agree" are
            # different states, and an amber word with no cause behind it renders them as one.
            why = stability.get("why_not")
            assert not why or _door_prose(why) in row, (
                "{!r} says NOT RE-DRAWN and the feed's own reason for it ({!r}) is not in that "
                "row, so the reader is told there is no family and not why".format(label, why))
            continue
        for edge in ("redraw_min_gbp", "redraw_mean_gbp", "redraw_max_gbp"):
            value = stability.get(edge)
            assert isinstance(value, (int, float)), (
                "{!r} claims a checked re-draw family carrying no {}, so the band is "
                "unfalsifiable".format(label, edge))
            assert _door_gbp(value) in row, (
                "{!r} rendered without its {} ({}) -- the reader met the winner of the re-draw "
                "and not the re-draw".format(label, edge, _door_gbp(value)))
        # THE ONE THING THIS PAGE DERIVES, CHECKED AGAINST THE FEED'S OWN WORD. The door compares
        # the published draw with the mean to say where in its family it fell; the generator says
        # the same thing in prose inside `verdict_withheld_because`. Two statements of one fact
        # is the shape that rots -- so they are asserted to agree rather than left to. It is also
        # the ONLY thing this page still says twice: the three edges were retired from the
        # headline on 2026-09-08 and the placement was kept, because it is a reading of the family
        # rather than a member of it and no cell carries it.
        mean = float(stability["redraw_mean_gbp"])
        expected = ("ABOVE the centre" if float(figure) > mean
                    else "BELOW the centre" if float(figure) < mean else "AT the centre")
        assert expected in row, (
            "{!r} rendered its family without saying the published draw sat {}".format(
                label, expected))
        if isinstance(withheld, str) and "the centre of its own family" in withheld:
            side = expected.split()[0]
            assert "sits {} the centre".format("exactly AT" if side == "AT" else side) in withheld, (
                "the band table says the {!r} draw sat {} its family and the feed's own prose "
                "says otherwise -- one page, two answers".format(label, side))


def test_MUTATION_a_figure_whose_family_is_missing_never_renders_bare(live):
    """The rung above must be failable by taking the band away, not only by the page being right.

    Run against the DOOR rather than the builder, because the subject is the render: a feed whose
    contrasts carry no `verdict_stability` is exactly the state the page was in for every leg
    before 2026-09-08, and the question is what a reader meets then. The published figures must
    survive the mutation -- otherwise the mutation removed the subject and proves nothing.

    R15, run and reverted against the live door on 2026-09-08:
      * delete `$("arms-redraw").innerHTML = redrawBand(d.current_world);` ->
        `test_the_published_advantage_renders_beside_its_own_redraw_band` reds on the empty panel.
      * drop the mean column from `redrawBand` -> the same rung reds on `redraw_mean_gbp`.
      * render the band for the whole advantage and neither leg -> reds on the choosing row.
    """
    # ON THE BOUNDED FIXTURE (2026-10-04): the QEP pair publishes no family, so on the live feed
    # the mean this rung removes is already absent and `'' not in rendered` cannot fail.
    base = _feed_whose_current_world_block_speaks()
    base_rendered = _render(base)["arms-redraw"]
    feed = copy.deepcopy(base)
    cw = feed.get("current_world") or {}
    if not cw.get("available"):
        pytest.fail("the bounded fixture carries no current-world contrast, so there is no band "
                    "to remove")
    cw.pop("verdict_stability", None)
    for key in ("selection_leg", "level_leg"):
        if cw.get(key):
            cw[key].pop("verdict_stability", None)
    rendered = _render(feed)["arms-redraw"]

    assert _door_gbp(cw.get("value_advantage_gbp")) in rendered, (
        "the mutation removed the figure as well as its family, so it tests nothing")
    assert "NOT RE-DRAWN" in rendered, (
        "a contrast with no re-draw family rendered without saying so -- the fail-open this "
        "whole block exists for")
    live_mean = ((base.get("current_world") or {}).get("verdict_stability") or {}).get(
        "redraw_mean_gbp")
    assert live_mean is not None, "the bounded fixture carries no re-draw mean to remove"
    assert _door_gbp(live_mean) not in rendered, (
        "the mean survived the removal of the family it comes from, so the assertion in the rung "
        "above is satisfied by some other text and is an equivalence, not a control")
    assert base_rendered != rendered, (
        "the door rendered the same band with and without the re-draw families, so it is not "
        "reading them")


# ── can the company order who leaves ─────────────────────────────────────────────────────────
#
# THE READING THE WHOLE THESIS TURNS ON, and until 2026-08-31 it reached no reader. The claim
# under test is that the advantage comes from INFERENCE and never from ACCESS; the SVT route is
# the one population where that sentence is measurable, because the belief is formed after the
# roll, on a route it does not seed, and the world's own hazard is scored on the same rows. The
# reading moved 0.4691 -> 0.5482 per exposure-day against a ceiling of 0.6091 that clears, and
# it lived in two staging documents and a design note while `site/` carried only the superseded
# figure inside a lane-claim string.
#
# R15 -- the mutations, each run and reverted:
#   * publish `belief_auc` instead of `exposure_offset.belief_auc_per_exposure_day` ->
#     `test_the_superseded_uncorrected_reading_never_reaches_the_reader` reds. This is the one
#     that matters: the uncorrected figure CLEARS its null and reads "the belief orders who
#     leaves", and this project has already published that mistake once.
#   * drop the ceiling row from the render -> `test_the_belief_reaches_the_reader_beside_its
#     _ceiling_and_never_alone` reds.
#   * render `inside_the_null` with a two-branch ternary -> `test_an_arm_with_no_interval_renders
#     _unknown_and_never_the_flattering_reading` reds.
#   * return early when `svt_drift_belief.available` is false ->
#     `test_an_unavailable_reading_renders_its_reason_and_never_an_empty_block` reds.
# The null rung is `test_a_reading_that_clears_its_null_is_not_reported_as_cannot_tell`: it must
# stay green throughout, because every mutation above is about what a reader meets and none of
# them is about a belief that actually works.


def _svt(feed: dict) -> dict:
    block = feed.get("svt_drift_belief") or {}
    if not block.get("available"):
        pytest.fail("the live feed carries no SVT belief reading ({}), reported as a failure "
                    "and never skipped".format(block.get("why")))
    return block


def test_the_belief_reaches_the_reader_beside_its_ceiling_and_never_alone(live):
    """A belief's AUC means nothing without the one a perfect reader of this world would reach.

    0.548 looks like a result on its own and is a failure against a ceiling of 0.609 that clears.
    Both figures, on the page, or the reading is not published.

    Fires on: dropping the ceiling row, or rendering the arms without it.
    """
    block = _svt(_live_feed())
    rendered = live["arms-svt-belief"]
    belief = block["arms"][0]

    assert "{:.4f}".format(belief["per_exposure_day"]) in rendered, (
        "the company's belief about the route carrying most of its departures is not on the page")
    assert "{:.4f}".format(block["ceiling"]) in rendered, (
        "the belief is published without the ceiling it is a failure against, so a reader cannot "
        "tell a shortfall from a result")
    assert "{:.4f}".format(block["ceiling_null_low"]) in rendered, (
        "the ceiling is published without the interval that makes it a signal rather than a "
        "number")


def test_a_ceiling_verdict_whose_world_is_unknown_is_withheld_where_the_reader_sees_it(live):
    """A RESOLVED DIRECTION MAY NOT BE READ OFF AN ARTEFACT THAT NAMES NO WORLD.

    THE DEFECT. `svt_drift_belief_grade.json` carries neither `world_identity` nor
    `generated_at`. The page rendered `ceiling_clears` from it as a green "the signal is there"
    -- a resolved direction -- two paragraphs under a headline stating that no direction on this
    page may be read as resolved, because the departure level decides how much signal there is
    to find and this grade cannot say which level it was measured over. Every other bound on
    this page was made to name its world on 2026-09-04; this block was the one left, and it is
    the one that RESOLVES rather than refuses, so it failed open in the flattering direction.

    THE THIRD STATE IS THE POINT. Withholding the verdict as `False` would render "no signal
    established", which reads as a grading that came back empty. It did not come back empty --
    it was never placed in a world. The two must not collapse.

    Fires on: restoring the two-branch ternary in `arms-svt-belief` (the null then renders as
    "no signal established"); dropping `ceiling_verdict_withheld_because` from the render;
    or publishing `clears_the_null` unconditionally in `_svt_drift_belief`.

    WHAT THIS DELIBERATELY DOES NOT ASSERT, so nobody re-adds it: that the ceiling and its
    interval survive the withholding. Blanking that row reds
    `test_the_belief_reaches_the_reader_beside_its_ceiling_and_never_alone` above -- verified by
    mutation, not assumed -- and a second control over one property is the duplication this
    repository names as a defect in its own right.
    """
    block = _svt(_live_feed())
    rendered = live["arms-svt-belief"]

    if block.get("measured_in_world"):
        pytest.skip("the grade now names world {}, so the verdict is legitimately stated and "
                    "this control has nothing to withhold".format(block["measured_in_world"]))

    assert block["ceiling_clears"] is None, (
        "the grade names no world, so the ceiling's DIRECTION must be withheld as None -- "
        "False would say the ceiling was graded and did not clear, which is a different claim")
    assert "the signal is there" not in rendered, (
        "the page states a resolved direction off a grade that cannot say which world it was "
        "measured in -- the exact reading the headline above it refuses")
    assert "no signal established" not in rendered, (
        "the withheld verdict rendered as a grading that came back empty; 'we cannot say which "
        "world this was graded in' and 'it does not clear' are different states")
    assert "world unknown" in rendered.lower(), (
        "nothing in the verdict cell tells a reader the direction was withheld")
    assert "names no world" in rendered.lower(), (
        "the verdict is withheld and the reason is not on the page beside it, which is a "
        "refusal a reader cannot check")


def test_the_reading_inside_its_null_says_we_cannot_tell_where_a_reader_sees_it(live):
    """The director's words, on the surface, not in a footnote.

    "If the concordance sits inside its null, the page says we cannot tell, in those words."
    The belief reads 0.5482 inside [0.4125, 0.5866], so the page must say so.

    Fires on: rendering the table without the sentence, or softening the phrase.
    """
    block = _svt(_live_feed())
    rendered = live["arms-svt-belief"]

    assert block["arms"][0]["inside_the_null"] is True, (
        "this control assumes the belief still cannot be told from chance; if that changed, the "
        "reading is a FINDING and this test must be rewritten deliberately rather than deleted")
    assert "we cannot tell" in rendered.lower(), (
        "the belief sits inside its null and the page does not say we cannot tell, in those words")


def test_the_superseded_uncorrected_reading_never_reaches_the_reader(live):
    """THE MISTAKE THIS PROJECT HAS ALREADY MADE ONCE, and the reason the offset key is the only
    quotable one.

    The artefact carries a bare `belief_auc` of 0.6220 that CLEARS its null and reads "the belief
    orders who leaves", beside a per-exposure-day reading of 0.5482 that does not. Cap segments
    run 1-92 days, so the bare figure credits the belief with what the billing calendar was
    doing. `delivery.json.what_it_got_wrong` records the uncorrected 0.6054 having been published
    where the offset 0.4691 belonged.

    Fires on: publishing `belief_auc` in place of the offset reading.
    """
    rendered = live["arms-svt-belief"]
    route = (json.loads(
        (SITE.parent / "docs" / "observability" / "svt_drift_belief_grade.json")
        .read_text(encoding="utf-8")).get("per_route") or {}).get("svt_segment") or {}
    for arm in route.get("company_belief") or []:
        if not arm.get("available") or arm.get("belief_auc") is None:
            continue
        assert "{:.4f}".format(arm["belief_auc"]) not in rendered, (
            "the SUPERSEDED uncorrected reading for `{}` is on the page. It clears its null and "
            "the quotable one does not, so a reader meets the flattering half of a figure the "
            "artefact itself withdrew".format(arm.get("field")))


def test_an_arm_with_no_interval_renders_unknown_and_never_the_flattering_reading():
    """A missing bound is a third state, not a pass.

    An arm whose null could not be computed has not cleared anything. A two-branch ternary would
    print "orders who leaves" for it, which is the fail-open direction on the one figure this
    page exists to bound.

    Fires on: rendering `inside_the_null` with `v ? ... : ...`.
    """
    feed = copy.deepcopy(_live_feed())
    _svt(feed)["arms"][0]["inside_the_null"] = None
    feed["svt_drift_belief"]["arms"][0]["null_95_low"] = None
    feed["svt_drift_belief"]["arms"][0]["null_95_high"] = None

    rendered = _render(feed)["arms-svt-belief"]

    assert "no interval" in rendered.lower(), (
        "an arm carrying no null renders no third state, so a reader cannot tell an unbounded "
        "reading from a bounded one")
    assert "orders who leaves" not in rendered.split("no interval")[-1].lower(), (
        "an arm with no interval is reported as having cleared one -- the fail-open reading")


def test_an_unavailable_reading_renders_its_reason_and_never_an_empty_block():
    """THE NULL RUNG FOR THE ABSENCE. An unavailable check is a failed check.

    A publish that could not produce the reading must say so with its reason. An omitted
    paragraph and a discharged caveat look identical to a reader, which is exactly how this
    reading went unpublished for a day in the first place.

    Fires on: returning early when `available` is false.
    """
    feed = copy.deepcopy(_live_feed())
    feed["svt_drift_belief"] = {
        "available": False,
        "why": "the belief grade artefact could not be read for this publish",
        "sentence": ("On whether the company can order who leaves the standard variable tariff, "
                     "we cannot tell: the artefact could not be read."),
        "arms": [],
        "ceiling": None,
    }

    rendered = _render(feed)["arms-svt-belief"]

    assert "we cannot tell" in rendered.lower(), (
        "an unproducible reading renders no verdict at all, so the page falls silent instead of "
        "failing closed")
    assert "could not be read" in rendered.lower(), (
        "the page reports an absence without its reason, so a reader cannot tell a broken "
        "producer from a belief nobody has built")


def test_a_reading_that_clears_its_null_is_not_reported_as_cannot_tell():
    """THE NULL RUNG. This block must be able to report a SUCCESS.

    A control that can only ever say "we cannot tell" is pinned to today's answer, not to the
    property -- it would stay green while the belief became genuinely good and go red for the
    right reason never. Driven with an arm moved above its own interval.
    """
    feed = copy.deepcopy(_live_feed())
    arm = _svt(feed)["arms"][0]
    arm["per_exposure_day"] = 0.7100
    arm["inside_the_null"] = False
    arm["cannot_tell"] = None
    feed["svt_drift_belief"]["sentence"] = (
        "The company's belief about who leaves the standard variable tariff clears the interval "
        "a signal carrying no information reaches.")

    rendered = _render(feed)["arms-svt-belief"]

    assert "0.7100" in rendered, "a belief that cleared its null does not reach the page"
    assert "orders who leaves" in rendered.lower(), (
        "a belief that clears its null is not reported as clearing it, so this block cannot "
        "publish a success and its failures mean nothing")


# ---------------------------------------------------------------------------
# THE SECOND CUT REACHES THE READER -- method_skill.fixed_horizon
# ---------------------------------------------------------------------------
#
# The block above puts the SELECTION on the page: the concordance is computed over survivors and
# no book size fixes it. Having said that, a page showing only the survivor figure would be naming
# the flattering rung and choosing it in the same breath. `method_skill.fixed_horizon` is the cut
# that scores every PRICED decision -- a departure at the nothing it produced -- and until this
# block landed nothing under site/ read it, so the reader-facing half did not exist.
#
# THE KILLER AIMED AT HERE is the one the survivorship block was corrected for: every run on disk
# predates this estimand, so the live feed is in the WITHHELD branch and every control that only
# looked at the live page would pass against a door with no available branch at all. Reachability
# is therefore proven FIRST, through both producers, before anything grades what the page says.


def _fixed_horizon_feed(log, records, events=None):
    """A live feed whose fixed-horizon block was composed by BOTH producers, end to end.

    No count, leg or verdict is written here. `run_value_cycle_ab.method_skill` is what a run
    writes into its artefact and `generate_value_arms_data._skill_fixed_horizon` is what the feed
    carries, so driving the door through both is the only version of this control that can tell
    "the page reads the run" from "the page prints a string a test handed it".
    """
    from tools.generate_value_arms_data import _skill_fixed_horizon
    from tools.run_value_cycle_ab import method_skill

    phase2b = {"value_arm_log": log, "all_records": records}
    if events is not None:
        phase2b["customer_events"] = list(events)
    # THE WHOLE `method_skill` BLOCK, as `_method_skill` hands it over in production. It used to
    # be `{"fixed_horizon": produced}`, which was enough for the legs and blind to everything the
    # block says about the SURVIVOR cut beside them -- `_control_leg_agreement` compares the two
    # and would have had no headline spread to compare against, in the harness only.
    whole = method_skill({"phase2b": phase2b})
    feed = copy.deepcopy(_live_feed())
    feed["method_skill"]["fixed_horizon"] = _skill_fixed_horizon(whole)
    return whole["fixed_horizon"], feed


def _fh_produced_ms(log, records, events=None):
    """The run's own `method_skill` block, for controls that need to perturb it before the feed."""
    phase2b = {"value_arm_log": log, "all_records": records}
    if events is not None:
        phase2b["customer_events"] = list(events)
    from tools.run_value_cycle_ab import method_skill
    return method_skill({"phase2b": phase2b})


def _fh_feed_from_ms(ms):
    """A live feed whose fixed-horizon block was composed from `ms` by the real producer."""
    from tools.generate_value_arms_data import _skill_fixed_horizon

    feed = copy.deepcopy(_live_feed())
    feed["method_skill"]["fixed_horizon"] = _skill_fixed_horizon(ms)
    return feed


def _fh_settled(account, *, paid, net, mwh=10.0, on="2022-06-01"):
    return {"customer_id": account, "settlement_date": on, "commodity": "electricity",
            "consumption_kwh": mwh * 1000.0, "revenue_gbp": paid,
            "margin_gbp": net, "net_margin_gbp": net}


def _fh_priced(account, margin, term="2022-01-01"):
    return {"customer_id": account, "term_start": term,
            "chosen_margin_gbp_per_mwh": margin, "believed_p_retain": 0.9}


def _fh_book():
    """Four settled decisions, one departure, and a settled book that runs past every horizon.

    The SPECTATOR row belongs to an account the arm never priced, so it moves the observation end
    and nothing else -- censoring and scoring have to be separable or the fixture cannot tell a
    run-length artefact from a departure, which is the distinction the whole block publishes.
    """
    log = [_fh_priced("A%d" % i, 1.0 + i) for i in range(4)]
    records = [_fh_settled("A%d" % i, paid=2000.0, net=100.0 * (i + 1)) for i in range(4)]
    records.append(_fh_settled("SPECTATOR", paid=1.0, net=1.0, on="2024-01-05"))
    # A0 renews again and leaves at that renewal: the term settles nothing, so the concordance
    # drops it and this estimand scores it at the 0.0 it produced.
    log.append(_fh_priced("A0", 99.0, term="2023-01-01"))
    events = [{"customer_id": "A0", "event_date": "2023-01-01", "event_type": "churned"}]
    return log, records, events


def test_the_unselected_cut_CAN_reach_the_reader_at_all():
    """REACHABILITY FIRST, before anything asserts what the block says.

    The live feed is in the WITHHELD branch -- no run on disk carries the estimand -- so every
    control below would pass against a door that rendered the refusal unconditionally and had no
    available branch at all. `survived` means two opposite things when the branch was never
    reached, so this drives it explicitly.

    Fires on: a door that renders only the refusal; on the block wired to `msk.survivorship`
    rather than `msk.fixed_horizon`, which would render nothing here.
    """
    produced, feed = _fixed_horizon_feed(*_fh_book())
    assert produced["available"] is True, "the fixture never reached the available branch"
    assert produced["decisions_scored_at_zero_because_the_term_settled_nothing"] == 1, (
        "the fixture never reached the departure this estimand exists to score")
    rendered = _text(_render(feed)["arms-method"])

    assert "And the same question over every decision the arm priced?" in rendered
    # BOTH POPULATIONS NAMED, which is the item's own acceptance test.
    assert "5 of 5 priced decisions are scored here" in rendered
    assert "1 of them at the nothing their term produced" in rendered


def test_the_page_shows_the_BRIDGE_and_not_only_the_headline():
    """WITHOUT THE MIDDLE LEG THE READER ATTRIBUTES THE WHOLE MOVE TO SURVIVORSHIP.

    Two things differ between the concordance above and the figure here -- the POPULATION and the
    UNIT, because a household that left has no counterfactual over the horizon. A page showing
    only the two endpoints invites exactly the attribution this project's own rule forbids: when a
    result moves and more than one thing changed, you cannot say which did it.

    So all three nested legs are on the surface, each with the population it was computed over.

    Fires on: rendering only `fh.concordance`; on the legs table dropping the pounds-over-settled
    row, which is the only one that isolates the unit.
    """
    produced, feed = _fixed_horizon_feed(*_fh_book())
    rendered = _text(_render(feed)["arms-method"])
    legs = produced["legs"]

    for key in ("the_published_population_ratio_outcome", "settled_only_ratio_outcome",
                "settled_only_pounds_outcome", "every_priced_decision_pounds_outcome"):
        assert ("%.4f" % legs[key]["concordance"]) in rendered, key
    assert "CENSORING alone" in rendered
    assert "the UNIT change alone" in rendered
    assert "the POPULATION change alone" in rendered
    # The verdict the producer composed FROM those legs, not a sentence this page types.
    assert produced["reading"][:60] in rendered
    # ...and the bound, which is a DIFFERENT bound from the concordance's and is the declared
    # weakness of this cut. A figure whose weakness lives only in a docstring is published without
    # it, so its absence from the page is the defect this leg names.
    assert "carries account SIZE" in rendered or "POUNDS" in rendered


def test_WHICH_of_the_four_cuts_can_see_the_departures_reaches_the_reader():
    """THE DEFECT THIS EXISTS FOR, and it was live and it was read by a reader (2026-09-09).

    The survivorship block tells the reader that `method_skill.concordance` is computed over
    households that STAYED. The bridge table then shows four concordances over four populations,
    and nothing between them said which of the four inherited that conditioning. A Lane 0 item
    read the page in exactly that state and concluded all four did -- *"every one of those four
    numbers, INCLUDING the worse-than-chance estimand, is a statement about survivors and not
    about the book"*. Three are. The estimand is not, and that is the only reason it was built:
    the page was carrying its own best evidence and had no way to show it.

    So the count each cut can see is a COLUMN, rendered per row from that row's own measured
    number, and the verdict beneath it is the producer's sentence rather than one typed here.

    Driven through BOTH producers on a book with a real departure, so a pass is evidence the page
    read the run.

    Fires on: the column being dropped; on every row being given the estimand's count; on the
    survivor rows rendering a bare 0 that a reader cannot tell from "not measured".
    """
    produced, feed = _fixed_horizon_feed(*_fh_book())
    conditioning = produced["leg_conditioning"]
    rendered = _text(_render(feed)["arms-method"])

    # REACHABILITY FIRST: the fixture must actually contain a departure the estimand admits, or
    # every assertion below passes against a block that always says the flattering thing.
    assert conditioning["available"] is True
    assert conditioning["priced_decisions_the_world_recorded_as_a_departure"] == 1
    assert conditioning["the_estimand_admits_the_departures"] is True

    assert "Departures this cut can see" in rendered
    # The estimand's row can see the departure; the three survivor rows cannot. Both readings are
    # on the surface, in the cells, next to the numbers they qualify.
    assert "1 of 1" in rendered
    assert "0 of 1" in rendered
    # ...and the verdict the producer composed from those counts, never a sentence this page types.
    assert conditioning["reading"][:60] in rendered
    assert "is not a survivor cut" in rendered


def test_a_feed_that_never_measured_the_conditioning_says_so_and_never_renders_a_ZERO():
    """FAIL CLOSED AT THE SURFACE, and this is the fail-open the column could most easily become.

    "This cut can see 0 of the departures" and "we were not told who left" render as the same
    cell to a reader if the absence is allowed to reach the page as a number. The second is what
    every feed generated before this split carries, and printing 0 for it would tell a reader
    that ALL FOUR cuts are survivor cuts -- the single most misleading thing this table could
    say, and the exact claim the block exists to refute.

    Fires on: `departures()` defaulting to 0 or to a dash; on the refusal omitting its reason;
    on the verdict paragraph rendering the available branch's sentence for an absent split.
    """
    produced, feed = _fixed_horizon_feed(*_fh_book())
    assert produced["leg_conditioning"]["available"] is True, "reachability, before the absence"

    blind = copy.deepcopy(feed)
    blind["method_skill"]["fixed_horizon"].pop("leg_conditioning", None)
    rendered = _text(_render(blind)["arms-method"])

    assert "not measured" in rendered
    assert "Which of these four cuts can see the households that left?" in rendered
    assert "regenerating the feed" in rendered
    # The number the available branch produces must be GONE, or the absence rendered as an answer.
    assert "0 of 1" not in rendered
    assert "1 of 1" not in rendered
    assert "is not a survivor cut" not in rendered


def test_the_conditioning_column_on_the_LIVE_feed_carries_THAT_FEEDS_own_state():
    """THE LIFT, and every other control on this column is blind to it.

    The two tests above drive the door through `_fixed_horizon_feed`, which BUILDS a feed. They
    establish that the door renders a conditioning block correctly and they establish nothing
    about whether the block `site/data/value_arms.json` actually carries reaches the page -- a
    door test that builds its own feed controls the RENDER, not the LIFT. That gap is not
    hypothetical here: this column's whole purpose is to say which state the published run is in,
    and the published run changes by a file copy that touches no source and runs no test.

    KEYED TO THE PROPERTY, NOT TO TODAY'S ANSWER, which is the only reason it can be written now.
    Today the live feed carries the named absence and this asserts the absence reached the reader
    WITH THE FEED'S OWN REASON. After a run carrying `method_skill.fixed_horizon.leg_conditioning`
    is promoted, the same test asserts the four measured counts reached the reader instead. A
    control pinned to today's state would go red on the promotion -- green when the claim rots and
    red when the page becomes more honest, which is exactly backwards.

    THE FAIL-OPEN THIS IS WRITTEN AROUND, found by writing it the naive way first: the door's
    absence branch carries its OWN fallback sentence (`|| "this page's own feed was generated
    before..."`), so if the lift broke completely -- the key gone from the feed -- "Not measured by
    this run." would still render and a test asserting only that string would pass on a page
    reading nothing at all. So the feed's reason is required to be NON-EMPTY before it is required
    to reach the reader, and that assertion is what makes this a lift control rather than a
    second copy of the render controls above.

    EACH CELL IS CHECKED ON ITS OWN ROW, and the first draft of this test did not do that. Written
    the obvious way -- `assert cell in rendered` for each leg -- it survived a door mutation that
    puts the ESTIMAND's cell on all four rows: three of the four legs carry the same count on
    every honest run, so "0 of 40" is somewhere in the text whatever row it came from, and a
    page-wide substring check is vacuous exactly when the table is telling the truth. So each cell
    is looked for in its own row's text slice, bounded by the two labels the door renders.

    ONE MUTATION SURVIVES AND IT IS AN EQUIVALENCE, recorded rather than left for a reader to
    assume the flattering answer. Changing a COUNT IN THE FEED -- giving the estimand the survivor
    rows' 0 -- does not fire this test, and cannot: the subject here is the CORRESPONDENCE between
    the feed and the page, so a feed-side edit moves both sides together and they still agree.
    That is the control working, not a hole in it. What separates the two readings is the
    door-side twin of the same mutation (the page attributing one leg's count to another row),
    and that one kills. A feed publishing a wrong count is a different defect with a different
    owner, and `_leg_conditioning`'s own producer suite is where it is refused.

    Fires on: the column disappearing; on the page rendering counts the feed did not measure or an
    absence when it did; on any leg's cell carrying another leg's count; on the verdict paragraph
    being a sentence typed here rather than the producer's; on the feed's own reason not reaching
    a reader in the absence state.
    """
    feed = _live_feed()
    lc = (((feed.get("method_skill") or {}).get("fixed_horizon") or {})
          .get("leg_conditioning") or {})
    rendered = _text(_render(feed)["arms-method"])

    # THE COLUMN ITSELF, asserted before either branch, because "the page dropped the column" and
    # "the page is in the other state" are different defects and only one of them is about the feed.
    assert "Departures this cut can see" in rendered

    if lc.get("available"):
        by_leg = lc.get("by_leg") or {}
        # REACHABILITY BEFORE THE READING. A block that measured no legs would satisfy every
        # assertion in the loop below by never entering it.
        assert len(by_leg) == 4, "the split names four legs or this branch asserts nothing"
        total = lc["priced_decisions_the_world_recorded_as_a_departure"]
        # The table's own row order, each leg named beside the label the door renders for it. The
        # cell sits before its label in the row, so a leg's slice runs from the previous label to
        # this one.
        #
        # THE SPACE BEFORE THE COMMA IS NOT A TYPO. The door emphasises a word mid-label
        # (`term <strong>settled</strong>,`) and `_text` replaces each tag with a space, so what a
        # reader's text stream carries is "term settled , on the ratio". Written the way the
        # source reads, these labels match nothing and the whole branch reds -- which is how they
        # were found, by running the poison round before trusting the battery.
        rows = (("the_published_population_ratio_outcome",
                 "every decision whose term settled , on the ratio"),
                ("settled_only_ratio_outcome",
                 "the same, less the terms whose 365 days had not closed"),
                ("settled_only_pounds_outcome", "those decisions, in pounds"),
                ("every_priced_decision_pounds_outcome",
                 "every decision the arm priced , in pounds"))
        cursor = rendered.index("Departures this cut can see")
        for name, label in rows:
            assert name in by_leg, "the split names no leg {}".format(name)
            here = rendered.find(label, cursor)
            assert here > -1, (
                "the page renders no row labelled {!r}, so no cell can be attributed to leg "
                "{}".format(label, name))
            leg = by_leg[name]
            cell = "{} of {}".format(leg["of_those_the_world_recorded_as_a_departure"], total)
            assert cell in rendered[cursor:here], (
                "leg {} measured {!r} and its own row on the page reads {!r}".format(
                    name, cell, rendered[cursor:here]))
            cursor = here + len(label)
        # ...and the verdict COMPOSED from those counts, never a sentence this page types.
        assert lc["reading"][:60] in rendered
        assert "Not measured by this run." not in rendered
    else:
        reason = lc.get("reason") or ""
        # THE NON-EMPTY LEG IS THE WHOLE CONTROL -- see the docstring. Without it the door's own
        # fallback sentence satisfies the assertion below on a feed carrying nothing.
        assert reason, ("the live feed neither measured the split nor said why, so the page's "
                        "'not measured' is the door's own sentence and no reader is being told "
                        "anything this run knows")
        assert reason[:60] in rendered
        assert "Not measured by this run." in rendered


def test_the_control_rows_AGREEMENT_is_not_published_as_corroboration():
    """TWO IDENTICAL INTERVALS ON ONE PAGE, AND A READER COUNTS THEM AS TWO.

    The bridge's first row is labelled "the figure above, rebuilt here as a control", and its
    interval matches the headline's to the last bit on every run this book has produced. That
    agreement is guaranteed: one permutation, one seed, one population, performed twice. Left
    unsaid, the page shows a reader what looks like two samples agreeing and is one arithmetic
    identity printed in two places -- the corroboration-from-a-shared-cause shape this file
    already refuses once, arriving on the surface a second way.

    ONE CONTROL OVER THE WHOLE PARTITION rather than a leg per branch: a block that printed "not
    corroboration" unconditionally would pass any single-branch test, and it is the FLATTERING
    reading in exactly one of the three states -- the one where the two paths disagree.

    Fires on: the sentence not reaching the reader; on it being a constant rather than derived
    from the run's own seed, draw count and population (the independent branch below); on the
    same-permutation-different-answer defect rendering as a caveat about sample size; on the
    amber styling applied unconditionally, which would make the emphasis say nothing.
    """
    ms = _fh_produced_ms(*_fh_book())
    leg = ms["fixed_horizon"]["legs"]["the_published_population_ratio_outcome"]
    assert leg["null_spread"]["available"] and ms["null_spread"]["available"], (
        "the fixture never permuted both sides, so nothing below is attributable")

    same = _text(_render(_fh_feed_from_ms(copy.deepcopy(ms)))["arms-method"])
    assert "that is NOT corroboration" in same
    assert "%d draws at seed %d" % (
        ms["null_spread"]["draws"], ms["null_spread"]["seed"]) in same.replace(",", "")
    assert "one computation agreeing with itself is arithmetic" in same

    # THE INDEPENDENT BRANCH, and it is what proves the sentence above is derived. A run whose
    # control leg is permuted at its own seed makes the agreement a real check, and the page has
    # to stop calling it arithmetic without anyone editing this file.
    independent = copy.deepcopy(ms)
    independent["fixed_horizon"]["legs"][
        "the_published_population_ratio_outcome"]["null_spread"]["seed"] += 1
    told = _text(_render(_fh_feed_from_ms(independent))["arms-method"])
    assert "the permutation seed differs" in told
    assert "NOT corroboration" not in told, (
        "the page called an independently permuted agreement arithmetic, so the sentence is a "
        "constant and not a reading of the run")

    # ...AND THE STATE NOBODY HAS SEEN: permuted identically, two different answers. That is a
    # defect in one of the two code paths and the page has to say so rather than soften it.
    broken = copy.deepcopy(ms)
    broken["fixed_horizon"]["legs"][
        "the_published_population_ratio_outcome"]["null_spread"]["null_95_interval"] = [0.2, 0.9]
    defect = _text(_render(_fh_feed_from_ms(broken))["arms-method"])
    assert "DEFECT, AND READ IT BEFORE THE TABLE" in defect
    assert "One of the two code paths is wrong" in defect

    # THE STYLING CARRIES THE MEANING and `_text` is blind to it, exactly as for the verdict
    # sentence above: the two states that qualify the table are amber, the one that makes the
    # agreement meaningful is not.
    def _paragraph_around(raw, phrase):
        at = raw.index(phrase)
        return raw[raw.rindex("<p", 0, at):raw.index("</p>", at)]

    assert "--amber" in _paragraph_around(
        _render(_fh_feed_from_ms(copy.deepcopy(ms)), raw=True)["arms-method"],
        "NOT corroboration")
    assert "--amber" not in _paragraph_around(
        _render(_fh_feed_from_ms(independent), raw=True)["arms-method"],
        "the permutation seed differs"), (
        "an agreement that IS a check was styled as a caveat, so the amber says nothing")


def test_a_censored_horizon_is_named_on_the_page_as_a_run_length_artefact():
    """A BOUND A LONGER RUN REMOVES, and the reader cannot tell it from a coverage gap by looking
    at the total. Rendered only when it exists, so the sentence cannot become furniture.

    Fires on: the censored count being folded into the excluded total on the surface; on the
    phrase appearing when nothing was censored.
    """
    log, records, events = _fh_book()
    # THE SAME BOOK OBSERVED A YEAR LESS FAR. The four 2022 terms still close inside it; A0's
    # 2023 renewal does not, so it is CENSORED rather than scored at the zero it would otherwise
    # have contributed. That is the whole distinction -- the same decision is a departure in one
    # observation window and an unfinished horizon in the other, and only the run's length
    # differs. A book where EVERYTHING is censored would render the refusal branch instead and
    # would prove nothing about this sentence.
    short = [r for r in records if r["customer_id"] != "SPECTATOR"]
    short.append(_fh_settled("SPECTATOR", paid=1.0, net=1.0, on="2023-06-01"))
    produced, feed = _fixed_horizon_feed(log, short, events)
    assert produced["available"] is True
    assert produced["excluded_by_reason"]["horizon_open_at_the_end_of_the_settled_book"] == 1
    assert produced["decisions_scored_at_zero_because_the_term_settled_nothing"] == 0
    rendered = _text(_render(feed)["arms-method"])
    assert "censored because their 365 days had not finished" in rendered
    assert "run-length artefact, not a poor outcome" in rendered

    # ...and it is ABSENT from the book where nothing was censored, or the phrase says nothing.
    _, whole = _fixed_horizon_feed(log, records, events)
    assert "censored because their 365 days had not finished" not in _text(
        _render(whole)["arms-method"])


def test_the_live_page_says_it_CANNOT_offer_the_unselected_cut_yet(live):
    """The branch the published feed is actually in, and it must be on the surface.

    Every run on disk predates the estimand, so the feed withholds it. A page that withheld the
    ABSENCE too would leave the concordance above -- which the block immediately before it has
    just told the reader is computed over survivors -- standing alone as though it were the whole
    answer. "Not available from this run" is a result and it belongs on the page.

    AND THE ABSENCE IS OURS. Unlike the survivorship split, nothing about the world blocks this:
    regenerating the feed from a run carrying the estimand is all it needs, and the refusal says
    so rather than implying a bound.

    Fires on: rendering the refusal into a footnote or not at all; on the refusal not naming its
    reason; on the question disappearing when there is no answer.
    """
    horizon = (_live_feed()["method_skill"] or {}).get("fixed_horizon")
    rendered = _text(live["arms-method"])

    # THE QUESTION IS ON THE PAGE IN BOTH STATES. Only the ANSWER is conditional.
    assert "And the same question over every decision the arm priced?" in rendered

    if horizon and horizon.get("available"):
        # THE BRANCH FLIPS THE DAY A RUN CARRIES THE ESTIMAND, and this control must not go red
        # for the reason it was built to want. Same subject, the other side of the partition.
        assert str(horizon["decisions_priced"]) in rendered
        return

    assert "Not available from this run" in rendered
    # THE REFUSAL NAMES THE REASON IT ACTUALLY HAS, and which of the two absences the feed is in
    # is not this control's to assume -- it FLIPPED under this test mid-turn, when a daemon
    # regenerated the feed with the landed producer and moved it from "no block at all" to "the
    # block, withheld with the run's own reason". A control pinned to either state would have gone
    # red for the wrong cause. Both branches are driven explicitly, from constructed feeds, in
    # `test_the_two_ABSENCES_are_told_apart_on_the_page`; this one asserts only that whichever
    # state the live page is in, its refusal carries that state's reason.
    if horizon and horizon.get("reason"):
        assert horizon["reason"][:60] in rendered
    else:
        assert "OURS" in rendered


def test_the_two_ABSENCES_are_told_apart_on_the_page():
    """MUTATION D4 SURVIVED FIRST, and it is the same three-state defect the survivorship block
    was corrected for -- found there by the commit gate, found here by a battery.

    There are two ways this cut can be missing and they are not one state. A feed generated before
    the producer existed carries no `fixed_horizon` key at all, and that absence is OURS: it needs
    a regenerated feed and nothing else. A feed that HAS the block and withholds it carries the
    run's own named reason -- a population that does not reconcile is a defect in the run, not a
    thing regenerating fixes. Rendering one sentence for both would tell a reader the wrong one is
    true half the time, and a refusal that does not name its reason is the one thing a refusal on
    this page may not be.

    Fires on: the door ignoring `fh.reason` and always printing the generic sentence.
    """
    from tools.generate_value_arms_data import _skill_fixed_horizon

    # THE RUN'S OWN REFUSAL, carried through the real producer rather than typed here.
    withheld = _skill_fixed_horizon({"fixed_horizon": {
        "available": True, "reconciles": False,
        "reconciliation": "4 scored + 1 excluded = 5 against 9 priced",
        "legs": {}}})
    feed = copy.deepcopy(_live_feed())
    feed["method_skill"]["fixed_horizon"] = withheld
    rendered = _text(_render(feed)["arms-method"])

    assert "Not available from this run" in rendered
    assert "does not add up" in rendered
    assert "9 priced" in rendered, "the run's own arithmetic never reached the reader"
    # ...and the OTHER absence's sentence is not what got printed, or the two are one state.
    assert "generated before the fixed-horizon estimand existed" not in rendered

    # The feed with no block at all still gets its own sentence, and it names whose problem it is.
    missing = copy.deepcopy(_live_feed())
    missing["method_skill"].pop("fixed_horizon", None)
    other = _text(_render(missing)["arms-method"])
    assert "generated before the fixed-horizon estimand existed" in other
    assert "does not add up" not in other


def _fh_ranked(descending: bool, n: int = 8):
    """A book the arm ranked PERFECTLY, one way or the other, on `n` decisions.

    Eight decisions is the smallest population whose permuted interval (0.214–0.786) a perfect
    ranking clears in EITHER direction, which is what makes both outer readings reachable from
    the real producer rather than from a hand-written leg. The margin rises across accounts; the
    net margin either falls with it (the arm's dearest prices produced least — the extracting
    book) or rises with it.
    """
    log = [_fh_priced("A%d" % i, 1.0 + i) for i in range(n)]
    records = [_fh_settled("A%d" % i, paid=2000.0,
                           net=100.0 * ((n - i) if descending else (i + 1)))
               for i in range(n)]
    records.append(_fh_settled("SPECTATOR", paid=1.0, net=1.0, on="2024-01-05"))
    return log, records, None


def test_NO_CUT_of_the_bridge_reaches_the_reader_without_the_interval_its_own_n_earns():
    """THE PROPERTY, at the surface where the defect actually bit.

    Until 2026-09-09 this table rendered four concordances over four populations and no interval,
    while the survivor cut a few hundred pixels above carried [0.4494, 0.5503], a p and a
    detectability block. The published estimand was 0.4209 on 161 decisions and the visible
    interval belonged to 168 different ones. Nothing stopped a reader subtracting.

    BOTH SIDES ARE DRIVEN. A leg with its own interval shows both; a leg whose run could not
    permute it shows WITHHELD and no number. A page that withheld everything would pass the
    second half alone, which is why the first half is asserted on the same feed.

    Fires on: the interval column dropped; on one interval broadcast across the rows; on a leg
    with no spread rendering its concordance anyway.
    """
    produced, feed = _fixed_horizon_feed(*_fh_book())
    rendered = _text(_render(feed)["arms-method"])

    assert "no-information signal reaches on THIS cut" in rendered
    for name, leg in produced["legs"].items():
        low, high = leg["null_spread"]["null_95_interval"]
        assert ("%.4f" % leg["concordance"]) in rendered, name
        assert ("%.4f–%.4f" % (low, high)) in rendered, name

    # A LEG WITH NO INTERVAL LOSES ITS NUMBER, and the page says which state it is in. The run's
    # own refusal is what travels: `_horizon_leg_published` withholds and this renders it.
    from tools.generate_value_arms_data import _skill_fixed_horizon
    stripped = copy.deepcopy(produced)
    bare_leg = stripped["legs"]["settled_only_pounds_outcome"]
    bare_leg.pop("null_spread")
    partial = copy.deepcopy(feed)
    partial["method_skill"]["fixed_horizon"] = _skill_fixed_horizon({"fixed_horizon": stripped})
    text = _text(_render(partial)["arms-method"])
    assert "withheld" in text
    assert "no interval on this cut" in text
    # ...and the legs that DO have their own bound are untouched, or "withheld" is furniture.
    kept = stripped["legs"]["every_priced_decision_pounds_outcome"]
    assert ("%.4f" % kept["concordance"]) in text


def _every_cut_carrying_a_concordance(node, path="method_skill"):
    """Every cut in the feed with a concordance of its own, DISCOVERED and never enumerated.

    The enumeration is the thing being avoided. Two controls already hold this property and both
    name their subject: one the survivor headline, one the bridge legs. A THIRD cut added to the
    feed tomorrow is covered by neither, and the page would render it bare with a full green
    suite -- the shape this project has paid for as "a whole-page presence check becomes a
    fail-open the day the page gains a second subject".
    """
    found = []
    if isinstance(node, dict):
        if node.get("concordance") is not None:
            found.append((path, node))
        for key, value in node.items():
            found.extend(_every_cut_carrying_a_concordance(value, path + "." + key))
    elif isinstance(node, list):
        for index, value in enumerate(node):
            found.extend(_every_cut_carrying_a_concordance(value, "%s[%d]" % (path, index)))
    return found


def _concordance_reaches_the_reader(value, rendered):
    """Does this cut's number appear, in either precision the page renders numbers at?"""
    return ("%.4f" % value) in rendered or ("%.3f" % value) in rendered


#: THE WORD `concordance` NAMES TWO DIFFERENT QUANTITIES IN THIS FEED, and the first draft of the
#: control below read straight past the difference -- it collected
#: `what_it_could_have_detected.floor[]` and demanded an interval for each, which is nonsense: a
#: floor row is the effect size you would NEED, paired with the `decisions_needed` to reach it. It
#: is a requirement, not a measurement, and it has no sample to compute an interval on.
#:
#: The discrimination is therefore on the SAMPLE, not on the path: a measured cut carries the n it
#: was computed over (`decisions` on a bridge leg, `decisions_scored` on a headline); a
#: hypothetical carries `decisions_needed`. Measured at the time of writing: 6 measured, 12
#: hypothetical, and NOTHING in neither class.
#:
#: A narrowing that kills a false positive can only hide things, so this one refuses to be silent:
#: a block carrying a `concordance` that fits neither shape FAILS the control rather than being
#: skipped. That is the branch a future block would arrive on.
_SAMPLE_KEYS = ("decisions", "decisions_scored")
_HYPOTHETICAL_KEYS = ("decisions_needed",)


def _measured_cuts_only(cuts):
    """Split discovered blocks into measured cuts and hypotheticals, refusing the unclassifiable."""
    measured, hypothetical, unclassifiable = [], [], []
    for path, cut in cuts:
        if any(key in cut for key in _SAMPLE_KEYS):
            measured.append((path, cut))
        elif any(key in cut for key in _HYPOTHETICAL_KEYS):
            hypothetical.append(path)
        else:
            unclassifiable.append(path)
    assert not unclassifiable, (
        "these blocks carry a `concordance` and neither the sample it was measured on nor the "
        "sample it would need, so this control cannot tell a published figure from a target and "
        "refuses to guess: {}".format(unclassifiable))
    return measured, hypothetical


def test_NO_cut_ANYWHERE_in_the_feed_renders_its_number_without_its_OWN_interval():
    """THE PROPERTY OVER THE WHOLE PARTITION, and at the surface rather than upstream of it.

    THE DEFECT THIS EXISTS FOR (2026-09-09, and it was live). `fixedHorizonBlock`'s `row()` set
    its figure from the concordance alone and gated the withheld branch on `c === null`. Driven
    with a leg carrying a number and no `null_95_low`, it printed **0.4210** and wrote "no
    interval on this cut's own n" in the cell beside it. Its own comment said that "cannot occur
    -- the row above withholds the number", which was a true statement about
    `_horizon_leg_published` and never a statement about this function.

    So the property was held in exactly ONE place, upstream, and the page inherited it. That is
    the arrangement that ends with a lane relaxing the producer and nothing going red.

    TWO THINGS MAKE THIS DIFFERENT FROM THE TWO CONTROLS ABOVE IT, which is why it is not a
    third copy of them:

      * **The cuts are discovered, not named.** `_every_cut_carrying_a_concordance` walks the
        payload, so a leg added to `fixed_horizon.legs` -- or any future block that carries a
        `concordance` and gets rendered -- is held to the same rule by construction. The other
        two name `method_skill` and `produced["legs"]` respectively.
      * **The subject bypasses the producer.** The poison leg below is injected into the feed
        directly, which is a shape `_skill_fixed_horizon` will not emit. `test_NO_CUT_of_the_
        bridge...` builds its subject THROUGH that producer and so cannot construct this input
        at all -- it is testing the refusal, and this is testing what happens without one.

    ITS HONEST LIMIT, named rather than left for the next reader, and CORRECTED after the first
    draft got it wrong. This can only speak about cuts the page actually RENDERS, and
    `fixedHorizonBlock` is NOT generic over `legs` -- it names its four rows in four `row(...)`
    calls. So a leg added to the producer under a new name renders nothing, reaches no reader, and
    passes here vacuously. The first draft of the poison round below injected exactly such a leg
    and went green against the unrepaired page, which is how the claim was caught.

    What this does cover by construction is the discovery side: every cut ALREADY drawn is found
    by walking the feed rather than by being named here, so the day one of them loses its interval
    -- or a fifth row is drawn for a leg the feed already carries -- this fires without being
    edited.

    Fires on: the surface printing a number it has no interval for; a bounded cut losing its
    interval; the withheld branch leaking the figure it exists to withhold.
    """
    produced, feed = _fixed_horizon_feed(*_fh_book())
    rendered = _text(_render(feed)["arms-method"])

    discovered = _every_cut_carrying_a_concordance(feed.get("method_skill") or {})
    cuts, hypothetical = _measured_cuts_only(discovered)
    assert len(cuts) >= 2, (
        "the walker found fewer than two measured cuts, so this control is not measuring a "
        "partition: {}".format([p for p, _ in cuts]))
    # BOTH CLASSES MUST BE PRESENT, or the splitter above is an equivalence nobody would notice.
    assert hypothetical, (
        "no hypothetical block was discovered, so the measured/hypothetical split is untested "
        "here and could be returning everything it is handed")

    bounded_and_rendered = 0
    for path, cut in cuts:
        low, high = cut.get("null_95_low"), cut.get("null_95_high")
        if low is None or high is None:
            assert not _concordance_reaches_the_reader(cut["concordance"], rendered), (
                "{} renders its concordance with no interval computed on its own sample".format(
                    path))
            continue
        if not _concordance_reaches_the_reader(cut["concordance"], rendered):
            continue
        assert ("%.4f" % low) in rendered or ("%.3f" % low) in rendered, (
            "{} is on the page without the low end of its own interval".format(path))
        assert ("%.4f" % high) in rendered or ("%.3f" % high) in rendered, (
            "{} is on the page without the high end of its own interval".format(path))
        bounded_and_rendered += 1

    # THE BRANCH THAT MUST BE REACHABLE. A feed that rendered nothing would satisfy every
    # assertion above, so the pass is worth nothing until this holds -- one control over the
    # whole partition rather than a leg per branch.
    assert bounded_and_rendered >= 2, (
        "no two bounded cuts reached the reader, so the loop above proved nothing: only "
        "{} did".format(bounded_and_rendered))

    # THE POISON ROUND. A leg the page DRAWS, with its number kept and its interval taken away --
    # the shape `_horizon_leg_published` will not emit, applied to the published feed directly so
    # the producer's refusal is out of the path. A leg under a NEW name would not do: the block
    # names its four rows, so an unknown leg renders nothing and would pass this vacuously.
    # The value is 0.4210267 -- the real estimand from the 09-09 run -- and NOT the fixture's own
    # 1.0, which renders as "1.000" and collides with other digits on the page. Asserted absent
    # from the clean render first, so a hit below is attributable to the poison and to nothing
    # else. (The first draft used the fixture's value and went red on a substring collision.)
    poisoned = copy.deepcopy(feed)
    bare = poisoned["method_skill"]["fixed_horizon"]["legs"]["settled_only_pounds_outcome"]
    bare["concordance"] = 0.4210267
    bare.pop("null_95_low", None)
    bare.pop("null_95_high", None)
    assert not _concordance_reaches_the_reader(bare["concordance"], rendered), (
        "the poison value already appears on the clean page, so a hit below would not be "
        "attributable to the poisoned leg")
    poison_text = _text(_render(poisoned)["arms-method"])
    assert not _concordance_reaches_the_reader(bare["concordance"], poison_text), (
        "the page rendered a concordance it has no interval for: the surface is relying on the "
        "producer's refusal and does not hold the property itself")
    assert "withheld" in poison_text, (
        "the unbounded cut vanished instead of being refused in words -- a reader cannot tell a "
        "withheld figure from a cut nobody computed")
    # ...and the poison did not simply blank the table, or the assertion above is furniture.
    kept = produced["legs"]["every_priced_decision_pounds_outcome"]
    assert ("%.4f" % kept["concordance"]) in poison_text, (
        "the bounded legs stopped rendering, so 'withheld' above is not attributable to the "
        "poisoned one")


def test_the_page_tells_WORSE_THAN_CHANCE_apart_from_WE_CANNOT_TELL():
    """THE WHOLE PARTITION, on the surface, from the real producer.

    These are three answers a reader conflates and they need three different things. *Inside its
    own interval* means a larger book. *Below it* means the arm's ranking is real and INVERTED --
    the director's own case, and the finding this instrument exists to be able to report. *No
    interval at all* means running something and says nothing about the method.

    ONE CONTROL OVER THE PARTITION rather than a leg per branch: a page that printed "we cannot
    tell" for every state would pass any single-branch test, and "we cannot tell" is the
    flattering reading of a figure that points the wrong way.

    Fires on: the verdict sentence not rendered; on the below-interval case reading as "we cannot
    tell"; on the amber styling applied unconditionally, which would make the emphasis say nothing.
    """
    produced, feed = _fixed_horizon_feed(*_fh_ranked(descending=True))
    estimand = produced["legs"]["every_priced_decision_pounds_outcome"]
    low, _high = estimand["null_spread"]["null_95_interval"]
    assert estimand["concordance"] < low, "the fixture never reached the below-interval branch"
    worse = _text(_render(feed)["arms-method"])
    assert "reads WORSE than chance" in worse
    assert "ranking is real and INVERTED" in worse
    assert "we cannot tell: 0.000" not in worse

    # THE OTHER SIDE OF THE PARTITION, same book with the outcome order reversed.
    rising, feed_up = _fixed_horizon_feed(*_fh_ranked(descending=False))
    up = rising["legs"]["every_priced_decision_pounds_outcome"]
    assert up["concordance"] > up["null_spread"]["null_95_interval"][1]
    better = _text(_render(feed_up)["arms-method"])
    assert "reads BETTER than chance" in better

    # ...AND THE MIDDLE, which is where every real run of this book has sat. The small fixture's
    # 0.6 on five decisions cannot clear an interval that runs 0.100-0.900.
    flat_produced, flat_feed = _fixed_horizon_feed(*_fh_book())
    flat_leg = flat_produced["legs"]["every_priced_decision_pounds_outcome"]
    flat_low, flat_high = flat_leg["null_spread"]["null_95_interval"]
    assert flat_low <= flat_leg["concordance"] <= flat_high
    flat = _text(_render(flat_feed)["arms-method"])
    assert "we cannot tell" in flat
    assert "reads WORSE than chance" not in flat
    assert "reads BETTER than chance" not in flat

    # THE STYLING CARRIES THE MEANING and `_text` is blind to it. A verdict that qualifies the
    # figure is amber; one that clears it is not. Ambering both would make the emphasis furniture.
    def _paragraph_around(raw, phrase):
        """The one `<p>` element carrying `phrase`, so the styling asserted is that verdict's own
        and not whatever markup happens to sit near it."""
        at = raw.index(phrase)
        return raw[raw.rindex("<p", 0, at):raw.index("</p>", at)]

    assert "--amber" in _paragraph_around(
        _render(feed, raw=True)["arms-method"], "reads WORSE than chance")
    assert "--amber" not in _paragraph_around(
        _render(feed_up, raw=True)["arms-method"], "reads BETTER than chance"), (
        "the clearing verdict was styled as a caveat, so the amber says nothing")


def test_what_the_UNSELECTED_cut_could_have_detected_reaches_the_reader():
    """"WE CANNOT TELL" FROM AN INSTRUMENT THAT COULD NEVER HAVE SAID ANYTHING ELSE.

    The interval says the figure is flat. It does not say whether a flat reading was the only
    reading available, and those look identical on a page. The survivor cut has carried this block
    since 2026-09-04; the estimand carried nothing until 2026-09-09, so the unflattering cut was
    the one a reader could not weigh.

    THE COUNT IS THIS CUT'S OWN. `method_skill.accounts` and `method_skill.decisions_scored`
    belong to the survivor population, and either of them over this leg's n is a ratio that is not
    a quantity.

    Fires on: the block rendered from `msk.what_it_could_have_detected` (the survivor cut's) --
    which would put the wrong n on the page and pass every text check that does not read it.
    """
    produced, feed = _fixed_horizon_feed(*_fh_book())
    estimand = produced["legs"]["every_priced_decision_pounds_outcome"]
    rendered = _text(_render(feed)["arms-method"])

    assert "smallest departure from 0.5 this instrument could have called" in rendered
    assert "On the %d decisions it had" % estimand["decisions"] in rendered
    survivors = (feed["method_skill"] or {}).get("decisions_scored")
    if survivors and survivors != estimand["decisions"]:
        assert "On the %d decisions it had" % survivors not in rendered.split(
            "And the same question over every decision the arm priced?")[-1], (
            "the estimand's detectability block was computed on the survivor cut's population")


# ── the split IS the headline, and the selection leg's refusal reaches a reader ───────────────
#
# WHY THESE ARE HERE AND NOT IN A NEW FILE. Same page, same door, same harness, same PANELS
# tuple -- a second module would have re-declared `_render`, `_text` and `live` to control one
# more element of the section this file already owns.
#
# WHAT THEY WERE BUILT OUT OF. `current_world.selection_leg.verdict_withheld_because` and both
# legs' `redraw_band` were computed on every publish and RENDERED NOWHERE on this site:
# `redrawBand` collected `withheld` into its row objects and then never printed it. So the page
# stated a composite advantage of GBP 17,739 as its headline, of which GBP 17,468 is the price
# LEVEL, while the leg that is actually the thesis -- the choosing, GBP 270 -- carried a
# computed refusal saying its direction depends on which draw the run made, and no reader could
# see it. The position on whether that composite is the wrong headline quantity at all is
# docs/design/THE_LEVEL_LEG_IS_AVAILABLE_TO_THE_FLAT_RULE_SUPPLIER_2026-09-08.md.
#
# EACH NAMES THE DEFECT IT FIRES ON. The reachability leg is
# `test_MUTATION_a_dropped_leg_renders_as_a_named_absence_and_the_sum_is_withheld`, which drives
# BOTH states -- a guard that refused every feed would pass the absence half and fail the
# present half.


def test_the_split_block_precedes_the_composite_headline_in_the_document():
    """The ordering claim, and it is a claim about the SOURCE, which is where order lives.

    The render harness returns a dict of elements, so it cannot see document order at all. This
    is therefore deliberately a source-text control and is named as one: it proves the block is
    ahead of the headline, and the controls below prove the block says something.

    Fires on: moving `#arms-legs-first` back under the headline, which is the whole defect --
    a reader who meets the sum first has already read a price level as an inference.
    """
    source = _published_blob(DOOR_REL)
    legs = source.index('id="arms-legs-first"')
    headline = source.index('id="arms-headline"')
    assert legs < headline, (
        "the split renders BELOW the composite headline, so a reader meets GBP 17,739 as the "
        "advantage before meeting the two legs it is made of")


def test_both_legs_reach_the_reader_with_their_own_figures_before_the_sum(live):
    """Both legs, both figures, and the total stated AFTER them inside the same block.

    Fires on: rendering only the bigger leg; rendering the total first; dropping either figure.
    """
    feed = _live_feed()
    cw = feed["current_world"]
    rendered = live["arms-legs-first"]

    selection = _gbp(cw["selection_leg"]["figure_gbp"])
    level = _gbp(cw["level_leg"]["figure_gbp"])
    total = _gbp(cw["value_advantage_gbp"])

    for label, figure in (("choosing", selection), ("price level", level)):
        assert figure in rendered, (
            "the {} leg's own figure {} never reaches the reader, so the split is a heading "
            "over one number".format(label, figure))
    assert total in rendered, "the block states no total at all"

    # THE ORDER INSIDE THE BLOCK, which is the point of the block. The sum is last.
    assert rendered.index(total) > max(rendered.index(selection), rendered.index(level)), (
        "the composite total is printed before one of the legs it is made of")
    # ...and the thesis's own leg is the one the reader meets first.
    assert rendered.index(selection) < rendered.index(level), (
        "the price level -- the leg that is value MOVED -- is met before the choosing, which is "
        "the only leg the thesis is about")


def test_the_selection_legs_withheld_verdict_reaches_the_reader(live):
    """The field this whole block was built for: a computed refusal that rendered nowhere.

    Fires on: dropping `verdict_withheld_because` from the render; printing a direction for a
    leg the feed refuses to give one for.
    """
    # ON THE BOUNDED FIXTURE (2026-10-04): the QEP pair's leg carries no bound, so it withholds
    # nothing -- it has no verdict to withhold. Its own refusal is held by the rung below this one.
    feed = _feed_whose_current_world_block_speaks()
    selection = feed["current_world"]["selection_leg"]
    if not selection.get("verdict_withheld_because"):
        pytest.fail("the bounded fixture states a direction for the selection leg, so this "
                    "control cannot run -- reported as a failure and never skipped, because a "
                    "control that quietly stops asking is the failure it was written against")

    rendered = _render(feed)["arms-legs-first"]
    assert "NO DIRECTION IS STATED FOR THIS LEG" in rendered
    # The REASON, in the feed's own words, not a paraphrase this page composed.
    assert _door_prose(selection["verdict_withheld_because"])[:120] in rendered, (
        "the leg is marked withheld and the run's own reason for withholding it does not reach "
        "the reader, which reads as a page being coy rather than a run being unable to say")


def test_the_no_sign_clause_reaches_the_reader_whichever_field_the_feed_puts_it_in(live):
    """`no_sign` is the STRONGER refusal, and it must not be deletable by the field it lands in.

    THE QUESTION THIS ANSWERS (Lane 0, 2026-09-21): `no_sign` is in
    `site/data/value_arms.json` and was rendered nowhere in the page -- so is it wired, or is it
    already carried by `verdict_withheld_because`? The answer is BOTH, and only the second is
    true today. `_leg_in_this_world` either assigns `no_sign` to `verdict_withheld_because` or
    appends it, so on the live feed it is a SUBSTRING of it and the sentence does reach a reader.
    That is the first leg below, and it is recorded rather than assumed.

    IT IS NOT STRUCTURAL, WHICH IS WHY THE DOOR NOW GUARDS IT. Both folding branches in the
    producer are gated on `resolved is not None`. A leg with no point estimate whose floor family
    IS read reaches `_resolvable` with `value=None`, takes `resolved = None` before either branch
    runs, and publishes a non-empty `no_sign` beside `verdict_withheld_because: None` -- at which
    point the old door fell through to "AND NO REASON IS GIVEN" with the reason one field away.
    Leg [2] drives exactly that feed and asserts the sentence still lands.

    AND IT MAY NOT PRINT TWICE. Leg [3] is the other half: a door that concatenated
    unconditionally would satisfy leg [2] and give every ordinary reader the same paragraph twice.
    """
    feed = _feed_whose_selection_leg_has_no_sign()
    leg = feed["current_world"]["selection_leg"]
    no_sign = leg.get("no_sign")
    if not no_sign:
        pytest.fail("the signless fixture's selection leg carries no `no_sign`, so this control "
                    "has no subject")

    # [1] TODAY: the producer folds it in, so the reader meets it through the withheld reason.
    assert no_sign in (leg.get("verdict_withheld_because") or ""), (
        "`no_sign` is no longer inside `verdict_withheld_because`, so the containment this "
        "control records has stopped holding -- the door's own concatenation is now what puts "
        "the sentence on the page, and that is a finding rather than a failure")
    rendered = _render(feed)["arms-legs-first"]
    assert _door_prose(no_sign) in rendered, (
        "the strongest disqualification the feed carries -- the family straddles zero -- is not "
        "on the page a reader opens")

    # [2] THE REACHABLE GAP. A leg whose reason lands ONLY in `no_sign` must still be read out.
    orphaned = copy.deepcopy(feed)
    orphaned["current_world"]["selection_leg"]["verdict_withheld_because"] = None
    panel = _render(orphaned)["arms-legs-first"]
    assert _door_prose(no_sign) in panel, (
        "a leg whose refusal sits only in `no_sign` renders with the reason dropped")
    assert "AND NO REASON IS GIVEN" not in panel, (
        "the page tells a reader no reason exists while holding one in `no_sign` -- the "
        "fail-OPEN this guard exists against")

    # [3] AND NOT TWICE on the ordinary feed, which is what an unconditional concatenation gives.
    assert rendered.count(_door_prose(no_sign)) == 1, (
        "the withheld reason prints `no_sign` {} times: the door is concatenating a sentence the "
        "producer already folded in".format(rendered.count(_door_prose(no_sign))))


def test_the_resolved_leg_is_not_given_the_withheld_legs_sentence():
    """The two verdicts must not be interchangeable, or one sentence renders for both states.

    ITS SUBJECT MOVED OFF THE LIVE FEED ON 2026-09-18, and the move is the repair rather than a
    convenience. This rung read `_live_feed()` and failed loudly unless the PUBLISHED level leg
    resolved -- a control keyed to today's answer, and it went red the day the page became more
    honest: the current-world block is not the later of the two runs the page carries, so no leg
    of it may state a direction any more and there is no resolved sentence on that screen to find.
    The property this rung is actually about is that the resolved branch and the withheld branch
    are DIFFERENT sentences, which needs a feed carrying both states -- and
    `_feed_whose_current_world_block_speaks` is the one the producer composes a verdict for, built
    from runs on disk, for exactly this reason one directory of rungs down.

    THE PUBLISHED FEED IS STILL ASSERTED, in
    `test_no_leg_of_a_superseded_run_states_a_direction_to_the_reader`, which is the other side of
    the same partition: this rung owns "a stated direction looks nothing like a withheld one",
    that one owns "the superseded run states none".

    AND IT WAS KEYED TO TODAY'S ANSWER A SECOND TIME, WHICH THE 2026-09-22 REPETITION RULE FOUND.
    The paragraph above names the disease and this rung still had it: it read `level_leg`
    specifically and failed unless THAT leg resolved. When the repetition rule reached
    `_leg_in_this_world`, the level leg's family turned out to repeat 4 of its 9 draws and it
    correctly stopped stating a direction -- so this rung went red for the page becoming MORE
    honest, exactly as it had in September. A control pinned to which leg resolves goes red when
    the code improves and stays green when the claim rots.

    SO THE WITNESS IS NOW WHICHEVER LEG THE PRODUCER'S OWN RULES PERMIT TO RESOLVE, and it is
    synthesised only if none does. Promoting a leg is legitimate here because the subject of this
    rung is the RENDERER -- `legVerdict` must not print one sentence for both states -- and it is
    bounded: only a leg whose repetition rule PASSES may be promoted, so the state driven through
    the renderer is one the producer could actually compose. Whether any leg can resolve at all is
    a producer question and is owned elsewhere, by
    `test_the_current_world_panels_leg_withholds_its_direction_for_repeated_draws`, whose clean
    branch asserts exactly that.

    Fires on: ambering both legs; giving the resolved leg a refusal; swapping the two branches.
    """
    feed = _feed_whose_current_world_block_speaks()
    legs = {name: leg for name, leg in feed["current_world"].items()
            if isinstance(leg, dict) and "verdict_withheld_because" in leg}
    assert len(legs) >= 2, (
        "this panel renders fewer than two legs, so 'both states on one screen' is unreachable "
        "whatever the renderer does")

    resolved_name = next((name for name, leg in legs.items() if leg.get("resolved") is True), None)
    if resolved_name is None:
        # NO LEG RESOLVES TODAY, SO ONE IS PROMOTED -- and only one the repetition rule clears, so
        # this is a state the producer permits rather than one this file invented.
        clean = [name for name, leg in legs.items()
                 if (leg.get("repetition") or {}).get("draws_that_repeat_another") == 0
                 and leg.get("bound_available") is True]
        assert clean, (
            "every bounded leg of this panel repeats a draw, so there is no leg the producer "
            "would ever let state a direction and the resolved branch is unreachable -- which is "
            "a finding about the floors on disk, not a renderer defect")
        resolved_name = clean[0]
        promoted = dict(legs[resolved_name], resolved=True, verdict_withheld_because=None,
                        no_sign="")
        feed = dict(feed, current_world=dict(feed["current_world"],
                                             **{resolved_name: promoted}))
        legs = dict(legs, **{resolved_name: promoted})
    level = legs[resolved_name]
    assert any(leg.get("resolved") is not True for name, leg in legs.items()
               if name != resolved_name), (
        "every leg on this screen states a direction, so the withheld sentence asserted below "
        "cannot appear and this control would be measuring nothing")

    rendered = _render(feed)["arms-legs-first"]
    assert "A direction IS stated for this leg" in rendered
    # Both states on one screen at once is the whole assertion: one withheld, one stated.
    assert "NO DIRECTION IS STATED FOR THIS LEG" in rendered, (
        "only one verdict state renders, so a page that printed the same sentence for every leg "
        "would pass every other leg of this control")
    # ...and the resolved leg's own band sentence is what carries its bound.
    assert _door_prose(level["redraw_band"])[:80] in rendered, (
        "the resolved leg states a direction and never says across what spread")


def test_no_leg_of_a_superseded_run_states_a_direction_to_the_reader(live):
    """The published block's verdicts, against the published block's own ordering flag.

    THE DEFECT (2026-09-18, Lane 0). `is_the_later_run: false` reached the feed on 2026-09-09 and
    the headline went quiet, correctly. The VERDICTS did not: the block published `resolved: true`
    on the whole advantage and on the price-level leg, drawn from the 2026-09-08 run, and
    `legVerdict` rendered "A direction IS stated for this leg" -- on a page whose later run states
    no direction anywhere, because its error bar is older than the figure it bounds. The most
    confident sentence a reader could find was the one from the oldest run, with nothing beside it
    saying so.

    KEYED TO THE FEED'S OWN FLAG AND ASSERTED IN BOTH DIRECTIONS, so this follows the page the day
    a genuinely later run lands on the current-world path: the withdrawal must then be ABSENT and
    a stated direction is allowed again. A rung that only checked for the refusal would stay green
    on a producer that had started printing it unconditionally -- the asymmetry this file has been
    repaired for twice already.

    AND THE FIGURES MUST SURVIVE IT. The withdrawal is of the claim, never of the measurement, so
    both legs' own figures are asserted still on the reader's screen: a block whose numbers went
    with its verdict takes the composition -- value made or value moved -- off the page with them.

    Fires on: restoring a verdict on the superseded panel; withdrawing the figures with it;
    withdrawing a verdict on a block that IS the later run; dropping the reason so the refusal
    reads as a leg nobody measured.
    """
    cw = _live_feed()["current_world"]
    if not cw.get("available"):
        pytest.fail("the published current-world block is unavailable ({}), so this rung has no "
                    "verdict to grade -- reported as a failure, never skipped".format(
                        cw.get("why_not")))
    rendered = live["arms-legs-first"]
    superseded = cw.get("is_the_later_run") is False

    for name in ("selection_leg", "level_leg"):
        leg = cw[name] or {}
        if superseded:
            assert leg.get("resolved") is None, (
                "{}: the published feed states a direction from a run it marks superseded, and "
                "that is the number a reader takes".format(name))
            # A REASON, ALWAYS -- but NOT NECESSARILY THE ORDERING'S, and that distinction is
            # the producer's design rather than a gap here. A leg already withholding for its own
            # re-draws keeps its own sentence: the ordering is the weaker reason and overwriting
            # the stronger one with it deletes a remedy from the page. What must never happen is
            # a verdict removed in silence, which reads exactly like a leg nobody measured.
            assert leg.get("verdict_withheld_because"), (
                "{}: the leg states no direction and gives no reason at all".format(name))
        # BOTH BRANCHES MEET THE SAME TWO ASSERTIONS: the page must attribute the leg's verdict
        # to the leg, and the leg's own figure must be on the screen either way.
        #
        # THE MISSING-FIGURE STATE IS NAMED HERE RATHER THAN CRASHED THROUGH. `_gbp(None)` raises
        # a TypeError, which is still a red but is a red about this file's formatter instead of
        # about the page -- and the next reader spends the cost working out which. A leg the feed
        # drops has its own rung (`test_MUTATION_a_dropped_leg_renders_as_a_named_absence...`);
        # what this one owes is the statement that a WITHDRAWAL did not take the number with it.
        assert isinstance(leg.get("figure_gbp"), (int, float)), (
            "{}: the published block carries no figure for this leg at all, so there is no "
            "measurement left for the withdrawal to have spared".format(name))
        assert _gbp(leg["figure_gbp"]) in rendered, (
            "{}: the leg's figure left the reader's screen, so the withdrawal took the "
            "measurement with the claim".format(name))
        states_a_direction = leg.get("resolved") is True and not leg.get(
            "verdict_withheld_because")
        if not states_a_direction:
            assert "NO DIRECTION IS STATED FOR THIS LEG" in rendered, (
                "{}: the feed states no direction for this leg and the page says so nowhere "
                "on the screen the reader meets it".format(name))

    if superseded:
        assert "A direction IS stated for this leg" not in rendered, (
            "every leg of the published block is withheld and the page still states a direction "
            "somewhere in the split, so a reader attributes it to one of them")
        # AND THE ORDERING REACHES THE READER ON THIS SCREEN, once, from the feed's own bytes.
        # Asserted over the block rather than per leg for the reason above -- but asserted, because
        # a block where every leg withholds for its own private reason never tells a reader that
        # the RUN is why, and "these figures cannot be called" is a different sentence from "these
        # figures are the older run's". The panel's own withdrawal is the sentence being looked
        # for, so a producer that withdrew the verdicts and said nothing about why reds here.
        ordering = cw.get("verdict_withheld_because") or ""
        assert "WITHDRAWN FOR WHICH RUN THIS IS" in ordering, (
            "the block's verdicts are gone and the block itself names no ordering as the cause, "
            "so a reader cannot tell a superseded panel from an unmeasurable one")
        assert _door_prose(ordering)[:100] in rendered, (
            "the withdrawal's reason is in the feed and never reaches the screen the reader meets "
            "these figures on, which is the footnote this page's own rule refuses")


def test_MUTATION_a_dropped_leg_renders_as_a_named_absence_and_the_sum_is_withheld():
    """POISON ROUND FIRST, then the absence -- `survived` means two opposite things otherwise.

    A split with one leg on screen and a total beside it reads as a split that was measured and
    came out one-sided. It was not measured; the leg is missing.

    Fires on: rendering the surviving leg alone with the composite total still printed.
    """
    # THE PRESENT STATE, so a renderer that refused everything cannot pass the half below.
    present = _render(copy.deepcopy(_live_feed()))["arms-legs-first"]
    assert "NOT SPLIT OUT" not in present, (
        "the live feed carries both legs and the block already calls one of them absent")
    assert _gbp(_live_feed()["current_world"]["value_advantage_gbp"]) in present

    feed = copy.deepcopy(_live_feed())
    feed["current_world"].pop("selection_leg", None)
    rendered = _render(feed)["arms-legs-first"]

    assert "NOT SPLIT OUT" in rendered, "a leg the feed does not carry vanished from the page"
    assert "No total is stated here" in rendered, (
        "one leg is missing and the composite total still prints beside the other, which is the "
        "undivided headline wearing a split's clothes")
    assert _gbp(feed["current_world"]["value_advantage_gbp"]) not in rendered


def test_MUTATION_a_leg_with_no_verdict_and_no_reason_renders_as_unread_not_as_quiet():
    """The third state, and it is the flattering one if nothing names it.

    `resolved: null` with no `verdict_withheld_because` is a leg nobody asked about. Rendered
    silently it reads exactly like a leg with nothing to report.

    Fires on: collapsing the no-verdict branch into either of the other two.
    """
    feed = copy.deepcopy(_live_feed())
    feed["current_world"]["level_leg"]["resolved"] = None
    feed["current_world"]["level_leg"]["verdict_withheld_because"] = None
    rendered = _render(feed)["arms-legs-first"]

    assert "NO DIRECTION IS STATED FOR THIS LEG, AND NO REASON IS GIVEN" in rendered
    assert "this leg is unread rather than unremarkable" in rendered
    # It is NOT the resolved sentence, and the figure still renders -- an unread leg is still a leg.
    # Counted against the live render, not asserted absent: the OTHER leg may carry a direction
    # of its own (selection did from the 20261004h pair), and that sentence is not this leg's.
    resolved_sentence = "A direction IS stated for this leg"
    live = _render(copy.deepcopy(_live_feed()))["arms-legs-first"]
    live_level_resolved = 1 if _live_feed()["current_world"]["level_leg"].get("resolved") else 0
    assert rendered.count(resolved_sentence) == live.count(resolved_sentence) - live_level_resolved
    assert _gbp(feed["current_world"]["level_leg"]["figure_gbp"]) in rendered


# --------------------------------------------------------------------------------------------
# WHAT THE INVERSION IS MADE OF, ON THE SURFACE, BESIDE THE FIGURE.
#
# The estimand reached this page reading 0.4210 with p=0.0045 and the sentence "the ranking is
# real and INVERTED", and nothing beside it said what produced that. The count of decisions
# scored at zero was rendered a few lines below as a bare number, which made "a quarter of the
# sample is tied at the floor, so it is a tie artefact" the most natural reading available on
# the surface -- and that reading is wrong in the direction that lets us dismiss our own worst
# finding. Pre-registered against in `docs/staging/records/SEAT_PREREGISTRATION_WHETHER_THE_
# ESTIMANDS_INVERSION_IS_THE_TIE_MASS_OR_THE_ARM_2026-09-09.md`.
# --------------------------------------------------------------------------------------------


def _fh_book_with_two_departures(*zero_margins):
    """`_fh_book`'s four settled decisions, with the departures' own margins as the free variable.

    Two of them, not one: with a single zero row the tie mass is C(1, 2) = 0 pairs and the block
    would be graded on a fixture that has no tie mass to be wrong about -- the vacuous pass this
    whole split exists to argue against.
    """
    log = [_fh_priced("A%d" % i, 1.0 + i) for i in range(4)]
    records = [_fh_settled("A%d" % i, paid=2000.0, net=100.0 * (i + 1)) for i in range(4)]
    records.append(_fh_settled("SPECTATOR", paid=1.0, net=1.0, on="2024-01-05"))
    events = []
    for i, margin in enumerate(zero_margins):
        log.append(_fh_priced("A%d" % i, margin, term="2023-01-01"))
        events.append({"customer_id": "A%d" % i, "event_date": "2023-01-01",
                       "event_type": "churned"})
    return log, records, events


def test_the_attribution_of_the_inversion_reaches_the_reader_BESIDE_the_figure():
    """REACHABILITY FIRST, and on the LIVE feed, because the lift is the thing at issue.

    A door test that builds its own feed controls the RENDER and not the LIFT: it proves the page
    can draw a pair-stratum sentence and says nothing about whether the published feed carries
    one. So this drives the page's own JavaScript over `site/data/value_arms.json` as shipped, and
    requires the cross stratum's number and the estimand's number to be on the surface TOGETHER.
    Apart, the figure gets quoted alone, which is the entire premise of the item that commissioned
    this block.

    Fires on: the producer dropping `pair_strata`; the renderer rendering it somewhere the reader
    is not; the feed being regenerated from a run whose split refused.
    """
    feed = _live_feed()
    strata = ((feed.get("method_skill") or {}).get("fixed_horizon") or {}).get("pair_strata") or {}
    estimand = ((feed.get("method_skill") or {}).get("fixed_horizon") or {}).get("concordance")
    if not strata.get("available"):
        pytest.fail(
            "the published feed carries no pair-stratum attribution ({}), so the estimand is on "
            "the page with nothing saying what produces it -- reported as a failure and never "
            "skipped".format(strata.get("reason") or "no reason given"))

    rendered = _text(_render(feed)["arms-method"])
    cross = strata["strata"]["cross"]

    assert estimand is not None and ("%.4f" % estimand) in rendered, (
        "the estimand's own figure is not on the page, so 'beside the figure' is not a claim "
        "this render can support")
    # THE FINDING ITSELF, and it is a statement about the ESTIMATOR rather than about the book:
    # every pair among the zero rows is tied on the outcome and excluded, so the tie mass
    # supplies none of the comparable pairs. This is the one sentence that stops the estimand
    # being dismissed as an artefact of its own ties.
    assert "cannot move the figure" in rendered
    assert "NOT A TIE-HANDLING ARTEFACT" in rendered, (
        "the live feed no longer says what the inversion is made of, so the figure above it is "
        "on the page unexplained")

    # AND THE ATTRIBUTION IS CARRIED ON A BOUNDED SCALE, never as a bare rank. Whichever way the
    # cross stratum arrives, the page holds `test_NO_cut_ANYWHERE...`'s rule: a figure with no
    # interval computed on its own pairs does not reach a reader. Both branches are graded here
    # because which one the feed is in depends on the run, not on this control.
    counterfactual = strata["the_estimand_if_the_cross_stratum_carried_no_information"]
    assert ("%.4f" % counterfactual) in rendered, (
        "the page does not tell the reader what the estimand would read without the cross "
        "stratum's information ({:.4f}), which is the attribution on the only scale that "
        "carries an interval here".format(counterfactual))
    if cross.get("concordance") is None:
        assert ("%.4f" % cross["concordance_withheld"]) not in rendered, (
            "the cross stratum's figure is withheld for want of its own interval and the page "
            "rendered it anyway")
        assert "withheld" in rendered
    else:
        assert ("%.4f" % cross["concordance"]) in rendered
        assert ("%.4f" % cross["null_95_low"]) in rendered, (
            "the cross stratum's number is on the page without the interval that let it be "
            "published")


def test_the_pages_verdict_FLIPS_when_the_arm_prices_its_departures_the_other_way():
    """KEYED TO THE PROPERTY, NOT TO TODAY'S ANSWER -- proved on the surface, not in the producer.

    A page that printed "NOT A TIE-HANDLING ARTEFACT" whatever the run said would pass the control
    above on today's feed forever. So the same fixture is driven through BOTH producers twice --
    departures priced above every survivor, then below every one -- and the rendered text has to
    change. Both renders come from `run_value_cycle_ab.method_skill` and
    `generate_value_arms_data._skill_fixed_horizon`, so this cannot pass by a string the test
    handed the page.
    """
    _, up = _fixed_horizon_feed(*_fh_book_with_two_departures(99.0, 98.0))
    _, down = _fixed_horizon_feed(*_fh_book_with_two_departures(0.2, 0.1))
    up_text, down_text = _text(_render(up)["arms-method"]), _text(_render(down)["arms-method"])

    # POISON ROUND: both fixtures must actually reach the block, or the difference below is two
    # absences rather than two readings.
    for name, text in (("priced-up", up_text), ("priced-down", down_text)):
        assert "comparable pairs" in text, (
            "the {} fixture rendered no pair-stratum sentence at all".format(name))

    assert "NOT A TIE-HANDLING ARTEFACT" in up_text
    assert "NOT A TIE-HANDLING ARTEFACT" not in down_text, (
        "the page says the inversion is the arm on a book where the arm priced its departures "
        "BELOW the customers it kept, so the sentence is furniture rather than a reading")


def test_a_feed_with_no_attribution_says_so_rather_than_rendering_a_blank():
    """The third state, and it must not read as either of the other two.

    "The tie mass is not the cause" and "we could not check" are opposite claims, and a page that
    renders the second as whitespace publishes the first by omission. A run predating the split
    has to say the figure above it stands unexplained.
    """
    _, feed = _fixed_horizon_feed(*_fh_book_with_two_departures(99.0, 98.0))
    ok = _text(_render(feed)["arms-method"])
    assert "Not attributable from this run" not in ok, (
        "the clean render already refuses, so a hit below would not be attributable to the "
        "removal")

    stripped = copy.deepcopy(feed)
    stripped["method_skill"]["fixed_horizon"].pop("pair_strata", None)
    text = _text(_render(stripped)["arms-method"])

    assert "Not attributable from this run" in text
    assert "must not be quoted as a fact about the method" in text
    # ...and the removal did not blank the block, or the assertion above is furniture.
    assert "priced decisions are scored here" in text


# ── what would settle the sign, where the reader meets the refusal ───────────────────────────

def test_what_would_settle_the_selection_legs_sign_reaches_the_reader(live):
    """THE DEAD END THIS CLOSES. The page told a reader that the leg the whole thesis turns on
    carries no direction, and stopped. Its only remedy arithmetic is measured on another book and
    splits another contrast and refuses itself for both reasons, so "we cannot tell" arrived with
    nowhere to go. "We cannot tell, and here is what it would take" is the result, and it belongs
    beside the refusal rather than in the payload.

    Fires on: rendering `legVerdict` without `whatWouldSettleIt`; dropping either priced row;
    dropping the lower-bound caveat that is the block's whole licence to be published.
    """
    feed = _feed_whose_selection_leg_has_no_sign()
    block = ((feed["current_world"]["selection_leg"]).get("what_would_settle_the_sign") or {})
    if not block.get("available"):
        pytest.fail("the signless fixture prices no remedy for the selection leg's sign ({}), so this "
                    "control cannot run -- reported as a failure and never skipped".format(
                        str(block.get("why_not"))[:200]))

    rendered = _render(feed)["arms-legs-first"]
    # THE REFUSAL AND THE REMEDY ON ONE SCREEN. Either alone is a different page: the refusal
    # alone is the dead end, the remedy alone is a price for a question nobody was told about.
    assert "NO DIRECTION IS STATED FOR THIS LEG" in rendered
    assert "But what it would take IS stated" in rendered, (
        "the leg's refusal renders and what would settle it does not, which is the state this "
        "block was written to end")

    for row in block["rows"]:
        assert row["which_figure"] in rendered, (
            "the {} row never reaches the reader, so the page answers one reading of its own "
            "refusal and silently drops the other".format(row["which_figure"]))
        if not row.get("times_this_book"):
            continue
        # THE COUNTS, IN THE READER'S UNITS. A multiple with no decisions and no renewals under it
        # is a ratio a reader cannot check against the funnel three panels up.
        for count in ("priced_decisions_needed", "renewals_the_world_must_offer"):
            assert "{:,}".format(row[count]) in rendered, (
                "the {} row's {} ({:,}) is in the feed and not on the page".format(
                    row["which_figure"], count, row[count]))

    # THE CAVEAT WITHOUT WHICH THE NUMBERS ARE WRONG IN THE FLATTERING DIRECTION. Every count is
    # the corner where none of the spread is the rest of the book's churn cascade, so the real
    # book is larger. A page printing the counts and not this has published an underestimate as
    # an answer.
    assert "EVERY COUNT ABOVE IS A LOWER BOUND" in rendered
    assert _door_prose(block["why_it_is_a_lower_bound"])[:100] in rendered
    # AND THE REACHABILITY QUESTION IT DECLINES TO ANSWER, on the surface rather than omitted --
    # an absent caveat and a cleared one read identically, which is the shape this file refuses
    # everywhere else.
    assert _door_prose(block["what_is_not_established"])[:100] in rendered


def test_MUTATION_the_book_a_sign_needs_is_read_from_the_feed_and_never_from_the_page():
    """POISON ROUND FIRST, then the substitution -- a rendered number that happens to match the
    feed proves nothing about where the page got it.

    Fires on: hard-coding either count in the door; rendering the multiple and computing the
    decisions from it in JavaScript rather than taking the feed's own.
    """
    # THE PRESENT STATE. Both counts on screen, so the half below is a change and not an absence.
    real = _feed_whose_selection_leg_has_no_sign()
    row = real["current_world"]["selection_leg"]["what_would_settle_the_sign"]["rows"][0]
    present = _render(real)["arms-legs-first"]
    assert "{:,}".format(row["priced_decisions_needed"]) in present, (
        "the live feed's own count is not on the page, so the substitution below would be "
        "measuring an absence rather than a source")

    moved = _feed_whose_selection_leg_has_no_sign()
    block = moved["current_world"]["selection_leg"]["what_would_settle_the_sign"]
    block["rows"][0]["priced_decisions_needed"] = 424242
    block["rows"][0]["renewals_the_world_must_offer"] = 515151
    rendered = _render(moved)["arms-legs-first"]
    assert "424,242" in rendered and "515,151" in rendered, (
        "the page rendered its own number instead of the feed's, so what a reader is shown is "
        "not what the producer measured")
    assert "{:,}".format(row["priced_decisions_needed"]) not in rendered, (
        "the original count is still on screen beside the substituted one, so the page carries "
        "the figure in two places and one of them is not the feed")


def test_MUTATION_a_leg_the_feed_prices_no_remedy_for_renders_the_reason_not_a_silence():
    """A remedy that quietly disappears reads as a remedy nobody needed.

    THE PARTITION IN ONE CONTROL. `available: false` with a reason must render the reason; the
    block absent entirely must render nothing at all -- a leg the producer never asked about is
    not a leg it asked about and refused. A renderer that showed the same thing for both, or
    nothing for both, passes a control that only drove one.
    """
    # The remedy belongs to a leg that names no direction, so both halves put the selection leg
    # in that state whatever the live feed says -- it resolved on the 20261004h pair, and a
    # resolved leg renders no remedy at all.
    def _withheld(feed):
        leg = feed["current_world"]["selection_leg"]
        leg["resolved"] = None
        leg["verdict_withheld_because"] = None
        return feed

    refused = _withheld(copy.deepcopy(_live_feed()))
    refused["current_world"]["selection_leg"]["what_would_settle_the_sign"] = {
        "available": False, "why_not": "THIS LEG WAS NEVER PRICED for a reason of its own."}
    refused_text = _render(refused)["arms-legs-first"]
    assert "NO PRICE IS STATED FOR SETTLING IT" in refused_text
    assert "THIS LEG WAS NEVER PRICED" in refused_text, (
        "the feed refused with a named reason and the page rendered a silence, which is the "
        "fail-open reading: no remedy shown looks like no remedy needed")
    assert "But what it would take IS stated" not in refused_text

    absent = _withheld(copy.deepcopy(_live_feed()))
    absent["current_world"]["selection_leg"].pop("what_would_settle_the_sign", None)
    absent_text = _render(absent)["arms-legs-first"]
    assert "NO PRICE IS STATED FOR SETTLING IT" not in absent_text, (
        "a leg the producer never priced was given a refusal it never made")
    assert "NO DIRECTION IS STATED FOR THIS LEG" in absent_text, (
        "dropping the remedy took the refusal with it, so the two are one block and the page "
        "loses its own verdict when the remedy is unavailable")


# ---------------------------------------------------------------------------------------------
# THE SECOND DRAW'S CONTROL ARM, AND THE SECOND RULE FOR CALLING A SIGN (2026-09-11)
#
# Both of these are "the feed holds it and no sentence carries it" defects, and they are the same
# defect twice. `departure_term_rerun`'s baseline used to be whatever run was last promoted onto
# the canonical path, so a promotion on 2026-09-10 withdrew the page's one EXPERIMENT without
# anyone editing a module. `error_bar.distinguishable_from_zero` -- the run artefact's own answer
# to the question this whole panel exists to settle -- reached no sentence anywhere on the site: a
# grep over `site/` returned the payload key and one door test.
#
# R15 -- the mutations, each run and reverted:
#   * delete the `baseline_is_the_pages_current_run === false` branch from `departureRerun` ->
#     `test_MUTATION_a_baseline_that_is_not_the_pages_current_run_SAYS_SO` reds.
#   * render that branch unconditionally -> `test_the_live_page_does_NOT_disclaim_a_baseline...`
#     reds (a caveat that always renders is a caveat a reader stops reading).
#   * delete the `distinguishable_reconciliation` render -> both reconciliation tests below red.
#   * render the disagreement in `--muted` rather than `--amber` ->
#     `test_MUTATION_the_two_rules_disagreeing_renders_LOUDLY` reds.
# ---------------------------------------------------------------------------------------------


def test_the_runs_own_answer_to_which_side_of_zero_reaches_the_reader(live):
    """The payload held two answers to one question and rendered one of them.

    Fires on: dropping the reconciliation render. Keyed to the feed's own sentence, so it holds at
    whatever the next floor reads and whichever way the two rules fall.
    """
    feed = _live_feed()
    block = (feed.get("error_bar") or {}).get("distinguishable_reconciliation")
    if not block:
        pytest.fail("the published feed carries no reconciliation of the two rules that answer "
                    "'can we call the side', so `distinguishable_from_zero` is in the payload and "
                    "in no sentence -- the state this control was written to end")
    rendered = live["arms-errorbar"]
    assert _door_prose(block["reading"]) in rendered, (
        "the run artefact's own answer reaches no sentence on the page")
    # THE BAR REACHES THE READER, OR THE PAGE SAYS THE ARTEFACT NEVER STATED ONE (2026-09-18).
    #
    # THIS USED TO BE `str(bar_sems) in rendered` AND IT WAS KEYED TO TODAY'S ANSWER TWICE OVER.
    # It passed only while the bar was the integer `2`: the page prints the bar to three decimal
    # places, so `str(2.1098155778333156)` is in no sentence the reader ever sees, and the
    # assertion would have gone red on the day the producer adopted the honest bar -- when the
    # page became MORE correct, not less. It would also have gone red as `"None"` on every family
    # folded before the producer began stamping the bar it graded at, which is a real and honest
    # state rather than a defect.
    #
    # THE PROPERTY IT MEANT TO ASSERT: a reader can tell which rule produced the verdict. Either
    # the threshold is on the page, or the page says plainly that the artefact did not record one.
    # An unstated bar rendered silently is the fail-open reading -- the reader assumes the two
    # rules matched because nothing said otherwise.
    floor_bar = block["the_floors_rule"]["bar_sems"]
    if floor_bar is None:
        assert "does not state the bar" in block["reading"], (
            "the artefact never said which bar it was graded at and the page does not say so, so "
            "a reader takes the agreement below as an agreement between two RULES when it is only "
            "between two answers")
    else:
        # ACCEPTED IN EITHER SPELLING THE BLOCK CAN PRODUCE, because the page prints the sentence
        # the block composes and the block formats an integer bar and a derived one differently.
        # Pinning one spelling is what made the previous version of this assertion a control on
        # today's artefact rather than on the property.
        spellings = {"{:g}".format(floor_bar), "{:.3f}".format(floor_bar)}
        assert any(text in rendered for text in spellings), (
            "the floor's bar ({}) does not reach the reader in any spelling, so the two answers "
            "cannot be told apart even when both are printed".format(sorted(spellings)))


def test_MUTATION_the_two_rules_disagreeing_renders_LOUDLY_and_states_no_side():
    """R15 reachability on the branch that matters, and it is not hypothetical: `origin/main`
    carried `distinguishable_from_zero: true` under prose reading 'cannot yet resolve ... in
    either direction' on the day this landed.

    Amber, not muted: the disagreement is the one state in which the page is entitled to neither
    answer, and a reader skims grey.
    """
    feed = _live_feed()
    eb = dict(feed["error_bar"])
    eb["distinguishable_reconciliation"] = dict(
        eb["distinguishable_reconciliation"],
        agree=False,
        reading="THESE TWO RULES DISAGREE, so no side is stated on this page.")
    feed["error_bar"] = eb
    raw = _render(feed, raw=True)["arms-errorbar"]
    assert "THESE TWO RULES DISAGREE" in raw, (
        "a disagreement between the run's rule and the page's rendered nothing at all")
    assert "var(--amber)" in raw.split("THESE TWO RULES DISAGREE")[0][-200:], (
        "the disagreement renders in the page's ordinary prose colour, so the one sentence saying "
        "this figure has two answers reads like the rest of the paragraph")


def test_MUTATION_a_baseline_that_is_not_the_pages_current_run_SAYS_SO():
    """The reader must not meet a `before` figure that matches nothing else on the page in silence.

    This is the state `origin/main` is in: its canonical run is the 2026-09-10 one and this
    experiment's control arm is the pinned 2026-09-09 pre-departure run. On THIS base the two are
    the same run, so the branch is entered here by feeding the flag the value origin's feed has.
    """
    feed = _live_feed()
    block = feed.get("departure_term_rerun")
    if not block or not block.get("available"):
        pytest.skip("no second-draw block is published; its own tests own that branch")
    feed["departure_term_rerun"] = dict(
        block,
        baseline_is_the_pages_current_run=False,
        baseline_generated_at="2026-09-09T13:58:12Z",
        baseline_artefact="docs/observability/value_cycle_ab_s1_three_arm_20260909c.json",
        baseline_note="THE CONTROL ARM IS PINNED TO A DATED RUN -- and here is why.")
    rendered = _render(feed)["arms-errorbar"]
    assert "THE CONTROL ARM IS PINNED TO A DATED RUN" in rendered, (
        "the page printed a baseline figure drawn from a different run than every other figure "
        "on it, and said nothing")
    assert "2026-09-09T13:58:12Z" in rendered, (
        "the disclaimer does not name WHICH run the baseline is, so a reader cannot check it")
    assert "value_cycle_ab_s1_three_arm_20260909c.json" in rendered, (
        "the disclaimer names no artefact, so the claim cannot be followed to a file")


def test_the_live_page_does_NOT_disclaim_a_baseline_that_IS_its_current_run(live):
    """The other half of the partition. A caveat that renders in every state is a caveat that
    carries no information and that a reader learns to skip -- and it would hide the day the
    baseline really does diverge."""
    feed = _live_feed()
    block = feed.get("departure_term_rerun") or {}
    if block.get("baseline_is_the_pages_current_run") is not True:
        pytest.skip("on this publish the pinned baseline is NOT the page's current run, so the "
                    "disclaimer is correct to render -- the mutation test above owns that branch")
    assert "is NOT the run this page's other figures are drawn from" not in live["arms-errorbar"], (
        "the page disclaims a divergence between its baseline and its current run on a publish "
        "where they are the same run")
# ---------------------------------------------------------------------------
# THE BLIND ENVELOPE — four books that cannot see a home, and where the chosen one sits
#
# WHY THIS SECTION EXISTS. Every other control in this file grades the page against ONE baseline.
# The thesis's own requirement is a baseline to beat, and a single baseline cannot answer the
# question that decides whether a gap is a result at all: how far apart do two baselines sit
# anyway? On 2026-09-11 four fabric-blind books existed in one world for the first time, so the
# spread BETWEEN baselines became measurable — and it turned out to be WIDER than the gross-margin
# gap everyone had been reading as the cost of choosing, and NARROWER than the bad-debt and net
# margin gaps nobody had published.
#
# WHAT THESE CONTROLS ARE KEYED TO, and it is deliberately not today's answer. A control pinned to
# "net margin reads −3.01%" goes red the day a fifth arm lands and makes the page MORE honest, and
# stays green if the whole block silently starts rendering the wrong direction. So the property
# is: for every line the feed carries, a position against the blind span reaches the reader, and
# the position the reader gets is the position the producer computed. Both halves survive any
# number moving; neither survives the block going quiet or disagreeing with its own feed.
# ---------------------------------------------------------------------------

#: What a reader is shown for each of the producer's three position states. The door spells these
#: out rather than printing the enum, so the map is the door's contract and lives here, once.
_BLIND_POSITION_WORDS = {"inside": "INSIDE the span",
                         "above_all": "ABOVE every blind book",
                         "below_all": "BELOW every blind book"}


def _blind(feed=None) -> dict:
    """The envelope block as published, or a skip naming what is missing."""
    block = ((_live_feed() if feed is None else feed).get("blind_envelope")) or {}
    if not block.get("available"):
        pytest.skip("this publish carries no available blind envelope ({}) -- "
                    "`test_a_blind_envelope_the_producer_WITHHELD_renders_its_reason` owns that "
                    "branch".format(block.get("why_not")))
    return block


def test_every_line_the_producer_MEASURED_reaches_the_reader_with_a_position(live):
    """THE PROPERTY, and the whole reason the block was built: a reader can see where the chosen
    book sits against the blind span on EVERY line, not on the flattering ones.

    Keyed to the feed's line list, so a sixth line added to the artefact is covered the day it is
    added. Keyed to the position WORD and never to a percentage, so every figure here may move
    without this going red — and the block cannot go quiet on a line without it going red.

    Fires on: dropping any row from the render, and on a line rendering a span with no position
    beside it (which is the shape that reads as "measured, no verdict").
    """
    block = _blind()
    text = live["arms-blind-envelope"]
    assert block.get("lines"), "the producer published an available envelope carrying no lines"
    for line in block["lines"]:
        assert line["label"] in text, (
            "the {!r} line is measured in the feed and reaches no reader of the page".format(
                line["label"]))
        if not line.get("available"):
            continue
        word = _BLIND_POSITION_WORDS[line["position"]]
        assert word in text, (
            "the page shows no position for {!r}: the producer computed {!r} and the reader gets "
            "a span with no verdict beside it".format(line["label"], line["position"]))


def test_the_position_the_reader_GETS_is_the_position_the_producer_COMPUTED(live):
    """The page does not get to disagree with its own feed about which side of the span it fell.

    THE COUNTING IS WHAT MAKES THIS BITE. Asserting each position word is merely PRESENT is an OR
    across every line — three lines below the span and one wrongly rendered below make the string
    appear either way. So the number of lines the producer put in each state must equal the number
    of times a reader is told that state, which is falsified by a single line rendering the wrong
    side even when the other four are right.

    Fires on: inverting the position map, and on any single row taking another row's word.
    """
    block = _blind()
    text = live["arms-blind-envelope"]
    for state, word in _BLIND_POSITION_WORDS.items():
        expected = sum(1 for ln in block["lines"]
                       if ln.get("available") and ln.get("position") == state)
        assert text.count(word) == expected, (
            "the producer computed {} line(s) {!r} and the page says so {} time(s)".format(
                expected, state, text.count(word)))


def test_the_digest_that_makes_the_five_arms_comparable_is_on_the_block(live):
    """Five arms are one experiment only because they are five arms of ONE world.

    A reader shown a span across four books with no way to check they are the same world is being
    asked to take the comparison on trust, and "a spread from one world over an estimate from
    another" is this repository's named way of publishing something misleading. The digest is the
    precondition of every row, so it renders with them.

    Fires on: dropping the digest line, and on the block rendering while the producer's own
    comparability sentence goes nowhere.
    """
    block = _blind()
    text = live["arms-blind-envelope"]
    assert block["world_digest"] in text, (
        "the block publishes a span across {} books and never says they share a world".format(
            block["blind_arm_count"]))


def test_the_three_caveats_that_bound_every_row_reach_the_reader(live):
    """Fast-mode pounds, one seed, and one arm held second-hand.

    Each of these makes a row mean LESS than it looks, and a figure published without the bound
    its evidence earns is worse than no figure. They are the producer's sentences, asserted by
    identity rather than by keyword, so a reworded caveat cannot pass by containing the word the
    test happened to look for.

    Fires on: dropping any of the three from the render.
    """
    block = _blind()
    text = live["arms-blind-envelope"]
    for key in ("pounds_are_not_publishable", "one_seed", "second_hand_caveat"):
        sentence = (block.get(key) or "").split(" -- ")[0].split(". ")[0]
        assert sentence and sentence in text, (
            "the {!r} caveat bounds every row above it and reaches no reader".format(key))


def test_MUTATION_which_direction_is_WORSE_comes_from_the_feed_and_not_from_the_sign():
    """THE DEFECT THIS CATCHES IS A PAGE THAT READS PERFECTLY AND IS BACKWARDS.

    On four of the five lines the chosen book being ABOVE the blind books is it doing better. On
    bad debt — the line that carries the whole result — above is it doing WORSE. A block that took
    the direction from the arithmetic would mark bad debt as the good news and net margin as the
    bad, print a fluent sentence either way, and pass every presence control in this file.

    ONE VARIABLE. The two subjects differ in `higher_is_better` on one line and in nothing else;
    the producer's own `worse_for_the_chosen_book` follows it, and the WORSE marking must follow
    that. Both branches are exercised, because a page that marked everything WORSE would satisfy
    a one-sided assertion.
    """
    block = _blind()
    worse_line = next((ln for ln in block["lines"]
                       if ln.get("available") and ln.get("worse_for_the_chosen_book") is True),
                      None)
    assert worse_line is not None, (
        "no line on this publish is worse for the chosen book, so this control cannot be run "
        "against the live feed -- it is UNAVAILABLE, which is a failed check")

    def _rendered(worse):
        feed = copy.deepcopy(_live_feed())
        for line in feed["blind_envelope"]["lines"]:
            if line.get("label") == worse_line["label"]:
                line["worse_for_the_chosen_book"] = worse
        return _render(feed)["arms-blind-envelope"]

    marked = _rendered(True)
    unmarked = _rendered(False)
    assert "WORSE" in marked, "a line the producer calls worse for the chosen book is not marked"
    assert marked.count("WORSE") > unmarked.count("WORSE"), (
        "the WORSE marking does not follow `worse_for_the_chosen_book`, so the page is deciding "
        "which direction is bad from the sign -- and on bad debt the sign says the opposite")


def test_MUTATION_a_verdict_that_TURNS_ON_the_second_hand_arm_is_marked_differently():
    """A verdict that survives dropping the one arm we did not read ourselves is not the same claim
    as one that does not. Rendering both at one confidence publishes the flattering one as though
    it were as solid as the rest.

    WHY THIS ONE COMPOSES ITS SUBJECT INSTEAD OF FINDING IT IN THE LIVE FEED, from 2026-09-15. The
    producer withholds this column entirely when no second-hand arm is in the span, which is the
    live state since ARM C' was excluded for its houses -- so there is no line here to pick and a
    test that picked one would have gone red on a feed that became MORE honest. The RENDER branch
    it guards is still reachable the day a second-hand arm is stamped into this world, and this
    keeps the door for it. What the live feed does instead is covered by
    `test_the_reason_there_is_NO_robustness_column_reaches_the_reader`, which is the branch that
    is actually taken today.

    Both branches, one variable: the same line rendered with the producer's robustness verdict
    flipped and nothing else changed.

    Fires on: rendering the robustness column as one constant string, and on dropping it.
    """
    block = _blind()
    subject = block["lines"][0]

    def _rendered(survives):
        feed = copy.deepcopy(_live_feed())
        # The column exists only when the producer says there is something to drop, so the
        # composed feed has to say so too -- otherwise this asserts against a block that has no
        # fourth column at all and both branches render identically for the wrong reason.
        feed["blind_envelope"]["why_no_robustness_column"] = None
        for line in feed["blind_envelope"]["lines"]:
            if line.get("label") == subject["label"]:
                line["survives_dropping_the_second_hand_arm"] = survives
        return _render(feed)["arms-blind-envelope"]

    holds = _rendered(True)
    turns = _rendered(False)
    assert holds != turns, (
        "a verdict that turns on the second-hand arm renders identically to one that holds "
        "without it, so the reader cannot tell the flattering pair from the solid three")
    assert "turns on it" in turns, (
        "a verdict the producer says does not survive dropping the second-hand arm is not said so")


def test_an_arm_the_producer_EXCLUDED_from_the_span_reaches_the_reader_with_its_reason(live):
    """THE DEFECT: a span over three books, on a page whose record holds five, with no sentence
    about the other two.

    ARM C' cannot be placed in this tree's houses and is out of the span. A reader shown the table
    alone is shown a narrower comparison than the artefact supports and has no way to know it --
    and, worse, the block reads as though every arm ever run agreed to be measured here.

    Keyed to the producer's list, so an arm that comes back into the span stops being asserted and
    a second exclusion is covered the day it appears. Fires on: dropping the exclusions from the
    render, and on rendering the labels without the reasons.
    """
    block = _blind()
    text = live["arms-blind-envelope"]
    gone = block.get("excluded_arms") or []
    if not gone:
        pytest.skip("this publish excludes no arm, so there is nothing owed to the reader here")
    for arm in gone:
        assert arm["label"] in text, (
            "{!r} is not in the span and the page never says so".format(arm["label"]))
        assert _door_prose(arm["why"])[:80] in text, (
            "{!r} is dropped in front of the reader with no reason".format(arm["label"]))


def test_the_reason_there_is_NO_robustness_column_reaches_the_reader(live):
    """FAIL CLOSED, ON THE SURFACE, for a column that used to be there and is not.

    A table that quietly loses its fourth column reads as a question nobody asked. The producer
    sends `why_no_robustness_column` precisely so the absence is stated, and an absence stated only
    in the feed is not stated.

    Fires on: rendering the block with the column gone and the sentence dropped.
    """
    block = _blind()
    why = block.get("why_no_robustness_column")
    if not why:
        pytest.skip("this publish carries a robustness column -- "
                    "`test_MUTATION_a_verdict_that_TURNS_ON_the_second_hand_arm_is_marked_"
                    "differently` owns that branch")
    assert _door_prose(why)[:80] in live["arms-blind-envelope"], (
        "the robustness column is absent and the page does not say why")


def test_MUTATION_the_number_of_blind_books_in_the_HEADING_follows_the_feed():
    """THE DEFECT, and it was live until 2026-09-15: the heading said "four books" in words while
    the table below it held however many the feed carried.

    An arm was then excluded and the span became three. A heading that counts on its own would have
    gone on saying four over a table of three, with nothing on the page to disagree with it -- the
    most readable kind of wrong.

    One variable, both branches: the same feed rendered at two arm counts.
    """
    _blind()  # a withheld block has no heading to count in -- that branch has its own control

    def _rendered(count):
        feed = copy.deepcopy(_live_feed())
        feed["blind_envelope"]["blind_arm_count"] = count
        return _render(feed)["arms-blind-envelope"]

    assert "3 books that cannot see" in _rendered(3)
    assert "7 books that cannot see" in _rendered(7), (
        "the heading's arm count does not come from the feed, so it can disagree with the table "
        "under it and nothing here would notice")


def _per_win_feed(per_win, basis="BASIS-SENTENCE the totals sum each settled book unweighted"):
    """The live feed with every available line's per-weighted-win reading set to `per_win`."""
    feed = copy.deepcopy(_live_feed())
    feed["blind_envelope"]["per_weighted_win_basis"] = basis
    for line in feed["blind_envelope"]["lines"]:
        if line.get("available"):
            line["per_weighted_win"] = copy.deepcopy(per_win)
    return feed


def test_MUTATION_the_per_win_reading_reaches_the_reader_beside_the_totals():
    """THE DEFECT (2026-10-07): the only comparison against the flat-rule baseline ranked an
    unweighted total of a sample drawn for DIFFERENCE against culls that weight every account the
    same. The per-win reading is the like-for-like one; a page that carries it only in the feed
    publishes the misleading column alone.

    Both branches, one variable: the same per-win block at two positions, and its withheld form.
    The withheld branch must render the producer's own reason, never a blank cell.
    """
    _blind()
    below = {"available": True, "position": "below_all", "distance_pct": -16.2,
             "distance_in_standard_errors": -1.07, "worse_for_the_chosen_book": True}
    above = dict(below, position="above_all", distance_pct=3.0, distance_in_standard_errors=0.4,
                 worse_for_the_chosen_book=False)
    lo = _render(_per_win_feed(below))["arms-blind-envelope"]
    hi = _render(_per_win_feed(above))["arms-blind-envelope"]
    assert "below every blind book, by -16.20% (1.1 standard errors)" in lo, lo[-1500:]
    assert "above every blind book, by +3.00% (0.4 standard errors)" in hi
    assert "per settlement-weighted win" in lo and "BASIS-SENTENCE" in lo, (
        "the per-win column renders with no header or no statement of what it counts")
    gone = _render(_per_win_feed({"available": False,
                                  "why_not": "ARM Q carries no per-weighted-win figures"}))
    assert "withheld: ARM Q carries no per-weighted-win figures" in gone["arms-blind-envelope"]


def test_the_per_win_column_adds_no_UPPER_CASE_position_words_to_the_totals_count():
    """The totals column is controlled by COUNTING its position words. A per-win column that reused
    them would double the count and either red that control or, worse, let a wrong totals row hide
    behind a per-win word. The per-win words are lower case for exactly that reason."""
    block = _blind()
    text = _render(_per_win_feed({"available": True, "position": "below_all", "distance_pct": -1.0,
                                  "distance_in_standard_errors": None}))["arms-blind-envelope"]
    for state, word in _BLIND_POSITION_WORDS.items():
        expected = sum(1 for ln in block["lines"]
                       if ln.get("available") and ln.get("position") == state)
        assert text.count(word) == expected, (state, text.count(word), expected)


def test_MUTATION_a_blind_envelope_the_producer_WITHHELD_renders_its_reason_and_not_a_gap():
    """FAIL CLOSED, ON THE SURFACE. A block that simply vanishes when its artefact goes missing
    reads to a reader as a comparison nobody thought to make, which is exactly the state this page
    was in before the block existed.

    Fires on: an early return of "" on the unavailable branch, and on a refusal that renders
    without naming its cause.
    """
    feed = copy.deepcopy(_live_feed())
    feed["blind_envelope"] = {
        "available": False,
        "why_not": ("these arms do not share one world, so their spread is a figure from one "
                    "world differenced against a figure from another")}
    text = _render(feed)["arms-blind-envelope"]
    assert text.strip(), "a withheld envelope renders NOTHING, so the page goes quiet about it"
    assert "do not share one world" in text, (
        "the refusal does not name its reason, so a reader cannot tell a missing artefact from "
        "arms that were never comparable")


def test_MUTATION_a_single_WITHHELD_line_renders_as_a_row_and_not_as_a_shorter_table():
    """Four rows where there were five reads as four lines having been measured.

    Fires on: filtering unavailable lines out of the table rather than rendering their reason.
    """
    _blind()  # skips, with the reason named, when this publish has no envelope to withhold FROM
    feed = copy.deepcopy(_live_feed())
    subject = feed["blind_envelope"]["lines"][0]
    label = subject["label"]
    feed["blind_envelope"]["lines"][0] = {
        "key": subject.get("key"), "label": label, "available": False,
        "why_not": "not every arm reports this line, so no span over them is the same quantity"}
    text = _render(feed)["arms-blind-envelope"]
    assert label in text, "a withheld line is dropped from the table rather than saying so"
    assert "WITHHELD" in text, "a withheld line renders with no word telling the reader it is one"
    assert "no span over them is the same quantity" in text, (
        "the withheld line names no reason, so it reads as a line nobody got round to")


# ---------------------------------------------------------------------------
# WHETHER THE ARM WON BY KNOWING ANYTHING, BESIDE HOW MUCH IT WON (2026-09-17)
#
# The direction standing over this work: the discrimination is reported beside the advantage on
# EVERY run, *because the 0.4653 reading is what makes the advantage unattributable*. The panel
# published an 18-draw advantage, three legs and their verdicts, and no discrimination reading.
# ---------------------------------------------------------------------------


def _feed_with_discrimination(block) -> dict:
    """The live feed with the discrimination block replaced, driven through the real door.

    `None` removes the key entirely, which is a THIRD state and not a spelling of absence: a feed
    that never carried the block and a feed carrying a refusal must not render the same.
    """
    feed = copy.deepcopy(_live_feed())
    if block is None:
        feed["error_bar"].pop("discrimination_across_the_family", None)
    else:
        feed["error_bar"]["discrimination_across_the_family"] = block
    return feed


def test_the_families_discrimination_reaches_the_reader_BESIDE_the_advantage(live):
    """THE DEFECT: an advantage published with nothing beside it saying whether it was earned.

    The legs say how much the arm beat the control by. Whether it beat it by KNOWING anything is
    the other half of the same question, and this page has published the first without the second
    before -- `withdrawn_claim` is the retraction of an argument built on a single AUC reading
    from an estimator that scored 0.646, 0.672, 0.465, 0.465 and 0.130 in four days.

    KEYED TO THE PROPERTY, NOT TO TODAY'S ANSWER. It asserts a reader meets a discrimination
    verdict in the same panel as the advantage, whatever that verdict is. A family that gains a
    real AUC keeps this green; a page that goes quiet about it reds.
    """
    rendered = live["arms-errorbar"]
    assert "DISCRIMINATION BESIDE THIS ADVANTAGE" in rendered.upper(), (
        "the advantage and its legs reach the reader with no discrimination verdict beside them, "
        "so a reader cannot tell an arm that won by knowing from one that won by charging: "
        + rendered[-600:])


def test_a_discrimination_that_CANNOT_be_read_says_so_rather_than_going_quiet():
    """R15 fail-silent, on the branch this page is actually in today.

    A block that rendered only when it resolved would put "measured and unavailable" into the same
    pixels as "nobody asked" -- which is the exact defect this panel was repaired for this morning
    one level up, where a leg nobody summarised read identically to a leg with nothing in it.
    """
    rendered = _render(_feed_with_discrimination({
        "available": False, "state": "asked_and_unanswerable",
        "seeds_carrying_an_auc": 0, "seeds_in_family": 18,
        "reading": "THIS FAMILY WAS ASKED AND CANNOT ANSWER.",
        "what_this_costs": "So this page cannot say whether it won by knowing anything.",
        "reason": "18 of 18 seed rows carry no figure."}))["arms-errorbar"]
    assert "CANNOT BE READ" in rendered.upper(), rendered[-500:]
    assert "THIS FAMILY WAS ASKED AND CANNOT ANSWER." in rendered, rendered[-500:]
    assert "won by knowing anything" in rendered, (
        "the refusal reached the page without what it COSTS, so it reads as a footnote rather "
        "than as half the thesis going unmeasured: " + rendered[-500:])
    assert "0 of 18" in rendered, (
        "the counts that let a reader check the refusal did not reach them: " + rendered[-500:])


def test_MUTATION_a_feed_with_NO_discrimination_block_AT_ALL_says_so_rather_than_going_quiet():
    """THE FALLTHROUGH BRANCH, which is the one a truthy check silently takes.

    "The feed carries no block" and "the block says unavailable" are different failures -- the
    first is a publisher that stopped emitting, the second a family that cannot answer -- and a
    page that rendered nothing for the first would hide a regression in the producer behind a
    sentence that looks like a considered refusal.
    """
    rendered = _render(_feed_with_discrimination(None))["arms-errorbar"]
    assert "SAYS NOTHING ABOUT WHETHER THE ARM WON BY KNOWING ANYTHING" in rendered.upper(), (
        "the discrimination block vanished from the feed and the page rendered nothing at all, so "
        "a producer that stops emitting it is invisible to a reader: " + rendered[-500:])


def test_a_MEASURED_discrimination_renders_its_FIGURE_with_the_no_information_point(live):
    """THE OTHER HALF: without it, every control above is satisfied by a page that only refuses.

    A renderer that returned the refusal on every branch would pass both tests above. This drives
    the measured branch -- the state a floor run under today's producer will be in -- and asserts
    the figure reaches the reader NEXT TO 0.5, because 0.61 means nothing to a reader who is not
    told what no information would have scored.
    """
    rendered = _render(_feed_with_discrimination({
        "available": True, "state": "measured", "seeds_in_family": 9,
        "spread": {"mean": 0.6148, "min": 0.55, "max": 0.68},
        "reading": "Measured over the same 9 draws. 0.5 is the no-information point."
    }))["arms-errorbar"]
    assert "0.615" in rendered, (
        "a measured discrimination did not reach the reader as a figure: " + rendered[-500:])
    assert "0.550" in rendered and "0.680" in rendered, (
        "the spread across draws did not reach the reader, so one family's mean reads as a "
        "single settled number: " + rendered[-500:])
    assert "0.5 is the no-information point" in rendered, rendered[-500:]


# ---------------------------------------------------------------------------
# AND WHETHER WHAT WAS MEASURED CLEARS ITS OWN NULL (2026-09-17)
#
# The block above reached the reader saying "0 of 18 draws carry a figure". That is a count and it
# answers the thesis question in neither direction. The AUC's own null needs no family -- it is
# `sqrt((n1+n2+1)/(12*n1*n2))` over the outcome counts -- so the reading was available at one seed
# the whole time and the page published a count instead.
# ---------------------------------------------------------------------------


def test_the_AUC_reaches_the_reader_AGAINST_ITS_OWN_NULL_and_not_as_a_count(live):
    """THE DEFECT: a page that can only say how many draws carry a figure.

    KEYED TO THE PROPERTY. It asserts the reader meets a distance from the no-information point
    and a side, never that the side is today's NOT DEMONSTRATED. An arm that starts clearing its
    null keeps this green, which is the direction a control must stay green in.
    """
    rendered = live["arms-errorbar"]
    assert "own null" in rendered, (
        "the page states a discrimination count with nothing placing it against the null of the "
        "statistic itself, so a reader cannot tell 0.57 from chance: " + rendered[-600:])
    assert "null SDs from chance" in rendered, (
        "the reading reaches the reader with no ruler on it, and an AUC without its null is the "
        "figure this page already retracted once")


def test_the_PER_DRAW_verdict_the_REFUSED_pooling_and_the_PRICE_reach_the_reader(live):
    """THE DEFECT: a family mean against a null, and nothing a reader can act on.

    Three things the feed has carried since 2026-09-19 and the page did not render. Each answers a
    question the mean cannot: whether any SINGLE draw cleared its own null; what the sqrt(n) this
    block refuses would have read had it been taken; and what a sign COSTS, in rosters, beside the
    money leg's own price in seeds. The third is the one that changes a decision -- read without
    its unit, the smaller number says the rank question is the cheap one.

    KEYED TO THE PROPERTY. It asserts the reader meets a per-draw count, the refused arithmetic
    labelled as refused, and a price with its unit on it -- never today's zero-of-twelve, 3.77 or
    four rosters. A family that starts clearing its null keeps every leg of this green.
    """
    rendered = live["arms-errorbar"]
    assert "clear their own null" in rendered, (
        "the page states the family mean's distance and never says how many single draws cleared "
        "the bar, so twelve draws each 1.1 SDs out and twelve straddling chance render alike: "
        + rendered[-600:])
    assert "as independent would read" in rendered and "It is refused" in rendered, (
        "the sqrt(n) that would state this advantage is refused only in the producer's docstring, "
        "so a reader cannot tell it was rejected on evidence rather than never considered")
    assert "independent rosters" in rendered, (
        "the price of a sign does not reach the reader in the unit the statistic replicates in, "
        "which is the half of this reading that tells anyone what compute to buy")


def test_the_two_prices_NEVER_render_without_the_unit_that_makes_them_comparable():
    """4 against 102 is a decision a reader would get backwards.

    Fires on: printing the roster count and the money leg's seed count side by side with no
    sentence saying they are different units. Driven through a constructed feed rather than the
    live one so the leg keeps firing on the day the live counts change.
    """
    feed = _feed_with_discrimination({
        "available": False, "state": "asked_and_unanswerable", "seeds_in_family": 18,
        "seeds_carrying_an_auc": 0, "reading": "This family was asked and cannot answer.",
        "what_this_costs": "The advantage beside it cannot be attributed.",
        "against_the_statistics_own_null": {
            "available": True, "mean_auc": 0.5629, "demonstrated": False, "seeds_read": 12,
            "null_sds_above_no_information": 1.08, "null_point": 0.5,
            "seeds_clearing_their_own_null": 0, "widest_single_seed_distance": 1.5,
            "sds_needed_to_state_a_sign": 1.959963984540054,
            "reading": "Inside its own exact 95% null.",
            "rosters_to_state_a_sign": {
                "available": True, "rosters_needed_to_state_a_sign": 4,
                "the_unit_is_a_roster_not_a_seed": "A roster is one independently drawn book.",
                "what_this_count_is": "the rosters this reading would need at this distance."},
            "against_the_money_legs_price": {
                "available": True, "money_leg_seeds_needed_to_state_a_sign": 102,
                "the_units_differ": (
                    "the money leg's count is in SEEDS and the rank leg's is in ROSTERS.")},
        }})
    text = _render(feed)["arms-errorbar"]
    assert "4 independent rosters" in text and "102 seeds" in text, (
        "the two prices stopped rendering together, so this control is asserting against a block "
        "that is not on the page (R15)")
    assert "SEEDS" in text and "ROSTERS" in text, (
        "the page prints 4 beside 102 with no unit on either, so a reader takes the rank question "
        "for the cheaper one when they are not counted in the same thing")


def test_the_seed_familys_spread_NEVER_renders_as_the_AUCs_interval():
    """The tempting wrong repair, refused where a reader would actually meet it.

    Fires on: a renderer that prints the family's min-max across draws beside the AUC with nothing
    saying it is seed sensitivity. Measured 2026-09-17: that spread is seven times narrower than
    the null, so it is the most misleading interval this block could carry.

    Driven through the MEASURED branch, which the live feed is not in -- a control that only ever
    saw today's refusal could not fire on the branch where the wrong ruler becomes renderable.
    """
    feed = _feed_with_discrimination({
        "available": True, "state": "measured", "seeds_in_family": 9,
        "spread": {"mean": 0.6148, "min": 0.55, "max": 0.68},
        "spread_is_seed_sensitivity_not_the_null": (
            "This is how far the AUC moved when the SEED moved. It is not the interval on the "
            "figure."),
        "reading": "Measured over the same 9 draws. 0.5 is the no-information point.",
        "against_the_statistics_own_null": {
            "available": True, "mean_auc": 0.6148, "demonstrated": False,
            "null_sds_above_no_information": 1.99, "null_point": 0.5,
            "reading": "Inside its own exact 95% null, so discrimination is not demonstrated.",
            "family_spread_is_not_the_interval": {
                "family_sd": 0.0083, "times_narrower_than_the_null": 6.9,
                "why": "A seed family measures how far this instrument moves when its SEED moves."},
        }})
    text = _render(feed)["arms-errorbar"]
    assert "0.550" in text or "0.55" in text, (
        "the measured branch stopped rendering its spread at all, so this control is asserting "
        "against a block that is not on the page (R15)")
    assert "when the SEED moved" in text, (
        "a range across draws renders beside the AUC with nothing telling the reader it is seed "
        "sensitivity rather than the figure's interval")
    assert "narrower than this null" in text, (
        "the page prints two widths and no reason to prefer either, which leaves the narrower -- "
        "and wrong -- one as the reader's interval")


def test_a_feed_carrying_NO_null_reading_says_so_rather_than_going_quiet():
    """R15 fail-silent. "Nobody computed it" and "computed and it clears nothing" are not the
    same sentence, and a block rendered only when it resolves puts them in the same pixels.
    """
    feed = _feed_with_discrimination({
        "available": False, "state": "asked_and_unanswerable", "seeds_in_family": 18,
        "seeds_carrying_an_auc": 0, "reading": "This family was asked and cannot answer.",
        "what_this_costs": "The advantage beside it cannot be attributed."})
    text = _render(feed)["arms-errorbar"]
    assert "NOTHING PLACES IT AGAINST ITS OWN NULL" in text.upper(), (
        "a feed with no null reading renders nothing about it, so a page that has stopped "
        "computing the figure looks exactly like a page whose figure sits on chance")


def test_a_familys_repeated_draws_reach_the_reader_beside_its_sign(live):
    """The census showed the sems and hid what the bound was made of.

    A family's sign is its mean against its bound, and its bound is a standard deviation across
    its draws. When two of those draws returned the same value to fifteen digits, the bound is
    measuring how often the instrument PINNED and not how far the choosing moves -- and the page's
    only stated selection sign rests on exactly such a bound. A reader handed `3.14 standard
    errors from zero (negative)` with no repeat count beside it is being handed the decisive half.

    KEYED TO THE PARTITION. Nothing here asserts a repeat COUNT: it asserts that whatever count
    the feed reached arrives on the page, for every family, including the ones that repeat none --
    "0 of 12" is the row that makes the others mean anything.
    """
    census = (_live_feed().get("error_bar") or {}).get("does_the_sign_replicate") or {}
    assert census.get("families"), "the published census names no family"
    rendered = live["arms-errorbar"]
    counted = 0
    for family in census["families"]:
        rep = family.get("repetition") or {}
        if not rep.get("countable"):
            continue
        counted += 1
        assert "{} of {} draws repeat another".format(
            rep["draws_that_repeat_another"], rep["draws"]) in rendered, (
            "{!r} carries {} of {} draws repeating another in the feed and the page does not say "
            "so, so its bound reaches a reader with nothing to qualify it".format(
                family["family"], rep["draws_that_repeat_another"], rep["draws"]))
    assert counted, (
        "NO family in the published census carries a countable repeat count, so this control "
        "asserted nothing -- an empty evidence set reading to the guard as no complaint")
    assert _door_prose(census["width_against_repetition"]["reading"]) in rendered, (
        "the census compares the widths of the repeating families against the clean ones and the "
        "page does not carry the answer, so five repeat counts are left for a reader to assemble")


def test_MUTATION_a_family_that_repeats_a_draw_renders_amber_and_a_clean_one_does_not():
    """R15 fail-silent on the styling: a row ambered on every branch qualifies nothing.

    Stripped to text, "2 of 12 draws repeat another" and "0 of 12 draws repeat another" are two
    similar-looking rows, and the one that matters is the one whose bound is not a fact about the
    world. The colour is what stops a skimming reader taking the narrowest family's sign at face
    value, so both branches are driven and the markup is asserted -- which `_text` cannot see.

    THE SUBJECT IS THE RENDERER, so the feed is built here. Borrowing the live census would make
    this control silently un-runnable the day no published floor repeats a draw.
    """
    def _census(repeats):
        return {
            "the_reading": "A sentence about whether the signs survive a change of floor.",
            "families": [{"family": "SOME FLOOR", "available": True, "seeds": 12,
                          "repetition": {"countable": True, "draws": 12,
                                         "distinct_values": 12 - repeats,
                                         "draws_that_repeat_another": repeats},
                          "legs": {"selection_gbp": {"sems_from_zero": 3.14,
                                                     "what_this_family_states": "negative"}}}],
            "per_leg": {"selection_gbp": {
                "subject": "the selection leg", "verdict": "not_settled",
                "families_that_state_a_sign": 1, "families_that_could_grade_it": 1,
                "signs_stated": ["negative"]}},
            "width_against_repetition": {
                "answerable": False,
                "reading": "There are not two groups here to compare widths between."},
        }

    def _rendered(repeats, raw=False):
        feed = _live_feed()
        feed["error_bar"] = dict(feed["error_bar"], does_the_sign_replicate=_census(repeats))
        return _render(feed, raw=raw)["arms-errorbar"]

    assert "2 of 12 draws repeat another" in _rendered(2), _rendered(2)[-500:]
    assert "0 of 12 draws repeat another" in _rendered(0), (
        "a floor that repeats NO draw says nothing about its draws, so the count appears only "
        "where it is bad news and a reader cannot tell a clean floor from an unasked one")

    def _own_span(raw, marker):
        """The FAMILY ROW's own opening tag, not whatever span happens to precede it.

        A fixed character window fails open here: the leg rows immediately above a family are
        ambered whenever the sign is unsettled, so a window wide enough to be safe swallows THEIR
        colour and the control passes on a family row that carries none of its own.
        """
        before = raw.split(marker)[0]
        assert "<span" in before, before[-300:]
        return before[before.rindex("<span"):]

    assert "var(--amber)" in _own_span(_rendered(2, raw=True), "2 of 12 draws repeat another"), (
        "a family whose bound is made of repeated draws renders in the same colour as one drawn "
        "clean, so the qualification on the page's only stated sign is invisible to a skim")
    assert "var(--amber)" not in _own_span(
        _rendered(0, raw=True), "0 of 12 draws repeat another"), (
        "a family that repeats nothing is ambered anyway, so the amber qualifies nothing")


def test_the_HEADLINE_floors_own_repeat_count_reaches_the_reader(live):
    """THE DEFECT: the qualification was two inches down the page and did not reach the claim.

    The census above carries a repeat count per family, and the finding beside it establishes that
    every family on this disk that repeats a draw is bounded more tightly than every one that does
    not, with no overlap. The floor the HEADLINE is stated on -- the strongest claim this page
    makes about the choosing, and the one leg that could be value MADE rather than moved -- is not
    one of those families. So a reader met "sits 2.5 standard errors from zero against this
    family's own bar of 2.11" with its own count published nowhere, while the evidence that
    qualifies it rendered a few hundred pixels below about OTHER floors.

    KEYED TO THE FEED'S OWN COUNT AND NOT TO 5-OF-18. The day a floor drawn clean at this book
    lands, the count goes to zero and this control asserts THAT number arrived instead. A control
    pinned to today's answer reds when the evidence improves and stays green when the claim rots.
    """
    leg = ((_live_feed().get("error_bar") or {}).get("selection_leg") or {})
    rep = leg.get("repetition") or {}
    rendered = live["arms-errorbar"]
    assert rep, (
        "the headline block publishes no repeat count for the floor it is stated on, so the "
        "sentence a reader meets carries no qualification and nothing on the page can supply one")
    if rep.get("countable") is not True:
        assert _door_prose(rep["why_not"]) in rendered, (
            "the page cannot say whether its own floor repeated a draw and does not tell the "
            "reader that -- an uncounted question rendering as a question answered 'none'")
        return
    assert "{} of those {} draws repeat another draw".format(
        rep["draws_that_repeat_another"], rep["draws"]) in rendered, (
        "the headline floor's repeat count is in the feed and not on the page")
    # AND THE CONSEQUENCE, NOT ONLY THE COUNT. A number with nothing saying what it does to the
    # bound is a number a reader skims past; the producer's own sentence is what makes it a
    # qualification, and it is asserted here rather than re-typed so the two cannot drift.
    why = leg.get("sign_withheld_because_the_family_repeats_draws")
    if rep["draws_that_repeat_another"] > 0:
        assert why, (
            "the published floor repeats its own draws and the feed states no consequence, so the "
            "page's strongest claim is qualified by a bare integer")
        assert _door_prose(why) in rendered, (
            "the reason the count matters is in the feed and not on the page")
        assert leg.get("sign") is None and leg.get("sign_is_stateable") is not True, (
            "the page states a side off a bound partly made of draws that pinned")
    else:
        assert why is None, (
            "a floor that repeats nothing carries a refusal keyed to repetition, so the refusal "
            "is not keyed to the property it names")


def test_the_CURRENT_WORLD_panels_own_legs_carry_their_repeat_counts_to_the_reader(live):
    """THE DEFECT: the page's SECOND home for the sign verdict asked the question nowhere.

    The rung above covers the headline block, whose leg builder is `_leg_over_its_own_family`. The
    current_world panel composes its verdict through `_leg_in_this_world` instead and never
    touches that function, so until 2026-09-22 the repetition rule reached the headline and not
    the three legs rendering in `#arms-legs-first`. One legal requirement, two implementations, on
    a page where the second one would have stated a side two inches under a headline withholding
    its own for exactly this reason.

    IT IS NOT A DORMANT RULE ON TODAY'S FEED. The level leg's family repeats 4 of its 9 draws and
    its verdict is `True` the moment the rule is removed -- it clears its bound, survives a
    re-draw and determines a sign. What keeps it off the page today is the panel's superseded-run
    withdrawal, one gate further out and for an unrelated reason.

    KEYED TO THE FEED'S OWN COUNTS AND NOT TO 4-OF-9. The day a clean floor lands in this world
    every leg goes to zero and this control asserts THAT number arrived, on every leg, because a
    count that renders only when it is bad news teaches a reader its absence means the question
    was not asked.
    """
    # ON THE BOUNDED FIXTURE (2026-10-04): no leg of the QEP pair is bounded, so the live feed
    # leaves this control nothing to count.
    feed = _feed_whose_current_world_block_speaks()
    panel = feed.get("current_world") or {}
    legs = {name: leg for name, leg in panel.items()
            if isinstance(leg, dict) and "verdict_withheld_because" in leg}
    assert legs, (
        "the current-world panel publishes no legs at all, so this control has no subject and is "
        "passing on absence")
    rendered = _render(feed)["arms-legs-first"]

    counted = 0
    for name, leg in legs.items():
        rep = leg.get("repetition")
        if leg.get("bound_available") is not True:
            assert rep is None, (
                "{} has no admitted floor and carries a repeat count anyway, so the page "
                "qualifies a bound it does not have".format(name))
            continue
        assert rep, (
            "{} is bounded and publishes no repeat count, so a reader cannot tell whether the "
            "width it is graded against is partly the instrument pinning".format(name))
        if rep.get("countable") is not True:
            assert _door_prose(rep["why_not"]) in rendered, (
                "{}'s floor cannot say whether it repeated a draw and the page does not tell the "
                "reader that -- an uncounted question rendering as one answered 'none'".format(
                    name))
            counted += 1
            continue
        assert "{} of those {} draws repeat another draw".format(
            rep["draws_that_repeat_another"], rep["draws"]) in rendered, (
            "{}'s repeat count is in the feed and not on the page".format(name))
        counted += 1
        if rep["draws_that_repeat_another"] > 0:
            # AND THE CONSEQUENCE, IN THE PRODUCER'S OWN WORDS. A bare integer is skimmed past;
            # asserting the feed's sentence rather than a retyped one is what stops this panel
            # growing a second wording of the rule, which is the whole subject of the repair.
            assert _door_prose(leg["verdict_withheld_because"] or "") in rendered, (
                "{} repeats its own draws and the reason that disqualifies it is in the feed "
                "and not on the page".format(name))
            assert leg.get("resolved") is None, (
                "{} states a direction off a bound partly made of draws that pinned".format(name))

    assert counted >= 2, (
        "fewer than two legs of this panel were checkable, so a page rendering the count for one "
        "leg and dropping it for the others would pass this control")


# BOTH READINGS OF THE CHOOSING, EACH LABELLED WITH THE CODE IT WAS MEASURED ON (2026-09-27).
#
# THE DEFECT. Every bounded selection reading on this page comes from a floor family measured on the
# code of 2026-09-10, and that family states a NEGATIVE direction for the choosing at 2.50 standard
# errors. The SAME 18 seeds re-run at HEAD on 2026-09-25 return a mean on the OTHER side of zero at
# 0.31, and `run_value_cycle_ab --fold` refused to pool the two on the seeds themselves (exit 2, all
# 18 disagree). The page therefore stated a direction the code now running does not reproduce, and
# nothing on it told a reader so. The finding recommended WITHDRAWING the served figure; the
# director reversed that himself on 2026-09-26 -- "Don't withdraw the selection figure -- I was
# wrong to push that. Report what you found" -- so the remedy is BOTH readings, side by side, each
# with its own code, and no direction stated off the pair.
#
# R15 -- the mutations, each run and reverted on 2026-09-27:
#   * delete the `#arms-selection-across-code` assignment -> every rung below reds.
#   * drop `sac.this_page_states` -> `..._states_no_direction_off_the_pair` reds. That block is the
#     only thing on the page standing between two disagreeing readings and a reader who takes the
#     louder one.
#   * amber the leading sentence unconditionally -> `..._OVER_THE_WHOLE_PARTITION` reds. IT
#     SURVIVED TWICE BEFORE THAT RUNG WAS WRITTEN THIS WAY, and both survivals are recorded because
#     each is a named shape. First the rung asked `"var(--amber)" in raw` over the whole block, and
#     two other spans carry amber for their own reasons -- a grep over a block is satisfied by any
#     hit in it. Then, narrowed to the leading span, it still passed: the LIVE readings disagree, so
#     amber is the correct answer on the only feed the rung met, and a page ambered unconditionally
#     agrees with it. The property is that the styling MOVES with the evidence, which cannot be
#     asserted from one branch -- hence one control over both, with a constructed agreeing feed.
#   * cut the row loop to `i < 1` -> `..._BOTH_readings_...` reds. IT ALSO SURVIVED ITS FIRST DRAFT:
#     the composed sentence at the top of the block already names both figures, so `mean_stated in
#     rendered` was green on a page carrying ONE row and a sentence about two. The assertion is the
#     row's own contiguous furniture now, which exists once per reading.
#   * return early on `!sac.available` instead of `!sac.the_reading` -> the constructed-feed rung
#     below reds: a block that renders nothing when it cannot grade the pair publishes the same
#     thing as a block whose two families agreed.
#   * move the assignment BELOW `if (!d.available) return;` -> `..._survives_an_unavailable_feed`
#     reds. That is `blindEnvelope`'s live position and the reason this one is not there.
#
# THE ANTI-TAUTOLOGY LEG IS `test_the_block_states_AGREEMENT_when_the_two_readings_agree`, AND IT
# PAID FOR ITSELF WITHIN THE HOUR. Every rung above asks what the page says while the two families
# disagree, and a block that printed "NO DIRECTION" on every input would pass all of them --
# including on the day a re-run reproduces the served sign, which is the day this page would be at
# its most wrong. `this_page_states` WAS that literal when this rung first ran; it is composed from
# the rows now (`_cross_code_statement`), and the same defect was found a second time in the amber.
def _cross_code(feed: dict) -> dict:
    """The feed's own cross-code block, or a failure naming which half is missing.

    FAIL CLOSED AND NEVER SKIP. A published feed with no such block is the state this whole section
    was written to end, so it is a red here and not a `pytest.skip` -- a skipped control and a
    passing one are indistinguishable in the log that anybody actually reads.
    """
    block = feed.get("selection_across_code")
    assert isinstance(block, dict) and block.get("readings"), (
        "the published feed carries no cross-code selection block, so the page cannot be carrying "
        "both readings and every rung below would be grading an absence")
    return block


def _graded_readings(block: dict) -> list:
    """The readings this block could actually grade, with at least two required.

    TWO IS THE FLOOR AND IT IS ASSERTED, because one reading is not a contrast: a block reduced to
    the served family alone is precisely the page state this section removes, and it would satisfy
    every presence check written over a loop.
    """
    rows = [r for r in block["readings"] if r.get("available")]
    assert len(rows) >= 2, (
        "the published block grades {} reading(s); a single reading is not a contrast and the page "
        "would be back to stating one family's direction unqualified".format(len(rows)))
    return rows


def test_BOTH_readings_of_the_choosing_reach_the_reader_with_their_own_figure_and_date(live):
    """R7: both figures and both measurement dates, on the page, from the published feed.

    KEYED TO THE FEED AND NOT TO TODAY'S TWO NUMBERS. Nothing here asserts -£959.78 or +£169.60:
    the figures, the dates and the commits are all read off the published block, so this rung
    follows the page when a third family lands or when a re-run replaces one of these two. A
    control that hard-coded the pair would go red the day the evidence improved and stay green the
    day the page dropped half of it.
    """
    block = _cross_code(_live_feed())
    rendered = live["arms-selection-across-code"]
    assert rendered, (
        "the cross-code panel rendered nothing at all, so a reader meets one family's direction "
        "with nothing saying today's code does not reproduce it")
    for row in _graded_readings(block):
        # THE ROW AND NOT THE PANEL, and the difference is a survived mutation: the composed
        # sentence at the top of this block already names both figures, so `mean_stated in rendered`
        # stayed green with the row loop cut to `i < 1` -- a page carrying ONE reading and a
        # sentence about two. So the assertion is the row's own contiguous furniture, which only
        # exists once per reading.
        # A SWITCH ROW CARRIES ITS INTERVAL AND NO STANDARD ERROR (2026-09-28): the feed nulls the
        # Gaussian keys on a family the shape check calls two states, and the row must say which.
        bound = ("which fall into two states rather than spreading about one, so no standard "
                 "error is stated; the mean's 90% interval from how often the switch fires is "
                 "{} to {}.".format(*row["switch"]["mean_interval_stated"])
                 if row.get("switch") else "standard error {},".format(row["sem_stated"]))
        expected = "{label} \u2014 {states} : {mean} on {n} seeds, {bound}".format(
            label=_door_prose(row["label"]), states=row["states"].upper(),
            mean=row["mean_stated"], n=row["n"], bound=bound)
        assert expected in rendered, (
            "{}'s own row is not on the page -- expected {!r}. Both readings side by side is the "
            "whole remedy here; a sentence naming two figures with one row rendered is the defect "
            "in its cheapest form".format(row["label"], expected))
        # THE DATE THE CODE WAS RUN, not the date the fold was written. A reader asking "which
        # code" is asking about the runs; the fold date is a filing stamp and was ten days later on
        # one of these two families.
        drawn = ((row.get("which_code") or {}).get("member_runs_drawn_at") or [""])[0][:10]
        assert drawn and drawn in rendered, (
            "{} was measured on runs drawn {} and that date is not on the page, so a reader cannot "
            "tell which of these readings is the older one".format(row["label"], drawn))
        for short in (row.get("which_code") or {}).get("commits_short") or []:
            assert short in rendered, (
                "{} was measured on {} and the page does not name it, so 'labelled with the code "
                "it was measured on' is not what a reader gets".format(row["label"], short))


def test_the_page_states_no_direction_off_the_pair_while_the_two_readings_disagree(live):
    """The one sentence standing between two disagreeing readings and a reader who takes one.

    THE PROPERTY, NOT TODAY'S ANSWER. The branch asserted is chosen by how many DISTINCT sides the
    published readings state -- so on the day a re-run reproduces the served sign this rung asks
    for the agreement sentence instead, without an edit. See the anti-tautology rung below, which
    drives the door with exactly that feed to prove the other branch is reachable at all.
    """
    block = _cross_code(_live_feed())
    rows = _graded_readings(block)
    rendered = live["arms-selection-across-code"]
    sides = {row["states"] for row in rows}
    if len(sides) > 1:
        assert _door_prose(block["this_page_states"]) in rendered, (
            "the published readings state {} different sides for the choosing and the page does "
            "not carry the feed's own refusal to pick one".format(sorted(sides)))
        assert "NO DIRECTION" in rendered, (
            "two readings disagree and the page nowhere says it states no direction, so a reader "
            "is left to take whichever figure they met first")
        # AND THE INSTRUMENT'S OWN VERDICT, which is the part a reader cannot reconstruct from the
        # two means: the fold tool refused to pool these families on the SEEDS, not on a summary.
        assert _door_prose(
            (block.get("the_fold_tools_own_verdict") or {}).get("what_it_means") or "") in rendered
    else:
        assert "not a property of which code measured it" in rendered, (
            "every published reading states the same side and the page does not say so, which is "
            "the reading a reader is most owed once these families agree")


def _agreeing_feed() -> dict:
    """The published feed with both readings made to state ONE side, and nothing else touched.

    THE SENTENCES ARE THE PRODUCER'S, recomposed by its own composers rather than typed here: a
    control that hand-wrote the agreement wording would be a second home for it, green on the day
    the producer's wording moved and the page's went stale. Only `states` is edited, so a page that
    reached the agreeing branch by DROPPING a reading still reds on the figure checks.
    """
    from tools import generate_value_arms_data as gva

    feed = json.loads(json.dumps(_live_feed()))
    block = _cross_code(feed)
    one_side = _graded_readings(block)[0]["states"]
    for row in block["readings"]:
        if row.get("available"):
            row["states"] = one_side
    block["the_reading"] = gva._cross_code_reading(block["readings"], [one_side], 0)
    block["this_page_states"] = gva._cross_code_statement(block["readings"])
    return feed


def _leading_span(raw: str) -> str:
    """The block's first span, whose style attribute is the one a reader's eye is caught by.

    THE WHOLE BLOCK IS THE WRONG SUBJECT and that is a survived mutation, not a preference: this
    rung read `"var(--amber)" in raw` and stayed green through a leading sentence ambered
    unconditionally, because two other spans carry amber for their own reasons. A grep over a block
    is satisfied by any amber in it. The leading span nests nothing, so its style is the substring
    before the first close.
    """
    assert "</span>" in raw, "the panel emitted no closed span, so the leading style cannot be read"
    return raw[:raw.index("</span>")]


def test_the_disagreement_is_flagged_in_the_markup_OVER_THE_WHOLE_PARTITION():
    """R15: amber qualifies, muted footnotes, and stripped to text the two are identical.

    ONE CONTROL OVER BOTH BRANCHES, because a leg over the live feed alone cannot fail. The live
    readings DISAGREE, so amber is the right answer there and a page ambered unconditionally passes
    -- measured on 2026-09-27, the mutation went green twice before this rung was written this way.
    The property is that the styling MOVES with the evidence, which needs both branches in one
    control and a constructed feed for the branch the evidence is not currently in.

    A BLOCK THAT AMBERED NEITHER BRANCH ALSO REDS HERE, which is the other half: the two states must
    differ AND the contested one must be the amber one. Either alone passes on a page that is wrong
    in the opposite direction.
    """
    live_sides = {r["states"] for r in _graded_readings(_cross_code(_live_feed()))}
    assert len(live_sides) > 1, (
        "the published readings AGREE, so this control's contested arm has no live subject -- the "
        "arms below would both be rendering the same branch and the partition is not covered")
    contested = _leading_span(_render(_live_feed(), raw=True)["arms-selection-across-code"])
    agreeing = _leading_span(_render(_agreeing_feed(), raw=True)["arms-selection-across-code"])
    assert "var(--amber)" in contested, (
        "the published readings state {} different sides and the page's leading styling does not "
        "warn the reader that something is contested -- amber qualifies a figure and muted "
        "footnotes it, and the two read identically once the tags are stripped".format(
            len(live_sides)))
    assert "var(--amber)" not in agreeing, (
        "the page ambers its leading sentence on readings that AGREE, so the colour is not keyed to "
        "the evidence and carries no information for a reader at all")


def test_the_cross_code_block_survives_an_unavailable_feed():
    """The branch this block exists for MOST, and the one `blindEnvelope` does not reach.

    `#arms-blind-envelope` is assigned AFTER the door's `if (!d.available) return`, so its own
    comment's claim to render "on every branch" is false. This block is assigned BEFORE it, on
    purpose: a publish whose three-arm artefact cannot be read is exactly the publish on which
    "the page states a direction today's code does not reproduce" would go unnoticed, because
    everything that would have qualified it is gone with the run.

    MUTATION: move the assignment below the early return -> this rung reds and no other does.
    """
    feed = dict(_live_feed())
    block = _cross_code(feed)
    feed["available"] = False
    feed["reason"] = "constructed: the three-arm artefact could not be read"
    rendered = _render(feed)
    assert block["readings"][0]["mean_stated"] in rendered["arms-selection-across-code"], (
        "the three-arm run went unreadable and the cross-code readings left the page with it, so "
        "the one publish that most needs this qualification is the one that loses it")
    assert rendered["arms-note"], (
        "the unavailable feed did not reach the door's own absence notice, so this control proved "
        "nothing about the ordering it is asserting")


def test_the_block_states_AGREEMENT_when_the_two_readings_agree():
    """THE ANTI-TAUTOLOGY LEG. A block printing "NO DIRECTION" on every input passes every rung above.

    WHY IT IS DRIVEN THROUGH THE REAL DOOR AND NOT THE PRODUCER. The claim being refuted is about
    what a READER meets, and a producer composing an agreement sentence nothing renders is the exact
    shape this file exists for. So the feed is edited to make the two readings state one side (see
    `_agreeing_feed`) and the door is driven with it.

    IT CAUGHT THE DEFECT IT WAS WRITTEN FOR, within the hour: `this_page_states` was a literal
    reading "NO DIRECTION for the choosing" on every input, so the page would have gone on refusing
    to pick a side on the day a re-run reproduced the served sign -- the day this block would be at
    its most wrong. It is composed from the rows now.
    """
    feed = _agreeing_feed()
    block = _cross_code(feed)
    assert "NO DIRECTION" not in block["this_page_states"], (
        "the producer's own statement says it states no direction on readings that AGREE, so that "
        "sentence is a literal and not a finding -- the page below cannot be graded on it")
    rendered = _render(feed)["arms-selection-across-code"]
    assert "not a property of which code measured it" in rendered, (
        "the two readings were made to agree and the page did not say so, so its disagreement "
        "branch is unconditional and every rung asserting it proves nothing")
    assert "NO DIRECTION" not in rendered, (
        "the page says it states no direction on a feed whose readings agree, so that sentence is "
        "not keyed to the evidence and cannot be read as a finding")
    for row in _graded_readings(block):
        assert row["mean_stated"] in rendered, (
            "the agreement branch dropped {}'s figure, so it reached agreement by publishing "
            "less".format(row["label"]))


# ── what the selection residual is, where the seed count used to be (2026-09-27) ─────────────

def test_the_selection_legs_root_cause_reaches_the_reader_and_no_seed_count_does(live):
    """THE STATE THIS CLOSES. The feed priced the selection leg's sign in seeds ("14 seeds to state
    a sign") from a standard error over re-draws. The residual turned out to be one household's
    renewal roll priced by a world write-off rule that is under fidelity review. More seeds only
    re-draw that coin, so the count is a precision claim about the wrong unknown.

    Fires on: the producer publishing a seed count, sems-from-zero or a standard error on this leg
    again; the page not rendering the root-cause statement; the statement losing the account, the
    renewal, or its citation.
    """
    leg = _live_feed()["current_world"]["selection_leg"]
    rc = leg.get("root_cause") or {}
    if not rc.get("available"):
        pytest.fail("the live feed states no root cause for the selection leg ({}), so this "
                    "control cannot run -- reported as a failure and never skipped".format(
                        str(rc.get("why_not"))[:200]))
    # NO GAUSSIAN PRICE, read off the feed rather than the page, because the page never rendered
    # these keys and a page-only check would be green before the change too.
    distance = leg.get("distance_to_a_sign") or {}
    # ABSENT IS ALSO NO PRICE: a leg with no bound (the QEP pair) carries no distance block at all.
    assert not distance or (distance.get("available") is False
                            and distance.get("voided_because")), (
        "the selection leg still publishes a distance to a sign: {}".format(distance))
    for key in ("sems_from_zero", "seeds_needed_to_state_a_sign", "seeds_at_the_point_estimate",
                "seeds_needed_interval"):
        assert key not in distance, "the voided distance block still carries `{}`".format(key)
    assert (leg.get("bound") or {}).get("sem_gbp") is None, (
        "the selection leg's bound still carries a standard error")

    rendered = live["arms-legs-first"]
    assert _door_prose(rc["statement"])[:200] in rendered, (
        "the root cause is in the feed and not on the page")
    for fact in (rc["account"], rc["renewal_date"], rc["record"], rc["fidelity_question"]):
        assert fact in rendered, "`{}` does not reach the reader".format(fact)


def test_MUTATION_the_root_cause_renders_all_three_states_distinctly():
    """ONE CONTROL OVER THE WHOLE PARTITION, so a renderer that shows the same thing for two states
    cannot pass. Available renders the statement; refused renders the named reason; absent renders
    neither, because a leg the producer never asked about has not been refused.
    """
    base = copy.deepcopy(_live_feed())
    statement = "POISONED ROOT CAUSE 7f3a: one household, one roll."
    base["current_world"]["selection_leg"]["root_cause"] = {"available": True,
                                                            "statement": statement}
    stated = _render(base)["arms-legs-first"]

    refused = copy.deepcopy(base)
    refused["current_world"]["selection_leg"]["root_cause"] = {
        "available": False, "why_not": "RECORD 9c1e IS NOT ON DISK."}
    refused_text = _render(refused)["arms-legs-first"]

    absent = copy.deepcopy(base)
    absent["current_world"]["selection_leg"].pop("root_cause")
    absent_text = _render(absent)["arms-legs-first"]

    assert statement in stated and "NO ROOT CAUSE IS STATED" not in stated
    assert "RECORD 9c1e IS NOT ON DISK" in refused_text and statement not in refused_text, (
        "the producer refused with a named reason and the page did not say so")
    assert "NO ROOT CAUSE IS STATED" not in absent_text and statement not in absent_text, (
        "a leg the producer never asked about was given a refusal it never made")


def _split_or_fail(feed: dict) -> dict:
    split = (feed.get("current_world") or {}).get("selection_split") or {}
    if not split.get("available"):
        pytest.fail("the live feed does not split the selection leg ({}), so this control cannot "
                    "run -- reported as a failure and never skipped".format(
                        str(split.get("why_not"))[:200]))
    return split


def test_the_selection_legs_two_parts_reach_the_reader_on_every_draw(live):
    """THE STATE THIS CLOSES. The page published selection as one signed number, which reads as
    the per-customer view choosing badly. Split, it is churn pricing winning on every draw and one
    account's write-off losing on every draw. The record said so and the page could not.

    Fires on: the producer dropping either part or a seed; the parts not adding up to the seed's
    selection; the page not rendering a part's figure, the dominant account, or the statement.
    """
    feed = _live_feed()
    split = _split_or_fail(feed)
    assert split["seeds"], "the split names no draws"
    rendered = live["arms-redraw"]
    for row in split["seeds"]:
        for key in ("selection_gbp", "churn_pricing_gbp", "credit_gbp"):
            assert isinstance(row.get(key), (int, float)), "seed {} has no `{}`".format(
                row.get("seed"), key)
        assert abs(row["churn_pricing_gbp"] + row["credit_gbp"] - row["selection_gbp"]) <= (
            split["tolerance_gbp"]), "seed {}: the parts do not rebuild selection".format(row)
        for key in ("churn_pricing_gbp", "credit_gbp"):
            assert _gbp(row[key]) in rendered, "seed {}'s `{}` ({}) is not on the page".format(
                row["seed"], key, _gbp(row[key]))
    for part in ("churn_pricing", "credit"):
        assert _gbp(split[part]["mean_gbp"]) in rendered, "the {} mean is not on the page".format(
            part)
    assert split["dominant_credit_account"]["statement"] in rendered
    assert _door_prose(split["statement"])[:200] in rendered


def test_MUTATION_the_split_renders_all_three_states_distinctly():
    """One control over the whole partition: a split renders its parts, a refusal renders its
    named reason and no parts, an absent block renders neither.
    """
    base = copy.deepcopy(_live_feed())
    _split_or_fail(base)
    base["current_world"]["selection_split"]["credit"]["mean_gbp"] = -7311.0
    stated = _render(base)["arms-redraw"]

    refused = copy.deepcopy(base)
    refused["current_world"]["selection_split"] = {
        "available": False, "why_not": "SELECTION IS NOT SPLIT: SEED 4d2e DOES NOT RECONCILE."}
    refused_text = _render(refused)["arms-redraw"]

    absent = copy.deepcopy(base)
    absent["current_world"].pop("selection_split")
    absent_text = _render(absent)["arms-redraw"]

    assert "−£7,311" in stated and "The choosing leg, split" in stated
    assert "SEED 4d2e DOES NOT RECONCILE" in refused_text
    assert "The choosing leg, split" not in refused_text and "−£7,311" not in refused_text
    assert ("SEED 4d2e" not in absent_text and "The choosing leg, split" not in absent_text), (
        "a split the producer never made was given a rendering")


# ── the same arms through each household's own weights (M3) ──────────────────────────────────
#
# The verdict is published beside the household column and must reach the reader as the scorer
# said it, with the needs it could not measure named. "We cannot tell" is a result (fail closed,
# on the surface). Mutations run 2026-12-10 with the door staged, each reverted: drop the
# `needWeightsBlock` call -> both rungs red; print "better" for every available arm -> the
# partition rung reds.


def _need_weight_arm(key, name, verdict, reason):
    return {"key": key, "name": name, "available": True, "verdict": verdict, "reason": reason,
            "breaches": 0, "flipped_by": [], "households_compared": 120,
            "unmeasured_needs": ["cash_flow", "certainty", "control", "floor"],
            "unpriced_needs": ["time"], "worlds": []}


def test_the_published_need_weight_verdict_reaches_the_reader_with_its_reason():
    """The live feed's block, whatever it says, reaches `#arms-household` -- keyed to the
    property: an absent verdict renders its reason, a present one renders each arm's word."""
    feed = _live_feed()
    nw = feed.get("need_weights")
    assert nw, "the published feed carries no need_weights block"
    rendered = _render(feed)["arms-household"]
    assert "own weights" in rendered
    if nw["available"]:
        for arm in nw["arms"]:
            assert arm["name"] in rendered
    else:
        assert "Not scored" in rendered and nw["reason"].split(":")[0] in rendered


def test_both_need_weight_verdicts_reach_the_reader_and_the_unmeasured_needs_are_named():
    """One rung over the partition: an arm scored "worse", an arm scored "we cannot tell", and an
    arm not scored, all on one page. A renderer that printed one word for every arm reds."""
    feed = copy.deepcopy(_live_feed())
    feed["need_weights"] = {
        "available": True, "unit": "utils pinned per household, never summed",
        "what_this_is_not": "Not value created and not a total.",
        "not_a_target": "A diagnostic, not a target.",
        "arms": [
            _need_weight_arm("value", "Per-customer", "we cannot tell",
                             "positive in every sweep world, but not 'better'"),
            _need_weight_arm("level", "Flat at the same level", "worse",
                             "median household and majority worse off in every sweep world"),
        ],
    }
    rendered = _render(feed)["arms-household"]
    assert "we cannot tell" in rendered and "worse" in rendered
    assert "unmeasured: cash_flow, certainty, control, floor" in rendered
    assert "unpriced: time" in rendered
    assert "<strong>better</strong>" not in rendered
    feed["need_weights"]["arms"][1] = {"key": "level", "name": "Flat at the same level",
                                       "available": False, "reason": "it predates the column"}
    assert "not scored: it predates the column" in _render(feed)["arms-household"]
