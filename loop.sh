#!/usr/bin/env bash
# Politeia autonomous loop. Run inside tmux:  tmux new -s politeia './loop.sh'
# Controls:
#   touch state/PAUSE        pause before the next iteration (rm to resume)
#   state/GUIDANCE.md        direction injected into every prompt until removed
#   tail -f state/STATUS.md  current status
set -uo pipefail
cd "$(dirname "$0")"
mkdir -p state logs
LOCK="$HOME/.politeia-lock"
STALL_REPLAN=6      # iterations without passing gate before a re-plan prompt
STALL_HALT=14       # iterations without passing gate before halting for a human
PROTECTED="gates/gates.py loop.sh milestones.json prompts/iteration.md"

verify() {
  if [ ! -f "$LOCK" ]; then sha256sum $PROTECTED > "$LOCK"; fi
  if ! sha256sum --quiet -c "$LOCK" >/dev/null 2>&1; then
    echo "Protected files changed (gates, loop, milestones, prompt). Halting." | tee -a state/STATUS.md
    exit 4
  fi
}

field() { python3 -c "import json,sys;m={x['id']:x for x in json.load(open('milestones.json'))}[sys.argv[1]];v=m[sys.argv[2]];print('\n'.join('- '+a for a in v) if isinstance(v,list) else v)" "$1" "$2"; }

status() {
  {
    echo "# Politeia loop status"
    echo "updated: $(date -Is)"
    echo "state: $1"
    echo "milestone: ${MID:-?} ($(field "${MID:-M0}" title 2>/dev/null))"
    echo "iteration: $ITER   stalls on this milestone: $STALL"
    echo "pages: $(gh api "repos/$(gh repo view --json nameWithOwner -q .nameWithOwner 2>/dev/null)/pages" -q .html_url 2>/dev/null)"
    echo
    echo "## gates"
    if [ "${2:-}" != light ]; then python3 gates/gates.py --all 2>/dev/null | sed -n '1,12p'; else echo "(skipped while paused)"; fi
    echo
    echo "## last gate output"
    echo '```'
    echo "${GATE_OUT:-}" | head -40
    echo '```'
    echo
    echo "## journal tail"
    tail -n 25 state/journal.md 2>/dev/null
  } > state/STATUS.md
}

ITER=$(cat state/iter 2>/dev/null || echo 0)
STALL=$(cat state/stall 2>/dev/null || echo 0)
LAST_MID=$(cat state/last_mid 2>/dev/null || echo "")
touch state/journal.md

sync_remote() {
  # commit local state, pick up remote guidance (state/GUIDANCE.md) from scheduled check-ins, push
  git add -A >/dev/null 2>&1 && git commit -qm "loop: state sync" >/dev/null 2>&1
  git pull -q --rebase -X ours origin main >/dev/null 2>&1 || git rebase --abort >/dev/null 2>&1
  git push -q origin HEAD >/dev/null 2>&1 || true
}

while true; do
  sync_remote
  verify
  while [ -f state/PAUSE ]; do status paused light; sleep 120; done

  MID=$(python3 gates/gates.py --current)
  if [ "$MID" = "COMPLETE" ]; then
    GATE_OUT="all gates pass"; status COMPLETE
    git add -A && git commit -qm "Politeia complete" ; git push -q origin HEAD
    echo "All milestones complete."; exit 0
  fi
  if [ "$MID" != "$LAST_MID" ]; then
    [ -n "$LAST_MID" ] && echo "- $(date -Is) advanced: $LAST_MID passed, now $MID" >> state/milestones.log
    STALL=0; LAST_MID=$MID; echo "$MID" > state/last_mid
  fi

  ITER=$((ITER+1)); echo $ITER > state/iter
  GATE_OUT=$(python3 gates/gates.py --check "$MID" 2>&1)

  if [ "$STALL" -ge "$STALL_HALT" ]; then
    status "HALTED: $STALL iterations on $MID without passing; needs guidance in state/GUIDANCE.md then rm state/PAUSE"
    touch state/PAUSE; continue
  elif [ "$STALL" -ge "$STALL_REPLAN" ]; then
    MODE="You have been on this milestone for $STALL iterations without passing. Stop and re-plan: read the journal, identify why progress stalled, write a short plan under '## Re-plan $MID' in state/journal.md, choose a simpler path that still honestly meets the acceptance criteria, then execute the first step."
  else
    MODE="Continue the milestone."
  fi

  GUIDANCE=$(cat state/GUIDANCE.md 2>/dev/null || echo "(none)")
  JOURNAL=$(tail -n 60 state/journal.md)
  PROMPT=$(python3 - "$ITER" "$MID" "$GATE_OUT" "$GUIDANCE" "$JOURNAL" "$MODE" <<'PY'
import json, sys
it, mid, gate, guid, jour, mode = sys.argv[1:]
m = {x["id"]: x for x in json.load(open("milestones.json"))}[mid]
t = open("prompts/iteration.md").read()
for k, v in {"ITER": it, "MID": mid, "TITLE": m["title"], "GOAL": m["goal"],
             "ACCEPTANCE": "\n".join("- " + a for a in m["acceptance"]),
             "GATE": gate, "GUIDANCE": guid, "JOURNAL": jour, "MODE": mode}.items():
    t = t.replace("{{" + k + "}}", v)
print(t)
PY
)
  status "running iteration $ITER on $MID"
  LOG="logs/iter-$(printf %04d $ITER)-$MID.jsonl"
  claude -p "$PROMPT" --dangerously-skip-permissions --output-format stream-json --verbose > "$LOG" 2>&1
  RC=$?

  if [ $RC -ne 0 ]; then
    if grep -qiE 'rate.?limit|usage limit|overloaded|429|529' "$LOG"; then
      status "rate limited; sleeping 20 min"; sleep 1200
    else
      status "claude exited $RC; sleeping 2 min"; sleep 120
    fi
  fi

  git add -A && git commit -qm "loop: iteration $ITER ($MID)" 2>/dev/null
  git push -q origin HEAD 2>/dev/null || true

  if python3 gates/gates.py --check "$MID" >/dev/null 2>&1; then
    STALL=0
  else
    STALL=$((STALL+1))
  fi
  echo $STALL > state/stall
  GATE_OUT=$(python3 gates/gates.py --check "$MID" 2>&1)
  status "between iterations"
  sync_remote
done
