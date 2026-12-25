# Software Factory

A general-purpose autonomous engineering harness, built around native Codex capabilities. Cohesion over perfection; evidence over assertions; incremental improvement over rewrites.

**Current status:** Founding specification and bootstrap assignment only. No factory implementation, CI gates, Figma integration, deployment, or automated orchestration exists yet.

## Start here

- [Founding specification](SPECIFICATION.md) — the product philosophy, architecture, UX, verification, governance and open decisions.
- [First implementation assignment](FIRST_ASSIGNMENT.md) — concrete MVP deliverables and acceptance criteria.
- [AGENTS.md](AGENTS.md) — concise repository instructions for Codex.
- [Milestone 1 issue](https://github.com/dovidweisz/software-factory/issues/1) — implementation tracking.

## Start in Codex Cloud

1. Open [Codex](https://chatgpt.com/codex) and select or create an environment for this private repository, `dovidweisz/software-factory`. If it is not visible, grant only the needed repository access through the GitHub connection.
2. Keep the default sandbox constraints and use no secrets, paid services or extra integrations. This bootstrap is documentation-only so it has no initial build or setup dependencies.
3. Start a task with this prompt:

> Read AGENTS.md, SPECIFICATION.md, and FIRST_ASSIGNMENT.md. Implement milestone 1 using the repository's principles and native Codex subagents where available. Verify actual capabilities, write and run reproducible tests, and return a proposed change with evidence and limitations. Do not deploy, auto-merge, modify another repository or incur additional charges.

4. Review the task output and proposed changes before accepting them. The initial task should validate the actual capabilities available in Cloud and record any differences from the CLI. If supported, create a PR for review; do not merge automatically.

## Local alternative

Clone this repository in an authorized development environment and open Codex in its root with the same task prompt. Confirm the actual installed version supports the intended custom agents and skills before relying on them.

The factory's reusable capabilities should live here; each application's own standards and decisions live in its own repository.
