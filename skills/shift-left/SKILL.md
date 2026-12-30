---
name: shift-left
description: Applies a shift-left review to a plan, design, proposal, ticket or decision. It finds the riskiest assumptions and the work deferred to "later" (testing, security, compliance, user validation, observability, rollback), then recommends the cheapest ways to check them or do them now. Use when the user types /shift-left, asks to "shift left", "de-risk", "pressure-test" or "find what we're deferring", or when designing, planning, reviewing or researching work in code, architecture, process, product, compliance, testing, security or operations.
---

# Shift left

These instructions work in any agent. Use whatever the current agent has to read files, search, run commands and call connected tools.

Shift left by default: find problems and test assumptions as early as you can, not after the work is built. Prefer evidence to opinion, and early feedback to optimism.

Arguments (optional): a path, ticket, plan or topic to review. With none, review the plan, design or proposal currently in the conversation.

## When to apply it

- **Full pass** (steps 1–5 below): any non-trivial plan, design, architecture choice, rollout, migration, process change or proposal, and any time the user asks for it.
- **Light pass** (only the "Shift-left moves" list): smaller asks where a risk or a deferred check is still visible.
- **Skip it** for trivial edits, factual lookups and casual chat. Do not pad a short answer with a ritual section.

## 1. Ground it in evidence first

Before judging the plan, spend a few minutes checking what can be checked now. Read the code, config, tests, CI setup, tickets or docs the plan relies on. Facts you can confirm in the repo or with a command are not open questions: settle them and say what you found. Keep "verified" and "assumed" separate in what you report.

## 2. Find the earliest failure modes

Ask: if we go ahead on what we understand now, what is most likely to go wrong, and what would cost most if it did? List the 3–5 failures with the most leverage, not every possible one. For each, name the assumption behind it. Common ones:

- An interface, data shape, volume or behaviour that nobody has checked against the real system.
- Users or stakeholders who have not seen the thing they will be asked to accept.
- An integration, permission, quota or environment difference first met in staging or production.
- A dependency on another team, vendor, review or approval with no date.
- A step that cannot be undone, with no tested way back.

## 3. Move validation left

For each major unknown, propose the cheapest test that would settle it now or within a day:

- A spike, prototype or throwaway script against the real API or data.
- A failing test, contract test or type check written before the implementation.
- A query or sample of real data, logs or metrics.
- A review of a sketch, schema or RFC by the person who will object later (security, compliance, ops, the client).
- A five-minute walkthrough with a user, or a feature flag shipped dark to a small group.

State what result would change the plan. A check that cannot change a decision is not worth running.

## 4. Question the sequence

Is there a smaller, earlier deliverable, prototype or decision that would make later work safer, or unnecessary? Look for:

- A thin end-to-end slice before building out any one layer.
- A decision that unblocks or removes several tasks, which should be made first.
- Expensive work that depends on an untested assumption and should wait until the assumption is checked.

## 5. Call out late-stage work

List anything the plan puts at the end or calls "later". Usual suspects: testing, security review, compliance or legal, accessibility, performance and load, observability (logs, metrics, alerts), the rollback plan, docs, data migration, user validation, cost. For each, propose a real but smaller version that can be done earlier, such as a threat model of one page, a single alert on the key metric, a rollback rehearsed in staging, or the acceptance test written first.

## Default bias

When the trade-offs are close, choose the option that brings quality, safety, feedback or measurement earlier. Say so when this bias decided a close call.

Do not shift left past the point where it pays. Exploratory or easily undone work (local prototypes, drafts, feature-flagged changes) needs lighter checks. One-way doors, such as data migrations, public APIs, security boundaries and client commitments, need heavier checks.

## Output

Give your recommendation first, then end with this section:

```markdown
## Shift-left moves

1. **<action>**: <what it checks or pulls forward>. *Cost:* <minutes/hours/day>. *Changes the plan if:* <result>.
2. ...

**Deferred work pulled earlier:** <item → earlier version>, ...
**Verified now:** <facts checked during this review, with how>
**Still assumed:** <open assumptions, ranked by risk>
```

Keep it to the 3–7 moves with the most leverage, ordered by value for the cost. Each move must be something a person or agent can start today: a command, a test, a question to a named role, or a prototype with a scope. "Consider security" is not a move. "Run `npm audit` and list the high findings" is.

If the work is a markdown plan with phases, add each accepted move to the earliest phase it fits, as a task with a checkable acceptance criterion.
