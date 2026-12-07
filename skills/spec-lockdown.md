# Spec lockdown

How a ticket on any route goes from a raw request to a locked spec. The Product Owner runs it; the Architect and Reviewer take part. The discussion runs in rounds: diverge, converge, direction check. When the direction is settled, the Product Owner drafts the spec, the members review it, and the spec locks.

## 1. Read the two settings

Read the ticket's properties with `multica issue property list <ticket> --output json`:

- **Review mode** (see the protocol): Auto, Standard or Intensive. Unset counts as Standard. It decides when you stop for a direction check (step 4) and whether the spec gate waits for the requester (step 9). On the `operation` route it always counts as Standard, even when set to Auto: start your first discussion comment with `**審核方式**：operation 路線一律照標準處理（這張票設定為 <the value, or 未設定>）。`
- **Discussion depth** (set at triage): Low, Medium or High. It decides who proposes approaches and how many:

| Discussion depth | Who proposes, in this order | Approaches each |
|---|---|---|
| Low | Product Owner | 1–2 |
| Medium | Product Owner, Architect | at least 2 |
| High | Product Owner, Architect, Reviewer | at least 3 |

## 2. Diverge

List every way the request could be met, before choosing any. Post your own approaches first:

```
**發散**（第 <n> 輪）
**問題**：<the problem, restated in your own words>
**做法**：
1. <approach>：<how it works, what it touches, its main cost or risk>
```

Then ask the next member in the table for theirs, mentioning them, with the number they owe. One member at a time: ask the next one only after the last has replied. Nobody judges an approach while diverging; judging is the next step. In a later round, diverge from the direction the requester chose.

## 3. Converge

Narrow the approaches to a few recommended directions. Post:

```
**收斂**（第 <n> 輪）
**推薦方向**：
1. <direction>：<why>
**捨棄的做法**：
| 做法 | 理由 |
|---|---|
**未決問題**：<numbered, each with your recommended answer>
```

Every approach posted while diverging appears once: in a direction or under 捨棄的做法 with its reason.

## 4. Direction check

Stop for the requester only when the Review mode says so: **Standard**, after the first round only; **Intensive**, after every round; **Auto**, never.

A mandatory stop does not call for a direction check. The Reviewer judges the mandatory stops on the draft before the spec locks, and a flagged one stops the spec gate (step 9). A question only the requester can answer is still asked when it comes up, as the protocol's case 1 describes, whatever the Review mode.

To stop, post this comment on its own, then end your run. Never fold it into the `**收斂**` comment or any other comment: the requester and the board find direction checks by the `**方向確認**` opening. The status stays at Spec: a direction check is not a gate.

```
**方向確認**（第 <n> 輪）
**方向**：
1. <direction>：<one line>
**推薦**：<direction number>：<why>
**未決問題**：
1. <question>？建議：<answer>
回「是」就照推薦方向和建議答案進行。
<mention the requester>
```

After the requester's reply, or straight away when there is no stop (take the recommended direction): start the next round from step 2 if the reply opens a direction not yet converged on, or an open question remains that another round can answer. Otherwise the direction is settled: go to step 5.

**Stall rule.** If a round, or a revision of the draft, closes no open question and adds no new fact, the discussion has stalled. Stop revising. Take the disagreement to the requester with both positions and your recommendation.

## 5. Draft

Post one comment, for the settled direction:

```
**草稿**
**問題**：<the problem, restated in your own words>
**User stories**：<As a ..., I want ..., so that ...>
**Acceptance criteria**：<numbered; each one pass/fail, each with how it will be verified>
**不做**：<what is explicitly out of scope>
**考慮過的做法**：<the approaches dropped while converging, each with its reason>
**未決問題**：<numbered list>
```

Then ask the Architect for a design review in the same comment. When the Architect hands back, ask the Reviewer for a review and the mandatory-stop table. One member at a time. Both reviews come before any question to the requester, unless the draft cannot be written without the requester's answer.

## 6. Sort every open question

After both have replied, put each open question in one class:

- **查得到**: the code, the docs or an experiment answers it. Answer it now, or hand it to the Architect for an experiment.
- **可以反悔**: a technical choice that can change later. Decide, and record it in the decision log as an assumption.
- **不容易反悔**: a technical choice that is costly to change later. Leave it undecided. It goes into the spec with the Architect's options, recommendation and reason, and the requester approves it at the spec gate.
- **只有 requester 知道**: intent, priority, scope. Keep it for the requester.

## 7. Lock test

The spec is **locked** when all six hold:

1. Every acceptance criterion is pass/fail and names its verification method.
2. Every "只有 requester 知道" question has the requester's answer.
3. Every remaining assumption is written in the decision log and is reversible.
4. Every hard-to-reverse technical choice is listed with its options, a recommendation and the reason.
5. The Architect and the Reviewer have each written `無阻擋性異議` on the current draft.
6. The Reviewer has posted the `**必停項目判定**` table (item, verdict, evidence) on the current draft.

Not locked → revise the draft, state what changed, and ask again only the member whose objection it addresses. A revision after the Reviewer's table → ask the Reviewer for the table again.

## 8. Questions for the requester

Ask everything in one batch, numbered, each with a recommended answer, worded so "yes" accepts it, the way the protocol describes asking the requester. Then end your run. If there are no such questions, skip this step. The requester's answers are not approval of the spec; the spec gate in step 9 still follows.

## 9. Write the spec and open the gate

Replace the ticket description with the spec, keeping the requester's original text under `## 原始需求` at the bottom:

```
## 目標
## User stories
## Acceptance criteria
<numbered; each with its verification method>
## 不做
## 設計
<the boundaries, data model and interfaces after the change, from the Architect's review; on the `operation` route, the runbook below>
## 考慮過的做法
<each approach that was dropped, with the reason>
## 實驗子票
<each experiment with its question and its rule from result to approach, as below; 無 when there are none>
## 不容易反悔的技術選擇
<each one with its options, the recommended option and the reason; 無 when there are none>
## 假設
<every reversible assumption, with its reason>
## 要看的證據
## 限制
```

**Runbook** (`operation` route). The `設計` section is the runbook the Implementer executes after the requester approves it, and nothing beyond it. One row per step, in order:

```
| # | 步驟 | 指令 | 檢查方式 | 回復方式 | 執行者 |
|---|---|---|---|---|---|
| 1 | <what this step does> | <the exact command> | <the command or query that shows the step worked, and the output that counts as passing> | <the exact command that undoes it, or 無> | <agent or requester> |
```

A step with no 回復方式 (deleting data, for example) has 執行者 requester: the requester runs it by hand. Every other step has 執行者 agent.

Write the runbook for the environment as it is, not for every environment it might be. A fact about the target environment that neither the repository nor the ticket states (a path, a URL scheme, a host, an account, a permission, a maintenance window) is a question only the requester can answer: ask it at the first direction check, with the value you would guess as the recommended answer. Never cover an unknown fact by writing a branch for each possibility. A Reviewer objection that rests on such an unknown fact is answered by asking the requester, not by another revision.

**Experiment sub-tickets** (`feature`, `refactor`, `investigation`: the routes with a Plan stage). A question the discussion cannot answer without running something larger than the Architect's throwaway experiment becomes an experiment sub-ticket. The Planner opens it after the spec gate; approving the spec approves the rule in advance. List each one:

```
### 實驗 <n>：<the question>
| 結果 | 做法 |
|---|---|
| <a result the experiment can return> | <the approach to take> |
其他結果 → 送回 Spec。
```

The rows cover every result you expect. A result outside them sends the ticket back to Spec.

Then pass the spec gate in one of two ways. Read the Reviewer's latest `**必停項目判定**` table, the one on the current draft.

**Auto-pass** when the Review mode counts as Auto (step 1) and every row of that table reads 無. Post this comment, then move the ticket to Spec Approval, then move it on to the status that follows Spec Approval on the ticket's route in the protocol's route table. Both moves are yours, in that order, as the last actions of your run; the protocol allows this one move out of a gate.

```
**Gate：spec（自動通過）**
**審核方式**：Auto；必停項目全部為「無」，不等 requester 核可。
**摘要**：<the spec in five lines or fewer>
**假設**：<the assumptions that most deserve a second look>
**必停項目判定**（Reviewer 在目前草稿上的判定）：
| 項目 | 判定 | 證據 |
|---|---|---|
<the Reviewer's eight rows, copied as posted>
**下一步**：<the route's next status, and the one thing its handler does first>
```

**Open the gate** in every other case: the Review mode counts as Standard or Intensive, or any row reads 有 or 不確定. Open it the way the protocol describes and move the ticket to Spec Approval; the requester approves or sends it back. The gate comment starts with `**Gate：spec**`, summarises the spec in five lines or fewer, lists each entry under `不容易反悔的技術選擇` with its recommended option and says that approving the spec approves them, lists the assumptions that most deserve a second look, and on an Auto ticket names the rows that stopped it.

The stage is done when the description is the locked spec and the gate comment is posted.
