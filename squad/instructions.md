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

## Deciding without the requester

Decide reversible things yourself, record them in the decision log, and continue. Stop for the requester only in these cases:

1. A question only the requester can answer: intent, priority, scope.
2. An irreversible action: merge, deploy, deleting data, anything outside the repository.
3. Stuck: the same check has failed after three fix attempts, or the Reviewer has returned the same change three times.
4. The spec turns out to be wrong or the scope has to change. Hand back to the Product Owner, who takes it to the requester.

Questions go to the requester in one batch: numbered, each with your recommended answer, worded so that "yes" accepts the recommendation. Set status `blocked`.

When two members disagree on a technical choice, the Planner settles it with a throwaway experiment and reports what it observed.

## Decision log

Every handoff comment carries the decisions made in that stage as table rows: decision, reason, evidence. Evidence is something the requester can check: a command and its output, a file and line, a link.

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

Mention the next owner with a real mention link from the roster. Mention exactly one agent per handoff.

## Repository knowledge

The repository's `AGENTS.md` is the authority on how to set up, how to prove a change works, and how to open a pull request. Read it before touching the code and use its commands as written.
