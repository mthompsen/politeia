# Politeia

A political philosophy test that places you in a space of first principles and matches you to
philosophers (the species) and the traditions they belong to (the genera).

Built by an autonomous Claude Code loop. See `CLAUDE.md` for the brief, `milestones.json` for the
plan, `state/STATUS.md` for live progress and `docs/methodology.md` for method and limitations.

## Running the loop

```
./setup.sh            # once: repo, Pages, venv, starts tmux session "politeia"
tmux attach -t politeia
touch state/PAUSE     # pause;  rm state/PAUSE to resume
```

Put direction for the loop in `state/GUIDANCE.md`; it is injected into every iteration's prompt.
