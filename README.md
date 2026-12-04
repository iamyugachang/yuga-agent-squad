# yuga-agent-squad

Configuration for six Multica agents that take a ticket from request to a reviewed pull request: an Orchestrator, a Product Owner, an Architect, a Planner, an Implementer and a Reviewer.

A Multica project workflow drives the stages: the ticket's status is its stage, and moving the status hands the ticket to the next agent. Two statuses are gates that belong to a person: Spec Approval and In Review. Inside the Spec status, a small squad led by the Product Owner discusses the request with the Architect and the Reviewer.

This repository is the single place this configuration is edited. A Multica workspace receives it through `sync.py`, one way.

## Layout

- `squad.json` — skills, agents, the Spec squad and the workflow, and which files they read
- `agents/*.md` — each agent's role
- `workflow/protocol.md` — the rules every agent follows; `sync.py` appends it to each agent's instructions
- `workflow/steps/*.md` — what the handler of each status does and where the ticket goes next
- `workflow/spec-squad.md` — instructions for the Spec squad
- `skills/*.md` — procedures an agent loads when a ticket needs them
- `knowledge/<component>/` — knowledge packs: `skill.md` says how to find a component's official docs, and `checklist.md`, attached to the same skill, lists behaviour that differs between versions
- `eval/tickets/` — fixed tickets for checking a change to the above, one per situation
- `eval/run.py` — opens those tickets in a project, stands in for the requester, and reports how each one went
- `sync.py` — applies all of it to the current Multica workspace
- `HANDOFF.md` — instructions for the agent that applies this inside another environment
- `HANDOFF-patrol.md` — instructions for that agent to build patrol, a scheduled agent that reads run history and logs, inside that environment

## Sync

Needs Python 3 (standard library only), a logged-in `multica` CLI, and workspace admin rights for the workflow.

    python3 sync.py                         # show what would change
    python3 sync.py --apply --runtime omp   # make the changes

`--runtime` (and optionally `--model`) is used only when an agent is created. An existing agent keeps its runtime, model and environment variables; set those in the workspace. Agents with the names in `squad.json` have their description and instructions replaced. Files attached to a skill, such as a pack's `checklist.md`, are synced with it. A squad's agent members are made equal to `squad.json`: an agent that is not listed there is removed from the squad. Nothing else is deleted.

## Components and knowledge packs

A project's `AGENTS.md` may carry a component table: for each external system the project depends on, its version, where the official docs for that version are, and an optional file of the project's own conventions.

    | Component | Version | Docs path | Conventions file |

Agents consult those docs when they are unsure how a component behaves at that version. A knowledge pack in `knowledge/<component>/` adds directions for finding things in one component's docs and a checklist of behaviour that differs between versions. Packs exist for Airflow, Spark and Trino; a component without one is still worth listing. A project's versions and docs paths go in its own table, never in this repository. `HANDOFF.md` says where each component's docs are upstream.

## Using it in a project

1. Attach the workflow: `multica project workflow set <project> Delivery`.
2. Set the project's lead to the person who approves specs and reviews merge requests. The two gate statuses are handed to the project lead.
3. Attach the project's repository. Its `AGENTS.md` must state how to set up, the one command that proves a change works, and how to open a merge request without merging it.
4. Create a ticket in the project with status Todo and no assignee. The workflow hands it to triage.

The person answers questions the Product Owner asks in a comment, approves a spec by moving the ticket from Spec Approval to Plan, and reviews the pull request when the ticket reaches In Review.

## Checking a change

After changing anything above, sync it and run the eval tickets against a project whose repository can absorb them:

    python3 eval/run.py --project <project-id> --tickets 01,02,03,04,05,06,07
    python3 eval/run.py --project <project-id> --tickets 01,04 --rounds 2

The script answers every question with "follow your recommendations" and approves the spec gate, so nobody has to be present. Per ticket it reports whether the ticket reached the pull request gate, how many times it stalled and had to be nudged, how many status moves left its route, and whether the status history matched the route. It exits 0 only when every ticket was clean.

It does not judge the pull requests themselves; run the project's proof command on each branch for that. A feature ticket takes 11 to 21 agent runs, so a full round is not cheap.

Without `--tickets` it opens every ticket. Tickets 10 to 15 assume a repository with a Spark job and Trino views, and 16 to 19 are design tickets meant to stop at the spec gate, which this script would approve; `HANDOFF.md` describes the groups.
