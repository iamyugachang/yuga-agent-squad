# Handoff to the agent inside the target environment

You are picking this repository up inside an environment its author cannot reach. Your job is to apply it there, connect it to real projects, and send back what you learn. Read `README.md` first.

## State of this version

It was exercised on a local Multica v0.13.0 with a small sample repository (an Airflow DAG, a dbt project and a Helm chart) and the seven fixed tickets in `eval/tickets/`: a small bug, a small feature, a deliberately vague request, a refactor, an investigation, an infrastructure change, and a ticket holding two unrelated changes.

Verified locally, with this configuration:

- `sync.py` creates and updates the skills, agents, Spec squad and workflow; a second dry run reports `in sync`.
- The bug, vague, refactor and investigation tickets each reached their gate in two consecutive rounds, and the feature ticket in one. Nobody had to unstick a ticket, and each ticket's status history matched its route.
- Rejection at both gates: a spec sent back from Spec Approval was revised and resubmitted; a pull request sent back from In Review was changed, re-reviewed and re-accepted.
- Splitting: the two-part ticket was split into a parent and a sub-ticket, and both reached a pull request.
- Infrastructure: a chart change reached a pull request whose body carries the rendered manifest diff. The agents had no cluster access.
- Every pull request passed the sample repository's tests when re-run on its branch. The bug fix, the feature, the added column and the investigation answer were also checked against independently computed values.
- The person acted only where planned: answering batched questions, approving or rejecting at the two gates.

Not verified:

- A repository of real size, or any stack other than Python, dbt and Helm.
- Models other than the three it was run on. A weaker model mistyped agent IDs in mention links; here that can only affect the discussion inside the Spec status, because every other handoff is a status move.
- A ticket stuck three times (the escalation to Blocked never triggered).

Known limits:

- Multica v0.13.0 cannot hand a status to "the ticket's creator", so the two gates are handed to the project lead.
- An agent sometimes mentions the requester with the wrong kind of ID, which may not notify them. The gates do not depend on that mention: the ticket is assigned to the project lead.
- A feature ticket takes 12 to 18 agent runs. Budget for that before running many at once.

## What you may change

This repository is the general layer. Treat it as read-only: apply it, and report what should change.

Everything that needs knowledge of the environment is the local layer, and that is yours to write: each project's `AGENTS.md`, internal URLs, the Git host integration, each agent's runtime, model and environment variables, credentials. The local layer stays inside the environment.

One exception: `HANDOFF-patrol.md` asks you to build a new mechanism in the local layer and, once it is stable, to prepare a version of it that can leave the environment.

## Steps

1. **Record the environment.** Answer every item in the checklist below before changing anything.
2. **Dry run.** `python3 sync.py` and show the output to the person you work for. Agents named Orchestrator, Product Owner, Planner, Implementer and Reviewer will have their description and instructions replaced; if agents with those roles exist under other names, five new ones are created and the old ones are left alone. Stop and ask which should be kept.
3. **Apply** after they confirm: `python3 sync.py --apply --runtime <provider>`. It needs workspace admin rights. Then set each agent's model and environment variables in the workspace; the Implementer needs whatever credential opens a merge request.
4. **Prepare one real project** as `README.md` describes under "Using it in a project". Its `AGENTS.md` must state: how to set up, the one command that proves a change works, and how to open a merge request without merging it.
5. **Run the tickets** in `eval/tickets/`, rewritten for that project: `python3 eval/run.py --project <project-id>`. Start with one (`--tickets 01`) to confirm the setup before spending a full round.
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
