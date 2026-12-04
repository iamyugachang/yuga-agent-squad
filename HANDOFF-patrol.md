# Handoff: build the patrol agent inside the target environment

You are inside an environment the author of this repository cannot reach. `HANDOFF.md` asks you to apply what this repository already contains. This file asks for something different: build a new mechanism, **patrol**, that does not exist here yet. Do the steps in `HANDOFF.md` first; patrol assumes the Delivery workflow is applied and at least one real project runs on it.

## What patrol is

Today every agent run starts from a ticket. Patrol is a run that starts from a schedule or an event instead. A sixth agent reads what the other agents and the systems left behind, finds what went wrong, and acts on it.

It reads three sources:

- **Run history**: what Multica keeps about tickets and agent runs: status changes, comments, handoffs, failed and stalled runs.
- **Daemon log**: the log of the Multica daemon on the machine that runs the agents: runtime disconnects, exhausted quota, failed dispatch.
- **Application log**: the logs and alerts of the applications the person is responsible for. Unrelated to Multica.

It produces three kinds of output:

- A **direct edit** to a versioned local-layer file, effective without prior approval and reviewed afterwards.
- A **feedback note** for the general layer, which you may not edit.
- A **bug ticket** for an application problem, handed to the existing Delivery workflow.

## Why it is built inside, and what you may change

Patrol has to be tuned against real run history and real logs, and both exist only where you are. So for this mechanism the usual direction is reversed:

- You build all of it in the local layer: the patrol agent's instructions, the autopilot, the check script, the rejected-edits list. Keep it in the environment's own Git host. While it is being tuned, that copy is the only one and you may edit it freely.
- Once it is stable (see "When it is stable"), you prepare a version with nothing that identifies the environment, and the person carries it out. Only then does it become part of this repository.

Everything already in this repository stays read-only for you, exactly as `HANDOFF.md` says. `sync.py` replaces the five agents' instructions with this repository's copy on every run, so an edit to them would be lost anyway.

## Rules

These were decided with the person. Build to them. Where a rule cannot be met in your environment, stop and ask the person instead of working around it.

### R1. The patrol agent

A new, sixth agent that does only patrol. It belongs to no squad and is not the Orchestrator: the Orchestrator does no work itself, and patrol judges the five existing agents, so it should not be one of them.

The person sets its runtime and model.

### R2. Triggers

One autopilot in `run_only` mode, assigned to the patrol agent, with three ways to start it:

| Trigger | When | What the run covers | Phase |
|---|---|---|---|
| Schedule | Every working day in the morning, person's local time | All run history and daemon log of the previous day | 1 |
| Check script, through a webhook | The script looks every 30 minutes and calls only when it finds something | The ticket or run named in the payload | 1 |
| Alert, through a webhook | An application raises an alert | The application log behind that alert | 2 |

A schedule trigger without `--timezone` runs in UTC. Always name the person's zone.

### R3. The check script

It calls no model. Every 30 minutes it looks for three things:

1. A **stalled ticket**: no named next owner, and nothing has happened on it for more than 2 hours. A ticket assigned to a person is not stalled: it is waiting at a gate or for an answer, as designed.
2. A **failed run**.
3. The **daemon or a runtime not healthy** (see R10).

For 1 and 2 it calls the autopilot's webhook with a payload that names the ticket or run. When it finds nothing, it does nothing, and no tokens are spent.

### R4. Daily cap

The check script and the alerts together may start patrol at most 6 times a day. The scheduled morning run does not count. Past the cap nothing is sent; the next morning's run picks it up.

The count is kept by the script, not by the agent's prompt. Alerts must therefore pass through the same counting point instead of calling the autopilot's webhook directly.

### R5. Direct edits

Patrol may change a local-layer file without asking first, when all of these hold:

- The file lives in the Git host and has version history. In practice this means each project's `AGENTS.md`.
- The change is one commit of its own, so it can be reverted alone.
- The change is recorded (R8).
- The change is not on the rejected-edits list (R9) and not in a proposal-only category (R6).

A direct edit the person does not respond to stays in effect. This is not a gate.

### R6. Proposal only

For these, patrol writes a proposal on its ticket and changes nothing until the person agrees:

1. Any rule that loosens or bypasses a gate, such as "small changes need no spec approval".
2. Credentials and permissions.
3. Runtime and model of any agent.
4. Patrol's own prompt, schedule, thresholds and cap.

### R7. Patrol cannot reach code

Patrol needs write access to a repository to commit to its `AGENTS.md`, and that access would also let it push code past the pull request gate. An instruction in the prompt is not enough.

Find what the Git host offers to restrict the patrol account **structurally** to configuration files: branch protection with path rules, a pipeline check that rejects a patrol commit touching any other path, or similar.

- If such a restriction exists and is in place, direct edits are allowed.
- If not, patrol opens a merge request for every change and the person merges it. Report that this is the case.

Patrol never changes application code and never merges.

### R8. Records

- A run that did something opens **one ticket**, assigned to the person, listing everything that run did: direct edits, feedback notes, proposals, bug tickets opened.
- Each entry states the decision, the reason, and the evidence (which ticket, which part of which log). A direct edit also names its commit.
- These tickets live in a project of their own that does **not** use the Delivery workflow, so the Orchestrator does not triage them.
- A run that found nothing opens no ticket. It is visible only in `multica autopilot runs`.

### R9. Rejection

- The person rejects a direct edit by commenting on the ticket with the word for "reject" they agree with you, plus a reason.
- On its next run patrol reverts that commit and reports on the same ticket. The person may also revert it themselves.
- Every rejected edit goes onto a **rejected-edits list** kept in the Git host: what was changed, and why it was rejected. Patrol reads the list at the start of every run and must not make an edit that is on it again.

### R10. Daemon trouble

Patrol itself is started through the daemon, so it cannot report a daemon that is down. The check script covers this:

- When the daemon or a runtime is not healthy, the script does **not** start patrol. It opens a ticket itself with the CLI, assigned to the person, stating what it saw.
- If an open ticket for the same condition exists, it does not open another.

Patrol could not fix these anyway: runtime, model and credentials are proposal-only.

### R11. General-layer problems

- A problem in the general layer becomes a feedback note in the report format of `HANDOFF.md`, with nothing that identifies the environment.
- If it cannot wait, patrol adds a **temporary rule** to the affected project's `AGENTS.md` (a direct edit, under R5) that says which feedback note it stands in for. When the fix arrives through `sync.py`, patrol removes the temporary rule.

### R12. Application problems (phase 2)

- An application problem becomes a ticket in that application's project, with goal, completion criteria, evidence to look at, known facts and constraints filled in, status Todo and no assignee. The Delivery workflow takes it from there as a bug.
- Before opening one, search. If a ticket for the same problem exists, add a comment to it instead.

## Starting values

These numbers have no measurement behind them. Build with them, and propose a change (R6, item 4) when the real numbers say otherwise.

| Value | Start with |
|---|---|
| Scheduled run | 07:30, working days, person's time zone |
| Check script interval | 30 minutes |
| Stalled after | 2 hours without activity |
| Daily cap for script and alerts | 6 |
| Stable after | 10 consecutive working days |
| Rejected direct edits, at most | 2 in 10 |

## Verify before you rely on it

Confirmed from the `--help` output of the Multica CLI v0.13.0:

- `multica autopilot create` takes `--mode create_issue|run_only`, one of `--agent`, `--squad`, `--squad-id`, and `--description`, which is the prompt of every run.
- `multica autopilot trigger-add` takes `--kind schedule` with `--cron` and `--timezone`, or `--kind webhook` with an optional `--event-filters-file`.
- `multica autopilot runs` lists an autopilot's run history.
- `multica issue timeline`, `runs`, `run-messages` and `usage` read run history. `multica daemon logs` reads the daemon log.

Taken from the reference file of v0.14.0 and **not** exercised on v0.13.0. Check each before building on it:

- A trigger that fires while a run of the same autopilot is in flight is skipped, not queued.
- An autopilot created by an agent is recorded as belonging to the person who asked for it, and that person needs write access.
- A run that did not start reports `skipped` with a reason (runtime offline, quota exhausted, duplicate in flight).

## Find out and report

The author does not know these. Answer each before building the part that depends on it.

- What can run the check script every 30 minutes on the machine: systemd timer, cron, a pipeline schedule, something else.
- What the Git host offers for R7, and whether the person can turn it on.
- How the autopilot's webhook is reached from where the check script runs.
- How application logs are read: files, a query interface, an MCP server. Needed for phase 2 only.
- How applications raise alerts, and whether an alert can be sent to a script.

## Steps

1. **Answer "Find out and report"** as far as phase 1 needs, and run the three checks under "Verify before you rely on it".
2. **Agree the details with the person**: the word for rejection (R9), the project that holds patrol's tickets (R8), the patrol agent's runtime and model (R1).
3. **Set up R7** or establish that it cannot be done.
4. **Write the patrol agent's instructions** from R5 to R9 and R11. Create the agent and the project for its tickets.
5. **Create the autopilot** and its schedule trigger. Leave it paused until step 7.
6. **Write the check script** (R3, R4, R10) and add the webhook trigger.
7. **Run the seven scenarios** below, one at a time.
8. **Activate** the schedule and the check script, and keep the statistics listed under "When it is stable".

Do not start phase 2 until the person says so.

## Acceptance scenarios

Stage each one on purpose. For each, keep the commands you ran and their output. Judge only what can be seen from outside: tickets and their content, commits, `multica autopilot runs`, the rejected-edits list. Do not judge the wording of the prompt or the inside of the script.

1. **Stalled ticket.** Leave a ticket with no next owner. Within 30 minutes of it passing the stalled threshold the script starts patrol, and patrol's ticket names that ticket and where it stopped.
2. **Missing instruction.** Remove the proof command from a project's `AGENTS.md` so that an agent run fails. Patrol restores it in one commit and records it.
3. **Rejection.** Reject that edit on the ticket. The commit is reverted and the edit appears on the rejected-edits list. Stage scenario 2 again: patrol does not make the edit a second time.
4. **Gate.** Stage a situation where the obvious fix is to loosen a gate. Patrol writes a proposal and makes no commit.
5. **Quiet day.** With nothing wrong, a scheduled run opens no ticket and appears in `multica autopilot runs`.
6. **Cap.** Cause a seventh trigger from the script in one day. It is not sent.
7. **Daemon down.** Stop the daemon. The script opens a ticket itself and does not start patrol.

Budget: about 8 to 10 patrol runs, each a single agent run. Run one scenario, look at the usage, then run the next.

## Phase 2

Application logs and alerts: R12, the third row of the table in R2, and the alert path through the counting point in R4. Its acceptance scenarios will be written once you have reported how application logs are read.

## When it is stable

Patrol is ready to be carried out when, over 10 consecutive working days:

- it ran every day,
- no change touched a proposal-only category (R6) without the person's agreement,
- at most 2 in 10 direct edits were rejected.

## What to send back

Everything below with nothing that identifies the environment: no hostnames, URLs, project names, system names or people. The person reads it before carrying it out.

- The answers to "Find out and report" and the results of the three checks, as types only ("a pipeline check on the default branch", not its name).
- The result of each acceptance scenario: passed or not, and what you had to change to make it pass.
- When stable: the patrol agent's instructions, the autopilot's settings and triggers, the check script, and the statistics for the period: number of runs per trigger, number of direct edits, feedback notes, proposals and bug tickets, number of rejections, and every starting value you proposed to change with the reason.
