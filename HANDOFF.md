# Handoff to the agent inside the target environment

You are picking this repository up inside an environment its author cannot reach. Your job is to apply it there, connect it to real projects, and send back what you learn. Read `README.md` first.

## State of this version

It was exercised on a local Multica v0.13.0 with a small sample repository (an Airflow DAG plus a dbt project) and the five fixed tickets in `eval/tickets/`: a small bug, a small feature, a deliberately vague request, a refactor and an investigation.

Verified locally:

- `sync.py` creates and updates the skills, agents, Spec squad and workflow; a second dry run reports `in sync`.
- With this exact configuration, all five tickets reached their gate in one round. Nobody had to unstick a ticket, and each ticket's status history matched its route.
- With the configuration it was derived from (same protocol and steps, agents named with a prefix), the bug, feature and vague tickets each did so in two consecutive rounds.
- Every pull request passed the sample repository's tests when re-run on its branch. The bug fix, the feature and the investigation answer were also checked against independently computed values.
- The person acted only where planned: answering batched questions, approving the spec by moving the ticket to Plan, and reviewing the pull request.

Not verified:

- A repository of real size, or any stack other than Python and dbt.
- A person rejecting at a gate. Every gate was approved.
- Sub-tickets. No ticket was large enough to be split.
- Models other than the three it was run on. A weaker model mistyped agent IDs in mention links; here that can only affect the discussion inside the Spec status, because every other handoff is a status move.

Known limits:

- Multica v0.13.0 cannot hand a status to "the ticket's creator", so the two gates are handed to the project lead.
- An agent sometimes mentions the requester with the wrong kind of ID, which may not notify them. The gates do not depend on that mention: the ticket is assigned to the project lead.

## What you may change

This repository is the general layer. Treat it as read-only: apply it, and report what should change.

Everything that needs knowledge of the environment is the local layer, and that is yours to write: each project's `AGENTS.md`, internal URLs, the Git host integration, each agent's runtime, model and environment variables, credentials. The local layer stays inside the environment.

## Steps

1. **Record the environment.** Answer every item in the checklist below before changing anything.
2. **Dry run.** `python3 sync.py` and show the output to the person you work for. Agents named Orchestrator, Product Owner, Planner, Implementer and Reviewer will have their description and instructions replaced; if agents with those roles exist under other names, five new ones are created and the old ones are left alone. Stop and ask which should be kept.
3. **Apply** after they confirm: `python3 sync.py --apply --runtime <provider>`. It needs workspace admin rights. Then set each agent's model and environment variables in the workspace; the Implementer needs whatever credential opens a merge request.
4. **Prepare one real project** as `README.md` describes under "Using it in a project". Its `AGENTS.md` must state: how to set up, the one command that proves a change works, and how to open a merge request without merging it.
5. **Run the five tickets** in `eval/tickets/`, rewritten for that project. Create each in the project with status Todo and no assignee.
6. **Measure and report** using the format below.

## Checklist

- Multica server and CLI version.
- Runtime provider and model behind each agent.
- Names of the existing agents, squads and workflows.
- Python 3 version on the machine that will run `sync.py`.
- Whether agents can reach a cluster or any credential beyond the Git host.
- How merge requests are opened from the command line there.
- How long one import of this repository into the environment takes.

## Report format

One note per round, with nothing that identifies the environment: no hostnames, URLs, project names, system names or people.

| Where it stalled | What was changed in the local layer (type only) | Suggested change to the general layer |
|---|---|---|

Add, per ticket: route, whether it reached the pull request gate, number of agent runs, number of times a person had to unstick it, and any stage or gate that was skipped.
