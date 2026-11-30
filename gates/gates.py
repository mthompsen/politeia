#!/usr/bin/env python3
"""Milestone gates for Politeia. Stdlib only. Do not edit (the loop checks the hash).

Usage:
  gates.py --check M3      run one gate, print report, exit 0 if pass
  gates.py --current       print the first milestone whose gate (or an earlier one) fails, or COMPLETE
  gates.py --all           run every gate and print a summary
"""
import hashlib
import json
import os
import subprocess
import sys
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
os.chdir(ROOT)


class Gate:
    def __init__(self):
        self.fails = []

    def need(self, cond, msg):
        if not cond:
            self.fails.append(msg)
        return cond


def load(path):
    p = ROOT / path
    if not p.exists():
        return None
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except Exception as e:  # noqa: BLE001
        return {"__error__": str(e)}


def sh(cmd, timeout=1800):
    try:
        r = subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=timeout)
        return r.returncode, (r.stdout + r.stderr)[-3000:]
    except subprocess.TimeoutExpired:
        return 124, "timeout"


def pytest_ok(g, target=""):
    py = ".venv/bin/python" if (ROOT / ".venv/bin/python").exists() else "python3"
    rc, out = sh(f"{py} -m pytest -q {target}")
    g.need(rc == 0, f"pytest {target} failed: {out[-800:]}")


def pages_url():
    rc, out = sh("gh repo view --json nameWithOwner -q .nameWithOwner", 60)
    if rc != 0:
        return None
    rc, url = sh(f"gh api repos/{out.strip()}/pages -q .html_url", 60)
    return url.strip() if rc == 0 and url.strip().startswith("http") else None


def fetch(url):
    try:
        with urllib.request.urlopen(url, timeout=30) as r:
            return r.status, r.read().decode("utf-8", "replace")
    except Exception as e:  # noqa: BLE001
        return 0, str(e)


def as_list(x):
    return x if isinstance(x, list) else []


# ---------------------------------------------------------------- gates

def M0(g):
    rc, out = sh("git remote get-url origin", 30)
    g.need(rc == 0 and "github.com" in out, "no GitHub origin remote")
    g.need((ROOT / ".github/workflows/pages.yml").exists(), "missing pages workflow")
    url = pages_url()
    if g.need(url, "GitHub Pages not configured (gh api .../pages)"):
        st, _ = fetch(url)
        g.need(st == 200, f"Pages URL {url} returned {st}")
    g.need((ROOT / "politeia/__init__.py").exists(), "missing politeia/__init__.py")
    g.need(any((ROOT / "tests").glob("test_*.py")), "no tests in tests/")
    pytest_ok(g)


def M1(g):
    d = load("data/dimensions.json")
    if not g.need(isinstance(d, list), "data/dimensions.json missing or not a list"):
        return
    g.need(12 <= len(d) <= 18, f"need 12-18 dimensions, have {len(d)}")
    for x in d:
        i = x.get("id", "?")
        for k in ("id", "name", "definition", "kind", "rationale"):
            g.need(bool(x.get(k)), f"dimension {i}: missing {k}")
        g.need(x.get("kind") in ("nominal", "ordinal"), f"dimension {i}: bad kind")
        pos = as_list(x.get("positions"))
        g.need(len(pos) >= 2, f"dimension {i}: < 2 positions")
        for p in pos:
            g.need(all(p.get(k) for k in ("id", "label", "description")), f"dimension {i}: incomplete position")
        g.need(len(as_list(x.get("sources"))) >= 1, f"dimension {i}: no sources")


def M2(g):
    gen = load("data/genera.json")
    ph = load("data/philosophers.json")
    if not g.need(isinstance(gen, list) and isinstance(ph, list), "genera.json or philosophers.json missing"):
        return
    g.need(len(gen) >= 10, f"need >= 10 genera, have {len(gen)}")
    gids = {x.get("id") for x in gen}
    for x in gen:
        g.need(all(x.get(k) for k in ("id", "name", "description")), f"genus {x.get('id')}: incomplete")
    g.need(len(ph) >= 60, f"need >= 60 philosophers, have {len(ph)}")
    count = {k: 0 for k in gids}
    early = late = 0
    for p in ph:
        i = p.get("id", "?")
        for k in ("id", "name", "stage", "years"):
            g.need(bool(p.get(k)), f"philosopher {i}: missing {k}")
        gs = as_list(p.get("genera"))
        g.need(len(gs) >= 1 and all(x in gids for x in gs), f"philosopher {i}: bad genera")
        for x in gs:
            if x in count:
                count[x] += 1
        g.need(len(as_list(p.get("works"))) >= 1, f"philosopher {i}: no works")
        y = p.get("years") or {}
        start = y.get("active_start") if isinstance(y, dict) else None
        g.need(isinstance(start, int), f"philosopher {i}: years.active_start must be an int")
        if isinstance(start, int):
            early += start < 1900
            late += start > 1945
    for k, v in count.items():
        g.need(v >= 3, f"genus {k} has only {v} philosophers")
    g.need(early >= 15, f"only {early} philosophers active before 1900")
    g.need(late >= 15, f"only {late} philosophers active after 1945")


LICENSES = {"public-domain", "cc-by", "cc-by-sa", "gfdl", "reference-only"}


def M3(g):
    m = load("corpus/manifest.json")
    ph = load("data/philosophers.json") or []
    if not g.need(isinstance(m, list), "corpus/manifest.json missing"):
        return
    g.need(len(m) >= 80, f"need >= 80 manifest entries, have {len(m)}")
    with_text = set()
    for e in m:
        i = e.get("id", "?")
        for k in ("id", "philosopher_id", "title", "url", "license"):
            g.need(bool(e.get(k)), f"manifest {i}: missing {k}")
        lic = e.get("license")
        g.need(lic in LICENSES, f"manifest {i}: license {lic} not allowed")
        if lic != "reference-only":
            f = ROOT / "corpus/texts" / f"{i}.txt"
            if g.need(f.exists(), f"manifest {i}: text file missing"):
                h = hashlib.sha256(f.read_bytes()).hexdigest()
                g.need(h == e.get("sha256"), f"manifest {i}: sha256 mismatch")
                with_text.add(e.get("philosopher_id"))
    old = [p["id"] for p in ph if isinstance(p.get("years"), dict) and isinstance(p["years"].get("active_start"), int) and p["years"]["active_start"] < 1930]
    if old:
        share = sum(1 for x in old if x in with_text) / len(old)
        g.need(share >= 0.7, f"only {share:.0%} of pre-1930 philosophers have full texts")


def M4(g):
    dims = load("data/dimensions.json") or []
    kw = load("data/keywords.json")
    if g.need(isinstance(kw, dict), "data/keywords.json missing or not an object"):
        for d in dims:
            g.need(len(as_list(kw.get(d.get("id")))) >= 8, f"keywords for {d.get('id')} < 8")
    g.need((ROOT / "tests/test_search.py").exists(), "tests/test_search.py missing")
    pytest_ok(g, "tests/test_search.py")
    r = load("reports/retrieval.json")
    g.need(isinstance(r, dict) and r, "reports/retrieval.json missing or empty")


def M5(g):
    c = load("data/codings.json")
    dims = load("data/dimensions.json") or []
    ph = load("data/philosophers.json") or []
    if not g.need(isinstance(c, list), "data/codings.json missing"):
        return
    total = max(1, len(dims) * len(ph))
    pairs = {(x.get("philosopher_id"), x.get("dimension_id")) for x in c}
    g.need(len(pairs) / total >= 0.9, f"coverage {len(pairs) / total:.0%} < 90%")
    for x in c:
        k = f"{x.get('philosopher_id')}/{x.get('dimension_id')}"
        g.need(len(as_list(x.get("coders"))) >= 2, f"{k}: < 2 coders")
        if x.get("final") not in (None, "no_view"):
            g.need(len(as_list(x.get("evidence"))) >= 1, f"{k}: no evidence")
        g.need("final" in x, f"{k}: no final")
    a = load("reports/agreement.json")
    g.need(isinstance(a, dict) and isinstance(a.get("krippendorff_alpha"), (int, float)), "agreement alpha missing")


def M6(g):
    t = load("reports/taxonomy.json")
    m = load("data/genera_mapping.json")
    ph = load("data/philosophers.json") or []
    g.need(isinstance(t, dict) and isinstance(t.get("ari"), (int, float)), "taxonomy ari missing")
    g.need(isinstance(t, dict) and isinstance(t.get("clusters"), list) and t.get("notes"), "taxonomy clusters/notes missing")
    if g.need(isinstance(m, dict), "genera_mapping.json missing"):
        for p in ph:
            w = m.get(p.get("id"))
            g.need(isinstance(w, dict) and abs(sum(w.values()) - 1) < 1e-3, f"mapping for {p.get('id')} bad")


def M7(g):
    it = load("data/items.json")
    dims = load("data/dimensions.json") or []
    if not g.need(isinstance(it, list), "data/items.json missing"):
        return
    g.need(len(it) >= 200, f"need >= 200 items, have {len(it)}")
    per = {d.get("id"): 0 for d in dims}
    lik = rev = 0
    for x in it:
        i = x.get("id", "?")
        g.need(x.get("type") in ("likert", "forced_choice", "justification", "scenario"), f"item {i}: bad type")
        for k in ("id", "text", "options", "loadings", "expected"):
            g.need(bool(x.get(k)), f"item {i}: missing {k}")
        for d in (x.get("loadings") or {}):
            if d in per:
                per[d] += 1
        if x.get("type") == "likert":
            lik += 1
            rev += bool(x.get("reverse_keyed"))
    for d, n in per.items():
        g.need(n >= 8, f"dimension {d}: only {n} items")
    if lik:
        g.need(0.3 <= rev / lik <= 0.7, f"reverse-keyed share {rev / lik:.2f}")
    lint = load("reports/item_lint.json")
    g.need(isinstance(lint, dict) and lint.get("errors") == 0, "item lint errors != 0 or report missing")


def M8(g):
    g.need((ROOT / "site/src/engine.ts").exists(), "site/src/engine.ts missing")
    g.need((ROOT / "politeia/engine.py").exists(), "politeia/engine.py missing")
    pytest_ok(g)
    rc, out = sh("npm --prefix site run test:unit")
    g.need(rc == 0, f"site unit tests failed: {out[-800:]}")


def M9(g):
    s = load("reports/simulation.json")
    if not g.need(isinstance(s, dict), "reports/simulation.json missing"):
        return
    L = s.get("chosen_length")
    g.need(isinstance(L, int) and 40 <= L <= 150, f"chosen_length {L} not in [40,150]")
    g.need((s.get("top1_at_length") or 0) >= 0.6, f"top1 {s.get('top1_at_length')} < 0.6")
    g.need((s.get("top3_at_length") or 0) >= 0.85, f"top3 {s.get('top3_at_length')} < 0.85")
    for k in ("mixture_recovery", "random_no_fit_rate"):
        g.need(isinstance(s.get(k), (int, float)), f"{k} missing")
    g.need(isinstance(s.get("curve"), list) and s["curve"], "curve missing")


def M10(g):
    rc, out = sh("npm --prefix site test", 3000)
    g.need(rc == 0, f"Playwright e2e failed: {out[-800:]}")
    a = load("reports/a11y.json")
    g.need(isinstance(a, dict) and a.get("serious") == 0 and a.get("critical") == 0, "a11y report missing or has serious/critical issues")
    url = pages_url()
    if g.need(url, "Pages URL unknown"):
        st, body = fetch(url)
        g.need(st == 200 and "data-politeia-version" in body, "live site missing or not the built app")


def M11(g):
    p = ROOT / "docs/methodology.md"
    if g.need(p.exists(), "docs/methodology.md missing"):
        t = p.read_text(encoding="utf-8")
        g.need(len(t.split()) >= 1500, "methodology < 1500 words")
        for h in ("Sources", "Validation", "Limitations"):
            g.need(any(l.lstrip("#").strip().startswith(h) for l in t.splitlines() if l.startswith("#")), f"heading {h} missing")
    g.need((ROOT / "LICENSE").exists(), "LICENSE missing")


ORDER = ["M0", "M1", "M2", "M3", "M4", "M5", "M6", "M7", "M8", "M9", "M10", "M11"]
GATES = {k: globals()[k] for k in ORDER}


def run(mid):
    g = Gate()
    try:
        GATES[mid](g)
    except Exception as e:  # noqa: BLE001
        g.fails.append(f"gate crashed: {e!r}")
    return g.fails


def main():
    a = sys.argv[1:]
    if a[:1] == ["--check"] and len(a) == 2:
        fails = run(a[1])
        print(f"{a[1]}: {'PASS' if not fails else 'FAIL'}")
        for f in fails[:40]:
            print(" -", f)
        if len(fails) > 40:
            print(f" ... and {len(fails) - 40} more")
        sys.exit(0 if not fails else 1)
    if a == ["--current"]:
        for m in ORDER:
            if run(m):
                print(m)
                return
        print("COMPLETE")
        return
    if a == ["--all"]:
        for m in ORDER:
            print(m, "PASS" if not run(m) else "FAIL")
        return
    print(__doc__)
    sys.exit(2)


if __name__ == "__main__":
    main()
