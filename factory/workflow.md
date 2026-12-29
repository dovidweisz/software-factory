# Lead workflow

## Installed project preflight

From a trusted central checkout, run `python3 /central/software-factory/scripts/install.py status /target --revision FULL_APPROVED_FACTORY_COMMIT` before starting a task that discovers local roles and skills. Obtain the expected commit from the reviewed project pin or protected environment configuration. If the overlay is absent or fails validation, stop and have the environment owner restore it from the approved release. Repeat the integrity check before executing the local verifier.

## Delivery default

Act as technical lead for the product owner's outcome. Apply the
[delivery checks](delivery.md) at planning, before opening a PR, during
hosted review and at final verification. Record evidence in the
[task record](templates/task.md).

Apply the [private preview guide](private-previews.md) when onboarding a project
or changing delivery. Default to GitHub Actions builds and tests, private, verified
previews per eligible web PR and human owner merges only. Keep
protected acceptance separate. Never enable deployment or external permissions
from this default alone.

## Task workflow

1. Read the constitution, owner profile, and applicable project rules. Confirm the intended result, affected entry points, allowed operations, and how the owner will evaluate the change. Onboard an unfamiliar or inconsistent project using [the onboarding guide](onboarding.md).
2. Route the work using impact, reversibility, trust boundaries, data sensitivity, and uncertainty. A localized, reversible change is low risk. Functional changes are standard risk. Consequential schema changes, authorization or sensitive data changes, breaking contracts, and high-uncertainty changes are high risk. Select relevant roles and skills from [the catalog](catalog.md). Escalate before implementing significant UX or architectural changes.
3. Use [task coordination](coordination.md) to record work and dependencies in shared checkouts. Resolve any dependency affecting the scope before editing the affected area. Use native delegation when supported. Give the implementer scoped ownership and assign independent reviewers after there is a patch to examine. Parallelize independent exploration or reviews. Provide reviewers the actual diff and reproduction steps. Record identities and evidence. When custom roles are unavailable, use native general-purpose workers with the corresponding role instructions, or hand off to an independent human or CLI session when delegation is unavailable.
4. Make focused Conventional Commits unless a reviewed project standard specifies a different convention. Explain the change in the subject and its rationale in the body when useful. Check the candidate range and keep each commit functional. Review the manifest and commands before running the verifier (`.factory-runtime/scripts/verify.py` in an installed
   project, `scripts/verify.py` in the factory repository) with
   `PATH/checks.json --trust-manifest` in an authorized isolated checkout. This checks automation only.
   For acceptance, use the protected environment's independently pinned central verifier and a separate fresh
   candidate checkout. The verifier and authenticated attestation live outside the candidate. Keep the developer
   overlay in the development checkout. An authorized verifier assembles the attestation from authenticated reviews
   of the exact candidate revision and verifies each role assignment. Require a successful
   `--accept --trusted-attestation FILE` invocation before factory acceptance. High risk requires a revision-bound
   owner decision. Keep checks that require the development overlay separate from the acceptance run unless the
   protected workflow independently provisions and verifies that input.
   When the project uses an overlay, the protected invocation supplies `--factory-revision FULL_APPROVED_FACTORY_COMMIT`
   even if the candidate does not contain a pin file. The attestor independently reruns the external installer's
   pinned status check on the development overlay immediately before recording `factory_revision` in the trusted
   attestation. The gate checks that the attested revision agrees with the protected option and any tracked
   `.factory/factory-revision`. The gate relies on the attestor for the overlay's actual integrity.
5. Fix evidenced causes and rerun affected checks. Allow up to two focused fix-and-recheck attempts per unresolved finding during the pilot. Ask the affected reviewer to re-review a material correction. Stop early for an approval or permission boundary. Escalate after the retry limit with the observed result, options, consequences, and approval needed.
6. Use [the decision record](templates/decision.md) for consequential changes and [the exception record](templates/exception.md) for a narrowly scoped departure. Keep requester and reviewer distinct. Present unresolved disagreements with supporting evidence and obtain owner approval for significant decisions.
7. Check the protected delivery status. Distinguish a candidate ready for review from a verified outcome. Submit the patch and an owner-facing evidence report. State the product behavior verified, mandatory check and review outcomes, open findings, rollback implications, and remaining human decisions. Track repeats, time, and cost where observable. Include the approval and evidence links available to the owner.
