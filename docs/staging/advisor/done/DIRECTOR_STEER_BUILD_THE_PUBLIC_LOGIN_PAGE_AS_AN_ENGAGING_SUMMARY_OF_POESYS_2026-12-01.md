**Severity:** LATENT · **Lane:** A_strategy_governance · **Epoch:** unassigned · **Atom:** `unminted`

# [DIRECTOR-STEER] Build the public login page as an engaging summary of Poesys

**Type:** STEER, through the advisor channel. The director's words, from chat:

- Sun 29 Nov 19:24 GMT: "Actually one thing I want is for an engaging summary of the project on the website log in page. Not too much inner works. A really smart and convincing page with some cool visuals, like the diagrams and code galaxy. Some headline stats and impressive depth of harness. Plan and design this for me, so we can agree and then brief CC"
- Tue 1 Dec 11:38 GMT, choosing between live and fixed figures: "Fixed not live but updated weekly if necessary"

The advisor designed a v0.1 with him on a private design canvas. The full source of its one artboard is the appendix below. It is a `.dc.html` design file. Adapt it to plain HTML and CSS. The `{{accent}}` holes are `#0047FF`, and the `<x-dc>`, `<helmet>` and the script block are design-tool wrappers to drop.

## What to build

1. **Replace the password gate's bare 401 page** (`functions/_middleware.js`) with this page: the summary with the password form built in. The form posts exactly as today's gate does. Every other gate behaviour stays as landed on 20 Nov:
   - every route gated;
   - `noindex`, `no-store`;
   - the deploy check reading through the gate;
   - the side-door sweep.
2. **The page is public.** It is the only page an unauthenticated reader sees, so every line is a public claim under the Poesys name (G5: irretractable public claims). Keep to what is true and checkable:
   - **The thesis stays an open question.** Do not claim per-customer value is proven; the last thesis result was a wiring fault.
   - Keep "a proof of concept, not a product".
   - Keep "with a human setting direction".
3. **Sections, in order (as designed):**
   - the question, with the sign-in box;
   - five headline figures;
   - how it works: world, wall, supplier, scored on money, cash flow, time, carbon and peace of mind;
   - the code galaxy;
   - how it keeps itself honest (six cards);
   - where it stands;
   - footer.
4. **Figures: fixed, not live. Review weekly, and update if necessary.** Use the design's values, each recounted at build from origin:
   - 10 years of the half-hourly record;
   - about 16,500 commits;
   - about 40,000 tests;
   - 90 domain invariants;
   - 289 research notes;
   - "more than 20" pre-commit checks.

   Keep each figure's source command in one small file beside the page. The weekly balance review recounts them and updates the page **only when a figure has moved materially**. Round down: never state a figure above what origin shows.
5. **The galaxy image** (`site/code/galaxy.png`) must be served to unauthenticated readers. Exempt that one asset path from the gate, and nothing else. Give it real alt text, as designed.
6. **Craft:**
   - Poesys brand tokens (`site/brand/tokens.css`).
   - Works at phone width, with no horizontal scroll.
   - Text contrast at least 4.5:1.
   - A real `<label>` and `<button>`.
   - No third-party scripts beyond the existing analytics notice.
7. **Done means:**
   - an unauthenticated fetch of poesys.net returns this page with 401 and `noindex`;
   - the right password still lets you in;
   - the galaxy loads unauthenticated;
   - a phone-width screenshot shows no overflow.

   Put a screenshot (desktop and phone) in the landing commit, so the advisor can show the director.

The director may still change the copy; the advisor relays any edits. This is a site item: place it in the supplier/site share after the cut-over, not ahead of it.

## Appendix: the agreed design (v0.1 artboard source)

```html
<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>Poesys sign in</title>
<script src="./support.js"></script>
</head>
<body>
<x-dc>
<helmet>
<style>
body{margin:0;background:#FFFFFF}
a{color:#0047FF}a:hover{color:#0A0A0A}
input:focus{outline:2px solid #0047FF;outline-offset:2px}
</style>
</helmet>
<div style="font-family: 'Helvetica Neue', Helvetica, Arial, sans-serif; color: #0A0A0A; background: #FFFFFF; min-height: 100vh">

<header style="max-width: 1240px; margin: 0 auto; padding: 28px 32px; display: flex; flex-wrap: wrap; justify-content: space-between; align-items: center; gap: 16px">
<div style="font-size: 26px; font-weight: 700; letter-spacing: -0.5px">poesys.</div>
<div style="font-size: 13px; color: #666666">A proof of concept. Invited readers only.</div>
</header>

<section style="max-width: 1240px; margin: 0 auto; padding: 48px 32px 72px; display: flex; flex-wrap: wrap; gap: 56px; align-items: flex-start">
<div style="flex: 999 1 560px; min-width: 0; display: flex; flex-direction: column; gap: 24px">
<div style="font-size: 13px; font-weight: 600; letter-spacing: 1.5px; text-transform: uppercase; color: {{accent}}">An autonomous energy supplier, built and run by AI</div>
<h1 style="margin: 0; font-size: 58px; line-height: 1.04; font-weight: 700; letter-spacing: -1.5px">Can a supplier that decides household by household create real value, not just move it around?</h1>
<p style="margin: 0; font-size: 19px; line-height: 1.5; color: #333333; max-width: 640px">Poesys rebuilds ten years of the real GB energy market, half-hour by half-hour, and puts an energy supplier inside it. The supplier sees only what a real one could see. The world keeps the truth hidden, and scores every decision against it.</p>
</div>
<form style="flex: 1 1 340px; min-width: 0; background: #0A0A0A; color: #FFFFFF; padding: 32px; display: flex; flex-direction: column; gap: 16px; border-radius: 4px">
<div style="font-size: 20px; font-weight: 700">Sign in</div>
<div style="font-size: 14px; line-height: 1.5; color: #BBBBBB">The live site holds the full model, the knowledge base and every published run.</div>
<label for="pw" style="font-size: 13px; color: #DDDDDD">Password</label>
<input id="pw" type="password" autocomplete="current-password" style="height: 48px; padding: 0 14px; font-size: 16px; border: 1px solid #555555; background: #1A1A1A; color: #FFFFFF; border-radius: 3px">
<button type="submit" style="height: 48px; background: {{accent}}; color: #FFFFFF; border: 0; font-size: 16px; font-weight: 600; border-radius: 3px; cursor: pointer">Enter</button>
<div style="font-size: 12px; color: #999999">No password? This site is shared by invitation.</div>
</form>
</section>

<section style="background: #F4F4F4">
<div style="max-width: 1240px; margin: 0 auto; padding: 56px 32px; display: grid; grid-template-columns: repeat(auto-fit, minmax(180px, 1fr)); gap: 32px">
<div style="display: flex; flex-direction: column; gap: 6px"><div style="font-size: 44px; font-weight: 700; letter-spacing: -1px">10 years</div><div style="font-size: 14px; color: #555555; line-height: 1.4">of the real GB half-hourly record, 2016 to 2025, the 2022 crisis included</div></div>
<div style="display: flex; flex-direction: column; gap: 6px"><div style="font-size: 44px; font-weight: 700; letter-spacing: -1px">16,500</div><div style="font-size: 14px; color: #555555; line-height: 1.4">changes made by the machine in six months, each one gated before it lands</div></div>
<div style="display: flex; flex-direction: column; gap: 6px"><div style="font-size: 44px; font-weight: 700; letter-spacing: -1px">40,000</div><div style="font-size: 14px; color: #555555; line-height: 1.4">automated tests, each written to name the fault it guards against</div></div>
<div style="display: flex; flex-direction: column; gap: 6px"><div style="font-size: 44px; font-weight: 700; letter-spacing: -1px">90</div><div style="font-size: 14px; color: #555555; line-height: 1.4">money and customer rules every run must pass before anything is published</div></div>
<div style="display: flex; flex-direction: column; gap: 6px"><div style="font-size: 44px; font-weight: 700; letter-spacing: -1px">289</div><div style="font-size: 14px; color: #555555; line-height: 1.4">sourced research notes behind the numbers the world and the supplier use</div></div>
</div>
</section>

<section style="max-width: 1240px; margin: 0 auto; padding: 88px 32px 40px; display: flex; flex-direction: column; gap: 16px">
<div style="font-size: 13px; font-weight: 600; letter-spacing: 1.5px; text-transform: uppercase; color: {{accent}}">How it works</div>
<h2 style="margin: 0; font-size: 38px; line-height: 1.1; letter-spacing: -0.8px; max-width: 820px">Two halves, and a wall between them</h2>
</section>

<section style="max-width: 1240px; margin: 0 auto; padding: 0 32px 88px; display: flex; flex-wrap: wrap; gap: 0; align-items: stretch">
<div style="flex: 1 1 320px; min-width: 0; border: 2px solid #0A0A0A; padding: 28px; display: flex; flex-direction: column; gap: 14px">
<div style="font-size: 13px; font-weight: 600; letter-spacing: 1.2px; text-transform: uppercase; color: #666666">The world</div>
<div style="font-size: 24px; font-weight: 700; line-height: 1.2">A synthetic Great Britain that behaves like the real one</div>
<div style="font-size: 15px; line-height: 1.55; color: #333333">Weather drives demand and wind. Gas, carbon and interconnectors set the price. Millions of half-hours settle as the industry settles them. Households have hidden lives: incomes, homes, habits, life events and their own sense of what matters to them.</div>
</div>
<div style="flex: 0 1 200px; min-width: 0; background: #0A0A0A; color: #FFFFFF; padding: 28px 20px; display: flex; flex-direction: column; justify-content: center; gap: 10px; text-align: center">
<div style="font-size: 13px; font-weight: 600; letter-spacing: 1.2px; text-transform: uppercase; color: #BBBBBB">The wall</div>
<div style="font-size: 16px; line-height: 1.45">Only what a real supplier could observe crosses. The truth never does.</div>
</div>
<div style="flex: 1 1 320px; min-width: 0; border: 2px solid #0A0A0A; padding: 28px; display: flex; flex-direction: column; gap: 14px">
<div style="font-size: 13px; font-weight: 600; letter-spacing: 1.2px; text-transform: uppercase; color: #666666">The supplier</div>
<div style="font-size: 24px; font-weight: 700; line-height: 1.2">An energy retailer that has to learn its customers</div>
<div style="font-size: 15px; line-height: 1.55; color: #333333">It bills, collects, hedges, prices and handles the fallout, from meter reads and direct debits to debt and supplier failures. It never sees a household's truth, so it has to infer what each one needs from what they do.</div>
</div>
<div style="flex: 1 1 100%; min-width: 0; border: 2px solid #0A0A0A; border-top: 0; padding: 24px 28px; display: flex; flex-wrap: wrap; gap: 24px; align-items: center; justify-content: space-between">
<div style="font-size: 18px; font-weight: 700">Every decision is scored on what it does for the household and for the supplier</div>
<div style="display: flex; flex-wrap: wrap; gap: 10px">
<div style="padding: 8px 14px; border: 1px solid #0A0A0A; font-size: 14px">Money</div>
<div style="padding: 8px 14px; border: 1px solid #0A0A0A; font-size: 14px">Cash flow</div>
<div style="padding: 8px 14px; border: 1px solid #0A0A0A; font-size: 14px">Time</div>
<div style="padding: 8px 14px; border: 1px solid #0A0A0A; font-size: 14px">Carbon</div>
<div style="padding: 8px 14px; border: 1px solid #0A0A0A; font-size: 14px">Peace of mind</div>
</div>
</div>
</section>

<section style="background: #0A0A0A; color: #FFFFFF">
<div style="max-width: 1240px; margin: 0 auto; padding: 88px 32px; display: flex; flex-wrap: wrap; gap: 56px; align-items: center">
<div style="flex: 1 1 380px; min-width: 0; display: flex; flex-direction: column; gap: 18px">
<div style="font-size: 13px; font-weight: 600; letter-spacing: 1.5px; text-transform: uppercase; color: {{accent}}">The code galaxy</div>
<h2 style="margin: 0; font-size: 38px; line-height: 1.1; letter-spacing: -0.8px">Over a thousand modules, written and wired by the machine</h2>
<p style="margin: 0; font-size: 16px; line-height: 1.55; color: #CCCCCC">Each dot is a module; each line is one module depending on another. The map is redrawn from the code every week, so the structure can be checked, not just claimed: where the world and the supplier touch, what has drifted, and what nothing uses any more.</p>
</div>
<div style="flex: 2 1 560px; min-width: 0">
<img src="/_blob/bd28f05a0e77f393a2ab193a5bdf4924" alt="A network map of the project's code: about a thousand modules as dots, joined by their dependencies" style="width: 100%; height: auto; display: block">
</div>
</div>
</section>

<section style="max-width: 1240px; margin: 0 auto; padding: 88px 32px; display: flex; flex-direction: column; gap: 40px">
<div style="display: flex; flex-direction: column; gap: 16px">
<div style="font-size: 13px; font-weight: 600; letter-spacing: 1.5px; text-transform: uppercase; color: {{accent}}">How it keeps itself honest</div>
<h2 style="margin: 0; font-size: 38px; line-height: 1.1; letter-spacing: -0.8px; max-width: 820px">An AI that builds, tests and corrects itself, with a human setting direction</h2>
</div>
<div style="display: grid; grid-template-columns: repeat(auto-fit, minmax(260px, 1fr)); gap: 24px">
<div style="border-top: 3px solid #0A0A0A; padding-top: 18px; display: flex; flex-direction: column; gap: 8px"><div style="font-size: 18px; font-weight: 700">Knowledge before code</div><div style="font-size: 15px; line-height: 1.5; color: #444444">Nothing is built until the evidence is written down, with its sources and its gaps. A number nobody can source is marked unknown, not made up.</div></div>
<div style="border-top: 3px solid #0A0A0A; padding-top: 18px; display: flex; flex-direction: column; gap: 8px"><div style="font-size: 18px; font-weight: 700">Predictions before results</div><div style="font-size: 15px; line-height: 1.5; color: #444444">Every experiment states what it expects before it runs. Misses stay on the record beside the claim, so the method can be checked.</div></div>
<div style="border-top: 3px solid #0A0A0A; padding-top: 18px; display: flex; flex-direction: column; gap: 8px"><div style="font-size: 18px; font-weight: 700">Gates that can fail</div><div style="font-size: 15px; line-height: 1.5; color: #444444">Every change passes more than 20 automated checks before it lands, and every check is proven able to catch the fault it exists for.</div></div>
<div style="border-top: 3px solid #0A0A0A; padding-top: 18px; display: flex; flex-direction: column; gap: 8px"><div style="font-size: 18px; font-weight: 700">Independent expert reads</div><div style="font-size: 15px; line-height: 1.5; color: #444444">A fresh reviewer, cast as an industry specialist, reads each published run cold, from an Ombudsman investigator to a billing-system tester.</div></div>
<div style="border-top: 3px solid #0A0A0A; padding-top: 18px; display: flex; flex-direction: column; gap: 8px"><div style="font-size: 18px; font-weight: 700">A learning loop</div><div style="font-size: 15px; line-height: 1.5; color: #444444">Every failure asks why the process let it through, and changes how the work is done. Then it measures whether the change helped.</div></div>
<div style="border-top: 3px solid #0A0A0A; padding-top: 18px; display: flex; flex-direction: column; gap: 8px"><div style="font-size: 18px; font-weight: 700">Runs itself</div><div style="font-size: 15px; line-height: 1.5; color: #444444">It plans its own week, picks its own work and watches its own health on a single machine, around the clock.</div></div>
</div>
</section>

<section style="background: #F4F4F4">
<div style="max-width: 1240px; margin: 0 auto; padding: 72px 32px; display: flex; flex-wrap: wrap; gap: 40px; align-items: flex-start">
<div style="flex: 1 1 380px; min-width: 0; display: flex; flex-direction: column; gap: 14px">
<div style="font-size: 13px; font-weight: 600; letter-spacing: 1.5px; text-transform: uppercase; color: {{accent}}">Where it stands</div>
<h2 style="margin: 0; font-size: 32px; line-height: 1.15; letter-spacing: -0.5px">The question is still open, and that is the point</h2>
</div>
<div style="flex: 2 1 520px; min-width: 0; font-size: 16px; line-height: 1.6; color: #333333">The world is now realistic enough to answer back. Early tests show that much of what looks like value in energy retail is money moving between customer and supplier, not value being created. The open question is whether deciding customer by customer can find the households where a different offer genuinely leaves both sides better off. Each published run says what it can and cannot conclude yet.</div>
</div>
</section>

<footer style="max-width: 1240px; margin: 0 auto; padding: 40px 32px 56px; display: flex; flex-wrap: wrap; gap: 16px; justify-content: space-between; font-size: 13px; color: #666666">
<div>© 2026 Poesys Platforms. A proof of concept, not a product.</div>
<div>Not indexed by search engines.</div>
</footer>

</div>
</x-dc>
<script type="text/x-dc" data-dc-script data-props='{"accent":{"editor":"color","default":"#0047FF","options":["#0047FF","#0A0A0A","#00873C"]},"$preview":{"width":1440,"height":3400}}'>
class Component extends DCLogic {
renderVals() {
return { accent: this.props.accent ?? '#0047FF' };
}
}
</script>
</body>
</html>

```

## Done

Built 1 Dec by the delivery seat. The password gate's 401 body in `functions/_middleware.js` is now
the v0.1 summary, as plain HTML and CSS, in the designed order: the question with the sign-in box,
five figures, the world, the wall and the supplier scored on the five needs, the galaxy, six honesty
cards, where it stands, and the footer. The form posts to `/__gate` with `password` and `next`, as
before. Every gate behaviour is unchanged: every route gated, `noindex`, `no-store`, the fail-closed
503, the `X-Poesys-Gate` reader header used by the deploy check, and the side-door sweep workflow.
`/code/galaxy.png` is the one path added to the open set, beside `/robots.txt`. No scripts are on
the page. The colours are the `site/brand/tokens.css` values, copied into the page because that file
sits behind the gate. The accent on the black galaxy band is `--blue-soft`, because `--blue-bright`
on black is about 3:1, under the 4.5:1 the steer sets.

**Figures, recounted from origin and rounded down** (sources in `functions/SIGN_IN_FIGURES.md`).
Three design figures stood above origin and were cut: tests 40,000 → **35,000** (35,887 collected),
domain invariants 90 → **50** (`len(ALL_INVARIANTS)`), research notes 289 → **270** (276 Markdown
notes). Commits 16,673 → 16,500 as designed.

**Copy changed for truth, for the advisor to relay** (the director may still change any of it):
- The commits line now says "since June 2026, each one *now* gated": the first commits predate the hooks.
- The tests line no longer says each test names its fault. Many do, not all.
- "Every check is proven able to catch its fault" became "a check is not trusted until it has been
  shown to catch the fault it exists for". That is the rule, and not every check has been mutated.
- The expert reviewer reads "published work", not "each published run".
- The galaxy is "redrawn from the code itself", not "every week". I did not establish its cadence.
- The footer adds the analytics sentence, without the privacy link, which is behind the gate.

**Done, as measured** by driving the real middleware in Chromium (every poesys.net request through
`onRequest`): `/` answers 401 with `X-Robots-Tag: noindex, nofollow`; the galaxy answers 200 without
auth; `scrollWidth` equals `clientWidth` at 390 px and at 1440 px, so there is no horizontal scroll.
Screenshots: `docs/design/sign_in_page/sign_in_desktop_2026-12-01.png` and `sign_in_phone_2026-12-01.png`.
`tests/tools/test_the_password_gate_refuses_a_stranger.py` adds a control. It checks that the page
and the form are what a stranger gets, that the galaxy opens and `/code/galaxy.png.bak` and `/code/` do
not, and that the page claims nothing is proven. Taking the galaxy out of the open set reds it
(mutation run). The live reading after deploy, and the right password still admitting on poesys.net,
are read by the deploy workflow's own check through the gate.

Decision: harness yes
