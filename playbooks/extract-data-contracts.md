# Playbook: Extract data contracts and detect cross-service drift

Reusable Devin Playbook. Produces the artifacts in this repo (`contracts/`, `persistence-inventory.*`,
`canonical-fields-report.md`) for any set of service repos, and re-runs them as a drift check.

## Overview

One **coordinator** Devin fans out one **child Devin per service repo** (in parallel), each extracting a
structured JSON inventory of that repo only. The coordinator merges the per-repo results, resolves
cross-service edges (who calls / consumes whom), clusters field names, and opens a single PR on the catalog repo.

```
coordinator ──┬── child: tm-account-service        ─┐
              ├── child: tm-ticketing-service       ├─► merge ─► cluster ─► PR on tm-data-contracts-catalog
              └── child: tm-venue-analytics-service ─┘
```

## Inputs

- `catalog.yaml` — list of service repos in scope (name, repo, stack, stores).
- Optional: `base_ref` per repo (default `main`), and for PR-triggered runs the repo + PR number that changed.

## Procedure

### Phase 1 — Fan out (parallel, one child per repo)

Run as a **Dynamic Workflow** (`parallel` over `catalog.yaml.services`) or as child Devin sessions — one per repo,
no shared state. Each child receives this exact task:

1. Clone `<repo>` at `<base_ref>`; record the commit SHA.
2. Enumerate every **inbound HTTP endpoint** (framework route decorators / routers), with request and response
   fields. Cite `path:line` for the route and for each field's declaration.
3. Enumerate every **outbound HTTP call** (URL templates in clients) and every field read from the response.
4. Enumerate every **event produced / consumed** (topic name, key, payload fields) with `path:line`.
5. Enumerate every **persisted field**: ORM models, SQL DDL/migrations, NoSQL key schemas and item attributes,
   warehouse DDL, and every place a job writes a column (`select(...).alias(...)`, `INSERT`, `PutItem`).
   Record store, table/collection/topic, column, type, nullability, PK/partition key, and read/write role.
6. For every **derived or copied field**, record the source expression (e.g. `concat_ws('-', account_prefix, id_num)`,
   `buyer_account_holder = account.account_holder_name`).
7. Return JSON matching the schema below. Do **not** edit the service repo.

Child output schema (structured output):

```json
{
  "repo": "jakejluo/tm-ticketing-service", "sha": "f7a03c3",
  "endpoints": [{"method": "POST", "path": "/v1/orders", "source": "src/routes/orders.ts:11", "request": [...], "response": [...]}],
  "calls":     [{"target_path": "/v1/accounts/{account_id}", "source": "src/clients/accountClient.ts:17", "fields_read": [...]}],
  "events":    [{"topic": "ticket.scanned", "role": "produce", "source": "...", "fields": [{"name": "...", "type": "...", "source": "..."}]}],
  "persistence": [{"store": "postgres", "location": "ticket_orders.account_prefix", "type": "char(8)", "role": "write", "source": "...", "derived_from": "..."}]
}
```

### Phase 2 — Merge (coordinator)

1. Join `calls[].target_path` to `endpoints[].path` and `events[produce]` to `events[consume]` across repos →
   write `contracts/service-dependency-graph.md` (Mermaid + cited edge table).
2. Emit OpenAPI 3.1 per service and JSON Schema (2020-12) per topic under `contracts/`; every property gets
   `x-source: <repo>/<path>:<line>`.
3. Emit `persistence-inventory.csv` and `.md` (service, entity, field, type, store, location, role, source, notes).

### Phase 3 — Canonical fields and drift (coordinator)

1. Cluster fields across services by normalised name (lowercase, strip `buyer_`/`acct`/spaces, split camel/snake),
   **and** by lineage (`derived_from` chains) — lineage beats spelling.
2. For each cluster pick a **candidate canonical field**: lives in the sole writer of the entity, is the PK or a
   NOT NULL attribute of it, and every other variant traces back to it. Mark it `Status: Pending Architect Sign-off`.
3. Flag **semantic drift**: the same column written from different upstream fields by different code paths
   (e.g. one job writes an email, another a name), type/width mismatches, and nullability changes that flow
   into NOT NULL or identity columns.
4. Write `canonical-fields-report.md` with `file:line` evidence for every claim.

### Phase 4 — Verify and open the PR

1. Run `python tools/verify_citations.py --root <dir with all checkouts>`; it must report `0 drifted`.
2. Spot-check 5 random citations by opening the cited line.
3. Open one PR on the catalog repo titled `feat: cross-service data contracts, persistence inventory, and canonical field report`.

## Drift checks (scheduled and PR-triggered)

| Trigger | Setup | What Devin does |
|---|---|---|
| **Scheduled** (weekdays 08:00) | Devin Automation on a schedule running this playbook against `main` of every repo in `catalog.yaml`; CI also runs `.github/workflows/contract-drift-check.yml` on a cron | Re-extracts, diffs against the catalog on `main`, opens a PR only if contracts changed |
| **PR-triggered** (any service repo) | Devin Automation on GitHub `pull_request` events for the repos in `catalog.yaml`, filtered to paths `**/migrations/**`, `**/models*`, `**/schemas*`, `**/events*`, `**/routes/**`, `warehouse/**`, `etl/**` | Runs Phase 1 for the changed repo only at the PR head, compares against the catalog, and comments a **blast-radius table** on the PR: changed field → every downstream consumer (`file:line`) → breaking / non-breaking |

A change is **breaking** when it removes or renames a field a consumer reads, narrows a type, makes a field
nullable that a consumer writes into an identity or NOT NULL column, or changes the meaning of a field.

When a breaking change is found, Devin opens a fix PR on the affected consumer repo(s) with a contract test.

## Specifications

- Every field in every artifact has a `repo/path:line` citation that `tools/verify_citations.py` accepts.
- Candidate canonical fields are never marked approved by Devin.
- Child sessions only read their repo; only the coordinator writes, and only to the catalog repo.

## Advice

- Prefer lineage over name similarity: `account_prefix` + `id_num` and `acct_id` are the same field as `account_id`
  even though no string similarity metric says so.
- Check column widths against their source (`varchar(254)` holding a "name" is a smell for an email).
- Treat a field written by two code paths as suspicious until both sources are proven equal.

## Forbidden actions

- Do not modify service repos during extraction (fix PRs are a separate, explicit step).
- Do not mark any candidate as approved or remove `Pending Architect Sign-off`.
- Do not merge PRs.

## Verification for fix PRs

When a drift check produces a fix PR on a service repo:
1. Run that service's full test suite and include the output in the PR.
2. Add a contract test that pins the corrected field semantics.
3. If the service has a UI or dashboard, start it locally (backend included), navigate its main pages, and attach a
   screen recording showing it still works.

## Required output

- Catalog PR link, child session links, `verify_citations.py` output, and the list of clusters with their status.
