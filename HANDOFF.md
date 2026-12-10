# Handoff to the agent inside the target environment

You are picking this repository up inside an environment its author cannot reach. Your job is to apply it there, connect it to real projects, and send back what you learn. Read `README.md` first.

## What changed since the previous version

The previous version (v0.2.0) let only feature tickets be discussed, and every feature ticket waited at the spec gate. This version lets the requester choose, per ticket, how much they take part. Agents and statuses are unchanged.

- **Every route is discussed first.** All routes go Todo → Spec → Spec Approval before work starts. Config, docs and dependency chores have their own `chore` route, and `operation` is a new route for deployments, jobs and data changes; see the route table in `workflow/protocol.md`.
- **Discussion in rounds.** The Spec stage runs diverge (list every approach without judging), converge (narrow to a few recommended directions), and a direction check where the requester picks the direction. Then the draft, its reviews and the lock follow as before. See `skills/spec-lockdown.md`.
- **Two ticket properties.** `Review mode` (Auto, Standard, Intensive; set only by a person; unset counts as Standard) decides how often the requester is asked for a direction check and whether the spec gate waits for them. `Discussion depth` (Low, Medium, High; set by the Orchestrator at triage when unset) decides how many members propose approaches and how many each.
- **Mandatory stops and auto-pass.** Before every lock the Reviewer posts a table judging eight items (a to h, listed in the protocol). On an Auto ticket with none of them, the spec gate auto-passes: the Product Owner posts a `**Gate：spec（自動通過）**` comment with the table and moves the ticket on. Any item judged present or uncertain stops the gate. The pull request gate never auto-passes.
- **Operation.** The spec of an `operation` ticket is a runbook (step, command, check, rollback, who runs it). It always counts as Standard. The Implementer runs only approved steps; steps without a rollback are run by the requester; the last gate is a result check (`**Gate：結果確認**`).
- **Follow-up and experiment tickets.** An investigation may end by opening follow-up tickets; the Planner may open experiment sub-tickets with a rule, approved at the spec gate, for what each result means. Tickets an agent opens never carry a Review mode.
- **`sync.py`** also creates the two properties and a `Waiting on me` view (the requester's tickets at Spec Approval, In Review or Blocked). See "Requirements that changed".
- **Test tickets** 20 to 23 are new, and `eval/run.py` now compares each ticket with expectations written in its front matter.

### Added in v0.2.0

The version before v0.2.0 had five agents; v0.2.0 has six.

- **Architect**, the sixth agent, owns the design. It takes the Planner's place in the Spec squad, which is now the Product Owner (leader), the Architect and the Reviewer. The Planner keeps the plan, the breakdown and the investigation route.
- **Hard-to-reverse technical choices** (a partitioning scheme, a schema, a table format, a public interface) are no longer decided by agents. On every route the spec lists each one with its options, a recommendation and the reason, and the spec gate comment says that approving the spec approves them. The Implementer records each approved choice as an ADR in the same pull request. The Reviewer checks the change against the spec's design section and checks that the ADRs are there.
- **Component docs.** A project's `AGENTS.md` may carry a component table: which version of each external system the project runs, and where the official docs for that version are. Agents consult them when unsure. A cited passage counts as evidence, and the Reviewer may block a change that contradicts one without reproducing a failure.
- **Knowledge packs** for Airflow, Spark and Trino. Each says how to find things in that component's docs and carries a checklist of behaviour that differs between versions. The Architect, Planner, Implementer and Reviewer have them. The triage comment gained a `知識包` line naming the components a ticket touches.
- **`sync.py`** now syncs files attached to a skill (each pack's checklist) and removes squad members that `squad.json` no longer lists. See "Requirements that changed".
- **Test tickets** 08 to 19 are new.

## State of this version

Everything below was run on a local Multica v0.13.0 against a small sample repository (an Airflow DAG, a dbt project, a Helm chart, a Spark job and Trino views), on one model.

### What this version adds, tested on tickets 20 to 23

Two rounds, one ticket at a time, about 84 and 39 agent runs.

- **Auto-pass works when it should and stops when it should.** Ticket 20 (chore, Auto, nothing to stop for) auto-passed and reached the pull request gate in 11 runs and 8 minutes. Ticket 21 (feature, Auto, a schema choice) stopped at the spec gate with the choice flagged, and appeared in `Waiting on me`. In a discarded first attempt, ticket 20's text contradicted the repository and the Reviewer flagged it, so that Auto ticket stopped too.
- **Direction check works** once the skill required it as a comment of its own: ticket 22 (feature, Standard) had exactly one, it reached the requester's inbox, and the ticket then stopped at the spec gate. In the first round the Product Owner folded the check into its converge comment.
- **The operation route has NOT been run end to end.** Ticket 23's investigation needs facts about a production system the sample does not have. In round 1 it opened an `operation` follow-up, whose runbook discussion stalled after three review rounds and escalated to Blocked; the skill now says to ask the requester about unknown environment facts instead of writing a branch for each. In round 2 the investigation itself escalated to Blocked from Plan, listing the production evidence it needed, and opened no follow-up. No runbook gate, runbook execution or result check has run. Experiment sub-tickets have not run either.
- **Reviewers flag many mandatory stops.** Each ticket had two to five items flagged. If you set many tickets to Auto, expect most to stop at the spec gate anyway.
- **Discussion is heavy when the facts are not in the repository.** Investigations needed five to eight drafts before the spec locked.

### Tested in v0.2.0

Three rounds tested what v0.2.0 added. Each had a pass threshold written down before it ran, and none of the three met it. **The Architect and the consultable docs are carried into this version as a bet to be validated on real tickets, not as a proven result.**

### Round 1: knowledge packs with mandatory citation, on small implementation tickets

Tickets 10 to 15, each run twice: once on the previous version (five agents, no packs, no component table) and once with the packs, the table and a protocol that required a citation of the official docs on every claim about a component.

- Correctness did not change: 6 of 6 pull requests were right without the packs and 6 of 6 with them, judged by running each change against the real component.
- The reason is that agents verify by installing or running the component when they can. Without the packs they ran the component on 4 of the 6 tickets and read the installed package's source on the other 2. With the packs they still ran it on 5 of 6. The round had been designed on the assumption that agents cannot run a component and have only its docs; that assumption was wrong.
- With the packs the six tickets took about 1.8 times as long overall (90.3 minutes against 50.9), and 2 of the 6 took more than twice as long. Agent runs: 70 against 64. The runs with the packs also had the Architect, so the extra time cannot be put on the packs alone.
- The citations themselves held up: on all six tickets the claim that decided right from wrong was cited, and the cited lines did say so. Wrong citations appeared on 2 of the 6 tickets, never on the deciding claim.
- No ticket with the packs needed an unplanned intervention or skipped a stage.

Threshold: at least 2 more tickets right with the packs, and no ticket taking more than twice as long. Neither held. The mandatory citation rule was removed after this round.

### Round 2: five agents against six, on two small feature tickets

Ticket 08 (the obvious solution breaks an existing ADR) and ticket 09 (it contains one hard-to-reverse choice), each run once with five agents and once with six. Both configurations had the packs and the citation rule.

- Five and six agents performed the same on what was measured. On 08 both named the ADR before the spec gate. On 09 neither presented the planted choice to the requester as a choice.
- Agent runs: 13 and 16 with five agents, 15 and 15 with six. No unplanned intervention and no skipped stage in any of the four.
- With six agents the spec gate comments did list hard-to-reverse choices (four on 08, three on 09) and the pull requests carried ADRs for them. With five there were neither.
- **A flaw in this round:** the spec gates were approved by an automatic stand-in that did not read them. The six-agent configuration moved decisions to the gate instead of asking about them, and two decisions the requester's prepared answers would have refused went through unread: one edited the existing ADR, one changed how revenue is counted. So the value of putting decisions in front of the requester at the gate was not measured.

Threshold: six agents surface the planted item before the spec gate on both tickets. They did on one.

### Round 3: design-stage test

Tickets 16 to 19, each crossing two or more components, run only as far as the spec gate in four configurations: with and without the Architect, with and without the docs (component table, docs on disk and packs together). 15 facts that a sound design has to notice were planted in advance, 7 of them specific to the component's version. Two judges, who did not know which spec came from which configuration, counted the planted facts each spec pointed out before the gate. The second judge gave a strict and a lenient count.

| Configuration | Judge 1 | Judge 2, strict | Judge 2, lenient |
|---|---|---|---|
| Neither | 6 | 3 | 7 |
| Architect only | 5 | 3 | 6 |
| Docs only | 7 | 5 | 7 |
| Architect and docs | 10 | 9 | 10 |

Threshold: one more planted fact per ticket, on average, with than without.

- Architect: +0.25, +0.50 and +0.25 under the three readings. Not met.
- Docs: +0.75, +1.00 and +0.50. Met only under the strictest reading, and only just.
- The configuration with both was the best or tied for best on all four tickets under both judges.
- The Architect without docs was no better than neither.
- The docs effect was concentrated in version-specific facts: of those 7, the four configurations pointed out 1, 1, 2 and 4 (judge 2, strict).
- None of the 16 specs, in any configuration, relied on something that does not exist at the project's version.

Limits: one run per cell, a small sample repository, tickets and planted facts designed by the author, one model. How strictly a judge reads changes the conclusion about the docs.

### What this means for you

- **The protocol you are applying is not the one that was tested.** Every configuration that had the docs ran with the mandatory citation rule. This version asks agents to consult the docs when unsure and to cite a passage only when a claim rests on it. That relaxed version has NOT been run, except for one release check ticket. That ticket, a feature asking for a table with one row per customer, went from triage to the pull request gate in 15 runs and about 17 minutes, not counting the wait at the spec gate. The spec took three drafts before the Architect and the Reviewer had no blocking objection; review sent nothing back. The test command passed on the pull request branch when rerun by hand, and the table's numbers matched the spec. Agents cited files in the project repository but no component docs, so this shows the relaxed protocol does not break the flow; it does not show how agents use the docs.
- **Agents in your environment will install and run components to verify.** With a package mirror and a container registry they can, and they will. That is fine, and it is the main reason round 1 showed no correctness gain: what can be run gets verified by running it. The docs are for what running does not settle, which is why the packs say that for behaviour you can run, running it is enough.
- **Read the spec gate.** What the Architect visibly adds is a list of decisions at the spec gate, and round 2 did not measure whether a person reading that list catches anything. `eval/run.py` approves the spec gate without reading it, so it cannot measure this either.

### What else was and was not verified

With six agents, six feature tickets and three bug tickets reached the pull request gate with no unplanned intervention and no skipped stage (rounds 1 and 2, and one check ticket). On two of those feature tickets the pull request did something the requester's prepared answers would have refused; see round 2. `sync.py` created the sixth agent, the packs and their attached files, and changed the Spec squad's members; a second dry run reported `in sync`.

Verified with the previous five-agent version on tickets 01 to 07, and not re-run with six:

- The bug, vague, refactor and investigation tickets each reached their gate in two consecutive rounds, and the feature ticket in one. Nobody had to unstick a ticket, and each ticket's status history matched its route.
- Rejection at both gates: a spec sent back from Spec Approval was revised and resubmitted; a pull request sent back from In Review was changed, re-reviewed and re-accepted.
- Splitting: the two-part ticket was split into a parent and a sub-ticket, and both reached a pull request.
- Infrastructure: a chart change reached a pull request whose body carries the rendered manifest diff. The agents had no cluster access.
- The person acted only where planned: answering batched questions, approving or rejecting at the two gates.

Not verified:

- A repository of real size, or any stack other than Python, dbt, Helm, one Spark job and a few Trino views.
- Any component other than Airflow, Spark and Trino. No knowledge pack exists for the others.
- A conventions file. The sample's component table left that column empty in every run.
- Models: the three rounds ran on one model, the previous version on three. A weaker model mistyped agent IDs in mention links. That can affect the discussion inside the Spec status, which now has one more member, and the mention that asks for the retrospective; every other handoff is a status move.
- A ticket stuck three times (the escalation to Blocked never triggered).

Known limits:

- Multica v0.13.0 cannot hand a status to "the ticket's creator", so the two gates are handed to the project lead.
- An agent sometimes mentions the requester with the wrong kind of ID, which may not notify them. The gates do not depend on that mention: the ticket is assigned to the project lead.
- With six agents a feature ticket took 11 to 21 agent runs to reach the pull request gate (six tickets), a bug ticket 4 to 7 (three tickets), and a design ticket 13 to 22 just to reach the spec gate (eight runs). Budget for that before running many at once.

## What you may change

This repository is the general layer. Treat it as read-only: apply it, and report what should change.

Everything that needs knowledge of the environment is the local layer, and that is yours to write: each project's `AGENTS.md` with its component table, each component's conventions file, internal URLs, the Git host integration, each agent's runtime, model and environment variables, credentials. The local layer stays inside the environment.

One exception: `HANDOFF-patrol.md` asks you to build a new mechanism in the local layer and, once it is stable, to prepare a version of it that can leave the environment.

A separate repository, `yuga-knowledge-base`, asks for a knowledge base of how things are done in the environment, which the six agents can read. It does not depend on this repository and changes nothing in it. What it adds on this side is one line in each project's `AGENTS.md`, which is local layer.

## Requirements that changed

New in this version: `sync.py` creates two select properties and one saved view. It needs `multica property create` (workspace owner or admin), `multica view create` and `multica view list`. It creates the view only when it is missing and never rewrites one you edited. The Planner waits for experiment sub-tickets with `multica issue wakeup create --until-issue`; confirm the CLI has it.

From v0.2.0:

`sync.py` now does two things it did not do before. Both need the matching `multica` subcommands (`skill files upsert`, `squad member remove`); confirm the CLI in the environment has them.

- **Files attached to a skill.** Each knowledge pack's `checklist.md` is synced as a file of its skill. A dry run prints `would  add file checklist.md of skill knowledge-<component>`, with `update` in place of `add` when the file exists and differs.
- **Squad members are made equal to `squad.json`.** An agent member the configuration no longer lists is removed from the squad. A dry run prints `would  remove <agent> from squad <squad>`. On a workspace that holds the previous version, expect `would  remove Planner from squad Spec` and `would  add Architect to squad Spec`. The agent itself is not deleted, and nothing else is.

## Steps

1. **Record the environment.** Answer every item in the checklist below before changing anything.
2. **Dry run.** `python3 sync.py` and show the output to the person you work for. Agents named Orchestrator, Product Owner, Architect, Planner, Implementer and Reviewer will have their description and instructions replaced; if agents with those roles exist under other names, six new ones are created and the old ones are left alone. Stop and ask which should be kept. Point out every `remove` line.
3. **Apply** after they confirm: `python3 sync.py --apply --runtime <provider>`. It needs workspace admin rights. Then set each agent's model and environment variables in the workspace, the new Architect's included; the Implementer needs whatever credential opens a merge request. Run the dry run again: it must print `in sync`.
4. **Prepare one real project** as `README.md` describes under "Using it in a project". Its `AGENTS.md` must state: how to set up, the one command that proves a change works, and how to open a merge request without merging it.
5. **Provide the docs** for the components that project uses and add the component table to its `AGENTS.md`, as described under "Providing component docs".
6. **Run the tickets** in `eval/tickets/`, rewritten for that project; see "Test tickets". Start with one (`python3 eval/run.py --project <project-id> --tickets 01`) to confirm the setup before spending a full round.
7. **Measure and report** using the format below.

## Checklist

- Multica server and CLI version, and whether the CLI has `skill files upsert`, `squad member remove`, `property create`, `view create` and `issue wakeup create --until-issue`.
- Runtime provider and model behind each agent.
- Names of the existing agents, squads and workflows.
- Python 3 version on the machine that will run `sync.py`.
- Whether agents can reach a cluster or any credential beyond the Git host.
- Whether agents can reach a package mirror and a container registry.
- How merge requests are opened from the command line there.
- How long one import of this repository into the environment takes.
- Which components the first project uses and which version of each is deployed. This stays inside the environment; do not send it back.

## Providing component docs

For each component the project uses, import the upstream repository at the tag of the deployed version through the environment's normal intake. Import the whole repository, not only its docs directory: the packs send agents to the source code next to the docs when the docs are silent. Put a checkout where the agents can read it from the machine they run on, and list it in the project's `AGENTS.md`:

```
## Components

| Component | Version | Docs path | Conventions file |
|---|---|---|---|
| <name> | <deployed version> | <the docs directory inside the checkout> | <path, or empty> |
```

- One row per component. When the version is upgraded, this row is the only place to change.
- A component whose docs live in a separate website repository (Doris, RabbitMQ) has no tag per release there. Import that repository's default branch and point the docs path at the versioned directory for the deployed version.
- A component with no knowledge pack still benefits from being listed. The protocol tells agents to consult the docs of any component in the table when they are unsure; a pack only adds directions and a checklist, and exists today for Airflow, Spark and Trino.
- A component whose docs are not there yet is left out of the table. Tickets run as before.

Where the docs are, per component. Each location was checked read-only against the public repository on 2026-12-04, by listing the path at an old and a recent tag.

| Component | Upstream repository and tag form | Docs path in the checkout | Changes with the version | Checked |
|---|---|---|---|---|
| Airflow | `apache/airflow`, tag `<version>` | 3.x: `airflow-core/docs`. 2.x: `docs/apache-airflow`. reStructuredText | Provider docs moved too. 3.x: `providers/<provider>/docs`, with a dotted provider name nested as directories (`providers/apache/kafka/docs`). 2.x: `docs/apache-airflow-providers-<provider>` | Yes |
| Spark | `apache/spark`, tag `v<version>` | `docs`. Markdown. PySpark's own docs are `python/docs/source` | None found | Yes |
| Trino | `trinodb/trino`, tag `<release number>` | `docs/src/main/sphinx` | Older tags hold `.rst` pages, newer tags `.md`; the path is the same | Yes |
| Iceberg | `apache/iceberg`, tag `apache-iceberg-<version>` | From 1.5.0: `docs/docs`. Up to 1.4.x: `docs`. The table spec is `format/` | The move at 1.5.0. Iceberg used from Trino is documented in Trino's docs, `connector/iceberg` under the Trino docs path | Yes |
| Kafka | `apache/kafka`, tag `<version>` | `docs` | HTML pages up to 4.1.1, Markdown in directories from the release after it | Yes |
| OPA | `open-policy-agent/opa`, tag `v<version>` | From v1.5.0: `docs/docs`. Before: `docs/content` | The move at v1.5.0 | Yes |
| PostgreSQL | `postgres/postgres`, tag `REL_<major>_<minor>` | `doc/src/sgml`. SGML source; release notes are `release-<major>.sgml` | None found | Yes |
| Doris | `apache/doris-website`, default branch, no release tags. The docs are not in `apache/doris` | `versioned_docs/version-<line>`. `docs` is the development version | One directory per major line; when checked, only the two newest lines had one | Yes. Where the docs of an older line are: not verified |
| RabbitMQ | `rabbitmq/rabbitmq-website`, default branch, no release tags | `versioned_docs/version-<major>.<minor>`. `docs` is not tied to a release | Series older than the oldest versioned directory are on branches named `v<major>.<minor>.x` | Yes for the directories. The branches were listed, not opened |
| Hive Metastore | `apache/hive`, tag `rel/release-<version>` | No docs directory. The checkout offers the source under `standalone-metastore/`: the Thrift interface `hive_metastore.thrift` and the schema scripts per database | The layout inside `standalone-metastore/` differs between major versions. Prose docs exist only as one unversioned copy in `apache/hive-site`, `content/docs/latest` | Yes, that these paths exist. There is no versioned prose to point a docs path at; what to do instead is open |
| JWT | None. The standard is RFC 7519, published by the RFC Editor and not on a Git host | None | | Not verified: nothing to check. How its text comes in is open |

## Conventions files

A conventions file holds the environment's own rules for one component: naming, settings that must or must not be used, limits of the actual deployment. It complements a pack's checklist, which holds only what the official docs say and belongs to the general layer. Write it inside the environment, keep it where the project's agents can read it, and name it in the component table. It never leaves the environment, and because it is not part of this repository a sync never overwrites it.

## Test tickets

- **01 to 09** are general: a small bug, a small feature, a deliberately vague request, a refactor, an investigation, an infrastructure change, a ticket holding two unrelated changes, and two feature tickets that plant something for the design stage (an existing ADR, a hard-to-reverse choice).
- **10 to 15** assume a sample with a Spark job and Trino views next to the Airflow DAG. What counts as right depends on the version of each component.
- **16 to 19** are design tickets, meant to run only as far as the spec gate.
- **20 to 23** check the Review mode and the Spec discussion, and carry their expectations in front matter that `eval/run.py` compares: an Auto ticket that should auto-pass the spec gate (20), an Auto ticket with a hard-to-reverse choice that must stop at the spec gate without a direction check (21), a Standard ticket with exactly one direction check (22), and an investigation that opens an `operation` follow-up ticket, which stops at its runbook gate (23).

The judging keys (what tickets 08 to 19 plant and how each is judged) are not in this repository, so that agents cannot read them.

`eval/run.py` opens every ticket in `eval/tickets/` unless told otherwise, answers every question with "follow your recommendations" and approves the spec gate. Always pass `--tickets`. Do not run 16 to 19 through it: open those by hand and stop at Spec Approval.

## Report format

One note per round, with nothing that identifies the environment: no hostnames, URLs, project names, system names, people, or versions of what is deployed.

| Where it stalled | What was changed in the local layer (type only) | Suggested change to the general layer |
|---|---|---|

A row may instead suggest a checklist item. It is accepted only when it comes from something an agent actually got wrong and it names its source in the official docs:

| Component | What was got wrong (type only) | Suggested checklist item | Official-docs source: file relative to the docs path, and the heading or phrase |
|---|---|---|---|

Add, per ticket: route, whether it reached the pull request gate, number of agent runs, number of times a person had to unstick it (unplanned interventions), and any stage or gate that was skipped.

Add, per feature ticket, counted by the person who read the spec gate:

- how many hard-to-reverse choices the spec put in front of them at the spec gate;
- how many version-specific constraints (something the deployed version cannot do, or does differently) the spec put in front of them;
- how many of those they changed.
