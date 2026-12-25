# Factory installation and lifecycle

## Decision

Use a local overlay generated from a full, reviewed Git commit in the central
factory repository. Environment setup can materialize the same pin before a
Cloud session, and a CLI user can run the same installer in a local checkout.
Python and Git are enough. There is no release service, package registry,
background process, or runtime network requirement once the central objects are
available.

| Approach | Trade-off |
| --- | --- |
| Git submodule | Gives the target a native commit pin, but requires submodule initialization and repository access in each environment. The nested checkout still needs integration with root discovery paths. |
| Versioned package | Can encapsulate a release, but introduces packaging and distribution work. Codex's project discovery paths still need materialization. |
| Environment setup from a Git commit | Reuses the existing source of truth and works with an authorized local checkout. The target stores a small optional pin and handoff. Each developer environment recreates the local overlay. |

Guidance, the owner profile, workflows, the verifier, commit checker, coordination tool, and blank templates live
under `.factory-runtime/`. Generated regular role files use namespaced
`factory-*` names in `.codex/agents/`. Generated skills use
`.agents/skills/factory-*/SKILL.md`. The manifest at
`.factory-runtime/manifest.json` lists the commit ID and expected SHA-256
digest of each managed file. Status compares the manifest and installed bytes
with a fresh derivation from the pinned commit in the central checkout.
Propose improvements in the central repository and upgrade to the resulting
reviewed commit.

Project-owned guidance, verification config, decisions, exceptions, and debt
stay in the target repository. For example, track `.factory/project.md`,
`.factory/checks.json` where appropriate for its command working directory,
and `.factory/decisions/`, `.factory/exceptions/`, and `.factory/debt.md`.
Copy a blank template to a project-owned path before filling it in. The
installer leaves existing root guidance intact. Add the printed short handoff
to `AGENTS.md` through the project's own review process, or direct the agent
to the installed workflow in a task prompt.

## Commands

Use Python 3.10+ and Git on Linux or macOS. Run the tool from a reviewed
central checkout, passing an authorized target Git root and the full central
commit ID. The installer reads committed Git objects. It does not use changes
in the central working tree as release content. Keep both the current and new
pin available in the central checkout for upgrades. A project can record the
full reviewed pin in a tracked file such as `.factory/factory-revision` and
have its environment setup read that file. The tool does not write that pin.

```sh
python3 /central/software-factory/scripts/install.py install /target --revision "$factory_revision"
python3 /central/software-factory/scripts/install.py install /target --revision "$factory_revision" --apply
python3 /central/software-factory/scripts/install.py status /target --revision "$factory_revision"
python3 /central/software-factory/scripts/install.py upgrade /target --revision "$next_revision"
python3 /central/software-factory/scripts/install.py upgrade /target --revision "$next_revision" --apply
python3 /central/software-factory/scripts/install.py uninstall /target
python3 /central/software-factory/scripts/install.py uninstall /target --apply
```

Mutating commands preview by default. Installation is idempotent at the same
pin. Upgrade removes obsolete files only when their installed bytes still match
the previous release. To return to an earlier version after a completed
upgrade, run `upgrade` with the earlier reviewed commit. Uninstall removes
only inventory-owned files with matching bytes. Empty parent directories can
remain. Conflicting, tracked, modified, missing, or symlinked managed paths
stop the operation. Restore from the pinned version only after preserving and
reviewing local changes. Files from the old copy bootstrap have no lifecycle
inventory and are left in place. Review them in the target repository before
migrating and retire only copies you can identify independently.

Each applied operation holds a local lock and writes a recovery journal in the
target Git metadata before changing files. The coordination tool stores local task state in the common Git directory, outside the overlay inventory. Install, upgrade, and uninstall preserve that task state. If interrupted, preview
`install.py rollback /target`, then rerun it with `--apply` to restore the
prior state. Later conflicting edits block rollback. Preserve and reconcile
those edits before retrying. Run lifecycle operations with the target idle.
The journal handles process interruption and retries. It does not coordinate
arbitrary concurrent editors or guarantee recovery from filesystem corruption
or a power failure. The Git metadata and managed paths must support same-filesystem
atomic replacement.

## Git and acceptance

Install and upgrade maintain a marked section in the target's local
`info/exclude`. Every entry is an exact inventory path, including the manifest.
Uninstall removes the section. Other exclusion entries and the tracked
`.gitignore` stay intact. If the managed section was manually edited or project
ignore rules make the overlay visible, correct the conflict before proceeding.
The exclusion update participates in previews and journal recovery. Use a
standalone checkout for development. Linked worktrees share a Git exclude
file and the installer declines to manage an overlay there.

Before using the overlay, and again before recording factory acceptance,
run the status command above from the trusted central checkout with the
approved pin. Status fails on a missing overlay, different pin, changed
bytes, missing managed file, or altered manifest. Do not run a modified local
verifier. Preserve local edits and propose an upstream change if needed.

Run protected acceptance in a separate clean candidate checkout with the
reviewed verifier outside it. For an installed project, the protected job
supplies `--factory-revision "$factory_revision"`. The independent attestor
runs the pinned status check on the developer overlay immediately before
recording the same full pin as `factory_revision` in the trusted attestation.
The protected job verifies that attested pin and any pin tracked by the
candidate. Do not materialize the developer overlay in that checkout. The gate still rejects preexisting ignored or untracked
files and any tracked or hidden-index changes. To retain expected ignored
build output, the protected invocation may add
`--allow-ignored-output dist` (repeatable for specific literal relative
directories). This applies only to output created during checks, inside the
specified directories, that Git already ignores. It does not exempt tracked
changes, symlinks, or unrelated untracked files. Keep the protected attestation
and collected reports outside the candidate.
