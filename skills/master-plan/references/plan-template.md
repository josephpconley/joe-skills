# PLAN.md Template

Copy this structure. Keep it factual; cite real paths. Delete guidance text.

````markdown
# Plan: <TICKET-KEY> <title>

- **Date:** <yyyy-mm-dd>
- **Plan dir:** `<path>`
- **Repos:** `<name>` (`<path>`), ...
- **Status:** draft | approved | in-progress | done

## 0. Source
- **Ticket:** [<KEY>](<url>): <title> (<jira|linear>, status: <status>)
- **Parent / epic:** <KEY: title, or none>
- **Snapshot:** `ticket.md` (fetched <timestamp> via <connected ticket tool | fetch_ticket.py | CLI | pasted>)
- **Existing child issues (scope context):** <list or none>
- **External blockers (linked issues):** <KEY: status, or none>
### Ticket deltas
| Ticket says | Plan does | Why (user instruction / finding) |
|---|---|---|

## 1. Goal
<2–4 sentences.>

### In scope
- ...
### Non-goals
- ...
### Acceptance criteria
- AC1: "<verbatim from ticket>"
- AC2: <derived testable statement> (proposed)
### Constraints & assumptions
- ASSUMPTION: ...

## 2. Recon
### Repo: <name>
- Stack / build / test commands: `...`
- Relevant areas: `path/`: <what it does>
- Conventions to follow: ...
### Conflict hotspots
| File / resource | Why hot | Resolution (owner WP / strategy) |
|---|---|---|
### Cross-repo contracts
| Contract | Producer | Consumer(s) | Defined in |
|---|---|---|---|

## 3. Contracts (verbatim)
<Exact interfaces, types, API shapes, schema changes, config keys,
pre-assigned identifiers (migration numbers, ports). Parallel WPs code
against these; do not paraphrase.>

```<lang>
...
```

## 4. Work packages
| ID | Title | Repo | Wave | Depends on | Size (S/M/L) | Owns (summary) |
|---|---|---|---|---|---|---|
| WP-00 | Foundation: contracts & deps | api | 0 | none | S | `src/types/foo.ts`, `package.json` |
| WP-01 | ... | api | 1 | WP-00 | M | `src/foo/**` |
| WP-99 | Integration | all | N | all | M | wiring files, lockfiles |

## 5. Schedule
```mermaid
flowchart LR
  WP00[WP-00 Foundation] --> WP01[WP-01 ...]
  WP00 --> WP02[WP-02 ...]
  WP01 --> WP99[WP-99 Integration]
  WP02 --> WP99
```
- Waves: W0: 1 WP · W1: k WPs · ... · Max parallel width: k
- Critical path: WP-00 → WP-0x → WP-99

### Wave verification gates
Each wave is verified after merging its WPs before the next wave is dispatched. If passing, move on to the next wave; else raise the test failure and stop the build.

| Wave | WPs | Outcome verified | Focused test command(s) | Gate rule |
|---|---|---|---|---|
| W0 | WP-00 | Foundation contracts & deps | `...` | Pass → W1; Fail → raise failure & stop build |
| W1 | WP-01, WP-02 | ... | `...` | Pass → WN; Fail → raise failure & stop build |
| WN | WP-99 | End-to-end integration & full suite | `...` | Pass → done; Fail → raise failure & stop build |

## 6. Conflict matrix
| WP pair (same wave) | Risk (textual/semantic/env) | Mitigation |
|---|---|---|
| WP-01 × WP-02 | both need a route registration | integrator applies wiring requests |
Validator result: `<paste summary of validate_plan.py output>`

## 7. Traceability
| Acceptance criterion | Covered by | Verified by |
|---|---|---|
| AC1 | WP-01, WP-99 | `pytest tests/foo` |

## 8. Integration
1. Merge order (running each wave's focused test gate between waves; stop the build on any test failure): WP-00 → [W0 gate] → (WP-01, WP-02 in WP-id order) → [W1 gate] → WP-99 → [WN gate]
2. Apply wiring requests collected from WP reports.
3. Full verification per repo (part of the final wave gate): `...`
4. Rollback plan: ...

## 9. Risks & open questions
- ...

## 10. Dispatch
<See protocol below; fill in agent count and branch names.>
````

## Dispatch protocol (include in section 10)

1. For each wave, in order:
   - For each WP in the wave, create an isolated workspace:
     `git worktree add ../<repo>-wp-XX -b <TICKET-KEY>/wp-XX-<short-name> <base>`
     (or a branch/clone if worktrees are unavailable). Including the ticket
     key lets Jira/Linear auto-link branches and PRs; start PR titles with it.
   - Launch one agent per WP with **only** the contents of `briefs/WP-XX.md`
     as its task, working in that workspace.
   - Wait for all WPs in the wave to report done + WP verification passing. If
     any WP's verification fails, raise the test failure and stop the build.
   - Merge the wave's branches into the integration branch in WP-id order.
   - **Run the wave's focused test suite** (`waves[w].verify` from `plan.json` /
     section 5) on the merged integration branch to verify the combined outcome
     of that wave.
   - **Wave gate:** If all focused wave tests pass, move on to the next wave
     (later waves branch from the updated integration branch). If any test
     fails, **raise the test failure** (report the wave, merged WPs, failing
     command, and test output) and **stop the build immediately**. Do not
     dispatch the next wave.
2. Collect each WP's final report (changed files, wiring requests, deviations,
   follow-ups) and feed wiring requests to the integration WP.
3. If a WP reports it needs a file it does not own, stop that WP, update the
   plan (re-assign ownership or add a dependency), and re-validate before
   continuing.
4. Once the final wave's verification gate passes, optionally post a single
   final completion update on the source Jira/Linear ticket if requested.

Any orchestrator works: independent agents launched by the current harness,
a script, or humans running separate sessions. Give each agent only its own
brief and workspace.
