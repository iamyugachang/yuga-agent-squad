# Handoff to the agent inside the target environment

You are picking this repository up inside an environment its author cannot reach. Your job is to apply it there, connect it to real projects, and send back what you learn. Read `README.md` first.

## State of this version

Draft. It was exercised on a local Multica v0.13.0 with a small sample repository (an Airflow DAG plus a dbt project) and three fixed tickets in `eval/tickets/`: a small bug, a small feature, and a deliberately vague request.

There are two variants. **The workflow variant is the recommended one.**

Verified locally for the workflow variant (`workflow/`), with the Spec status handled by a squad:

- All three tickets reached a pull request in two consecutive rounds. Nobody had to unstick a ticket, and each ticket's status history matched its route exactly.
- Every pull request passed the sample repository's tests when re-run on its branch; the bug fix and the feature were also checked against independently computed values.
- The person acted only where planned: answering batched questions, approving the spec by moving the ticket to Plan, and reviewing the pull request.

Verified locally for the squad variant (`sync.py`):

- `sync.py` creates and updates the skills, agents and squad; a second dry run reports `in sync`.
- Tickets reached pull requests, but the order of stages depends on each agent choosing the next one. A spec gate was skipped once, and a mistyped agent ID in a mention stalled a ticket once.

Not verified:

- The `refactor` and `investigation` routes.
- A repository of real size, or any stack other than Python and dbt.
- Models other than the three it was run on. A weaker model mistyped agent IDs in mention links; in the workflow variant that can only affect the discussion inside the Spec status.
- A person rejecting at a gate. Every gate was approved.
- `workflow/apply.py` is a prototype: it always writes, has no dry run, and prefixes agent names with `WF `.

## What you may change

This repository is the general layer. Treat it as read-only: apply it, and report what should change.

Everything that needs knowledge of the environment is the local layer, and that is yours to write: each project's `AGENTS.md`, internal URLs, the Git host integration, each agent's runtime, model and environment variables, credentials. The local layer stays inside the environment.

## Steps

1. **Record the environment.** Answer every item in the checklist below before changing anything.
2. **Dry run.** `python3 sync.py` and show the output to the person you work for. It creates the skills and the squad variant's agents; agents and a squad with the same names as in `squad.json` will have their description and instructions replaced. Nothing else is touched or deleted. If the existing agents have other names, stop and ask which should be replaced.
3. **Apply** after they confirm: `python3 sync.py --apply --runtime <provider>`, then `python3 workflow/apply.py --runtime <provider>` for the workflow variant (needs workspace admin rights; it creates agents prefixed `WF `, a `WF Spec` squad and a `Delivery` workflow). Set each agent's model and environment variables in the workspace. Attach the workflow to a project with `multica project workflow set <project> Delivery`, and set that project's lead to the person who approves specs and reviews merge requests: the two gate statuses are handed to the project lead.
4. **Prepare one real project.** Its `AGENTS.md` must state: how to set up, the one command that proves a change works, and how to open a merge request without merging it. The agents read these three things and nothing else about the project is assumed.
5. **Run the three tickets** in `eval/tickets/`, rewritten for that project: one small bug, one small feature, one deliberately vague request. Create each in the project with status Todo and no assignee; the workflow hands it to the first agent.
6. **Measure and report** using the format below.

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
