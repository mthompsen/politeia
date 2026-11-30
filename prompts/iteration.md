You are in iteration {{ITER}} of the Politeia autonomous loop. Read CLAUDE.md first.

## Current milestone: {{MID}} — {{TITLE}}

Goal: {{GOAL}}

Acceptance (checked by `python3 gates/gates.py --check {{MID}}`, which you may run but must not edit):
{{ACCEPTANCE}}

## Latest gate result
```
{{GATE}}
```

## Guidance from the human (overrides your plan if present)
{{GUIDANCE}}

## Recent journal
{{JOURNAL}}

## What to do now
{{MODE}}

1. Plan the next concrete chunk of work toward this milestone (aim for 30 to 90 minutes of work).
2. Do it. Prefer building reusable pipeline code in `politeia/` over hand-writing data, so
   later milestones and reruns are reproducible. Large batch jobs (coding cells, generating
   items) should be scripts that call `claude -p` per unit of work and write results
   incrementally, so they survive interruption and can resume.
3. Run the gate. Fix what you can.
4. Commit, append a short entry to `state/journal.md`, and stop.
