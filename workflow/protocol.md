# Delivery protocol

This project runs on a workflow. **The ticket's status is its stage, and moving the status is the handoff.** Entering a status assigns the ticket to that status's handler and starts their run. Your step instructions name the status to move to for each outcome; move there with `multica issue status <ticket> <status>` as the last action of your run.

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
| `bug` | Existing behaviour is wrong. Also config, docs and dependency chores. | Todo → In Progress → Review → In Review |
| `feature` | New behaviour. | Todo → Spec → Spec Approval → Plan → In Progress → Review → Acceptance → In Review |
| `refactor` | Structure changes, behaviour stays identical. | Todo → Plan → In Progress → Review → In Review |
| `investigation` | A question. No code changes. | Todo → Plan → In Review |

Spec Approval and In Review are gates: they belong to the requester. Agents move tickets into a gate and never out of one. Agents never merge.

A gate comment starts with `**Gate：spec**` or `**Gate：pull request**` and states exactly what the requester is asked to decide. A pull request gate comment ends by mentioning the Orchestrator with `請寫回顧`.

## Ticket fields

Work starts only on a ticket that carries these five fields in its description. The Product Owner fills in whatever is missing.

- **目標**: what is wrong, or what is wanted.
- **完成條件**: checks that pass or fail.
- **要看的證據**: the proof the requester wants to see (command output, a value, a diff).
- **已知事實**: symptoms, reproduction steps, links.
- **限制**: real constraints on the work.

## Deciding without the requester

Decide reversible things yourself, record them in the decision log, and continue. Stop for the requester only in these cases:

1. A question only the requester can answer: intent, priority, scope. Ask in one batch: numbered, each with your recommended answer, worded so that "yes" accepts it. Mention the requester, keep the status, and end your run; the requester's reply starts your next run.
2. An irreversible action: merge, deploy, deleting data, anything outside the repository.
3. Stuck: the same check has failed after three fix attempts, or the same change has been sent back three times. Escalate with what was tried and the evidence.
4. The spec turns out to be wrong or the scope has to change. Send the ticket back to Spec and say why.
5. A technical choice that is hard to reverse, such as a partitioning scheme, a schema, a table format or a public interface. On the `feature` route it goes into the spec with its options, a recommendation and the reason, and the requester approves it at the spec gate. On any other route, ask the requester as in case 1.

When two members disagree on a technical choice, the Architect settles it with a throwaway experiment and reports what it observed.

## Decision log

Every comment that ends a stage carries the decisions made in that stage as table rows: decision, reason, evidence.

**Evidence** is something the requester can check without trusting you: the command you ran together with the output lines that prove the point, a file and line, or a link. A result stated without its command is a claim, not evidence. For a claim about a component's behaviour, the file and line of the official docs for the project's version is evidence too; see Components below.

## Stage comment

Write every comment on the ticket in Traditional Chinese (Taiwan). Code, commit messages and pull requests follow the repository's own language. Post one comment before you move the status:

```
**<stage> 完成**
**完成**：<what this stage produced>
**證據**：<commands run and the lines of output that prove it; pull request link>
**未查證**：<claims about a component for which you found no passage in its official docs, or 無>
**決策紀錄**：
| 決定 | 理由 | 證據 |
|---|---|---|
**下一步**：<the status you are moving to, and the one thing its handler does>
```

## Repository knowledge

The repository's `AGENTS.md` is the authority on how to set up, how to prove a change works, and how to open a pull request. Read it before touching the code and use its commands as written.

## Components

A component is an external system the project depends on, such as a scheduler or a query engine. The repository's `AGENTS.md` may carry a component table: name, version, docs path, conventions file.

- **Cite the docs.** When the table gives a docs path for a component, every claim you make about that component's behaviour carries the file and line of the passage that states it, in the official docs or the source at that path: `<file relative to the docs path>:<line>`. Read the passage there before you write the claim; what you remember may describe another version. This holds for every component in the table, with or without a knowledge pack.
- **A citation is evidence.** A change that contradicts a cited passage is a blocking finding, and it needs no reproduction.
- **未查證.** When you find no passage for a claim, keep the claim, mark it `未查證`, and list it on the `**未查證**` line of your stage comment. The ticket moves on as usual. The Reviewer gathers every 未查證 claim on the ticket into the pull request gate comment. On the `feature` route the Product Owner opens that gate and repeats the Reviewer's list in it.
- **Knowledge packs.** The triage comment's `**知識包**` line names the components this ticket touches; the Planner may add to it in the plan comment. For each component named, follow the `knowledge-<component>` skill when you have one, and read the conventions file when the table names one.
