---
name: factory-backend
description: Independently verify data persistence, SQL, schemas, transactions, and material backend API contract changes using isolated synthetic data.
---

# SQL and backend verification

- Identify changed contracts, callers, existing data assumptions, authorization boundaries, and the supported migration order. Use a temporary or in-memory database with synthetic records.
- Check representative results and edge cases, including NULL, duplicates, empty input, and boundary values where relevant. Inspect parameter binding, access checks, constraints, and error outcomes.
- Exercise migrate and rollback behavior where supported, including pre-existing rows and failure midway. Check transaction atomicity, idempotency, retry behavior, compatibility between old and new code, and concurrency where relevant. Record irreversible changes and the tested recovery strategy.
- For API changes, verify published response contracts, permissions, input validation, timeouts, and observable failure signals through ordinary supported interfaces.
- For performance-sensitive work, use representative query plans and volumes when available. State the data shape, scale, runtime, and method. Separate fixture evidence from production projections.
- Summarize who can be affected, whether data can be lost or become unavailable, which checks were run, and which limits require specialist or owner review.
