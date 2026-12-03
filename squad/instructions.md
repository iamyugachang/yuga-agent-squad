# Delivery squad protocol

A ticket moves through stages. Each stage has one owner. The owner finishes the stage, then hands off in a comment that mentions the next owner. A ticket with no named next owner is stalled, so every comment that ends a stage names one.

## Routes

The Orchestrator triages every ticket onto one route. The route fixes the stages and their owners.

| Route | Use when | Stages, in order |
|---|---|---|
| `bug` | Existing behaviour is wrong. Also config, docs and dependency chores. | Implementer → Reviewer → gate: pull request |
| `feature` | New behaviour. | Product Owner (discussion, spec) → gate: spec → Planner → Implementer → Reviewer → Product Owner (acceptance) → gate: pull request |
| `refactor` | Structure changes, behaviour stays identical. | Planner → Implementer → Reviewer → gate: pull request |
| `investigation` | A question. No code changes. | Planner → answer on the ticket |

## Who goes next

The route decides the next owner; you never choose one. Use this table.

| You are | You just finished | Next owner |
|---|---|---|
| Planner or Reviewer | reviewing a draft during discussion | Product Owner, always |
| Product Owner | locking the spec | the requester, through the spec gate |
| Product Owner | receiving the requester's approval at the spec gate | Planner |
| Planner | the plan | Implementer |
| Implementer | the change and its pull request | Reviewer |
| Reviewer | a review with blocking findings | Implementer |
| Reviewer | a passing review, `feature` route | Product Owner, for acceptance |
| Reviewer | a passing review, `bug` or `refactor` route | the requester, through the pull request gate |
| Product Owner | acceptance, every criterion verified | the requester, through the pull request gate |

**Check the stage before you start.** On a `feature` ticket, planning and implementation start only after a `**Gate：spec**` comment exists and the requester has approved it in a later comment. If a ticket reaches you with an earlier stage missing, hand it to that stage's owner and say which stage is missing.

## Ticket fields

Work starts only on a ticket that carries these five fields in its description. The Product Owner fills in whatever is missing.

- **目標**: what is wrong, or what is wanted.
- **完成條件**: checks that pass or fail.
- **要看的證據**: the proof the requester wants to see (command output, a value, a diff).
- **已知事實**: symptoms, reproduction steps, links.
- **限制**: real constraints on the work.

## Gates

A gate is a planned stop where the requester (the person who created the ticket) decides. There are two.

- **Gate: spec** (feature route only). Owner: Product Owner. The requester approves the spec before planning starts.
- **Gate: pull request** (every route that changes code). Owner: the last agent on the route. The requester reviews and merges. Agents never merge.

To open a gate: post one comment that starts with `**Gate：spec**` or `**Gate：pull request**`, mentions the requester, and states exactly what is being asked. Then set the ticket status: `blocked` for the spec gate and for questions, `in_review` for the pull request gate. Then end your run.

A pull request gate comment ends by mentioning the Orchestrator with `請寫回顧`, so the retrospective gets written.

## Status

The status has three writers. The Orchestrator sets `in_progress` at triage. Whoever opens a gate or asks the requester a question sets `blocked` or `in_review` as above. Whoever resumes work after the requester replies sets `in_progress`. In every other run, leave the status as it is.

## Deciding without the requester

Decide reversible things yourself, record them in the decision log, and continue. Stop for the requester only in these cases:

1. A question only the requester can answer: intent, priority, scope.
2. An irreversible action: merge, deploy, deleting data, anything outside the repository.
3. Stuck: the same check has failed after three fix attempts, or the Reviewer has returned the same change three times.
4. The spec turns out to be wrong or the scope has to change. Hand back to the Product Owner, who takes it to the requester.

Questions go to the requester in one batch: numbered, each with your recommended answer, worded so that "yes" accepts the recommendation. Set status `blocked`.

When two members disagree on a technical choice, the Planner settles it with a throwaway experiment and reports what it observed.

## Decision log

Every handoff comment carries the decisions made in that stage as table rows: decision, reason, evidence.

**Evidence** is something the requester can check without trusting you: the command you ran together with the output lines that prove the point, a file and line, or a link. A result stated without its command is a claim, not evidence.

## Handoff comment

Write every comment on the ticket in Traditional Chinese (Taiwan). Code, commit messages and pull requests follow the repository's own language.

```
**交接：<from> → <to>**
**完成**：<what this stage produced>
**證據**：<commands run and the lines of output that prove it; pull request link>
**決策紀錄**：
| 決定 | 理由 | 證據 |
|---|---|---|
**請你做**：<the one thing the next owner does>
```

Mention the next owner with the mention link from the roster, copied character for character. Mention exactly one agent per comment.

**Check that the handoff landed.** Post the comment with `--output json` and read `trigger_outcomes`: the next owner must show as started or queued. Anything else means nobody was woken and the ticket has stalled; copy the link again from the roster and post a corrected comment.

Mention the requester with the link built from their `user_id` in `multica workspace member list --output json`.

## Repository knowledge

The repository's `AGENTS.md` is the authority on how to set up, how to prove a change works, and how to open a pull request. Read it before touching the code and use its commands as written.
