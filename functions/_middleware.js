// Cloudflare Pages middleware: the password gate in front of every route of poesys.net,
// poesys-net.pages.dev and the preview addresses. Director ruling 19 Nov ("Website password"),
// addendum 20 Nov 07:00 GMT: Zero Trust asked for a card, so the gate is this function.
// K8 note, routes and reversal: docs/design/POESYS_NET_BEHIND_A_LOGIN_2026-11-19.md.
//
// The password is the Pages secret SITE_PASSWORD. It is never in this repository. With the
// secret unset the gate FAILS CLOSED: every route answers 503 rather than serving the site open.
// It stops casual visitors and search engines. The repository is public, so it does not make
// Poesys private, and no page may say it does.

const COOKIE = "poesys_gate";
const LOGIN_PATH = "/__gate";
// robots.txt stays open so a crawler can read its own refusal. The galaxy picture is the one asset
// the sign-in page shows, so it is open too (director's steer, 1 Dec), and nothing else is.
const OPEN_PATHS = new Set(["/robots.txt", "/code/galaxy.png"]);
// Machine readers (the deploy check) send the password in this header instead of a cookie.
const READER_HEADER = "X-Poesys-Gate";
const MAX_AGE_SECONDS = 60 * 60 * 24 * 30;
const NOINDEX = { "X-Robots-Tag": "noindex, nofollow", "Cache-Control": "no-store" };

export async function onRequest(context) {
  const { request, env, next } = context;
  const url = new URL(request.url);
  if (OPEN_PATHS.has(url.pathname)) return next();

  const password = (env.SITE_PASSWORD || "").trim();
  if (!password) {
    return page(503, "The site's password gate has no password set, so it serves nothing.", null);
  }
  const token = await cookieToken(password);

  if (url.pathname === LOGIN_PATH) {
    if (request.method !== "POST") return signIn(null, "/");
    const form = await request.formData();
    const back = safeBack(form.get("next"));
    if (await same(String(form.get("password") || "").trim(), password)) {
      return new Response(null, {
        status: 303,
        headers: {
          Location: back,
          "Set-Cookie": `${COOKIE}=${token}; Path=/; Max-Age=${MAX_AGE_SECONDS}; HttpOnly; Secure; SameSite=Lax`,
          ...NOINDEX,
        },
      });
    }
    return signIn("That password is not right.", back);
  }

  const given = request.headers.get(READER_HEADER);
  if (given !== null && (await same(given.trim(), password))) return next();
  if (await same(readCookie(request, COOKIE), token)) return next();
  return signIn(null, url.pathname + url.search);
}

// The cookie carries a keyed hash of the password, never the password. Changing the secret
// signs every reader out.
async function cookieToken(password) {
  const key = await crypto.subtle.importKey(
    "raw", new TextEncoder().encode(password), { name: "HMAC", hash: "SHA-256" }, false, ["sign"]);
  const sig = await crypto.subtle.sign("HMAC", key, new TextEncoder().encode("poesys-gate-v1"));
  return [...new Uint8Array(sig)].map((b) => b.toString(16).padStart(2, "0")).join("");
}

// Compares digests, so the time taken does not depend on where two strings first differ.
async function same(a, b) {
  const [x, y] = await Promise.all([a, b].map((s) =>
    crypto.subtle.digest("SHA-256", new TextEncoder().encode(String(s)))));
  const u = new Uint8Array(x), v = new Uint8Array(y);
  let diff = 0;
  for (let i = 0; i < u.length; i++) diff |= u[i] ^ v[i];
  return diff === 0 && String(a).length > 0;
}

function readCookie(request, name) {
  for (const part of (request.headers.get("Cookie") || "").split(";")) {
    const [k, ...v] = part.trim().split("=");
    if (k === name) return v.join("=");
  }
  return "";
}

// Only a same-site path: "//host" and absolute URLs would make the login an open redirect.
function safeBack(value) {
  const s = String(value || "/");
  return s.startsWith("/") && !s.startsWith("//") && !s.startsWith("/\\") ? s : "/";
}

function escapeHtml(s) {
  return String(s).replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c]);
}

// The 503 only: the gate has no password, so nothing, not even the summary, is served.
function page(status, message) {
  const body = `<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<meta name="robots" content="noindex, nofollow">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Poesys</title></head>
<body><h1>Poesys</h1><p role="alert">${escapeHtml(message)}</p></body></html>`;
  return new Response(body, {
    status,
    headers: { "Content-Type": "text/html; charset=utf-8", ...NOINDEX },
  });
}

// The public sign-in page: the director's steer of 1 Dec, adapted from the advisor's v0.1 design.
// Every line is a public claim under Poesys's name. The thesis stays an open question. The figures
// are fixed, rounded DOWN from origin; each one's source command is in functions/SIGN_IN_FIGURES.md.
// The colours are site/brand/tokens.css's values, copied in because that file sits behind the gate.
function signIn(message, back) {
  const body = `<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<meta name="robots" content="noindex, nofollow">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Poesys: sign in</title>
<style>
:root{--black:#0A0A0A;--white:#FFFFFF;--grey-40:#666666;--grey-15:#D9D9D9;--grey-05:#F4F4F4;
--blue-bright:#0047FF;--blue-soft:#DCE7FF;--red-soft:#FFDDD6;
--font-house:"Helvetica Neue",Helvetica,Arial,sans-serif}
*{box-sizing:border-box}
body{margin:0;background:var(--white);color:var(--black);font-family:var(--font-house);overflow-wrap:break-word}
a{color:var(--blue-bright)}
.wrap{max-width:1240px;margin:0 auto;padding-left:32px;padding-right:32px}
.eyebrow{font-size:13px;font-weight:600;letter-spacing:1.5px;text-transform:uppercase;color:var(--blue-bright)}
.dark .eyebrow{color:var(--blue-soft)}
h1,h2,p{margin:0}
h1{font-size:58px;line-height:1.04;font-weight:700;letter-spacing:-1.5px}
h2{font-size:38px;line-height:1.1;letter-spacing:-.8px;max-width:820px}
.muted{color:var(--grey-40)}
header.wrap{padding-top:28px;padding-bottom:28px;display:flex;flex-wrap:wrap;justify-content:space-between;align-items:center;gap:16px}
.mark{font-size:26px;font-weight:700;letter-spacing:-.5px}
.small{font-size:13px}
.row{display:flex;flex-wrap:wrap;align-items:flex-start}
.row>*{min-width:0}
.hero{padding-top:48px;padding-bottom:72px;gap:56px}
.hero .lead{flex:999 1 560px;display:flex;flex-direction:column;gap:24px}
.hero .lead p{font-size:19px;line-height:1.5;max-width:640px}
form{flex:1 1 340px;background:var(--black);color:var(--white);padding:32px;display:flex;flex-direction:column;gap:16px;border-radius:4px}
form .title{font-size:20px;font-weight:700}
form p{font-size:14px;line-height:1.5;color:var(--grey-15)}
form label{font-size:13px;color:var(--grey-15)}
form input[type=password]{height:48px;padding:0 14px;font:inherit;font-size:16px;border:1px solid var(--grey-40);background:var(--black);color:var(--white);border-radius:3px;width:100%}
form input:focus,form button:focus{outline:2px solid var(--blue-soft);outline-offset:2px}
form button{height:48px;background:var(--blue-bright);color:var(--white);border:0;font:inherit;font-size:16px;font-weight:600;border-radius:3px;cursor:pointer}
form .alert{background:var(--red-soft);color:var(--black);padding:10px 12px;font-size:14px;border-radius:3px}
form .note{font-size:12px;color:var(--grey-15)}
.sunken{background:var(--grey-05)}
.figures{padding-top:56px;padding-bottom:56px;display:grid;grid-template-columns:repeat(auto-fit,minmax(180px,1fr));gap:32px}
.figures div{display:flex;flex-direction:column;gap:6px}
.figures b{font-size:44px;font-weight:700;letter-spacing:-1px}
.figures span{font-size:14px;line-height:1.4;color:var(--grey-40)}
.head{padding-top:88px;padding-bottom:40px;display:flex;flex-direction:column;gap:16px}
.halves{padding-bottom:88px;align-items:stretch}
.half{flex:1 1 320px;border:2px solid var(--black);padding:28px;display:flex;flex-direction:column;gap:14px}
.half .k,.wall .k{font-size:13px;font-weight:600;letter-spacing:1.2px;text-transform:uppercase;color:var(--grey-40)}
.half .t{font-size:24px;font-weight:700;line-height:1.2}
.half p{font-size:15px;line-height:1.55}
.wall{flex:0 1 200px;background:var(--black);color:var(--white);padding:28px 20px;display:flex;flex-direction:column;justify-content:center;gap:10px;text-align:center}
.wall .k{color:var(--grey-15)}
.wall p{font-size:16px;line-height:1.45}
.scored{flex:1 1 100%;border:2px solid var(--black);border-top:0;padding:24px 28px;display:flex;flex-wrap:wrap;gap:24px;align-items:center;justify-content:space-between}
.scored .t{font-size:18px;font-weight:700}
.needs{display:flex;flex-wrap:wrap;gap:10px;margin:0;padding:0;list-style:none}
.needs li{padding:8px 14px;border:1px solid var(--black);font-size:14px}
.dark{background:var(--black);color:var(--white)}
.galaxy{padding-top:88px;padding-bottom:88px;gap:56px;align-items:center}
.galaxy .words{flex:1 1 380px;display:flex;flex-direction:column;gap:18px}
.galaxy .words p{font-size:16px;line-height:1.55;color:var(--grey-15)}
.galaxy .pic{flex:2 1 560px}
.galaxy img{width:100%;height:auto;display:block}
.honest{padding-top:88px;padding-bottom:88px;display:flex;flex-direction:column;gap:40px}
.honest .h{display:flex;flex-direction:column;gap:16px}
.cards{display:grid;grid-template-columns:repeat(auto-fit,minmax(260px,1fr));gap:24px}
.cards div{border-top:3px solid var(--black);padding-top:18px;display:flex;flex-direction:column;gap:8px}
.cards b{font-size:18px}
.cards p{font-size:15px;line-height:1.5}
.stands{padding-top:72px;padding-bottom:72px;gap:40px}
.stands .h{flex:1 1 380px;display:flex;flex-direction:column;gap:14px}
.stands h2{font-size:32px;line-height:1.15;letter-spacing:-.5px}
.stands p{flex:2 1 520px;font-size:16px;line-height:1.6}
footer.wrap{padding-top:40px;padding-bottom:56px;display:flex;flex-wrap:wrap;gap:16px;justify-content:space-between;font-size:13px;color:var(--grey-40)}
@media (max-width:640px){
.wrap{padding-left:20px;padding-right:20px}
h1{font-size:36px;letter-spacing:-.8px}
h2{font-size:28px}
.figures b{font-size:36px}
.hero,.halves,.galaxy,.stands{flex-basis:auto}
.half,.wall,.hero .lead,form,.galaxy .words,.galaxy .pic,.stands .h,.stands p{flex-basis:100%}
.head,.honest,.galaxy{padding-top:56px}
.halves,.honest,.galaxy{padding-bottom:56px}
}
</style></head>
<body>
<header class="wrap">
<div class="mark">poesys.</div>
<div class="small muted">A proof of concept. Invited readers only.</div>
</header>

<main>
<section class="wrap row hero">
<div class="lead">
<div class="eyebrow">An autonomous energy supplier, built and run by AI</div>
<h1>Can a supplier that decides household by household create real value, not just move it around?</h1>
<p>Poesys rebuilds ten years of the real GB energy market, half-hour by half-hour, and puts an energy supplier inside it. The supplier sees only what a real one could see. The world keeps the truth hidden, and scores every decision against it.</p>
</div>
<form method="post" action="${LOGIN_PATH}">
<div class="title">Sign in</div>
<p>The live site holds the full model, the knowledge base and every published run.</p>
${message ? `<div class="alert" role="alert">${escapeHtml(message)}</div>` : ""}
<input type="hidden" name="next" value="${escapeHtml(back)}">
<label for="pw">Password</label>
<input id="pw" type="password" name="password" autocomplete="current-password" required>
<button type="submit">Enter</button>
<div class="note">No password? This site is shared by invitation.</div>
</form>
</section>

<section class="sunken" aria-label="Headline figures">
<div class="wrap figures">
<div><b>10 years</b><span>of the real GB half-hourly record, 2016 to 2025, the 2022 crisis included</span></div>
<div><b>16,500</b><span>changes committed by the machine since June 2026, each one now gated before it lands</span></div>
<div><b>35,000</b><span>automated tests over the world, the supplier and the machinery that builds them</span></div>
<div><b>50</b><span>money and customer rules a run's book must pass before it is published</span></div>
<div><b>270</b><span>sourced research notes behind the numbers the world and the supplier use</span></div>
</div>
</section>

<section class="wrap head">
<div class="eyebrow">How it works</div>
<h2>Two halves, and a wall between them</h2>
</section>

<section class="wrap row halves">
<div class="half">
<div class="k">The world</div>
<div class="t">A synthetic Great Britain that behaves like the real one</div>
<p>Weather drives demand and wind. Gas, carbon and interconnectors set the price. Millions of half-hours settle as the industry settles them. Households have hidden lives: incomes, homes, habits, life events and their own sense of what matters to them.</p>
</div>
<div class="wall">
<div class="k">The wall</div>
<p>Only what a real supplier could observe crosses. The truth never does.</p>
</div>
<div class="half">
<div class="k">The supplier</div>
<div class="t">An energy retailer that has to learn its customers</div>
<p>It bills, collects, hedges, prices and handles the fallout, from meter reads and direct debits to debt and supplier failures. It never sees a household's truth, so it has to infer what each one needs from what they do.</p>
</div>
<div class="scored">
<div class="t">Every decision is scored on what it does for the household and for the supplier</div>
<ul class="needs"><li>Money</li><li>Cash flow</li><li>Time</li><li>Carbon</li><li>Peace of mind</li></ul>
</div>
</section>

<section class="dark">
<div class="wrap row galaxy">
<div class="words">
<div class="eyebrow">The code galaxy</div>
<h2>Over a thousand modules, written and wired by the machine</h2>
<p>Each dot is a module; each line is one module depending on another. The map is redrawn from the code itself, so the structure can be checked, not just claimed: where the world and the supplier touch, what has drifted, and what nothing uses any more.</p>
</div>
<div class="pic">
<img src="/code/galaxy.png" width="1200" height="630" alt="A network map of the project's code: about a thousand modules as dots, joined by their dependencies">
</div>
</div>
</section>

<section class="wrap honest">
<div class="h">
<div class="eyebrow">How it keeps itself honest</div>
<h2>An AI that builds, tests and corrects itself, with a human setting direction</h2>
</div>
<div class="cards">
<div><b>Knowledge before code</b><p>Nothing is built until the evidence is written down, with its sources and its gaps. A number nobody can source is marked unknown, not made up.</p></div>
<div><b>Predictions before results</b><p>Every experiment states what it expects before it runs. Misses stay on the record beside the claim, so the method can be checked.</p></div>
<div><b>Gates that can fail</b><p>Every change passes more than 20 automated checks before it lands, and a check is not trusted until it has been shown to catch the fault it exists for.</p></div>
<div><b>Independent expert reads</b><p>A fresh reviewer, cast as an industry specialist, reads published work cold, from an Ombudsman investigator to a billing-system tester.</p></div>
<div><b>A learning loop</b><p>Every failure asks why the process let it through, and changes how the work is done. Then it measures whether the change helped.</p></div>
<div><b>Runs itself</b><p>It plans its own week, picks its own work and watches its own health on a single machine, around the clock.</p></div>
</div>
</section>

<section class="sunken">
<div class="wrap row stands">
<div class="h">
<div class="eyebrow">Where it stands</div>
<h2>The question is still open, and that is the point</h2>
</div>
<p>The world is now realistic enough to answer back. Early tests show that much of what looks like value in energy retail is money moving between customer and supplier, not value being created. The open question is whether deciding customer by customer can find the households where a different offer genuinely leaves both sides better off. Each published run says what it can and cannot conclude yet.</p>
</div>
</section>
</main>

<footer class="wrap">
<div>&copy; 2026 Poesys Platforms. A proof of concept, not a product.</div>
<div>Not indexed by search engines. Page views are counted with Cloudflare Web Analytics, which sets no cookies.</div>
</footer>
</body></html>`;
  return new Response(body, {
    status: 401,
    headers: { "Content-Type": "text/html; charset=utf-8", ...NOINDEX },
  });
}
