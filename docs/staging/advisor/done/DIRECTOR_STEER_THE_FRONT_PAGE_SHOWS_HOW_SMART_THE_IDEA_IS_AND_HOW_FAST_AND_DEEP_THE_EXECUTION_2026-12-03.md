**Severity:** LATENT · **Lane:** A_strategy_governance · **Epoch:** unassigned · **Atom:** `unminted`

# [DIRECTOR-STEER] The front page shows how smart the idea is and how fast and deep the execution is

**Type:** STEER, through the advisor channel. It amends the 1 Dec login-page steer and the 2 Dec diagram ruling. The director's words, from chat, Thu 3 Dec:

- 06:44 GMT, agreeing that a total profit is as unstable as profit per home at this book size: "True total is arguably worse"
- 07:18 GMT, declining the advisor's proposal to show the total with its range and a caveat: "No. I want the front page to be a more positive representation of how smart the idea is and how rapid and deep the execution is on many levels."

## What changes

1. **No profit figure on the front page at all.** It is not shown with a caveat, and it is not shown without one. The front page is about the idea and the execution. Results live behind the password, labelled as they already are.
2. **The tone is confident and positive, and still true.** Every line is a public claim (G5). The idea and the execution are genuinely strong and checkable, so say so plainly. Make no results claim about the thesis.
3. **A new section, "Built from nothing in six months"**, after the five figures. It shows the breadth of what exists, as two groups of chips, using the Capabilities page's own function names:
   - **The world:**
     - weather;
     - prices from weather, gas, carbon and interconnectors;
     - ten years of settlement data;
     - thermal buildings;
     - households with hidden lives and needs;
     - the settlement timetable;
     - Bacs direct debit;
     - the price cap and the 2022 crisis;
     - supplier failures.
   - **The supplier:**
     - bills that add up;
     - estimates and corrections;
     - quotes built like the cap;
     - can't-pay versus won't-pay;
     - noticing a home that stopped heating;
     - debt decisions from its own records;
     - hedging;
     - a real set of books;
     - regulatory obligations tracked.

   Show only functions the Capabilities page marks **Live**. Refresh the list with the weekly figures.
4. **The closing section becomes "Why it matters: a test most retail strategies never face"**, replacing "Where it stands":
   - profit cannot tell value created from money moved, and Poesys can, because its world knows each household's hidden truth;
   - so it is a place to find and prove the decisions that leave both sides better off, at the scale of a market and the pace of a machine.

   The updated copy is in the appendix.
5. Everything else in the 1 Dec steer and the 2 Dec ruling stands: the model diagram's top level, the galaxy, the six "keeps itself honest" cards, fixed figures refreshed weekly, the gate behaviour, and phone width.

## Appendix: the updated design (v0.2 artboard source; the model diagram replaces the three-box drawing, as ruled on 2 Dec)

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

<section style="max-width: 1240px; margin: 0 auto; padding: 88px 32px 0; display: flex; flex-direction: column; gap: 32px">
<div style="display: flex; flex-direction: column; gap: 16px">
<div style="font-size: 13px; font-weight: 600; letter-spacing: 1.5px; text-transform: uppercase; color: {{accent}}">Built from nothing in six months</div>
<h2 style="margin: 0; font-size: 38px; line-height: 1.1; letter-spacing: -0.8px; max-width: 900px">A whole energy market and a whole supplier, from the first line of code in June 2026</h2>
</div>
<div style="display: grid; grid-template-columns: repeat(auto-fit, minmax(320px, 1fr)); gap: 40px">
<div style="display: flex; flex-direction: column; gap: 12px">
<div style="font-size: 15px; font-weight: 700; border-bottom: 2px solid #0A0A0A; padding-bottom: 8px">The world</div>
<div style="display: flex; flex-wrap: wrap; gap: 8px">
<div style="padding: 8px 12px; background: #F4F4F4; font-size: 14px">Weather that behaves like weather</div>
<div style="padding: 8px 12px; background: #F4F4F4; font-size: 14px">Prices from weather, gas, carbon and interconnectors</div>
<div style="padding: 8px 12px; background: #F4F4F4; font-size: 14px">Ten years of real settlement data</div>
<div style="padding: 8px 12px; background: #F4F4F4; font-size: 14px">Buildings with real thermal behaviour</div>
<div style="padding: 8px 12px; background: #F4F4F4; font-size: 14px">Households with hidden lives and needs</div>
<div style="padding: 8px 12px; background: #F4F4F4; font-size: 14px">The industry's settlement timetable</div>
<div style="padding: 8px 12px; background: #F4F4F4; font-size: 14px">Direct debit on the Bacs rails</div>
<div style="padding: 8px 12px; background: #F4F4F4; font-size: 14px">The price cap and the 2022 crisis</div>
<div style="padding: 8px 12px; background: #F4F4F4; font-size: 14px">Supplier failures and their fallout</div>
</div>
</div>
<div style="display: flex; flex-direction: column; gap: 12px">
<div style="font-size: 15px; font-weight: 700; border-bottom: 2px solid #0A0A0A; padding-bottom: 8px">The supplier</div>
<div style="display: flex; flex-wrap: wrap; gap: 8px">
<div style="padding: 8px 12px; background: #F4F4F4; font-size: 14px">Bills that add up</div>
<div style="padding: 8px 12px; background: #F4F4F4; font-size: 14px">Estimates, and the correction when the read arrives</div>
<div style="padding: 8px 12px; background: #F4F4F4; font-size: 14px">Quotes built line by line like the cap</div>
<div style="padding: 8px 12px; background: #F4F4F4; font-size: 14px">Telling can't-pay from won't-pay</div>
<div style="padding: 8px 12px; background: #F4F4F4; font-size: 14px">Noticing a home that has stopped heating</div>
<div style="padding: 8px 12px; background: #F4F4F4; font-size: 14px">Debt decisions from its own records</div>
<div style="padding: 8px 12px; background: #F4F4F4; font-size: 14px">Hedging, and the margin it explains</div>
<div style="padding: 8px 12px; background: #F4F4F4; font-size: 14px">A real set of books</div>
<div style="padding: 8px 12px; background: #F4F4F4; font-size: 14px">Its regulatory obligations, tracked</div>
</div>
</div>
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
<div style="font-size: 13px; font-weight: 600; letter-spacing: 1.5px; text-transform: uppercase; color: {{accent}}">Why it matters</div>
<h2 style="margin: 0; font-size: 32px; line-height: 1.15; letter-spacing: -0.5px">A test most retail strategies never face</h2>
</div>
<div style="flex: 2 1 520px; min-width: 0; font-size: 16px; line-height: 1.6; color: #333333">Most supplier strategies are judged on profit, which cannot tell value created from money moved between customer and supplier. Poesys can. Its world knows each household's hidden truth, so every offer is scored on what it really did for the household as well as the supplier. That makes it a place to find, and prove, the decisions that leave both sides better off, at the scale of a whole market and the pace of a machine.</div>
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

## Addendum, Thu 3 Dec 07:22 GMT: the knowledge loop, and the data

The director's words: "Looks good. Like it. It doesn't mention the knowledge loop which is key though. And maybe something about data (taxonomy, ontology etc?)"

**A new section, "The knowledge loop"**, goes between "How it works" and the galaxy. It has two parts:

1. **The loop, as five steps:**
   1. Research: regulation, published data, academic work, and the customer voice.
   2. Knowledge: sources, mechanisms and GAPs, before any code.
   3. The world reacts: households feel and respond to real pain points.
   4. The supplier tests: predictions first.
   5. Insight: published with a trust grade, feeding the next research, so the loop turns again, deeper.

   This is the 30 Oct pain-point steer, K8, and the 4 Nov knowledge and insight layers, as they actually run. Draw them as five separate placed cards in order (see the appendix), not one image.
2. **The data, as two short claims:**
   - **Every fact has a place and a grade.** The one light taxonomy (4 Nov steer) puts five facets on every page and claim: domain, knowledge or insight, world or supplier side, trust, and use.
   - **No number without a source.** Every domain rate, price and threshold declares its origin and evidence grade, and `tests/architecture/test_a_domain_constant_carries_its_origin.py` refuses one that cannot.

**On "ontology", be careful.** The project has a taxonomy and a shared vocabulary at the seam, not a formal ontology. **Do not claim an ontology on a public page** unless one exists. If the machine thinks the seam's observables, the taxonomy and the knowledge map together amount to one, say so to the advisor with the evidence, and the director decides the word.

Both claims must be true at build. Check the taxonomy facets are actually on the published pages, and that the origin test is in force on origin. Drop or soften any line that is not.

## Appendix 2: the updated design (v0.3 artboard source; supersedes appendix 1)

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

<section style="max-width: 1240px; margin: 0 auto; padding: 88px 32px 0; display: flex; flex-direction: column; gap: 32px">
<div style="display: flex; flex-direction: column; gap: 16px">
<div style="font-size: 13px; font-weight: 600; letter-spacing: 1.5px; text-transform: uppercase; color: {{accent}}">Built from nothing in six months</div>
<h2 style="margin: 0; font-size: 38px; line-height: 1.1; letter-spacing: -0.8px; max-width: 900px">A whole energy market and a whole supplier, from the first line of code in June 2026</h2>
</div>
<div style="display: grid; grid-template-columns: repeat(auto-fit, minmax(320px, 1fr)); gap: 40px">
<div style="display: flex; flex-direction: column; gap: 12px">
<div style="font-size: 15px; font-weight: 700; border-bottom: 2px solid #0A0A0A; padding-bottom: 8px">The world</div>
<div style="display: flex; flex-wrap: wrap; gap: 8px">
<div style="padding: 8px 12px; background: #F4F4F4; font-size: 14px">Weather that behaves like weather</div>
<div style="padding: 8px 12px; background: #F4F4F4; font-size: 14px">Prices from weather, gas, carbon and interconnectors</div>
<div style="padding: 8px 12px; background: #F4F4F4; font-size: 14px">Ten years of real settlement data</div>
<div style="padding: 8px 12px; background: #F4F4F4; font-size: 14px">Buildings with real thermal behaviour</div>
<div style="padding: 8px 12px; background: #F4F4F4; font-size: 14px">Households with hidden lives and needs</div>
<div style="padding: 8px 12px; background: #F4F4F4; font-size: 14px">The industry's settlement timetable</div>
<div style="padding: 8px 12px; background: #F4F4F4; font-size: 14px">Direct debit on the Bacs rails</div>
<div style="padding: 8px 12px; background: #F4F4F4; font-size: 14px">The price cap and the 2022 crisis</div>
<div style="padding: 8px 12px; background: #F4F4F4; font-size: 14px">Supplier failures and their fallout</div>
</div>
</div>
<div style="display: flex; flex-direction: column; gap: 12px">
<div style="font-size: 15px; font-weight: 700; border-bottom: 2px solid #0A0A0A; padding-bottom: 8px">The supplier</div>
<div style="display: flex; flex-wrap: wrap; gap: 8px">
<div style="padding: 8px 12px; background: #F4F4F4; font-size: 14px">Bills that add up</div>
<div style="padding: 8px 12px; background: #F4F4F4; font-size: 14px">Estimates, and the correction when the read arrives</div>
<div style="padding: 8px 12px; background: #F4F4F4; font-size: 14px">Quotes built line by line like the cap</div>
<div style="padding: 8px 12px; background: #F4F4F4; font-size: 14px">Telling can't-pay from won't-pay</div>
<div style="padding: 8px 12px; background: #F4F4F4; font-size: 14px">Noticing a home that has stopped heating</div>
<div style="padding: 8px 12px; background: #F4F4F4; font-size: 14px">Debt decisions from its own records</div>
<div style="padding: 8px 12px; background: #F4F4F4; font-size: 14px">Hedging, and the margin it explains</div>
<div style="padding: 8px 12px; background: #F4F4F4; font-size: 14px">A real set of books</div>
<div style="padding: 8px 12px; background: #F4F4F4; font-size: 14px">Its regulatory obligations, tracked</div>
</div>
</div>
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

<section style="background: #F4F4F4">
<div style="max-width: 1240px; margin: 0 auto; padding: 88px 32px; display: flex; flex-direction: column; gap: 40px">
<div style="display: flex; flex-direction: column; gap: 16px">
<div style="font-size: 13px; font-weight: 600; letter-spacing: 1.5px; text-transform: uppercase; color: {{accent}}">The knowledge loop</div>
<h2 style="margin: 0; font-size: 38px; line-height: 1.1; letter-spacing: -0.8px; max-width: 880px">It learns the industry the way an expert does, then makes the world push back</h2>
</div>
<div style="display: grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr)); gap: 16px">
<div style="background: #FFFFFF; border-top: 4px solid {{accent}}; padding: 20px; display: flex; flex-direction: column; gap: 8px"><div style="font-size: 13px; font-weight: 700; color: {{accent}}">1</div><div style="font-size: 18px; font-weight: 700">Research</div><div style="font-size: 14px; line-height: 1.5; color: #444444">Regulation, published data, academic work and what customers actually say about their supplier.</div></div>
<div style="background: #FFFFFF; border-top: 4px solid {{accent}}; padding: 20px; display: flex; flex-direction: column; gap: 8px"><div style="font-size: 13px; font-weight: 700; color: {{accent}}">2</div><div style="font-size: 18px; font-weight: 700">Knowledge</div><div style="font-size: 14px; line-height: 1.5; color: #444444">Written up with sources, mechanisms and the gaps nobody has filled, before any code is built.</div></div>
<div style="background: #FFFFFF; border-top: 4px solid {{accent}}; padding: 20px; display: flex; flex-direction: column; gap: 8px"><div style="font-size: 13px; font-weight: 700; color: {{accent}}">3</div><div style="font-size: 18px; font-weight: 700">The world reacts</div><div style="font-size: 14px; line-height: 1.5; color: #444444">Households feel the pain points real customers feel, and respond as real customers do.</div></div>
<div style="background: #FFFFFF; border-top: 4px solid {{accent}}; padding: 20px; display: flex; flex-direction: column; gap: 8px"><div style="font-size: 13px; font-weight: 700; color: {{accent}}">4</div><div style="font-size: 18px; font-weight: 700">The supplier tests</div><div style="font-size: 14px; line-height: 1.5; color: #444444">It tries ways to do better for its customers, each with a prediction written down first.</div></div>
<div style="background: #FFFFFF; border-top: 4px solid {{accent}}; padding: 20px; display: flex; flex-direction: column; gap: 8px"><div style="font-size: 13px; font-weight: 700; color: {{accent}}">5</div><div style="font-size: 18px; font-weight: 700">Insight</div><div style="font-size: 14px; line-height: 1.5; color: #444444">What it learns is published with a trust grade, and feeds the next round of research. Then the loop turns again, deeper.</div></div>
</div>
<div style="display: flex; flex-wrap: wrap; gap: 40px; padding-top: 16px; border-top: 1px solid #D9D9D9">
<div style="flex: 1 1 360px; min-width: 0; display: flex; flex-direction: column; gap: 10px">
<div style="font-size: 20px; font-weight: 700">Every fact has a place and a grade</div>
<div style="font-size: 15px; line-height: 1.55; color: #444444">One light taxonomy tags every page and every claim on five facets: its subject, whether it is outside knowledge or the project's own insight, whether it belongs to the world or the supplier, how far it can be trusted, and what it is used for.</div>
</div>
<div style="flex: 1 1 360px; min-width: 0; display: flex; flex-direction: column; gap: 10px">
<div style="font-size: 20px; font-weight: 700">No number without a source</div>
<div style="font-size: 15px; line-height: 1.55; color: #444444">Every rate, price and threshold in the code declares where it came from and how strong that evidence is. An automated check refuses one that cannot say, and a figure nobody can source is marked unknown rather than guessed.</div>
</div>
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
<div style="font-size: 13px; font-weight: 600; letter-spacing: 1.5px; text-transform: uppercase; color: {{accent}}">Why it matters</div>
<h2 style="margin: 0; font-size: 32px; line-height: 1.15; letter-spacing: -0.5px">A test most retail strategies never face</h2>
</div>
<div style="flex: 2 1 520px; min-width: 0; font-size: 16px; line-height: 1.6; color: #333333">Most supplier strategies are judged on profit, which cannot tell value created from money moved between customer and supplier. Poesys can. Its world knows each household's hidden truth, so every offer is scored on what it really did for the household as well as the supplier. That makes it a place to find, and prove, the decisions that leave both sides better off, at the scale of a whole market and the pace of a machine.</div>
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

*Worker, 3 Dec.* The sign-in page (`functions/_middleware.js`, `signIn`) now follows the v0.3 design,
with these sections in order: hero, five figures, **Built from nothing in six months**, How it works
(the model diagram, as ruled on 2 Dec), **The knowledge loop** (five placed steps, then the two data
claims), the galaxy, the six honesty cards, and **Why it matters: a test most retail strategies never
face**, which replaces "Where it stands". The page carries no money figure at all.

Each claim was checked before it went up. Where a design line was stronger than the tree, it was
softened or dropped:

- **Chips:** only functions the Capabilities page marks Live, under that page's own names. Five
  design chips are not Live and were left off: the price cap and 2022 (Building), supplier
  failures (no such entry), quotes built like the cap (the pricing engine is Planned), and debt
  decisions (the collections journey is Building). Three Live functions were added: business
  failures, payment matching, and weather-normalised demand. The list and the refresh rule are in
  `functions/SIGN_IN_FIGURES.md`.
- **Figures:** the page keeps the origin-rounded figures (35,000 tests, 50 rules, 270 notes), not
  the design's 40,000, 90 and 289. Those three were cut to origin on 1 Dec and have not moved
  past them since.
- **"Every fact has a place and a grade":** this holds for every served Knowledge page, all
  facet-checked by `site/knowledge/test_every_page_carries_its_five_facets.py`, which passes on
  origin. It is worded "every page of the knowledge base", not "every page and every claim".
- **"No number without a source":** `test_a_domain_constant_carries_its_origin.py` is in force,
  but it covers `company/` and `saas/` only, and it ratchets a baselined debt of unsourced
  constants. The line now reads "No new number without a source", and the page says that the
  older unsourced constants are a debt that may only shrink.
- **Ontology:** the page does not claim one.
- Loop step 3 reads "respond to them", not "respond as real customers do". The behavioural
  fidelity behind that stronger claim is not established.
- The galaxy keeps "redrawn from the code itself", not "every week". The cadence was not
  verified.

Controls, in `tests/tools/test_the_password_gate_refuses_a_stranger.py`:

- The summary test no longer pins the copy "still open". It now checks the property: no
  "proven", and no `£` anywhere on the public page.
- A new test checks that every chip is a Live capability, and that at least ten chips render.
- Mutations: a Planned chip added, the chips emptied, and a `£` figure inserted each turn a test
  red.

Decision: harness changed
