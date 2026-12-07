# Delivery protocol

This project runs on a workflow. **The ticket's status is its stage, and moving the status is the handoff.** Entering a status assigns the ticket to that status's handler and starts their run. Your step instructions name the status to move to for each outcome; move there with `multica issue status <ticket> <status>` as the last action of your run. Your step instructions are the only authority on where the ticket goes: the workflow's status map may show a `next` status for a step, but that is the board's order, not your route.

Your role instructions use four verbs, and each one is a status move:

- **pass on** — move the ticket to the next status your step names;
- **send back** — move it to the earlier status your step names;
- **open a gate** — post the gate comment, then move it to the gate status your step names;
- **escalate** — move it to Blocked.

In the comment, name the next handler in plain text. The status move is what wakes them, and a mention on top of it starts a second, duplicate run.

Asking another member for input inside your own stage (a draft review, an experiment) is not a handoff: mention them in a comment and keep the status. Only the ticket's assignee moves the status.

**When a member asks you for input, end your reply with a mention of that member.** A reply without the mention wakes nobody and the ticket stalls.

**Check that every mention landed.** Post comments that mention an agent with `--output json` and read `trigger_outcomes`: the agent must show as started or queued. Anything else means nobody was woken; copy the mention link again from `multica agent list --output json` and post a corrected comment.

## Routes

| Route | Use when | Statuses, in order |
|---|---|---|
| `bug` | Existing behaviour is wrong. | Todo → Spec → Spec Approval → In Progress → Review → In Review |
| `chore` | Config, docs and dependency chores. | Todo → Spec → Spec Approval → In Progress → Review → In Review |
| `feature` | New behaviour. | Todo → Spec → Spec Approval → Plan → In Progress → Review → Acceptance → In Review |
| `refactor` | Structure changes, behaviour stays identical. | Todo → Spec → Spec Approval → Plan → In Progress → Review → In Review |
| `investigation` | A question, including an ad hoc question and a diagnosis. No code changes. | Todo → Spec → Spec Approval → Plan → In Review |
| `operation` | An action outside the repository: a deployment, a job run, a data change. | Todo → Spec → Spec Approval → In Progress → In Review |

Every route is discussed in Spec and passes the spec gate.

Spec Approval and In Review are gates: they belong to the requester. Agents move tickets into a gate and never out of one, with one exception: on an **auto-pass** (see Review mode below) the Product Owner moves the ticket into Spec Approval and then out to the route's next status. The pull request gate (In Review) has no exception, whatever the Review mode. Agents never merge.

A gate comment starts with `**Gate：spec**`, `**Gate：pull request**` or, on the `operation` route, `**Gate：結果確認**` (the result confirmation at In Review), and states exactly what the requester is asked to decide. An auto-pass leaves a gate comment too, starting with `**Gate：spec（自動通過）**`, so the requester can later see why the gate did not stop. A pull request gate comment ends by mentioning the Orchestrator with `請寫回顧`.

## Ticket fields

Work starts only on a ticket that carries these five fields in its description. The Product Owner fills in whatever is missing.

- **目標**: what is wrong, or what is wanted.
- **完成條件**: checks that pass or fail.
- **要看的證據**: the proof the requester wants to see (command output, a value, a diff).
- **已知事實**: symptoms, reproduction steps, links.
- **限制**: real constraints on the work.

## Review mode and Discussion depth

Every ticket can carry two properties. Read them with `multica issue property list <ticket> --output json`.

- **Review mode**: how much the requester takes part. **Never set or change the Review mode; only a person sets it.** Unset counts as Standard.
  - **Auto**: no direction check. The spec gate passes on its own (auto-pass) only when the Reviewer judged every mandatory stop 無; otherwise the gate waits for the requester as usual.
  - **Standard**: one direction check, after the first round of the Spec discussion. The spec gate waits for the requester.
  - **Intensive**: a direction check after every round. The spec gate waits for the requester.
- On the `operation` route the Review mode always counts as Standard, even when set to Auto: an action outside the repository never auto-passes its runbook gate.
- **Discussion depth**: how widely the Spec discussion diverges: Low, Medium or High. The Orchestrator sets it at triage when it is unset; the requester may change it.

A **mandatory stop** is an outcome of the discussion that the requester must decide at the spec gate, whatever the Review mode. Only the Reviewer's `**必停項目判定**` table judges them: each item 有, 無 or 不確定 on the draft before the spec locks; 不確定 counts as 有. An item judged 有 stops the spec gate for the requester. A mandatory stop does not call for a direction check. The size of a change is not a mandatory stop.

- a. A hard-to-reverse technical choice: a schema, a public interface, a table format, a partitioning scheme.
- b. A change to an ADR, the GLOSSARY or any rules document.
- c. A question only the requester can answer: intent, priority, scope.
- d. A scope that differs from the original request: something asked for is left out, or something not asked for is added.
- e. A new way to calculate or define a number people already use, such as a metric or a report.
- f. A new external dependency.
- g. Permissions, credentials or security.
- h. An unresolved blocking objection, or the stall rule fired.

## Deciding without the requester

Decide reversible things yourself, record them in the decision log, and continue. Stop for the requester only in these cases:

1. A question only the requester can answer: intent, priority, scope. Ask in one batch: numbered, each with your recommended answer, worded so that "yes" accepts it. Mention the requester, keep the status, and end your run; the requester's reply starts your next run.
2. An irreversible action: merge, deploy, deleting data, anything outside the repository. On an `operation` ticket the requester decides these at the runbook gate: the approved runbook's steps may run, nothing else may.
3. Stuck: the same check has failed after three fix attempts, or the same change has been sent back three times. Escalate with what was tried and the evidence.
4. The spec turns out to be wrong or the scope has to change. Send the ticket back to Spec and say why.
5. A technical choice that is hard to reverse, such as a partitioning scheme, a schema, a table format or a public interface. On the `feature` route it goes into the spec with its options, a recommendation and the reason, and the requester approves it at the spec gate. On any other route, ask the requester as in case 1.
6. A direction check in the Spec discussion, when the Review mode calls for one (see Review mode above). Like case 1, keep the status and end your run.

When two members disagree on a technical choice on the `feature` route, the Architect settles it with a throwaway experiment and reports what it observed. On any other route, ask the requester as in case 1.

## Decision log

Every comment that ends a stage carries the decisions made in that stage as table rows: decision, reason, evidence.

**Evidence** is something the requester can check without trusting you: the command you ran together with the output lines that prove the point, a file and line, or a link. A result stated without its command is a claim, not evidence. For a claim about a component's behaviour, the file and line of the official docs for the project's version is evidence too; see Components below.

## Stage comment

Write every comment on the ticket in Traditional Chinese (Taiwan). Code, commit messages and pull requests follow the repository's own language. Post one comment before you move the status:

```
**<stage> 完成**
**完成**：<what this stage produced>
**證據**：<commands run and the lines of output that prove it; pull request link>
**決策紀錄**：
| 決定 | 理由 | 證據 |
|---|---|---|
**下一步**：<the status you are moving to, and the one thing its handler does>
```

## Repository knowledge

The repository's `AGENTS.md` is the authority on how to set up, how to prove a change works, and how to open a pull request. Read it before touching the code and use its commands as written.

## Components

A component is an external system the project depends on, such as a scheduler or a query engine. The repository's `AGENTS.md` may carry a component table. For each component it gives the version, where the official docs for that version are, and an optional conventions file.

- **Consult them when you are unsure** how the component behaves at this version; what you remember may describe another version. When a claim rests on a passage, cite its file and line: `<file relative to the docs path>:<line>`.
- **A cited passage is evidence.** A change that contradicts a cited passage is a blocking finding, and it needs no reproduction.
- **Knowledge packs.** The triage comment's `**知識包**` line names the components this ticket touches; the Planner may add to it in the plan comment. For each component named, the `knowledge-<component>` skill, when you have one, says how to find a passage in its docs and lists behaviour that differs between versions.
