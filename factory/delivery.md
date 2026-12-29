# Delivery verification

The requester is the product owner. They set outcomes, constraints and priorities.
The lead owns technical completeness, even when the request includes detailed
implementation suggestions. Identify missing dependencies, resolve routine
engineering choices and surface decisions about scope, risk, cost or authorization.
Assume production quality for lasting features. Record any explicit prototype
scope and limits. The constitution's approval boundaries still apply.

## Required evidence

Before implementation, define the observable result and its intended environment
in the task record. Trace the path from an initiating action or event through
storage, processing and dependent services to the user-visible result. Include
failure behavior, expected timing and an owner for each dependency. Check the
existing project standard and update the delivery plan when the path changes.

| Check | Evidence the independent verifier must inspect |
| --- | --- |
| journey | Acceptance criteria, dependencies and an end-to-end scenario with expected results, including failure or delay |
| local | Before opening a PR, exercise the changed behavior and failure cases in isolation. Identify simulations and what requires a hosted environment. |
| preview | For eligible changes, exercise the same journey at the exact hosted revision, including sign-in, representative data and integration boundaries. Check the cleanup mechanism before merge. After closure, confirm the preview URL and its access have been retired. |
| data_access | For each environment, identify the data source, authorized identities and permitted operations. Verify allowed and denied paths using safe test records. |
| release | Record what merge triggers, who releases each component, required configuration and migrations, how to identify the deployed revision, verify it and roll back. Verify the path exists. |
| operations | For lasting services, identify runtime and owner. Exercise startup, persistence, restart and recovery without a development session. Check freshness, failure alerts, recipients and recovery instructions. |
| target | Exercise the user journey in the intended environment. Match the deployed artifact to the reviewed revision. Record the observed result, timing and relevant health signals, including downstream effects. |

Use a representative, authorized test. For async work follow the same input
through to visible output within the expected window. Verify sustained operation
across scheduled cycles. For local tools test the installed entry point. For
documentation follow the instructions from a clean checkout. Report unavailable
checks, unresolved dependencies and the next responsible party.

## Protected checks

The independent attestor supplies a `delivery` object in the external trusted
attestation. Include the full candidate `revision`, intended `environment` and
one object per row above. Verify the environment against the project scope and
authenticate each source for that revision. Use evidence references only.
Never put credentials or private payloads in evidence. The runner validates
the records. It does not contact services or authenticate references.

- Each row requires `status` and a nonempty `source`. A `pass` requires observed
  evidence. A `fail` fails the gate. Missing, skipped or unavailable checks block it.
- Only preview, data_access, release and operations can be `not_applicable`.
  Require a scope decision in `source` and a specific `reason`. Lack of access,
  an absent deployment path or a failed check cannot justify that decision.
- Only target can be `pending`, with a passing release plan, a scheduled
  post-merge check in `source` and a `reason`. Use this only when the final
  check depends on release. A failed observation cannot be marked pending.
- Before merge require `--accept`. Report pending delivery separately even
  when candidate acceptance passes. Neither status grants release permission.
- After authorized release, collect fresh target evidence and rerun protected
  acceptance with `--require-delivery` for the exact delivered revision.
  Obtain fresh decisions if the revision changed. Require a passing
  `delivery_status` before declaring the outcome complete. Report what was
  implemented, tested, deployed and observed operating, with remaining gaps.
