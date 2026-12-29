# Software Factory

A files-first engineering workflow for Codex. Start with the
[founding specification](SPECIFICATION.md) and the
[milestone assignment](FIRST_ASSIGNMENT.md).

## Start a task

Open the repository root in Codex Cloud or the CLI. Ask Codex to follow
the [lead workflow](factory/workflow.md) for a specific outcome. The
[role catalog](factory/catalog.md) routes specialists as needed. For a new
or existing target repository, use the [versioned installation guide](docs/installation.md)
and record scoped project decisions using the [onboarding guide](factory/onboarding.md).
Use the [coordination guide](factory/coordination.md) for shared task records,
exclusive refactor claims, integration, and Conventional Commit checks.

For new projects, follow the [private preview guide](factory/private-previews.md)
for GitHub Actions builds and tests, private verified previews and human
merges. The factory installer supplies guidance only.

## Run the pilot

Python 3.11+ and Node.js 20+ are sufficient for the mandatory pilot. The frontend
uses native browser modules so it can run without a package install or compiler.
The backend uses synthetic data in an in-memory SQLite database.

```sh
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s tests -v
python3 scripts/verify.py fixtures/frontend/checks.json --trust-manifest
python3 scripts/verify.py fixtures/backend/checks.json --trust-manifest
```

The frontend route passes and requests UX review. The backend route requests
a data specialist and exits 1 because the seeded migration rejects a label
already used by another project. The [pilot report](docs/pilot.md) records the
observed checks, reviewer evidence, and open decisions.

For the optional rendered behavior check, use local Playwright and Chromium
at `/usr/bin/chromium` and run `python3 fixtures/frontend/browser_check.py`.
The test serves only the fixture on an ephemeral loopback port and checks
real keyboard interaction at narrow and wide viewports.

## Wire up project checks

Place a JSON manifest in the working directory where its commands should run.
Declare impacts from `ui`, `behavior`, `backend`, `api`, `sql`, `schema`,
and `security`. To raise the risk tier, add an escalation record such as
`"escalation": {"risk": "high", "reason": "Breaking public API contract"}`.
Escalation can only raise the derived tier. Each check has a unique `id`,
a boolean `required`, and an `argv` array of executable and arguments.
At least one check must be mandatory. A check can declare a `skip_reason`
and a `timeout_seconds` value up to 300 seconds.

The runner writes JSON to stdout and command logs to stderr. The default
command gates automated checks only. Required checks determine the exit code
(0 passed, 1 failed, 2 blocked). The report retains optional outcomes and
elapsed times. In this mode, `acceptance_status` is `not_evaluated`, even
when `check_status` is `pass`.

## Enforce factory acceptance

Use the same runner in acceptance mode. It exits 0 only when mandatory
checks pass and the protected attestation contains an independent approval
for every routed role and, for high risk, the owner. It also requires
[delivery evidence](factory/delivery.md). Update protected attestation producers
before advancing the factory pin. Older attestations without `delivery` will
block acceptance. Local check-only invocations remain compatible.

Use the same command with `--require-delivery` for final verification.
Pending post-merge verification permits candidate acceptance but returns
exit 2 under `--require-delivery`. Only a passing delivery status confirms
completion. An observed failure returns 1.

```sh
python3 /trusted/factory/scripts/verify.py ./checks.json --trust-manifest \
  --accept --trusted-attestation /trusted/reviews/current.json
```

For a protected required check, use a verifier and fixed manifest path from
configuration controlled by the project owner. Prepare a fresh checkout of the
exact revision under review. Review the manifest, routing declarations,
referenced code, and executable resolution before allowing execution. Use
synthetic data and an isolated, credential-free runner with any protected
inputs mounted read-only. The candidate must have no ability to replace
the verifier, its invocation, or the attestation. Register the acceptance
invocation as the protected required check. For a manual pilot, a project
owner or designated verifier can run the same invocation under their control.
For an installed project, the protected invocation also takes
`--factory-revision "$factory_revision"`. The attestor must verify the
developer overlay from the trusted source and record that same pin. See
the [installation guide](docs/installation.md#git-and-acceptance).
No hosted CI is enabled here.

The authorized verifier assembles the attestation from authenticated review
records, using the project role assignments and stable account IDs from
their source. Verify that each principal is authorized for that role, each
decision is current for that exact revision, and the list of implementers
includes everyone who made the change. An owner decision has role `owner`
and the same provenance requirements. For example, the shape of a single
decision looks like this:

```json
{
  "revision": "<full Git commit ID>",
  "manifest": "checks.json",
  "implementers": ["github:user-id:101"],
  "delivery": {
    "revision": "<full Git commit ID>",
    "environment": "production",
    "journey": {"status": "pass", "source": "review/journey"},
    "local": {"status": "pass", "source": "tests/integration"},
    "preview": {"status": "pass", "source": "tests/preview"},
    "data_access": {"status": "pass", "source": "tests/access"},
    "release": {"status": "pass", "source": "review/release"},
    "operations": {"status": "pass", "source": "tests/recovery"},
    "target": {"status": "pending", "reason": "Release follows merge", "source": "jobs/post-release"}
  },
  "decisions": [
    {
      "role": "cohesion",
      "principal": "github:user-id:204",
      "revision": "<full Git commit ID>",
      "decision": "approve",
      "source": "<authenticated review record reference>"
    }
  ]
}
```

Supply one decision per required role. Missing, duplicate, stale, negative,
and self-review records block acceptance. The gate requires a tracked
manifest and a clean checkout, and checks the revision before and after
running commands. Keep the developer overlay in a separate checkout. The
protected invocation can explicitly allow newly generated ignored output
with `--allow-ignored-output DIR`. See the [installation guide](docs/installation.md#git-and-acceptance). Use a new attestation after any revision change. A
candidate-provided file, arbitrary handle, or approval note conveys no
authority. The runner validates the protected attestation's contents.
The authorized verifier or protected job is responsible for authenticating
the source records and supplying the protected file. The runner does not
fetch reviews or provide process isolation.

## Boundaries and next steps

The lead stops at an unmet approval or permission boundary, or escalates
after two focused attempts to fix an unresolved finding. Review the checks,
exceptions and residual risks before accepting the proposed change. Later
pilots can evaluate real projects, stronger provenance for CI and reviews,
and authorized Figma capabilities. The founding specification describes
when orchestration, durable queues, monitoring or a dashboard may be justified.

Checks that start background work should clean it up themselves. On POSIX,
the runner terminates the timed-out check's process group. Detached
processes require cleanup by the check or its isolated environment.
