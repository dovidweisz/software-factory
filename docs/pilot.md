# Milestone 1 pilot evidence

Both fixtures use synthetic data and ran in the Cloud checkout. The goal
was to exercise two different routes and show that a required test can
independently stop acceptance.

| Pilot | Verified result | Review and decision |
| --- | --- | --- |
| Preferences page | `python3 scripts/verify.py fixtures/frontend/checks.json --trust-manifest` exited 0. Two Node tests passed. Only UX guidance was selected. The manifest records manual browser review as skipped by the automated gate. | The independent reviewer ran `python3 fixtures/frontend/browser_check.py` and inspected screenshots at 360 px and 1280 px. The focus ring was visible, keyboard and pointer toggled the control, and content fit both viewports. Assistive technology and other browsers remain untested. |
| Label migration | `python3 scripts/verify.py fixtures/backend/checks.json --trust-manifest` exited 1. One SQLite check passed and one errored. The backend skill was selected, and the automated gate failed. | The independent reviewer reproduced the failure. Two projects cannot use the same label under the seeded index, although they should be able to. An index covering both project and label is the proposed fixture correction. Before any real migration, test representative existing data and rollback and obtain owner approval. |

These fixture commands report automated outcomes only. The separate acceptance mode requires protected, revision-bound decisions.
Native general-purpose subagents independently replayed the checks and
reviewed the rendered page. A runtime offering named custom roles may use the
checked-in definitions for the same handoffs. See the
[platform notes](platform.md) for the measured capability limits.

## Onboarding example

| Observation | Classification and evidence | Proposed action |
| --- | --- | --- |
| The toggle exposes its state on the native button. | Explicit fixture requirement exercised by browser assertions in `fixtures/frontend/browser_check.py`. | Preserve the label, keyboard operation, and state announcement in localized visual changes. |
| Spacing is owned by two layers. | Competing patterns. `fixtures/frontend/style.css` sets normal body spacing, while `fixtures/frontend/preferences.mjs` sets compact spacing inline. Evidence from this single component is too sparse to infer a project-wide standard. | Prefer CSS ownership of visual properties for future fixture edits. When touching this component, replace the inline margin with a state class and retain both viewport checks. Record the split as fixture debt until then. |
| A redesign would move settings into a new navigation model. | Example of a consequential design decision. Its approval status is pending. | Present a local prototype with alternatives and obtain an explicit owner decision for the proposed revision before implementing it. The optional Figma workflow can carry the same approval record. |

## Reviewed exception FE-01

The lead requested a fixture-only exception to the assignment's preferred
TypeScript example. The native browser modules and JSDoc state contract
let reviewers run the example with the installed Node runtime and no
dependency install. A TypeScript build would exercise a compiler but adds
a toolchain requirement to a fixture intended to isolate routing and
verification behavior. The Node and browser checks compensate for the
narrow behavior being demonstrated. A compiler/type-check workflow is
outside this example's coverage.

Independent reviewer `/root/review` approved this scope after executing
the Node and browser checks on 2026-12-25. The exception expires for the
first real typed frontend pilot. Mandatory checks retain their usual gate.

## Repeatability and overhead

The lead and independent reviewers repeated both fixture runs with the
same outcomes. The two mandatory fixture checks each took about a tenth
of a second in the initial recorded runner results. The full
`python3 -B -m unittest discover -s tests -v` run covers installation conflicts
and reruns, routing, missing tooling, skipped and timed-out checks,
failure exit codes, and checking review independence from the supplied
identities. Browser startup and review add separate overhead. No billing
or token measurement was available.

Reviewers and the owner still validate evidence provenance and the tested
revision, decide consequential changes, and assess domain risk and
rollback. The seeded backend failure stays visible for regression
demonstrations.
