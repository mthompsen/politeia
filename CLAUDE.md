# Politeia: philosopher-matching political philosophy test

You are the sole engineer on this project, running inside an autonomous loop (`loop.sh`).
Each invocation you get one milestone to advance. Work until you have made solid,
committed progress on it, then stop. The loop runs the gate checks, advances milestones,
and calls you again.

## Mission

Build a public, static website (GitHub Pages) that places a respondent in a space of
**first principles of political philosophy** and reports:

1. their nearest **philosophers** (philosopher-stages, e.g. "MacIntyre, post-1981"), with distances,
2. the **genera** (ideological families) those philosophers belong to, as probabilities,
3. the dimensions where they depart from their nearest match,
4. an explicit "no tradition fits well" result when that is the truth.

The species is the philosopher; the ideology is the genus. Genera are partly
**discovered**: philosophers are clustered in principle space and the clusters are compared
with conventional labels. Disagreements are reported, not hidden.

## Design principles (non-negotiable)

- **Principles, not policies.** Dimensions are foundational (human nature, source of
  authority, end of the state, property, neutrality vs. perfectionism, religion and polity,
  tradition vs. reform, unit of moral concern, equality, subsidiarity, etc.). Policy items
  appear only as probes of a principle.
- **Measure reasons.** Prefer justification-choice items ("which reason is closest to
  yours?"), forced trade-offs between two goods, and concrete scenarios over agree/disagree.
- **Even-handedness.** Every tradition is coded by its strongest, most charitable reading,
  in its own vocabulary. Coverage must include traditions underrepresented in academia
  (Thomist/integralist, distributist, Christian democratic, classical Marxist, anarchist,
  reactionary/traditionalist, Confucian, Islamic political thought, republican, etc.)
  alongside liberal, libertarian, egalitarian, communitarian and conservative ones.
- **Evidence or abstain.** Every coding of a philosopher on a dimension cites evidence
  (passage ids from the corpus, or a bibliographic citation for works not in the corpus).
  "No view / anachronistic" is a legitimate code; never guess to fill a cell.
- **Multiple coders.** Each cell is coded by at least two independent, blinded coding
  passes (separate `claude -p` subprocess calls that do not see each other's output).
  Report Krippendorff's alpha. Disagreement is data.
- **Copyright.** The corpus holds only public-domain or openly licensed texts, each with
  provenance (URL, edition, license, sha256). Modern copyrighted works are represented by
  bibliographic references only; the site quotes at most short excerpts with citation.
- **Psychometric hygiene.** No double-barreled items, no loaded terms, balanced keying,
  plain reading level, every dimension covered by enough items to be reliable.
- **Honesty about limits.** No real human calibration sample exists yet. Validation is by
  simulation from coded philosopher profiles. The methodology page says so plainly and
  describes the human validation study that should come next.

## Repository layout

```
data/        dimensions.json, genera.json, philosophers.json, keywords.json,
             codings.json, items.json, genera_mapping.json
corpus/      manifest.json (committed), texts/ (gitignored, local only)
index/       search index (gitignored)
politeia/    Python package: ingest, search, coding, taxonomy, items, simulate
site/        static site (vanilla TypeScript + Vite, no backend); builds to site/dist
design/      design reference from the Claude Design artifact (follow it)
reports/     agreement.json, taxonomy.json, item_lint.json, simulation.json, a11y.json
docs/        methodology.md
gates/       milestone gate checks (READ-ONLY for you)
state/       loop state; journal.md is yours to write; GUIDANCE.md is from the human
```

## Rules for you

- **Never edit anything in `gates/`, `loop.sh` or `milestones.json`.** The loop verifies
  their hashes and halts if they change. If a gate seems wrong, explain why in
  `state/journal.md` under a heading `GATE DISPUTE` and work around nothing.
- Read `state/GUIDANCE.md` first if it exists. It is direction from the human (or from a
  scheduled check-in acting for him) and overrides your own plan.
- Read the tail of `state/journal.md` to see what earlier iterations did.
- At the end of each invocation, append to `state/journal.md`: what you did, what is left
  for this milestone, and any blocker. Keep entries short.
- Commit your work with clear messages (`git add -A && git commit`). Do not push; the
  loop pushes.
- Python 3.11+, keep dependencies in `requirements.txt`; use a venv at `.venv`.
  Site: Node 20+, `site/package.json` with `build` and `test` scripts.
- Write tests for code you write (`pytest` in `tests/`, Playwright in `site/tests/`).
- Do not ask questions; there is no one to answer within an invocation. Decide, note the
  decision in the journal, and continue.
- Writing style for anything public: no em dashes, plain and precise prose.

## Site specifics

- Follow `design/README.md` and the artboards in `design/`.
- The built `index.html` root element carries `data-politeia-version="<version>"` (the M10 gate
  looks for it on the live site).
- Static only: data files are bundled JSON, scoring runs in the browser, answers live in
  localStorage and in the share-link fragment. No analytics.
- `state/GUIDANCE.md` may be rewritten remotely by scheduled check-ins (pulled each iteration).
  Treat its newest section as the current direction. Never edit GUIDANCE.md yourself.
