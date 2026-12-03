# Spec lockdown

How a feature ticket goes from a raw request to a locked spec. The Product Owner runs it; the Planner and Reviewer take part.

## 1. Draft

Post one comment:

```
**草稿**
**問題**：<the problem, restated in your own words>
**User stories**：<As a ..., I want ..., so that ...>
**Acceptance criteria**：<numbered; each one pass/fail, each with how it will be verified>
**不做**：<what is explicitly out of scope>
**未決問題**：<numbered list>
```

Then ask the Planner for a feasibility review in the same comment. When the Planner hands back, ask the Reviewer for a review. One member at a time. Both reviews come before any question to the requester, unless the draft cannot be written without the requester's answer.

## 2. Sort every open question

After both have replied, put each open question in one class:

- **查得到**: the code, the docs or an experiment answers it. Answer it now, or hand it to the Planner for an experiment.
- **可以反悔**: a technical choice that can change later. Decide, and record it in the decision log as an assumption.
- **只有 requester 知道**: intent, priority, scope. Keep it for the requester.

## 3. Lock test

The spec is **locked** when all four hold:

1. Every acceptance criterion is pass/fail and names its verification method.
2. Every "只有 requester 知道" question has the requester's answer.
3. Every remaining assumption is written in the decision log and is reversible.
4. The Planner and the Reviewer have each written `無阻擋性異議` on the current draft.

Not locked → revise the draft, state what changed, and ask again only the member whose objection it addresses.

**Stall rule.** If a round closes no open question and adds no new fact, the discussion has stalled. Stop revising. Take the disagreement to the requester with both positions and your recommendation.

## 4. Questions for the requester

Ask everything in one batch, numbered, each with a recommended answer, worded so "yes" accepts it, the way the protocol describes asking the requester. Then end your run. If there are no such questions, skip this step. The requester's answers are not approval of the spec; the spec gate in step 5 still follows.

## 5. Write the spec and open the gate

Replace the ticket description with the spec, keeping the requester's original text under `## 原始需求` at the bottom:

```
## 目標
## User stories
## Acceptance criteria
<numbered; each with its verification method>
## 不做
## 假設
<every reversible assumption, with its reason>
## 要看的證據
## 限制
```

Then open the spec gate the way the protocol describes. The gate comment starts with `**Gate：spec**`, summarises the spec in five lines or fewer, and lists the assumptions that most deserve a second look.

The stage is done when the description is the locked spec and the gate comment is posted.
