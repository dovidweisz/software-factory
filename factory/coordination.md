# Coordinate work in a shared repository

The coordination registry records work in Git's common directory so linked worktrees in one local repository can see each other's tasks. Use it to make dependencies visible when a refactor changes the conventions or shared structures that concurrent tasks rely on. SQLite serializes claim changes in a transaction. The registry is local and gates operations issued through its CLI. For work spanning separate clones or Cloud environments, designate a common checkout for registry operations and arrange an explicit maintainer handoff for sessions without access to it.

## Describe the work

Use the [task record](templates/task.md) to capture the intended outcome, branch, baseline revision, and relevant semantic areas. Choose area keys from the project standard. Use a parent area for a deliberately broad change and a narrower child for a scoped change. For example, `module/billing/invoices` overlaps `module/billing` and `module/billing/invoices/rendering`. It is independent of `module/billing/refunds`. Pick areas based on dependencies and conventions, even when files are in different folders.

- Feature tasks describe areas they rely on. Feature peers can proceed in parallel. Coordinate ordinary overlapping edits with the other implementers and review the resulting integration.
- Shared refactors claim the semantic areas whose structure or convention they change. Every feature or refactor that intersects a claim checks for and records the prerequisite before editing the affected area. Work outside that area can proceed.
- Apply the baseline to the requested edits. Register incidental structural cleanup as a separate refactor. If a feature needs the cleanup first, establish the order with the affected task owners.

## Registry commands

Use the reviewed central script or verified installed copy. Run branch-sensitive operations in the registered task checkout. In these examples, `coord` is a shell function for the chosen script and checkout.

```sh
coord() { python3 /factory/scripts/coordinate.py --repo /project "$@"; }
coord list
coord register feature-17 --type feature --owner session-a --area module/billing/invoices
coord register refactor-24 --type refactor --owner session-b --area module/billing/invoices \
  --base refs/heads/main --baseline-evidence 'Decision and characterization check reference' \
  --for-task feature-17
coord register feature-25 --type feature --owner session-c --area module/billing/invoices --depends-on refactor-24
coord ready feature-17
```

Register the refactor from its dedicated branch, using the project's trusted local integration ref. Use `--for-task` only after agreeing with the affected active feature owners. Repeat `--area` or `--for-task` for additional areas or affected features. Use `coord depend feature-17 refactor-24 --owner session-a` to record a dependency separately. If replacing an abandoned prerequisite, pass its ID with `--replace`.

## Keep a refactor separate

Register necessary refactoring as its own task. Agree on the affected areas,
establish a working baseline with the applicable checks and characterization
coverage, and acquire the claim on a dedicated branch before editing. Submit
a separate PR. Keep behavior changes, fixes, and features in separate tasks.
Run the baseline checks again, demonstrate that the application still works,
and request independent review of the diff and evidence. Keep requirements
for owner approval in force.

After approval, prioritize integrating the refactor to unblock dependent
branches. The responsible reviewer or maintainer authorizes and performs the
merge. Dependents can inspect completion in the registry even when the agent
who created the refactor session is no longer running.

## Resolve dependencies and integrate

Record the baseline revision and the trusted local integration ref. A ready result reflects the registry and local Git evidence at the time of the check. Recheck before editing a dependent area or submitting it for review. Once a prerequisite lands, update the dependent branch through the team's approved workflow. Re-evaluate the new baseline, rerun affected checks, and obtain any needed re-review. A registry operation does not replace Git integration, review, or owner approval.

After the approved integration, run `coord complete refactor-24 --owner session-b --evidence REVIEW_REFERENCE`. The registry checks the dedicated branch tip against the trusted local base. Refresh the local ref through the project's approved Git workflow if it is stale.
Keep the dedicated branch ref until completion is recorded. Completion currently
requires the refactor tip to be reachable from the base, as with an ordinary
merge or fast-forward. Squash and rebase integrations change that identity and
cannot release the claim through this command. Agree on a compatible integration
method before work begins. The evidence argument records a reference. A
trusted reviewer and existing acceptance checks establish approval. Feature and other ordinary task completions use the same command to record their outcome.

Renew an active task with `coord renew TASK --owner SESSION`. To stop it, run `coord abandon TASK --owner SESSION --reason REASON` and resolve each affected dependency explicitly. After 24 hours of inactivity, a different reviewer may use `coord recover TASK --reviewer DIFFERENT_SESSION --reason REASON` after independently confirming it is safe to recover and recording the evidence. Inspect the corresponding branch and integration evidence before clearing stale work. Preserve in-progress work and escalate disagreements over refactor ownership.

## Commit subject check

Run the centrally pinned checker from a trusted job or use the verified
installed copy during development.

```sh
python3 /factory/scripts/check_commits.py --repo /project --base "$reviewed_base" --head "$candidate"
```

Supply a full-history checkout and an ancestor base. The check evaluates the
candidate range only, including any merge commits in that range. Give merge
commits a Conventional Commit subject as well, or point a protected job at the
explicit candidate before synthetic CI merge commits. For a recorded project
override, pass its approved full-match regular expression with `--pattern`
from reviewed configuration. Reviewers still verify focus, reversibility, and
functional evidence. The checker verifies subjects.

The registry cannot coordinate separate object stores or detect semantic areas
an agent fails to declare. Keep approvals and merge authority in the project's
protected workflow. Where sessions cannot reach the designated registry, keep
potentially overlapping refactors pending until a maintainer records the claim
or dependency on their behalf.
