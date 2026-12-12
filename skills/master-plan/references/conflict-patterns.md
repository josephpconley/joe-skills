# Conflict Patterns and Mitigations

Use this during Recon (to find hotspots) and the Conflict Audit.

## Common hotspots

| Hotspot | Examples | Why it conflicts |
|---|---|---|
| Registries / routing tables | `routes.ts`, `urls.py`, `router.go`, plugin/command registries | Every new feature adds a line |
| DI / wiring / app bootstrap | `main.go`, `app.module.ts`, `container.py`, `Startup.cs` | Central composition root |
| Barrel / index files | `index.ts`, `__init__.py`, `mod.rs`, `lib.rs` | Re-exports for every module |
| Dependency manifests & lockfiles | `package.json`, `*.lock`, `go.sum`, `Cargo.lock`, `poetry.lock`, `requirements*.txt` | Lockfiles are regenerated wholesale; merges are painful |
| Database migrations | `migrations/`, `alembic/versions`, `db/migrate` | Sequence numbers / heads collide; schema semantic overlap |
| Shared types & schemas | `types.ts`, protobuf/OpenAPI/GraphQL schemas, `models.py` | Many consumers; changes ripple |
| Config & env | `.env.example`, `config.yaml`, `settings.py`, Helm values, Terraform vars | Same keys, same blocks |
| Generated code | gRPC stubs, ORM clients, OpenAPI clients, snapshots | Regenerated wholesale |
| CI / build | `.github/workflows/*`, `Makefile`, `BUILD`, `turbo.json`, `nx.json` | Shared pipeline definitions |
| Docs & changelogs | `CHANGELOG.md`, `README.md`, docs nav/sidebar | Everyone appends to the same spot |
| i18n catalogs | `en.json`, `messages.po` | Single big file |
| Test infrastructure | `conftest.py`, `jest.setup.*`, shared fixtures, snapshot dirs | Global setup shared by all tests |
| Feature flags | flag definitions file | Central list |

## Mitigation strategies (prefer earlier ones)

1. **Specify, don't share.** Put the exact contract (signature, schema, keys)
   in the plan so WPs code against it independently; one WP owns the file
   that actually defines it.
2. **Foundation-first.** Move all edits to the hotspot into the Wave 0 WP:
   add the dependency, create the migration skeleton, add the empty route
   group, declare the config keys, add stub interfaces.
3. **Integrator-owned.** Each WP produces self-contained new files and writes
   a short "wiring request" in its final report (e.g. "register
   `FooHandler` at `/foo`"). The integration WP applies all wiring requests.
4. **Per-WP files.** Replace one shared file with one file per WP when the
   codebase supports it (e.g. `routes/foo.ts` auto-loaded, `migrations/` with
   timestamped names assigned in the plan, changelog fragments like
   `changes/<id>.md`).
5. **Pre-assigned identifiers.** If sequence numbers/IDs/ports are needed,
   assign them in the plan (WP-03 uses migration `0042`, port `5433`).
6. **Sequence it.** If none of the above works, put the WPs in different
   waves. Correctness beats parallelism.

## Semantic conflict checklist (pairs in the same wave)

- Do both change behavior of the same function, endpoint, or CLI command?
- Do both alter the same DB table, index, or migration chain?
- Do both read/write the same env var, config key, cache key, or queue/topic?
- Do both bump or add the same dependency (possibly to different versions)?
- Do both rely on/modify global state, singletons, or test fixtures?
- Would both tests fight over the same port, DB, temp dir, or container?
- Does one WP's design assume something the other WP is deciding?

Any "yes" → mitigate with a strategy above or sequence the WPs.

## Multi-repo specifics

- Treat each cross-repo contract (API, schema, package version, event) as a
  foundation item. Write it verbatim in the plan.
- Producer and consumer WPs may run in parallel **only** if the contract is
  fully specified; the consumer codes against a mock/stub of it.
- Shared library changes: publish/version the library in an earlier wave, or
  have consumers use a local path/workspace link during development and let
  the integration WP switch to the released version.
- Record merge/release order across repos in the integration WP.

## Hidden coupling via git history

`scripts/cochange.py` lists file pairs that frequently change in the same
commit. If two WPs in the same wave own files that strongly co-change, look
for an implicit dependency (shared invariants, mirrored code, test data) and
either merge those WPs or make the coupling explicit in both briefs.
