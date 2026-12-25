# Software Factory

A files-first engineering workflow for Codex. Start with the
[founding specification](SPECIFICATION.md) and the
[milestone assignment](FIRST_ASSIGNMENT.md).

## Start a task

Open the repository root in Codex Cloud or the CLI. Ask Codex to follow
the [lead workflow](factory/workflow.md) for a specific outcome. The
[role catalog](factory/catalog.md) routes specialists as needed. For a new
or existing target repository, use the [platform and bootstrap guide](docs/platform.md)
and record scoped project decisions using the [onboarding guide](factory/onboarding.md).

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
Declare impacts from `ui`, `behavior`, `schema`, and `security`. Each check
has a unique `id`, a boolean `required`, and an `argv` array of executable
and arguments. At least one check must be mandatory. A check can declare a
`skip_reason` and a `timeout_seconds` value up to 300 seconds. See the two
fixture manifests for complete examples.

Use `--trust-manifest` only after reviewing the manifest, referenced code,
and executable resolution for the actual revision. Run in an isolated,
credential-free environment with authorized data. The runner does not
provide process isolation. In eligible CI, run it in a dedicated check
on a reviewed revision in a restricted job. Require that check in branch
settings and protect the runner, mandatory check configuration, and CI
entry point with owner review. If evaluating untrusted patches, establish
isolation and required-check definitions from a trusted revision before
executing project code. The repository enables no CI service.

The runner writes JSON to stdout and command logs to stderr. Required
checks determine the exit code (0 passed, 1 failed, 2 blocked). The JSON
also retains optional checks, skipped reasons and elapsed times. For a
pending or completed review, supply `--evidence FILE` with an
`implementer` identity and a `reviews` array of records containing
`role`, `reviewer`, `decision` and `evidence`. Use `pass` for a
positive review. Include exception decisions and remaining uncertainties
in the evidence file. High-risk approval also needs an `owner_approval`
reference. Check `approval` before accepting a change and independently
verify identity, scope, revision, and recorded evidence. The runner
validates the presence of review records and distinct identities without
authenticating their authors.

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
