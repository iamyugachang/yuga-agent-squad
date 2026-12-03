# yuga-agent-squad

Configuration for a five-agent Multica squad that takes a ticket from request to a reviewed pull request: an Orchestrator, a Product Owner, a Planner, an Implementer and a Reviewer.

This repository is the single place this configuration is edited. A Multica workspace receives it through `sync.py`, one way.

## Layout

- `squad.json` — the squad, its agents and skills, and which files they read
- `squad/instructions.md` — the protocol every member follows
- `agents/*.md` — each agent's instructions
- `skills/*.md` — procedures an agent loads when a ticket needs them
- `eval/tickets/` — fixed tickets for checking a change to the above
- `sync.py` — applies all of it to the current Multica workspace
- `workflow/` — an experimental variant that drives the stages with a Multica project workflow instead of squad handoffs; `workflow/apply.py` applies it
- `HANDOFF.md` — instructions for the agent that applies this inside another environment

## Sync

Needs Python 3 (standard library only) and a logged-in `multica` CLI.

    python3 sync.py                         # show what would change
    python3 sync.py --apply --runtime omp   # make the changes

`--runtime` (and optionally `--model`) is used only when an agent is created. An existing agent keeps its runtime, model and environment variables; set those in the workspace.
