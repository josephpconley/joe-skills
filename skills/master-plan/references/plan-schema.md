# plan.json Schema

Machine-readable manifest used by `scripts/validate_plan.py` and by any
orchestrator that dispatches the work. JSON (not YAML) so it can be validated
with the Python standard library.

```json
{
  "version": 1,
  "title": "Add widget export",
  "goal": "One-paragraph goal.",
  "source": {
    "type": "jira",
    "key": "ABC-123",
    "url": "https://acme.atlassian.net/browse/ABC-123",
    "title": "Export widgets as CSV",
    "fetched_at": "2026-11-14T16:40:00Z",
    "via": "fetch_ticket.py",
    "snapshot": "ticket.md"
  },
  "acceptance_criteria": [
    {"id": "AC1", "text": "Users can export widgets as CSV", "origin": "ticket"},
    {"id": "AC2", "text": "Export of 10k rows completes in < 5s", "origin": "proposed"}
  ],
  "repos": [
    {"name": "api", "path": "../api"},
    {"name": "web", "path": "../web"}
  ],
  "waves": [
    {
      "wave": 0,
      "outcome": "Export contract types compile and foundation dependencies are installed",
      "verify": ["npm run typecheck"],
      "on_pass": "next_wave",
      "on_fail": "raise_and_stop"
    }
  ],
  "packages": [
    {
      "id": "WP-00",
      "title": "Foundation: export contract + deps",
      "repo": "api",
      "wave": 0,
      "depends_on": [],
      "size": "S",
      "owns": ["src/export/types.ts", "package.json", "package-lock.json"],
      "reads": ["src/widgets/**"],
      "provides": ["ExportFormat type"],
      "consumes": [],
      "covers": ["AC1"],
      "verify": ["npm run typecheck"],
      "brief": "briefs/WP-00.md"
    }
  ],
  "shared_resources": [
    {"name": "postgres test db", "assignments": {"WP-01": "app_wp01", "WP-02": "app_wp02"}}
  ]
}
```

## Field rules

- `source`: where the work came from. `type` is `jira`, `linear`, or `none`.
  For `jira`/`linear`, `key` (e.g. `ABC-123`) is required and `url`,
  `snapshot` (path relative to plan.json, usually `ticket.md`) are expected.
  `via` records the retrieval channel (`connector`, `fetch_ticket.py`, `cli`,
  `pasted`).
- `acceptance_criteria[].origin`: `ticket` (verbatim from the ticket),
  `user` (from chat), or `proposed` (derived; needs confirmation).
- `repos[].path`: relative to the plan.json directory or absolute. Used to
  expand globs when checking overlaps. A single-repo plan may use one repo.
- `waves`: required list of wave gate objects, one per distinct wave number
  present in `packages[].wave`, in ascending order.
- `waves[].wave`: integer ≥ 0 matching a wave in `packages`. Every wave present
  in `packages` must have an entry in `waves` (and vice versa).
- `waves[].outcome`: concise description of the combined outcome this wave
  achieves and that its tests verify.
- `waves[].verify`: non-empty list of focused test commands run after merging
  all WPs in the wave to verify the wave's outcome. Intermediate waves should
  run a focused set of tests targeting that wave's changes; the final
  integration wave runs integration tests plus the full suite.
- `waves[].on_pass` / `waves[].on_fail`: optional gate policy fields
  (defaults: `"next_wave"` and `"raise_and_stop"`). If all `verify` commands
  pass, execution advances to the next wave; if any command fails, the
  orchestrator raises the test failure and stops the build immediately.
- `packages[].id`: unique, format `WP-NN` recommended.
- `packages[].repo`: must match a `repos[].name`. A WP that spans repos
  (usually only the integration WP) may use `"repo": "*"` and prefix owned
  paths with `<repo>:` e.g. `"web:package.json"`.
- `packages[].owns`: paths or globs (`*`, `**`, `?`) relative to the repo
  root, covering every file the WP may create or modify. Must not overlap with
  another WP in the same wave.
- `packages[].wave`: integer ≥ 0; must be greater than the wave of every
  dependency.
- `packages[].covers`: acceptance-criterion ids; every AC must be covered.
- `packages[].verify`: at least one command.
- `packages[].brief`: path relative to plan.json; file should exist.
- `shared_resources`: optional; documents pre-assigned ports, DBs, IDs, etc.
