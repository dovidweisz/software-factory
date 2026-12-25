# Codex platform and target bootstrap

## Repository files Codex discovers

| Surface | Factory location | Evidence |
| --- | --- | --- |
| Scoped guidance | Root `AGENTS.md`. A project may add narrower guidance in subdirectories. | Official [AGENTS.md guide](https://developers.openai.com/codex/guides/agents-md) and [upstream instruction loader](https://github.com/openai/codex/blob/main/codex-rs/codex-home/src/instructions/mod.rs). |
| Project configuration | `.codex/config.toml` when a project needs settings. CLI project configuration depends on workspace trust. This factory ships no settings overrides. | Official [configuration guide](https://developers.openai.com/codex/config-basic) and [upstream project configuration tests](https://github.com/openai/codex/blob/main/codex-rs/core/src/config/config_loader_tests.rs). |
| Custom roles | `.codex/agents/*.toml`. Each file has a `name`, `description`, and `developer_instructions`. | Official [subagents guide](https://developers.openai.com/codex/subagents) and [upstream role loader](https://github.com/openai/codex/blob/main/codex-rs/agent-roles/src/loader.rs) and [TOML parser](https://github.com/openai/codex/blob/main/codex-rs/agent-roles/src/agent_role_config.rs). |
| On-demand skills | `.agents/skills/<name>/SKILL.md`. Use YAML front matter with `name` and `description`, followed by the instructions. | Official [skills guide](https://developers.openai.com/codex/skills) and [upstream skill discovery tests](https://github.com/openai/codex/blob/main/codex-rs/app-server/tests/suite/v2/skills_list.rs). |

The Cloud proxy returned HTTP 403 for the developer site. The OpenAI Codex repository's documentation entry points and the upstream loaders and tests linked above were reachable and inspected.

## Capability record

- The Cloud task provided native subagent tools and a separate child completed the platform assignment. Its spawn tool accepted a task and instructions without a custom role selector. Pass the relevant role file as task context on that surface and record generic versus named delegation as observed.
- `codex --version` reported `0.172.0-alpha.2`. `codex features list` showed the legacy `multi_agent` flag enabled and `multi_agent_v2` disabled. Feature flags alone do not verify a spawn or file discovery.
- `codex app-server --print-startup-config` returned parseable JSON. `codex debug prompt-input` and a local app-server session hit a read-only CLI state directory. Launching the app server with an isolated SQLite path produced a warning that untrusted project configuration is disabled and then another read-only error. Live CLI role, instruction, and skill discovery remained unverified. The Cloud tool inventory did not establish repository skill discovery for a fresh task.
- The initial environment verified a read-only Git lookup for its configured factory checkout. Other projects need their own repository authorization and must be available to the session. A local path or a reference in a prompt grants no access.

## Target runtime

Use a reviewed commit in the central factory repository. The target setup materializes guidance and scripts locally under `.factory-runtime/` and places regular role and skill files under `.codex/agents/factory-*.toml` and `.agents/skills/factory-*/SKILL.md`. The installer writes exact local Git exclusions for those generated paths. Existing `AGENTS.md` stays in place. The target owner may track a short handoff and the project pin. Keep the protected acceptance checkout separate from the runtime overlay so it can verify the tracked candidate from a fresh checkout.

In a disposable Git checkout, `git check-ignore` confirmed that local exclusions hid generated regular role and skill files. The installed CLI app-server probe from that checkout reported that project configuration was disabled until trusted, then exited with a read-only filesystem error despite directing SQLite and logging to writable scratch. Git exclusion and file placement were verified. Live discovery of these ignored files remains unverified in CLI and Cloud.

See the [installation guide](installation.md) for target setup and pinning commands.

## Prepare a fresh Cloud environment

Prefer attaching the target and the central factory as separate repositories in
the environment settings. Select the target revision to develop and the
reviewed central revision for the installer. Use the actual mounted checkout
paths. Set `factory_source` and `target_root` to those checkout roots and set
`factory_revision` to the full reviewed commit ID. Verify the attached central
checkout before running its installer:

```sh
test "$(git -C "$factory_source" rev-parse HEAD)" = "$factory_revision"
```

If only the target is attached, an HTTPS fetch is an alternative when the
Cloud environment and GitHub connection authorize the central repository.
Repository access scoped to selected repositories can require attaching the
central repository even if GitHub access is otherwise available. With
checkout-only access, use the attached checkout. Use the platform's existing
Git proxy and leave TLS verification in place.

For the HTTPS path, run the following on the Cloud machine with an
full owner-reviewed commit ID in `factory_revision`. Set `target_root` to the
absolute path of the target checkout. The example uses a new scratch checkout.

```sh
mkdir -p /workspace/scratch
factory_source=$(mktemp -d /workspace/scratch/factory-central-XXXXXX)
git -C "$factory_source" init -q
git -C "$factory_source" fetch --no-tags \
  https://github.com/dovidweisz/software-factory.git "$factory_revision"
git -C "$factory_source" switch --detach "$factory_revision"
```

Once either source is ready, use its installer with the target's Git root and
reviewed pin. Run preview first to inspect the paths and then apply it in the
target developer checkout.

```sh
python3 "$factory_source/scripts/install.py" install "$target_root" --revision "$factory_revision"
python3 "$factory_source/scripts/install.py" install "$target_root" --revision "$factory_revision" --apply
python3 "$factory_source/scripts/install.py" status "$target_root" --revision "$factory_revision"
```

In the running Cloud machine, two fresh disposable checkouts exercised these
steps together. The Git proxy fetched reviewed installer commit `ac170cc` by
full ID over HTTPS without additional credentials. The installer verified 19
payload files and their manifest, left the target's Git status clean, and
Git confirmed that the generated UX agent and skill were ignored. Pinned
status rejected a deliberate change to the verifier. After restoring the
fixture, uninstall preserved the original local exclusions and tracked files.
This verifies setup commands in Cloud. It does not establish discovery in a
new Cloud task.

A CLI app-server probe from the installed target attempted a skill list
with the target explicitly trusted and SQLite and logs directed to writable
scratch paths. The CLI exited with a read-only filesystem error before
returning a verified skill list. Automatic discovery of ignored roles and
skills in a fresh Cloud task or CLI session remains unverified.

## Start a session

- **Cloud:** Select the target environment and branch with the reviewed project pin and prepare and verify the runtime before starting the session. Start a new task in the target checkout and ask it to identify which generated roles and skills it sees before routing any work. Follow the manual fallback if they are absent or their discovery cannot be confirmed.
- **CLI:** From a writable, trusted checkout, run `codex -C /path/to/target`. Make the trust decision in the normal CLI flow after reviewing the project files. Check the skill picker and request an independent, read-only custom role task. Confirm the displayed role, instructions and evidence before reporting named delegation. CLI versions and workspace policy determine what is available.
- **Manual fallback:** After pinned status succeeds, ask the lead to read `.factory-runtime/factory/workflow.md` directly. When skill discovery is unavailable, give the lead the explicit skill path, for example `.agents/skills/factory-ux/SKILL.md`. When named delegation is unavailable, give a native child the relevant installed role file, for example `.codex/agents/factory-ux.toml`, and a bounded task. If native delegation is unavailable, use a separate reviewer session or a qualified human. Give the reviewer the diff, acceptance criteria, applicable standard, and authorized checks. Leave the review blocked until that reviewer has returned evidence.

Use the [factory workflow](../factory/workflow.md) for routing, gates, retry boundaries, and escalation.
