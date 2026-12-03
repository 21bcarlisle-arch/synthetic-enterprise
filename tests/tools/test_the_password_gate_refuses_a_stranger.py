"""The site's password gate (`functions/_middleware.js`), driven by node against the real file.

Director ruling 19 Nov, addendum 20 Nov 07:00: every route behind a password, robots open, the
deploy check reading through the gate, fail closed with no secret. Each assertion names the
defect it catches. The first control asserts the gate CAN let a reader in, because a gate that
refuses everything passes every refusal test.
"""
from __future__ import annotations

import json
import shutil
import subprocess
import xml.dom.minidom
from pathlib import Path

import pytest

from tools.model_on_a_page_picture import TOP_OUT, build_top_level

ROOT = Path(__file__).resolve().parents[2]
GATE = ROOT / "functions" / "_middleware.js"

DRIVER = r"""
import fs from "node:fs";
const src = fs.readFileSync(process.argv[2], "utf8");
const mod = await import("data:text/javascript;base64," + Buffer.from(src).toString("base64"));
const cases = JSON.parse(process.argv[3]);
const out = [];
for (const c of cases) {
  let served = false;
  const init = { method: c.method || "GET", headers: c.headers || {} };
  if (c.form) init.body = new URLSearchParams(c.form);
  const request = new Request("https://poesys.net" + c.path, init);
  const next = async () => { served = true; return new Response("CONTENT", { status: 200 }); };
  const resp = await mod.onRequest({ request, env: c.env, next });
  out.push({ status: resp.status, served, location: resp.headers.get("Location"),
             cookie: resp.headers.get("Set-Cookie"), robots: resp.headers.get("X-Robots-Tag"),
             body: served ? "" : await resp.text() });
}
console.log(JSON.stringify(out));
"""

PW = "test-only-password-not-the-real-one"
ENV = {"SITE_PASSWORD": PW}


def _drive(tmp_path: Path, cases: list[dict]) -> list[dict]:
    node = shutil.which("node")
    if node is None:
        pytest.fail("node is not installed, so the gate cannot be driven")
    drv = tmp_path / "drive.mjs"
    drv.write_text(DRIVER)
    out = subprocess.run([node, str(drv), str(GATE), json.dumps(cases)],
                         capture_output=True, text=True, timeout=60)
    assert out.returncode == 0, out.stderr
    return json.loads(out.stdout)


def test_the_gate_can_open_and_refuses_everyone_else(tmp_path):
    login = _drive(tmp_path, [{"path": "/__gate", "method": "POST", "env": ENV,
                               "form": {"password": PW, "next": "/proof/"}}])[0]
    # Defect: a gate that never opens (wrong token, wrong redirect).
    assert login["status"] == 303 and login["location"] == "/proof/"
    token = login["cookie"].split(";")[0]
    assert PW not in login["cookie"], "the cookie must not carry the password itself"

    stranger, cookie, header, bad_cookie, bad_header, robots, wrong_pw = _drive(tmp_path, [
        {"path": "/", "env": ENV},
        {"path": "/data/dashboard.json", "env": ENV, "headers": {"Cookie": token}},
        {"path": "/", "env": ENV, "headers": {"X-Poesys-Gate": PW}},
        {"path": "/", "env": ENV, "headers": {"Cookie": "poesys_gate=deadbeef"}},
        {"path": "/", "env": ENV, "headers": {"X-Poesys-Gate": "guess"}},
        {"path": "/robots.txt", "env": ENV},
        {"path": "/__gate", "method": "POST", "env": ENV, "form": {"password": "guess"}},
    ])
    # The partition: each branch is taken at least once.
    assert cookie["served"] and header["served"] and robots["served"]
    for refused in (stranger, bad_cookie, bad_header, wrong_pw):
        assert refused["status"] == 401 and not refused["served"]
        assert refused["robots"] == "noindex, nofollow"
        assert "CONTENT" not in refused["body"]


def test_no_secret_fails_closed(tmp_path):
    # Defect: an unset secret serving the site open. It must serve nothing, even with a
    # header that would match an empty password.
    for env in ({}, {"SITE_PASSWORD": "  "}):
        r1, r2 = _drive(tmp_path, [{"path": "/", "env": env},
                                   {"path": "/", "env": env, "headers": {"X-Poesys-Gate": ""}}])
        assert r1["status"] == 503 and not r1["served"]
        assert r2["status"] == 503 and not r2["served"]


def test_the_login_is_not_an_open_redirect(tmp_path):
    for target in ("//evil.example/", "https://evil.example/", "/\\evil.example"):
        r = _drive(tmp_path, [{"path": "/__gate", "method": "POST", "env": ENV,
                               "form": {"password": PW, "next": target}}])[0]
        assert r["status"] == 303 and r["location"] == "/", target


def test_the_stranger_meets_the_summary_and_only_the_galaxy_is_open(tmp_path):
    # Director's steer, 1 Dec: the 401 page is the Poesys summary with the form built in, and
    # site/code/galaxy.png is the ONE asset served without the password.
    page, galaxy, near_galaxy, code_page, wrong = _drive(tmp_path, [
        {"path": "/proof/?x=1", "env": ENV},
        {"path": "/code/galaxy.png", "env": ENV},
        {"path": "/code/galaxy.png.bak", "env": ENV},
        {"path": "/code/", "env": ENV},
        {"path": "/__gate", "method": "POST", "env": ENV, "form": {"password": "guess", "next": "/x"}},
    ])
    # Defect: the exemption missing, so the page shows a broken picture.
    assert galaxy["served"]
    # Defect: the exemption written as a prefix, opening its neighbours.
    for gated in (near_galaxy, code_page):
        assert gated["status"] == 401 and not gated["served"]
    body = page["body"]
    assert page["status"] == 401 and page["robots"] == "noindex, nofollow"
    # Defect: the summary page losing the form, or the form no longer posting as the gate reads it.
    assert '<form method="post" action="/__gate">' in body
    assert 'name="password"' in body and '<label for="pw">' in body and '<button type="submit">' in body
    assert 'name="next" value="/proof/?x=1"' in body
    assert 'src="/code/galaxy.png"' in body and 'alt="A network map' in body
    assert "<script" not in body
    # Director, 3 Dec: the page shows the idea and the execution, never a result. Keyed to the
    # property, not the copy: no claim the thesis is proven, and no money figure at all.
    assert "proven" not in body.lower() and "£" not in body and "&pound;" not in body
    assert 'role="alert"' in wrong["body"] and "not right" in wrong["body"]


def test_the_top_level_diagram_is_open_and_the_full_one_is_not(tmp_path):
    # Director's ruling, 2 Dec 12:13: "Use the diagram." The sign-in page shows the top level of
    # the model-on-a-page picture, served without the password; the full diagram stays gated.
    top, full, near = _drive(tmp_path, [
        {"path": "/assets/model-top-level.svg", "env": ENV},
        {"path": "/assets/model-on-a-page.svg", "env": ENV},
        {"path": "/assets/", "env": ENV},
    ])
    # Defect: the exemption missing, so a stranger sees a broken picture.
    assert top["served"]
    # Defect: the inner workings opened with it, or the exemption written as a prefix.
    for gated in (full, near):
        assert gated["status"] == 401 and not gated["served"]
    body = _drive(tmp_path, [{"path": "/", "env": ENV}])[0]["body"]
    # Defect: the advisor's three-box drawing still standing in for the picture, or alt text lost.
    assert 'src="/assets/model-top-level.svg"' in body and 'alt="The model at its top level.' in body
    assert 'class="half"' not in body
    # The five needs stay under the picture: the snapshot's own score band does not name them.
    for need in ("Money", "Cash flow", "Time", "Carbon", "Peace of mind"):
        assert "<li>{}</li>".format(need) in body


def test_the_snapshot_is_the_top_level_only():
    # Defect: the served snapshot carrying the layers the ruling kept behind the password
    # (governance, the Now/Evolves columns), links into gated sheets, or the stale
    # "three currencies" note that contradicts the five needs printed under it.
    for svg in (TOP_OUT.read_text(encoding="utf-8"), build_top_level()):
        xml.dom.minidom.parseString(svg)
        for band in ("THE WORLD", "THE WALL", "THE COMPANY", "THE SCORE"):
            assert band in svg, band
        for inner in ("THE GOVERNANCE", "NOW —", "EVOLVES INTO", "Mission", "<a ", "three currencies"):
            assert inner not in svg, inner


def test_every_built_chip_is_a_capability_the_capabilities_page_marks_live(tmp_path):
    # Director, 3 Dec: "Show only functions the Capabilities page marks Live." Defect: a chip
    # naming a function that is Building or Planned, or one that has fallen back from Live since
    # the list was written, standing on a public page as built. The first assert is the partition
    # control: a section that renders no chips passes every subset check.
    import re
    body = _drive(tmp_path, [{"path": "/", "env": ENV}])[0]["body"]
    section = body.split('aria-label="What has been built"', 1)[1].split("</section>", 1)[0]
    chips = [c.replace("&#39;", "'") for c in re.findall(r"<li>(.*?)</li>", section)]
    assert len(chips) >= 10
    door = json.loads((ROOT / "site/data/capabilities_door.json").read_text())
    live = {e["name"] for side in ("world", "supplier") for e in door[side]["entries"]
            if e["status"] == "Live"}
    assert set(chips) <= live, sorted(set(chips) - live)
