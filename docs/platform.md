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

Use a reviewed commit in the central factory repository. The target setup materializes guidance and scripts locally under `.factory-runtime/` and places regular role and skill files under `.codex/agents/factory-*.toml` and `.agents/skills/factory-*/SKILL.md`. A target can opt into local Git exclusions for those generated paths. Existing `AGENTS.md` stays in place. The target owner may track a short handoff and the project pin. Keep the protected acceptance checkout separate from the runtime overlay so it can verify the tracked candidate from a fresh checkout.

In a disposable Git checkout, `git check-ignore` confirmed that local exclusions hid generated regular role and skill files. The installed CLI app-server probe from that checkout reported that project configuration was disabled until trusted, then exited with a read-only filesystem error despite directing SQLite and logging to writable scratch. Git exclusion and file placement were verified. Live discovery of these ignored files remains unverified in CLI and Cloud.

See the [installation guide](installation.md) for target setup and pinning commands.

## Start a session

- **Cloud:** Select the target environment and branch with the reviewed project pin and prepare the runtime before starting the session. Ask Codex to read `AGENTS.md`, run the factory workflow, and identify available on-demand skills and native delegation before routing a scoped task.
- **CLI:** From a writable, trusted checkout, run `codex -C /path/to/target`. Make the trust decision in the normal CLI flow after reviewing the project files. Check the skill picker and request an independent, read-only custom role task. Confirm the displayed role, instructions and evidence before reporting named delegation. CLI versions and workspace policy determine what is available.
- **Manual fallback:** When skill discovery is unavailable, read the selected `SKILL.md` by path. When named delegation is unavailable, give a native child the relevant role instructions and a bounded task. If native delegation is unavailable, use a separate reviewer session or a qualified human. Give the reviewer the diff, acceptance criteria, applicable standard, and authorized checks. Leave the review blocked until that reviewer has returned evidence.

Use the [factory workflow](../factory/workflow.md) for routing, gates, retry boundaries, and escalation.
