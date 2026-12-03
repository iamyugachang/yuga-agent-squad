# Handoff to the agent inside the target environment

You are picking this repository up inside an environment its author cannot reach. Your job is to apply it there, connect it to real projects, and send back what you learn. Read `README.md` first.

## State of this version

Draft. It was exercised on a local Multica v0.13.0 with a small sample repository (an Airflow DAG plus a dbt project) and three fixed tickets in `eval/tickets/`.

Verified locally:

- `sync.py` creates and updates the skills, agents and squad; a second dry run reports `in sync`.
- Squad variant: a bug ticket and a feature ticket each reached a pull request that passed the sample repository's tests, with a spec gate on the feature ticket.
- Workflow variant: a bug ticket reached a pull request that passed the tests; two feature tickets followed the statuses in order as far as they ran.

Not verified:

- Either variant running all three tickets twice in a row without a person having to unstick it. That is the bar for calling this version stable.
- The workflow variant with the `Spec` status handled by a squad (the current `workflow/workflow.json`). The configuration applies; no ticket has run through it.
- The `refactor` and `investigation` routes.
- Any model other than the two it was run on. Weaker models were seen to mistype agent IDs in mention links.

## What you may change

This repository is the general layer. Treat it as read-only: apply it, and report what should change.

Everything that needs knowledge of the environment is the local layer, and that is yours to write: each project's `AGENTS.md`, internal URLs, the Git host integration, each agent's runtime, model and environment variables, credentials. The local layer stays inside the environment.

## Steps

1. **Record the environment.** Answer every item in the checklist below before changing anything.
2. **Dry run.** `python3 sync.py` and show the output to the person you work for. Agents and a squad with the same names as in `squad.json` will have their description and instructions replaced; nothing else is touched or deleted. If the existing agents have other names, stop and ask which should be replaced.
3. **Apply** after they confirm: `python3 sync.py --apply --runtime <provider>`. Then set each agent's model and environment variables in the workspace.
4. **Prepare one real project.** Its `AGENTS.md` must state: how to set up, the one command that proves a change works, and how to open a merge request without merging it. The agents read these three things and nothing else about the project is assumed.
5. **Run the three tickets** in `eval/tickets/`, rewritten for that project: one small bug, one small feature, one deliberately vague request. Assign each to the squad, not to an agent.
6. **Measure and report** using the format below.

The workflow variant (`python3 workflow/apply.py --runtime <provider>`) is experimental and needs workspace admin rights. Apply it only if the person you work for asks for it.

## Checklist

- Multica server and CLI version.
- Runtime provider and model behind each agent.
- Names of the existing agents and squads; whether tickets are assigned to the squad or to the leader agent; the squad's `handoff_mode`.
- Python 3 version on the machine that will run `sync.py`.
- Whether agents can reach a cluster or any credential beyond the Git host.
- How merge requests are opened from the command line there.
- How long one import of this repository into the environment takes.

## Report format

One note per round, with nothing that identifies the environment: no hostnames, URLs, project names, system names or people.

| Where it stalled | What was changed in the local layer (type only) | Suggested change to the general layer |
|---|---|---|

Add, per ticket: route, whether it reached the pull request gate, number of agent runs, number of times a person had to unstick it, and any stage or gate that was skipped.
