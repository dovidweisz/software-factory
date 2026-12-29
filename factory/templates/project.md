# Project standard

- Project purpose, users, and supported environments
- Baseline revision, date, and responsible maintainer
- Architecture, ownership boundaries, relevant data sensitivity, and dependencies
- Runtime entry points and supported local setup
- Engineering conventions covering applicable naming, state, data access, errors, and component boundaries
- UX conventions covering applicable tokens, components, navigation, forms, responsive layouts, browser support, language, and accessibility
- Authorized verification commands, expected behavior, working directories, required tools, and when each check applies
- Known debt, baseline for requested edits, separately scoped refactors, escalation triggers, and linked decisions or exceptions
- Trusted local integration ref, coordination area names and boundaries, and the maintainer responsible for resolving cross-task conflicts

## Delivery and review

- Protected base branch, human owner allowed to merge and evidence of merge restrictions
- GitHub Actions workflow, locked build command, required tests and distinct protected acceptance check
- Eligible PRs, tested static output, synthetic data source and private preview provider and URL pattern, or reason a preview does not apply
- Trusted publisher and cleanup workflows, main-only GitHub Environment, approved audience and proof of denial on all hosts
- PR link and revision, cleanup verification, authorization status and remaining blockers. Record references only and omit secret values.

- Intended user journeys, expected timing and dependencies from input to visible output
- Environment data sources, principals, approved read/write scope, test records, safeguards and revocation
- Release owner, merge trigger or manual steps, migrations, version evidence, rollback and target checks
- Service owner, durable runtime, recovery, monitoring, freshness thresholds and alert destination

## Rules

| ID | Strength | Scope | Rule and rationale | Evidence or approved decision | Exception policy |
| --- | --- | --- | --- | --- | --- |
| Add rule ID | Gate, default, or advice | Affected paths or behavior | Include an example | Link source | State whether waivable |

## Observations

| Pattern or competing patterns | Confidence | Evidence and counterexamples | Proposed baseline or open question |
| --- | --- | --- | --- |
| Describe actual behavior | Explicit, strong, ambiguous, or likely historical accident | File, symbol, revision, or recorded decision | State scope and rollout |

## Debt

| Existing issue | Evidence and impact | Revisit trigger |
| --- | --- | --- |
| Describe behavior | Link example and affected users or maintainers | Identify next scoped opportunity |
