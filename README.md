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
