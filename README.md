# tm-data-contracts-catalog

Cross-service data contracts, persistence inventory and canonical field decisions for the
Ticketmaster fan → ticket → venue data path.

| Service repo | Role |
|---|---|
| [tm-account-service](https://github.com/jakejluo/tm-account-service) | System of record for fan accounts |
| [tm-ticketing-service](https://github.com/jakejluo/tm-ticketing-service) | Checkout, orders, gate scans |
| [tm-venue-analytics-service](https://github.com/jakejluo/tm-venue-analytics-service) | Venue capacity + fan attendance analytics |

The services in scope are listed in [`catalog.yaml`](catalog.yaml). Contracts are cited back to
source as `repo/path:line` so every field can be verified in one click.

| Artifact | What it answers |
|---|---|
| [`contracts/service-dependency-graph.md`](contracts/service-dependency-graph.md) | Who calls / consumes whom, and which stores each service owns |
| [`contracts/openapi/`](contracts/openapi) | OpenAPI 3.1 for every HTTP endpoint |
| [`contracts/events/`](contracts/events) | JSON Schema for every Kafka event |
| [`persistence-inventory.md`](persistence-inventory.md) / [`.csv`](persistence-inventory.csv) | Every data element, its store, and read/write role |
| [`canonical-fields-report.md`](canonical-fields-report.md) | Field clusters, candidate canonical fields, naming and semantic drift |
| [`playbooks/extract-data-contracts.md`](playbooks/extract-data-contracts.md) | Reusable Devin playbook (parallel fan-out + drift checks) |

## Drift check

```bash
# with the three service repos checked out next to this one
pip install pyyaml
python tools/verify_citations.py --root ..
```

CI runs the same check on every PR, on `main`, and every weekday morning.
